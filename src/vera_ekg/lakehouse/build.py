"""Build the bronze, silver and gold layers.

bronze  Every source table landed unchanged (CSV columns stay text), plus _source_file and _batch.
silver  One SQL file per source table (transforms/silver/<system>/<table>.sql): clean names, types,
        fiscal periods instead of calendar dates, eaches instead of boxes, signs, unpivoted layouts.
        Still keyed by each source's own keys. Tagged with the planning cycle's data snapshot tag.
gold    One SQL file per ontology class (transforms/gold/<table>.sql), cast to a schema generated
        from the ontology. Master IDs are minted from system-of-record keys (spec/sources.yaml).
        Tables from the Vera app pass straight through. Scenario plans are written to their own
        Iceberg branch first; approved plan versions are tagged.
"""

from __future__ import annotations

import time
from pathlib import Path

import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pyiceberg.catalog.sql import SqlCatalog

from ..ontology import REPO_ROOT, ClassDef, load_ontology
from .catalog import create_view, expose, write_table

TRANSFORMS = REPO_ROOT / "transforms"
RAW = REPO_ROOT / "data" / "raw"
SILVER_FIRST = ["erp/fiscal_calendar", "erp/fiscal_month"]  # other silver SQL may join to these
PLAN_FACTS = ["forecast_value", "supply_plan_value", "financial_plan_value"]
PRIMITIVES = {"string": pa.string(), "integer": pa.int64(), "float": pa.float64(), "boolean": pa.bool_(),
              "date": pa.date32(), "datetime": pa.timestamp("us")}


# ------------------------------------------------------------------ schemas from the ontology
def arrow_schema(cls: ClassDef) -> pa.Schema:
    return pa.schema([pa.field(a.name, PRIMITIVES.get(a.range, pa.string()), nullable=not a.required)
                      for a in cls.attributes])


def conform(data: pa.Table, cls: ClassDef) -> pa.Table:
    """Select and cast columns to the ontology schema; fail on columns the ontology does not know."""
    schema = arrow_schema(cls)
    extra = set(data.column_names) - set(schema.names)
    if extra:
        raise ValueError(f"gold.{cls.table_name}: columns not in the ontology: {sorted(extra)}")
    cols = []
    for f in schema:
        if f.name in data.column_names:
            cols.append(data[f.name].cast(f.type))
        else:
            cols.append(pa.nulls(data.num_rows, f.type))
    return pa.table(cols, schema=pa.schema([pa.field(f.name, f.type) for f in schema]))


