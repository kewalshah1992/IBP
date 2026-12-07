"""Checks on the lakehouse: bronze completeness, silver tags, gold schemas, Iceberg branches and tags, gold vs truth."""

from __future__ import annotations

import json

import duckdb
import pytest

from vera_ekg.lakehouse.build import arrow_schema, build_all
from vera_ekg.lakehouse.catalog import expose, get_catalog
from vera_ekg.lakehouse.compare import PENDING_ENTITY_RESOLUTION, compare
from vera_ekg.lakehouse.conformance import check
from vera_ekg.mockgen.__main__ import generate
from vera_ekg.ontology import load_ontology


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    generate(data)
    cat = get_catalog(tmp_path_factory.mktemp("warehouse"), fresh=True)
    summary = build_all(cat, raw=data / "raw")
    return dict(cat=cat, summary=summary, data=data, results=compare(cat, data / "truth"))


def test_bronze_lands_every_source_row(built):
    manifest = json.loads((built["data"] / "manifest.json").read_text())
    expected = {k.replace("/", "__"): v["rows"] for k, v in manifest["raw"].items()}
    assert built["summary"]["bronze"] == expected


def test_silver_is_tagged_with_the_cycle_snapshot(built):
    cat, tag = built["cat"], built["summary"]["cycle_tag"]
    assert tag == "cycle-fy26m12"
    for _ns, name in cat.list_tables("silver"):
        tbl = cat.load_table(f"silver.{name}")
        if tbl.current_snapshot() is not None:
            assert tag in tbl.metadata.refs, name


def test_gold_schemas_come_from_the_ontology(built):
    cat = built["cat"]
    for cls in load_ontology().classes.values():
        tbl = cat.load_table(f"gold.{cls.table_name}")
        assert tbl.schema().as_arrow().names == arrow_schema(cls).names, cls.table_name


def test_gold_matches_truth_everywhere(built):
    results = built["results"]
    differs = {k for k, v in results.items() if v["status"] != "match"}
    assert differs == set(PENDING_ENTITY_RESOLUTION) == set(), differs


@pytest.fixture(scope="session")
def gold(built):
    con = duckdb.connect()
    expose(con, built["cat"], "gold")
    return con


def test_merged_vendor_shows_the_board_is_single_sourced(gold):
    rows = gold.execute("""
        SELECT s.source_id, s.share_pct FROM gold.supplies s JOIN gold.item i ON i.id = s.target_id
        WHERE i.name ILIKE 'main control board'""").fetchall()
    assert len(rows) == 1 and abs(rows[0][1] - 1.0) < 1e-9  # the two Lumen records were one company


def test_every_reference_in_gold_resolves(gold):
    findings = check(gold)
    assert len(findings) > 150
    assert [f for f in findings if f["orphans"]] == []


def test_meridian_is_the_shared_parent_of_three_tier2_suppliers(gold):
    n = gold.execute("""
        SELECT count(*) FROM gold.supplier_owned_by o JOIN gold.supplier p ON p.id = o.target_id
        JOIN gold.supplier c ON c.id = o.source_id
        WHERE p.name ILIKE 'meridian%' AND c.tier = 2""").fetchone()[0]
    assert n == 3


def test_what_if_scenarios_live_on_their_own_branches(built):
    cat = built["cat"]
    tbl = cat.load_table("gold.financial_plan_value")
    refs = tbl.metadata.refs
    main = set(tbl.scan().to_pandas().plan_version_id)
    port = set(tbl.scan(snapshot_id=refs["scn-fy26m12-port"].snapshot_id).to_pandas().plan_version_id)
    tariff = set(tbl.scan(snapshot_id=refs["scn-fy26m12-tariff"].snapshot_id).to_pandas().plan_version_id)
    assert "PV-FY26M12-PORT-FIN" in port and "PV-FY26M12-TARIFF-FIN" not in port
    assert "PV-FY26M12-TARIFF-FIN" in tariff and "PV-FY26M12-PORT-FIN" not in tariff
    assert {"PV-FY26M12-PORT-FIN", "PV-FY26M12-TARIFF-FIN", "PV-FY26M12-CONS-FIN"} <= main


def test_approved_plan_versions_are_tagged(built):
    tbl = built["cat"].load_table("gold.financial_plan_value")
    tag = tbl.metadata.refs["pv-fy26m11-por-fin"]
    assert str(tag.snapshot_ref_type).lower().endswith("tag")
    assert "PV-FY26M11-POR-FIN" in set(tbl.scan(snapshot_id=tag.snapshot_id).to_pandas().plan_version_id)


def test_duckdb_reads_iceberg_files_in_place(built, tmp_path):
    con = duckdb.connect()
    expose(con, built["cat"], "gold")
    sql = con.execute("SELECT sql FROM duckdb_views() WHERE view_name = 'item'").fetchone()[0]
    assert "read_parquet" in sql and "warehouse" in sql
