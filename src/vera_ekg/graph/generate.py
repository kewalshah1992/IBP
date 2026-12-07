"""Render the property graph four ways from one spec (see spec.py).

- graph/duckdb_views.sql: graph views over the gold tables in DuckDB, plus a
  generic graph.node / graph.edge pair for plain-SQL traversal. Used by the
  prototype and its tests.
- graph/duckpgq.sql: the SQL/PGQ property graph for DuckDB's DuckPGQ extension.
- graph/bigquery.sql: views and the property graph for BigQuery Graph, reading
  the gold Iceberg tables in place (zero copy).
- graph/spanner.sql: tables and the property graph for Spanner Graph, which
  holds its own copy of the graph for low-latency serving.

Every file is generated: run `make graph`, never edit by hand.
"""

from __future__ import annotations

from pathlib import Path

from ..ontology import REPO_ROOT
from .spec import EdgeElement, GraphSpec, spec

GRAPH_DIR = REPO_ROOT / "graph"
HEADER = "-- Generated from the ontology by `make graph` (vera_ekg.graph). Do not edit by hand.\n"
SPANNER_TYPES = {"string": "STRING(MAX)", "integer": "INT64", "float": "FLOAT64", "boolean": "BOOL", "date": "DATE",
                 "datetime": "TIMESTAMP"}


def _filter(e: EdgeElement, gold: str, q=lambda x: x) -> str:
    """SELECT for one edge element over its gold table (keeps one target type for a split edge)."""
    target = spec().node(e.target).table
    where = f"\nWHERE e.target_id IN (SELECT id FROM {gold}{q(target)})" if e.split else ""
    return f"SELECT e.* FROM {gold}{q(e.table)} AS e{where}"


# ------------------------------------------------------------------ DuckDB (prototype)
def render_duckdb_views(g: GraphSpec) -> str:
    out = [HEADER, "CREATE SCHEMA IF NOT EXISTS graph;", "", "-- Node elements"]
    out += [f"CREATE OR REPLACE VIEW graph.{n.table} AS SELECT * FROM gold.{n.table};" for n in g.nodes]
    out += ["", "-- Edge elements (a polymorphic edge has one view per target type)"]
    out += [f"CREATE OR REPLACE VIEW graph.{e.view} AS {_filter(e, 'gold.')};" for e in g.edges]
    nodes = "\nUNION ALL ".join(
        f"SELECT '{n.name}' AS label, id, {'CAST(name AS VARCHAR)' if n.has_name else 'id'} AS name FROM graph.{n.table}"
        for n in g.nodes)
    edges = "\nUNION ALL ".join(
        f"SELECT '{e.name}' AS element, '{e.label}' AS label, '{e.source}' AS source_label, source_id, "
        f"'{e.target}' AS target_label, target_id FROM graph.{e.view}" for e in g.edges)
    out += ["", "-- Every node and every edge in one place, for plain-SQL traversal",
            f"CREATE OR REPLACE VIEW graph.node AS\n{nodes};", "", f"CREATE OR REPLACE VIEW graph.edge AS\n{edges};", ""]
    return "\n".join(out)


def render_duckpgq(g: GraphSpec) -> str:
    vertices = ",\n".join(f"  {n.table} LABEL {n.name}" for n in g.nodes)
    edges = ",\n".join(
        f"  {e.view}\n    SOURCE KEY (source_id) REFERENCES {g.node(e.source).table} (id)\n"
        f"    DESTINATION KEY (target_id) REFERENCES {g.node(e.target).table} (id)\n    LABEL {e.labels[0][0]}"
        for e in g.edges)
    return (f"{HEADER}-- DuckPGQ allows one label per element, so each edge uses its unique label.\n"
            "-- Run after graph/duckdb_views.sql, with the graph views on the search path.\n"
            "SET search_path = 'graph';\n\n"
            f"CREATE PROPERTY GRAPH vera_ekg\nVERTEX TABLES (\n{vertices}\n)\nEDGE TABLES (\n{edges}\n);\n")


