"""Entity resolution: matching rules, steward decisions, and the planted master data problems."""

from __future__ import annotations

import duckdb
import pytest

from vera_ekg.lakehouse.build import build_bronze, build_silver
from vera_ekg.lakehouse.catalog import get_catalog
from vera_ekg.mockgen.__main__ import generate
from vera_ekg.resolution.matching import CHANNEL_WORDS, best_match, normalize
from vera_ekg.resolution.resolve import Resolver


def test_normalize_drops_legal_words_and_punctuation():
    assert normalize("Lumen Electronics Co., Ltd.") == normalize("LUMEN ELECTRONICS")


@pytest.mark.parametrize("query, method, confidence", [
    ("Brightline Home Stores - Central", "name_exact", 0.99),
    ("BRIGHTLINE HOME", "name_subset", 0.97),
    ("BRIGHTLINE HOME STORES CE", "abbreviation", 0.95),
])
def test_match_methods_are_ranked(query, method, confidence):
    candidates = {"CUS-210022": ["Brightline Home Stores - Central"], "CUS-210052": ["Appliance Galaxy - Northeast"]}
    m = best_match(query, candidates, CHANNEL_WORDS)
    assert (m.master_id, m.method, m.confidence) == ("CUS-210022", method, confidence)


def test_a_parent_account_is_not_matched_to_a_child_by_subset():
    m = best_match("BRIGHTLINE HOME STORES", {"CUS-210022": ["Brightline Home Stores - Central"],
                                              "CUS-210020": ["Brightline Home Stores"]}, CHANNEL_WORDS)
    assert m.master_id == "CUS-210020"


def test_unrelated_names_do_not_match():
    assert best_match("Northwind Traders", {"CUS-1": ["Appliance Galaxy - Northeast"]}, CHANNEL_WORDS).master_id is None


@pytest.fixture(scope="module")
def resolved(tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    generate(data)
    cat = get_catalog(tmp_path_factory.mktemp("warehouse"), fresh=True)
    con = duckdb.connect()
    build_bronze(cat, data / "raw")
    build_silver(cat, con, "cycle-test")
    return Resolver(con).run()


def test_duplicate_lumen_vendor_merges_into_the_older_record(resolved):
    sx = resolved["mdm__supplier_xref"]
    lumen = sx[(sx.system == "erp") & sx.source_name.str.contains("lumen", case=False)]
    assert len(lumen) == 2 and lumen.master_id.nunique() == 1
    assert set(lumen.status) == {"survivor", "auto"}  # merged automatically, above the threshold


def test_every_record_resolves(resolved):
    for name in ("mdm__supplier_xref", "mdm__customer_xref"):
        assert resolved[name].master_id.isna().sum() == 0, name


def test_low_confidence_matches_wait_for_the_steward(resolved):
    q = resolved["mdm__review_queue"]
    assert len(q) == 10 and set(q.decision) == {"approved"} and set(q.decided_by) == {"PER-008"}
    assert (q.confidence < 0.97).all()


def test_lead_time_conflicts_are_flagged(resolved):
    lt = resolved["mdm__lead_time_conflicts"]
    assert len(lt) == 5 and (lt.sheet_lead_time_days > lt.erp_lead_time_days).all()
