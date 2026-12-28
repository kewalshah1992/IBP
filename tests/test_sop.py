"""The S&OP demo data: the client's scale, consistent IDs across tables, and every planted story findable."""

from __future__ import annotations

import json
from datetime import date

import duckdb
import pytest

from vera_ekg.sop.__main__ import build, write
from vera_ekg.sop.catalog import CATALOG


@pytest.fixture(scope="module")
def sop(tmp_path_factory):
    out = tmp_path_factory.mktemp("sop")
    g = build()
    counts = write(g, out)
    con = duckdb.connect(str(out / "sop.duckdb"), read_only=True)
    stories = json.loads((out / "stories.json").read_text(encoding="utf-8"))["stories"]
    return dict(con=con, counts=counts, stories=stories, out=out)


def q(con, sql, *params):
    return con.execute(sql, list(params)).fetchall()


def one(con, sql, *params):
    return q(con, sql, *params)[0][0]


def test_every_data_set_is_a_table_with_rows(sop):
    assert len(CATALOG) == 81  # the 80 client data sets plus the seed schedule
    assert all(sop["counts"][t] > 0 for t in CATALOG)
    for t, (domain, _) in CATALOG.items():
        assert (sop["out"] / "csv" / domain / f"{t}.csv").exists()
    assert one(sop["con"], "SELECT count(*) FROM _catalog") == 81


def test_matches_the_clients_scale(sop):
    con = sop["con"]
    active = one(con, "SELECT count(*) FROM sku WHERE lifecycle_status IN ('active', 'phase_out')")
    assert 2100 <= active <= 2450
    units = one(con, "SELECT sum(shipped_qty) FROM shipment_actual")
    assert 7_500_000 <= units <= 9_500_000
    assert one(con, "SELECT count(DISTINCT region_id) FROM market") == 6
    assert one(con, "SELECT count(DISTINCT erp_id) FROM erp_source_registry") == 4
    assert one(con, "SELECT count(*) FROM supplier WHERE supplier_type = 'contract_manufacturer'") == 12
    assert one(con, "SELECT count(*) FROM assembly_line") == 20
    buy = one(con, "SELECT count(*) FROM sku_location WHERE role = 'receiving_and_stocking'")
    assert 850 <= buy <= 1300
    assert one(con, "SELECT count(*) FROM location WHERE location_type = 'distribution_center' AND region_id = 'NA'") == 3
    prio = one(con, "SELECT sum(committed_units) FROM priority_commitment WHERE commitment_type = 'domestic_priority_sku'")
    assert prio > 1_000_000


@pytest.mark.parametrize(
    "table,column,ref,ref_column",
    [
        ("open_order", "sku_id", "sku", "sku_id"),
        ("shipment_actual", "customer_id", "customer", "customer_id"),
        ("locked_forecast", "sku_id", "sku", "sku_id"),
        ("inventory_on_hand", "location_id", "location", "location_id"),
        ("purchase_order", "supplier_id", "supplier", "supplier_id"),
        ("in_transit", "po_id", "purchase_order", "po_id"),
        ("production_schedule", "line_id", "assembly_line", "line_id"),
        ("production_schedule", "sku_id", "line_eligibility", "sku_id"),
        ("bom", "parent_sku_id", "sku", "sku_id"),
        ("sourcing_agreement", "sku_id", "sku", "sku_id"),
        ("route_leg", "to_location_id", "location", "location_id"),
        ("pos_sales", "customer_id", "customer", "customer_id"),
        ("product_transition", "from_sku_id", "sku", "sku_id"),
        ("sku_location", "planner_id", "app_user", "user_id"),
    ],
)
def test_ids_resolve_across_tables(sop, table, column, ref, ref_column):
    missing = one(
        sop["con"],
        f'SELECT count(*) FROM "{table}" t WHERE t."{column}" IS NOT NULL '
        f'AND t."{column}" NOT IN (SELECT "{ref_column}" FROM "{ref}")',
    )
    assert missing == 0


def test_rows_carry_their_regional_erp(sop):
    con = sop["con"]
    for t in ("sku", "customer", "open_order", "shipment_actual", "purchase_order"):
        assert one(con, f'SELECT count(*) FROM "{t}" WHERE source_erp IS NULL') == 0, t
    assert one(con, "SELECT count(DISTINCT source_erp) FROM sku") == 4