def _sql(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _view(con, cat, namespace: str, name: str) -> None:
    create_view(con, namespace, name, cat.load_table(f"{namespace}.{name}"))


# ------------------------------------------------------------------ bronze
def build_bronze(cat: SqlCatalog, raw: Path = RAW, batch: str = "cycle-fy26m12") -> dict[str, int]:
    counts = {}
    for system_dir in sorted(p for p in raw.iterdir() if p.is_dir()):
        for f in sorted(system_dir.iterdir()):
            if f.suffix == ".csv":
                df = pd.read_csv(f, dtype=str, keep_default_na=False)
                data = pa.Table.from_pandas(df, preserve_index=False)
            elif f.suffix == ".parquet":
                data = pq.read_table(f)
            else:
                continue
            rel = f"{system_dir.name}/{f.name}"
            data = data.append_column("_source_file", pa.array([rel] * data.num_rows, pa.string()))
            data = data.append_column("_batch", pa.array([batch] * data.num_rows, pa.string()))
            name = f"{system_dir.name}__{f.stem}"
            write_table(cat, "bronze", name, data)
            counts[name] = data.num_rows
    return counts


# ------------------------------------------------------------------ silver
def build_silver(cat: SqlCatalog, con: duckdb.DuckDBPyConnection, cycle_tag: str) -> dict[str, int]:
    expose(con, cat, "bronze")
    files = {p.relative_to(TRANSFORMS / "silver").with_suffix("").as_posix(): p for p in (TRANSFORMS / "silver").rglob("*.sql")}
    order = [k for k in SILVER_FIRST if k in files] + sorted(k for k in files if k not in SILVER_FIRST)
    counts = {}
    for key in order:
        system, table = key.split("/")
        name = f"{system}__{table}"
        data = con.sql(_sql(files[key])).to_arrow_table()
        write_table(cat, "silver", name, data)
        _view(con, cat, "silver", name)
        counts[name] = data.num_rows
    # Vera app tables are already ontology-shaped: pass through without the load metadata
    for _ns, name in cat.list_tables("bronze"):
        if name.startswith("vera_app__"):
            data = con.sql(f"SELECT * EXCLUDE (_source_file, _batch) FROM bronze.{name}").to_arrow_table()
            write_table(cat, "silver", name, data)
            _view(con, cat, "silver", name)
            counts[name] = data.num_rows
    # the planning cycle reads this snapshot of silver: tag every table with the cycle's data snapshot tag
    for _ns, name in cat.list_tables("silver"):
        tbl = cat.load_table(f"silver.{name}")
        if tbl.current_snapshot() is not None:
            tbl.manage_snapshots().create_tag(tbl.current_snapshot().snapshot_id, cycle_tag).commit()
    return counts


# ------------------------------------------------------------------ master data
def build_mdm(cat: SqlCatalog, con: duckdb.DuckDBPyConnection, cycle_tag: str | None = None) -> dict[str, pd.DataFrame]:
    """Entity resolution between silver and gold: crosswalks, review queue, conflicts (silver.mdm__*).

    The crosswalks are tagged with the cycle like the rest of silver, so a plan can be traced to the
    exact matching decisions that were in force when it was made.
    """
    from ..resolution.resolve import Resolver
    out = Resolver(con).run()
    for name, df in out.items():
        tbl = write_table(cat, "silver", name, pa.Table.from_pandas(df, preserve_index=False))
        if cycle_tag and tbl.current_snapshot() is not None:
            tbl.manage_snapshots().create_tag(tbl.current_snapshot().snapshot_id, cycle_tag).commit()
        _view(con, cat, "silver", name)
    return out


# ------------------------------------------------------------------ gold
def build_gold(cat: SqlCatalog, con: duckdb.DuckDBPyConnection) -> dict[str, dict]:
    expose(con, cat, "silver")
    macros = TRANSFORMS / "gold" / "_macros.sql"
    if macros.exists():
        con.execute(macros.read_text(encoding="utf-8"))
    onto = load_ontology()
    report = {}
    for cls in sorted(onto.classes.values(), key=lambda c: c.table_name):
        name = cls.table_name
        sql_file = TRANSFORMS / "gold" / f"{name}.sql"
        if sql_file.exists():
            source, data = "sql", con.sql(_sql(sql_file)).to_arrow_table()
        elif cat.table_exists(f"silver.vera_app__{name}"):
            source, data = "vera_app", con.sql(f"SELECT * FROM silver.vera_app__{name}").to_arrow_table()
        else:
            source, data = "pending", arrow_schema(cls).empty_table()
        data = conform(data, cls)
        if name in PLAN_FACTS:
            _write_plan_fact(cat, con, name, data)
        else:
            write_table(cat, "gold", name, data)
        report[name] = dict(source=source, rows=data.num_rows)
    return report


def _what_if_versions(con) -> dict[str, str]:
    """Plan versions of what-if scenarios, mapped to the scenario's Iceberg branch."""
    rows = con.execute("""
        SELECT v.source_id AS plan_version_id, s.iceberg_branch
        FROM silver.vera_app__version_of_scenario v
        JOIN silver.vera_app__scenario s ON s.id = v.target_id
        WHERE s.scenario_type = 'what_if' AND s.iceberg_branch IS NOT NULL""").fetchall()
    return dict(rows)


def _write_plan_fact(cat, con, name: str, data: pa.Table) -> None:
    """Shared plans go to main and approved versions are tagged there. Each what-if scenario is built on its own
    branch from that base snapshot, then published to main so scenarios can be compared side by side."""
    branches = _what_if_versions(con)
    approved = dict(con.execute("SELECT id, iceberg_tag FROM silver.vera_app__plan_version "
                                "WHERE status = 'approved' AND iceberg_tag IS NOT NULL").fetchall())
    pv = data["plan_version_id"].to_pylist()
    tbl = write_table(cat, "gold", name, data.filter(pa.array([p not in branches for p in pv])))
    if tbl.current_snapshot() is None:
        return
    base = tbl.current_snapshot().snapshot_id
    ms = tbl.manage_snapshots()
    for version in sorted(set(pv) & set(approved)):
        ms = ms.create_tag(base, approved[version])
    for branch in sorted(set(branches.values())):
        ms = ms.create_branch(base, branch)
    ms.commit()
    for branch in sorted(set(branches.values())):
        rows = data.filter(pa.array([branches.get(p) == branch for p in pv]))
        if rows.num_rows:
            cat.load_table(f"gold.{name}").append(rows, branch=branch)  # built in isolation on its branch
            cat.load_table(f"gold.{name}").append(rows)  # published to main


def build_all(cat: SqlCatalog, raw: Path = RAW) -> dict:
    t0 = time.time()
    con = duckdb.connect()
    bronze = build_bronze(cat, raw)
    cycle = con.execute(f"SELECT data_snapshot_tag FROM read_parquet('{raw}/vera_app/planning_cycle.parquet') "
                        "WHERE status = 'in_progress'").fetchone()[0]
    silver = build_silver(cat, con, cycle)
    mdm = build_mdm(cat, con, cycle)
    gold = build_gold(cat, con)
    return dict(bronze=bronze, silver=silver, mdm=mdm, gold=gold, cycle_tag=cycle, seconds=round(time.time() - t0, 1))
