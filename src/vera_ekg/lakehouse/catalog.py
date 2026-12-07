"""Local Iceberg catalog and the bridge that lets DuckDB read Iceberg tables in place.

The catalog is a PyIceberg SQL catalog backed by SQLite, with table data as
Parquet files under warehouse/. DuckDB never copies those files: each Iceberg
table is exposed as a view over the data files of the snapshot being read.
On Google Cloud the same tables would be BigLake Iceberg tables in BigQuery.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from urllib.parse import unquote

import duckdb
import pyarrow as pa
from pyiceberg.catalog.sql import SqlCatalog
from pyiceberg.table import Table

from ..ontology import REPO_ROOT

WAREHOUSE = REPO_ROOT / "warehouse"
NAMESPACES = ("bronze", "silver", "gold")


def _local_path(uri: str) -> str:
    """A data file's location as a local path, on Linux, macOS and Windows ('file:///C:/x' -> 'C:/x')."""
    path = uri.removeprefix("file://")
    if re.match(r"^/[A-Za-z]:[/\\]", path):
        path = path[1:]
    if "%" in path and not Path(path).exists() and Path(unquote(path)).exists():
        path = unquote(path)
    return path


def get_catalog(path: Path = WAREHOUSE, fresh: bool = False) -> SqlCatalog:
    if fresh and path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)
    cat = SqlCatalog("vera", uri=f"sqlite:///{path}/catalog.db", warehouse=f"file://{path}")
    for ns in NAMESPACES:
        if (ns,) not in cat.list_namespaces():
            cat.create_namespace(ns)
    return cat


def sanitize(table: pa.Table) -> pa.Table:
    """Make an Arrow table writable to Iceberg: no null-typed columns, microsecond timestamps."""
    cols = []
    for field in table.schema:
        col = table[field.name]
        if pa.types.is_null(field.type):
            col = col.cast(pa.string())
        elif pa.types.is_timestamp(field.type) and field.type.unit != "us":
            col = col.cast(pa.timestamp("us"))
        elif pa.types.is_large_string(field.type):
            col = col.cast(pa.string())
        cols.append(col)
    return pa.table(cols, names=table.column_names)


def write_table(cat: SqlCatalog, namespace: str, name: str, data: pa.Table) -> Table:
    """Create (or replace) an Iceberg table and append the data as its first snapshot."""
    ident = f"{namespace}.{name}"
    if cat.table_exists(ident):
        cat.drop_table(ident)
    data = sanitize(data)
    tbl = cat.create_table(ident, schema=data.schema)
    if data.num_rows:
        tbl.append(data)
    return cat.load_table(ident)


def data_files(tbl: Table, snapshot_id: int | None = None) -> list[str]:
    if tbl.current_snapshot() is None:
        return []
    scan = tbl.scan(snapshot_id=snapshot_id) if snapshot_id else tbl.scan()
    return [_local_path(t.file.file_path) for t in scan.plan_files()]


def expose(con: duckdb.DuckDBPyConnection, cat: SqlCatalog, namespace: str, ref: str | None = None) -> list[str]:
    """Create a DuckDB view per Iceberg table in the namespace, reading its Parquet files in place."""
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {namespace}")
    names = []
    for _ns, name in cat.list_tables(namespace):
        tbl = cat.load_table(f"{namespace}.{name}")
        snap = tbl.metadata.refs[ref].snapshot_id if ref and ref in tbl.metadata.refs else None
        create_view(con, namespace, name, tbl, snap)
        names.append(name)
    return names


def create_view(con: duckdb.DuckDBPyConnection, namespace: str, name: str, tbl: Table, snapshot_id: int | None = None) -> None:
    """A DuckDB view over the table's Parquet files, with Iceberg column names.

    PyIceberg encodes characters such as spaces in Parquet field names ("Registry ID" -> "Registry_x20ID"),
    so columns are aliased back by position (Parquet files keep the Iceberg schema order).
    """
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {namespace}")
    files = data_files(tbl, snapshot_id)
    iceberg_names = [f.name for f in tbl.schema().fields]
    if files:
        listing = ", ".join(f"'{f}'" for f in files)
        parquet_names = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet([{listing}])").fetchall()]
        cols = ", ".join(f'"{p}" AS "{i}"' for p, i in zip(parquet_names, iceberg_names))
        con.execute(f"CREATE OR REPLACE VIEW {namespace}.{name} AS SELECT {cols} FROM read_parquet([{listing}])")
    else:
        con.register(f"_empty_{namespace}_{name}", tbl.schema().as_arrow().empty_table())
        con.execute(f"CREATE OR REPLACE VIEW {namespace}.{name} AS SELECT * FROM _empty_{namespace}_{name}")