def test_story_priority_order_meets_full_lines(sop):
    s, con = sop["stories"]["S1_priority_vs_export"], sop["con"]
    assert one(con, "SELECT order_qty FROM open_order WHERE order_id = ?", s["order_id"]) == s["rush_units"]
    assert one(con, "SELECT order_type FROM open_order WHERE order_id = ?", s["order_id"]) == "rush"
    assert s["rush_units"] > 3 * s["na_dc_stock_units"]
    assert all(v >= 95 for v in s["firm_load_pct_by_line"].values())
    assert one(con, "SELECT sum(committed_units) FROM priority_commitment WHERE sku_id = ? AND commitment_type = 'export_commitment'", s["export_sku"]) > 0
    m = s["gross_margin_per_unit_usd"]
    assert m[s["priority_sku"]] > m[s["export_sku"]]  # gives the margin ranking something to rank


def test_story_lost_sales_vs_timing(sop):
    s, con = sop["stories"]["S2_lost_vs_timing"], sop["con"]
    lost = q(con, "SELECT DISTINCT reason_code FROM unfilled_demand WHERE sold_to_id = ? AND list_contains(?, sku_id) "
                  "AND event_date BETWEEN DATE '2026-12-07' AND DATE '2026-12-27'", s["retailer_id"], s["lost_skus"])
    assert ("no_stock",) in lost
    shelf = one(con, "SELECT max(on_hand_units) FROM retailer_inventory WHERE customer_id = ? AND list_contains(?, sku_id) "
                     "AND week_start BETWEEN DATE '2026-12-07' AND DATE '2026-12-28'", s["retailer_id"], s["lost_skus"])
    assert shelf == 0
    moved = one(con, "SELECT count(*) FROM order_change_log c JOIN open_order o USING (order_id) WHERE o.sold_to_id = ? "
                     "AND list_contains(?, o.sku_id) AND c.field = 'requested_date'", s["retailer_id"], s["timing_skus"])
    assert moved == s["shifted_order_lines"] > 0


def test_story_disruptions(sop):
    st, con = sop["stories"], sop["con"]
    a = st["S3a_late_container"]
    delay = one(con, "SELECT max(current_eta - original_eta) FROM in_transit WHERE container_id = ?", a["container_id"])
    assert delay == 9
    b = st["S3b_supplier_capacity_limit"]
    cap = one(con, "SELECT max_capacity_units FROM supplier_capacity WHERE supplier_id = ? AND family_id = ? AND month = ?",
              b["supplier_id"], b["family_id"], b["month"])
    assert cap == b["max_capacity_units"] < b["requirement_units"]
    assert one(con, "SELECT parent_supplier_id FROM supplier WHERE supplier_id = 'SUP-CM07'") == "SUP-PAR1"
    c = st["S3c_quality_hold"]
    assert one(con, "SELECT expected_release_date FROM quality_hold WHERE lot_id = ?", c["lot_id"]) == date(2027, 1, 12)
    d = st["S3d_vmi_shortage"]
    on_hand = one(con, "SELECT on_hand_units FROM vmi_stock WHERE component_id = ? AND snapshot_date = DATE '2027-01-04'", d["component_id"])
    assert on_hand == d["on_hand_units"] < d["firm_window_requirement_units"]
    e = st["S3e_line_breakdown"]
    assert one(con, "SELECT status FROM factory_event WHERE event_id = ?", e["event_id"]) == "open"


def test_story_launch_phase_out_and_slow_movers(sop):
    s, con = sop["stories"]["S4_portfolio"], sop["con"]
    assert {r[0] for r in q(con, "SELECT DISTINCT lifecycle_status FROM sku WHERE list_contains(?, sku_id)", s["launch_skus"])} == {"pre_launch"}
    assert one(con, "SELECT count(*) FROM shipment_actual WHERE list_contains(?, sku_id)", s["launch_skus"]) == 0
    assert one(con, "SELECT min(date) FROM production_schedule WHERE list_contains(?, sku_id)", s["launch_skus"]) >= date(2027, 2, 15)
    assert one(con, "SELECT count(*) FROM product_transition WHERE transition_type = 'successor_launch' AND launch_date = DATE '2027-03-01'") > 0
    assert 8 <= s["flagged_share_of_stock_value_pct"] <= 12


def test_firm_window_is_two_weeks(sop):
    con = sop["con"]
    assert one(con, "SELECT max(date) FROM production_schedule WHERE status = 'firm'") <= date(2027, 1, 17)
    assert one(con, "SELECT min(date) FROM production_schedule WHERE status = 'tentative'") >= date(2027, 1, 18)
