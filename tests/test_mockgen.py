"""Checks on the mock data generator: determinism, ontology fit, source integrity, planted quirks and stories."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from vera_ekg.mockgen.__main__ import generate
from vera_ekg.ontology import REPO_ROOT


@pytest.fixture(scope="session")
def data_dir(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("data")
    generate(out)
    return out


def raw(data_dir: Path, system: str, table: str) -> pd.DataFrame:
    p = data_dir / "raw" / system
    return pd.read_csv(p / f"{table}.csv") if system == "planning_sheet" else pd.read_parquet(p / f"{table}.parquet")


@pytest.fixture(scope="session")
def ak(data_dir) -> dict:
    return json.loads((data_dir / "truth" / "answer_key.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ structure
def test_generation_is_deterministic(data_dir, tmp_path):
    first = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    second = generate(tmp_path)
    for part in ("raw", "truth"):
        assert {k: v["fingerprint"] for k, v in first[part].items()} == {k: v["fingerprint"] for k, v in second[part].items()}


def test_source_catalog_matches_generated_tables(data_dir):
    spec = yaml.safe_load((REPO_ROOT / "spec" / "sources.yaml").read_text(encoding="utf-8"))
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    generated = {tuple(k.split("/")) for k in manifest["raw"]}
    listed = {(s, t) for s, sys in spec["systems"].items() for t in sys["tables"]}
    assert generated == listed


def test_truth_covers_every_ontology_class(data_dir):
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    from vera_ekg.ontology import load_ontology
    assert set(manifest["truth"]) == {c.table_name for c in load_ontology().classes.values()}


# ------------------------------------------------------------------ source integrity
def test_erp_keys_resolve(data_dir):
    mara = set(raw(data_dir, "erp", "mara").MATNR)
    lfa1 = set(raw(data_dir, "erp", "lfa1").LIFNR)
    kna1 = set(raw(data_dir, "erp", "kna1").KUNNR)
    po = raw(data_dir, "erp", "po_open")
    so = raw(data_dir, "erp", "sales_order_open")
    stpo = raw(data_dir, "erp", "stpo")
    assert set(po.LIFNR) <= lfa1 and set(po.MATNR) <= mara
    assert set(so.KUNNR) <= kna1 and set(so.MATNR) <= mara
    assert set(stpo.IDNRK) <= mara and set(stpo.PARENT_MATNR) <= mara
    assert raw(data_dir, "erp", "mara").MATNR.str.len().eq(18).all()


def test_crm_references_resolve(data_dir):
    acct = raw(data_dir, "crm", "account")
    assert set(acct.ParentId.dropna()) <= set(acct.Id)
    pp = raw(data_dir, "crm", "promotion_product__c")
    assert set(pp.Product__c) <= set(raw(data_dir, "crm", "product2").Id)


def test_vera_app_uses_master_ids_from_truth(data_dir):
    truth_ids = set()
    for p in (data_dir / "truth").glob("*.parquet"):
        df = pd.read_parquet(p, columns=None)
        if "id" in df.columns:
            truth_ids |= set(df["id"])
    for edge in ("decision_affects", "gap_scoped_to", "assumption_about"):
        df = raw(data_dir, "vera_app", edge)
        assert set(df.target_id) <= truth_ids, edge


# ------------------------------------------------------------------ planted quirks
def test_duplicate_vendors_and_dual_looking_board(data_dir):
    lfa1 = raw(data_dir, "erp", "lfa1")
    assert len(lfa1) - lfa1.STCD1.replace("", None).nunique() >= 3  # shared tax IDs
    mara = raw(data_dir, "erp", "mara")
    board = mara[mara.BISMT == "CB-MAIN"].MATNR.iloc[0]
    pir = raw(data_dir, "erp", "purchasing_info_record")
    assert pir[(pir.MATNR == board) & (pir.QUOTA_PCT > 0)].LIFNR.nunique() == 2


def test_customer_quirks(data_dir):
    kna1 = raw(data_dir, "erp", "kna1")
    acct = raw(data_dir, "crm", "account")
    assert (kna1.ZZ_SFDC_ID == "").sum() > 0
    assert len(acct) == len(kna1) + 3
    assert set(acct.BillingCountry) == {"United States", "USA", "US"}


def test_finance_and_unit_quirks(data_dir):
    gl = raw(data_dir, "erp", "gl_actuals")
    assert (gl[gl.RACCT.astype(str).str.startswith("4")].HSL < 0).all()
    budget = raw(data_dir, "planning_sheet", "budget_fy27")
    assert {f"FY27 P{m:02d}" for m in range(1, 13)} <= set(budget.columns)
    po = raw(data_dir, "erp", "po_open")
    assert (po.MEINS == "BOX").any()


def test_lead_time_conflicts(data_dir):
    sheet = raw(data_dir, "planning_sheet", "supplier_lead_times")
    pir = raw(data_dir, "erp", "purchasing_info_record").merge(raw(data_dir, "erp", "mara")[["MATNR", "BISMT"]], on="MATNR")
    erp_lt = pir.groupby("BISMT").APLFZ.max()
    diff = sheet[sheet["Quoted Lead Time (days)"] != sheet["Part Number"].map(erp_lt)]
    assert len(diff) >= 5


# ------------------------------------------------------------------ planted stories
def test_cq01_main_board_ranks_first(ak):
    assert ak["CQ01"]["top_component_code"] == "CB-MAIN"
    assert ak["CQ01"]["finished_goods"] > ak["CQ01"]["ranking"][1]["finished_goods"]


def test_cq02_strike_exposure(ak):
    assert len(ak["CQ02"]["delayed_shipments"]) >= 10
    assert ak["CQ02"]["scenario_margin_at_risk_usd"] > 0


def test_cq03_shared_parent(ak):
    assert len(ak["CQ03"]["children"]) == 3 and ak["CQ03"]["open_po_value_usd"] > 0


def test_cq04_air_freight_pays_off(ak):
    assert ak["CQ04"]["net_value_usd"] > 0 and ak["CQ04"]["approved_by"] == "PER-001"


def test_cq06_cooking_drives_the_gap(ak):
    assert ak["CQ06"]["largest_family"] == "PF-COOK" and ak["CQ06"]["ebitda_gap_usd"] > 0


def test_cq07_margins_are_realistic(ak):
    cons = ak["CQ07"]["cons_fin"]
    assert 0.20 < cons["PNL-GM"] / cons["PNL-REV"] < 0.30
    assert 0.06 < cons["PNL-EBITDA"] / cons["PNL-REV"] < 0.12


def test_cq10_only_brightline_is_biased(ak):
    b = ak["CQ10"]["bias_by_account"]
    top = ak["CQ10"]["most_biased_account"]
    assert b[top] > 0.10
    assert all(abs(v) < 0.05 for k, v in b.items() if k != top)


def test_cq11_overload_in_black_friday_build(ak):
    weeks = [int(w[-2:]) for w in ak["CQ11"]["weeks_over"]]
    assert weeks and all(36 <= w <= 45 for w in weeks)
    assert ak["CQ11"]["peak_utilization"] > 1.05


def test_cq15_key_accounts_ranked(ak):
    assert len(ak["CQ15"]["ranking"]) >= 2
