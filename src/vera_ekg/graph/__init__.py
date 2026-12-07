"""The property graph layer: generated views and DDL over the gold tables."""

from __future__ import annotations

import duckdb

from .generate import GRAPH_DIR


def connect(cat=None) -> duckdb.DuckDBPyConnection:
    """A DuckDB connection with the gold tables (read in place) and the graph views."""
    from ..lakehouse.catalog import expose, get_catalog

    con = duckdb.connect()
    expose(con, cat or get_catalog(), "gold")
    con.execute((GRAPH_DIR / "duckdb_views.sql").read_text(encoding="utf-8"))
    return con