# ------------------------------------------------------------------ Google Cloud
def _labels(labels) -> str:
    return "".join(
        f"\n      LABEL {name} " + ("PROPERTIES ALL COLUMNS" if cols is None
                                  else "PROPERTIES (" + ", ".join(f"`{c}`" for c in cols) + ")")
        for name, cols in labels)


def _edge_def(e: EdgeElement, g: GraphSpec, table: str) -> str:
    return (f"    {table} AS {e.name}\n      KEY (source_id, target_id)\n"
            f"      SOURCE KEY (source_id) REFERENCES {e.source} (id)\n"
            f"      DESTINATION KEY (target_id) REFERENCES {e.target} (id)" + _labels(e.labels))


def render_bigquery(g: GraphSpec, gold: str = "vera_gold", graph: str = "vera_graph") -> str:
    out = [HEADER,
           f"-- BigQuery Graph over the gold Iceberg tables, read in place from dataset {gold} (BigLake Iceberg",
           "-- tables over the same files the prototype writes). Views are only needed to split polymorphic",
           f"-- edges by target type; they live in dataset {graph} with the graph.", ""]
    q = lambda x: f"`{x}`"  # noqa: E731
    for e in g.edges:
        if e.split:
            out.append(f"CREATE OR REPLACE VIEW `{graph}.{e.view}` AS\n{_filter(e, gold + '.', lambda x: x)};\n")
    nodes = ",\n".join(f"    {gold}.{n.table} AS {n.name}\n      KEY (id)\n      LABEL {n.name} PROPERTIES ALL COLUMNS"
                       for n in g.nodes)
    edges = ",\n".join(_edge_def(e, g, f"{graph}.{e.view}" if e.split else f"{gold}.{e.table}") for e in g.edges)
    out.append(f"CREATE OR REPLACE PROPERTY GRAPH {q(graph + '.ekg')}\n  NODE TABLES (\n{nodes}\n  )\n"
               f"  EDGE TABLES (\n{edges}\n  );\n")
    return "\n".join(out)


def render_spanner(g: GraphSpec) -> str:
    def table(name: str, cols, key: tuple[str, ...]) -> str:
        body = ",\n".join(f"  `{c}` {SPANNER_TYPES.get(r, 'STRING(MAX)')}{' NOT NULL' if c in key else ''}" for c, r in cols)
        return f"CREATE TABLE {name} (\n{body}\n) PRIMARY KEY ({', '.join(key)});\n"

    out = [HEADER,
           "-- Spanner Graph holds its own copy of the graph for low-latency serving to agents and apps.",
           "-- A load job copies each gold table into the table of the same name; a polymorphic edge is",
           "-- loaded into one table per target type (the same SELECT as the BigQuery views).", ""]
    out += [table(n.table, n.columns, ("id",)) for n in g.nodes]
    out += [table(e.view, e.columns, e.key) for e in g.edges]
    nodes = ",\n".join(f"    {n.table} AS {n.name}\n      KEY (id)\n      LABEL {n.name} PROPERTIES ALL COLUMNS" for n in g.nodes)
    edges = ",\n".join(_edge_def(e, g, e.view) for e in g.edges)
    out.append(f"CREATE OR REPLACE PROPERTY GRAPH ekg\n  NODE TABLES (\n{nodes}\n  )\n  EDGE TABLES (\n{edges}\n  );\n")
    return "\n".join(out)


def render_all() -> dict[Path, str]:
    g = spec()
    return {GRAPH_DIR / "duckdb_views.sql": render_duckdb_views(g), GRAPH_DIR / "duckpgq.sql": render_duckpgq(g),
            GRAPH_DIR / "bigquery.sql": render_bigquery(g), GRAPH_DIR / "spanner.sql": render_spanner(g)}


def write_all() -> list[Path]:
    from .docs import render_graph_doc
    files = render_all()
    files[REPO_ROOT / "docs" / "graph.md"] = render_graph_doc()
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return list(files)
