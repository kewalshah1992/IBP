"""The export: one DuckDB file and CSVs that match the gold tables."""

from __future__ import annotations

import csv

import duckdb

from vera_ekg.export import export
from vera_ekg.ontology import load_ontology


def test_export_matches_gold(built, tmp_path):
    counts = export(tmp_path, cat=built["cat"])
    onto = load_ontology()
    con = duckdb.connect(str(tmp_path / "halvern.duckdb"), read_only=True)
    gold = {r[0] for r in con.execute("SELECT table_name FROM duckdb_tables() WHERE schema_name = 'gold'").fetchall()}
    assert gold == {c.table_name for c in onto.classes.values()}
    for c in onto.classes.values():
        assert con.execute(f"SELECT count(*) FROM gold.{c.table_name}").fetchone()[0] == counts[c.table_name]
    assert con.execute("SELECT count(*) FROM graph.edge").fetchone()[0] == counts["graph.edge"] > 0
    # The control board's two ERP vendors are one supplier in gold.
    assert con.execute("SELECT count(DISTINCT source_id) FROM gold.supplies WHERE target_id = 'ITM-30000001'").fetchone()[0] == 1
    with open(tmp_path / "csv" / "supplier" / "supplier.csv", encoding="utf-8", newline="") as f:
        assert sum(1 for _ in csv.reader(f)) - 1 == counts["supplier"]
    assert "gold.supplier" in (tmp_path / "README.md").read_text(encoding="utf-8")


def test_export_can_run_twice(built, tmp_path):
    export(tmp_path, csv=False, cat=built["cat"])
    export(tmp_path, csv=False, cat=built["cat"])
    assert (tmp_path / "halvern.duckdb").exists() and not (tmp_path / "csv").exists()
