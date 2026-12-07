"""The access layer: entity lookup, traversal, metrics from the registry, explanations, personas, tools."""

from __future__ import annotations

import inspect
import json
import math

import pytest
import yaml

from vera_ekg.access import AccessDenied, open_ekg
from vera_ekg.access.ekg import EKG
from vera_ekg.access.tools import TOOLS, call
from vera_ekg.ontology import REPO_ROOT

METRICS = yaml.safe_load((REPO_ROOT / "ontology" / "metrics.yaml").read_text(encoding="utf-8"))["metrics"]
Q1 = ["FY27-M01", "FY27-M02", "FY27-M03"]


@pytest.fixture(scope="module")
def ekg(built):
    return open_ekg(built["cat"])


@pytest.fixture(scope="module")
def key(built):
    return json.loads((built["data"] / "truth" / "answer_key.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ entities
def test_find_entity_tolerates_typos(ekg):
    top = ekg.find_entity("main controll board")["matches"][0]
    assert top["id"] == "ITM-30000001" and top["score"] > 0.9


def test_find_entity_by_id_is_exact(ekg):
    assert ekg.find_entity("sup-100001")["matches"] == [
        dict(id="SUP-100001", label="Supplier", name="Lumen Controls Ltd", score=1.0)]


def test_get_entity_has_properties_and_relationships(ekg):
    e = ekg.get_entity("SUP-100001")
    assert e["properties"]["country_code"] == "TW"
    assert {"direction": "in", "edge": "ORDERED_FROM", "other": "PurchaseOrder"}.items() <= next(
        r for r in e["relationships"] if r["edge"] == "ORDERED_FROM").items()


def test_traverse_finds_everything_a_decision_affects(ekg):
    counts = ekg.traverse("DEC-FY26M12-001", hops=1, direction="out", edges=["AFFECTS"])["counts"]
    assert counts == {"Item": 1, "PurchaseOrder": 4, "Site": 2, "Supplier": 1}


def test_traverse_up_the_bom_reaches_every_product_using_the_board(ekg, key):
    found = ekg.traverse("ITM-30000001", hops=4, direction="out", edges=["COMPONENT_OF"])["entities"]
    fgs = {f["id"] for f in found if ekg.get_entity(f["id"])["properties"]["item_type"] == "finished_good"}
    assert len(fgs) == key["CQ01"]["finished_goods"]
    assert all(f["path"][1] == "-[COMPONENT_OF]->" for f in found)


# ------------------------------------------------------------------ metrics
def test_every_metric_is_computable_or_says_what_is_missing():
    for m in METRICS:
        assert m["domain"] and (("sql" in m and bool(m["dimensions"])) != ("missing" in m)), m["id"]


@pytest.mark.parametrize("m", [m for m in METRICS if "sql" in m], ids=lambda m: m["id"])
def test_metric_sql_returns_its_dimensions_and_a_value(ekg, m):
    cols = [d[0] for d in ekg.con.execute(f"SELECT * FROM ({m['sql']}) LIMIT 0").description]
    assert set(m["dimensions"]) | {"num", "den"} <= set(cols)
    by = ["plan_version_id"] if "plan_version_id" in m["dimensions"] else []
    rows = ekg.get_metrics(m["id"], by=by)["rows"]
    assert rows and all(r["value"] is not None and math.isfinite(r["value"]) for r in rows)


def test_financial_metrics_agree_with_the_answer_key(ekg, key):
    for k, pv in key["CQ07"]["plan_versions"].items():
        rev = ekg.get_metrics("KPI-REVENUE", where={"plan_version_id": pv})["rows"][0]["value"]
        ebitda = ekg.get_metrics("KPI-EBITDA", where={"plan_version_id": pv})["rows"][0]["value"]
        assert rev == pytest.approx(key["CQ07"][k]["PNL-REV"], abs=0.01)
        assert ebitda == pytest.approx(key["CQ07"][k]["PNL-EBITDA"], abs=0.01)


def test_capacity_utilization_peak_agrees_with_the_answer_key(ekg, key):
    rows = ekg.get_metrics("KPI-CAP-UTIL", by=["fiscal_week"],
                           where={"plan_version_id": "PV-FY26M12-CONS-SUP", "resource_id": "RES-REF-A"})["rows"]
    assert round(max(r["value"] for r in rows), 3) == key["CQ11"]["peak_utilization"]
    assert [r["fiscal_week"] for r in rows if r["value"] > 1] == key["CQ11"]["weeks_over"]


def test_ratios_roll_up_from_numerators_and_denominators(ekg):
    by_family = ekg.get_metrics("KPI-GM-PCT", by=["product_family_id"], where={"plan_version_id": "PV-FY26M12-CONS-FIN"})["rows"]
    total = ekg.get_metrics("KPI-GM-PCT", where={"plan_version_id": "PV-FY26M12-CONS-FIN"})["rows"][0]
    assert total["value"] == pytest.approx(sum(r["numerator"] for r in by_family) / sum(r["denominator"] for r in by_family))
    assert total["value"] != pytest.approx(sum(r["value"] for r in by_family) / len(by_family))


def test_metric_guards(ekg):
    with pytest.raises(ValueError, match="needs a plan version"):
        ekg.get_metrics("KPI-EBITDA")
    with pytest.raises(ValueError, match="no dimension"):
        ekg.get_metrics("KPI-FILL-RATE", by=["region_id"])
    with pytest.raises(LookupError, match="Delivery records"):
        ekg.get_metrics("KPI-OTIF")


def test_metric_results_carry_lineage(ekg):
    r = ekg.get_metrics("KPI-EBITDA", where={"plan_version_id": "PV-FY26M12-CONS-FIN"})
    assert r["lineage"][0]["run"] == "RUN-FY26M12-CONS-FIN" and r["lineage"][0]["input_snapshot_tag"] == "cycle-fy26m12"
    assert r["as_of"] == {"cycle": "PC-FY26-M12", "snapshot_tag": "cycle-fy26m12"}


# ------------------------------------------------------------------ explanations
def test_explain_change_reproduces_the_margin_story(ekg, key):
    cq = key["CQ08"]
    x = ekg.explain_change("KPI-GM-PCT", cq["previous"], cq["current"], where={"fiscal_month": Q1})
    assert sum(c["numerator_change"] for c in x["contributions"]) == pytest.approx(cq["q1_gm_change_usd"], abs=0.01)
    d = x["drivers"]
    assert [a["id"] for a in d["assumptions_added"]] == cq["assumptions_added"]
    ch = d["assumptions_changed"][0]
    assert (ch["previous"], ch["current"], ch["from_value"], ch["to_value"]) == (
        cq["assumption_changed"]["previous"], cq["assumption_changed"]["current"],
        cq["assumption_changed"]["from_pct"], cq["assumption_changed"]["to_pct"])
    assert sorted(x["id"] for x in d["decisions"]) == cq["decisions"]
    assert {r["pnl_line_id"] for r in x["pnl_lines"]} >= {"PNL-REV", "PNL-COGS-MAT", "PNL-GM"}


# ------------------------------------------------------------------ personas
def test_personas_see_only_their_domains(built):
    sales = open_ekg(built["cat"], persona="sales")
    with pytest.raises(AccessDenied):
        sales.get_entity("SUP-100001")
    with pytest.raises(AccessDenied):
        sales.get_metrics("KPI-EBITDA", where={"plan_version_id": "BUDGET"})
    assert {m["id"] for m in sales.list_metrics()} == {"KPI-FCST-ACC", "KPI-FCST-BIAS", "KPI-FILL-RATE", "KPI-OTIF",
                                                       "KPI-INV-DAYS", "KPI-CAP-UTIL", "KPI-PREMIUM-FREIGHT"}
    assert all(m["label"] != "Supplier" for m in sales.find_entity("lumen controls")["matches"])
    assert "Supplier" not in sales.traverse("ITM-30000001", hops=2)["counts"]


def test_unknown_persona_is_refused(built):
    with pytest.raises(AccessDenied):
        open_ekg(built["cat"], persona="intern")


# ------------------------------------------------------------------ tools
def test_tool_schemas_match_the_functions():
    for t in TOOLS:
        params = set(inspect.signature(getattr(EKG, t["name"])).parameters) - {"self"}
        assert set(t["input_schema"]["properties"]) == params, t["name"]
        assert set(t["input_schema"].get("required", [])) <= params


def test_tool_calls_return_data_or_a_readable_error(ekg):
    assert call(ekg, "find_entity", {"text": "Port of Long Beach"})["matches"][0]["id"] == "SITE-USLGB"
    assert "metrics" in call(ekg, "list_metrics")
    assert "error" in call(ekg, "get_metrics", {"metric_id": "KPI-OTIF"})
    assert "error" in call(ekg, "traverse", {"start": "x"})
    assert "error" in call(ekg, "drop_table", {})


def test_every_role_can_see_the_questions_it_owns():
    from vera_ekg.ontology import load_ontology
    domain = {c.name: c.domain for c in load_ontology().classes.values()}
    policy = yaml.safe_load((REPO_ROOT / "spec" / "access_policy.yaml").read_text(encoding="utf-8"))["personas"]
    questions = yaml.safe_load((REPO_ROOT / "spec" / "competency_questions.yaml").read_text(encoding="utf-8"))["questions"]
    for q in questions:
        assert q["roles"], q["id"]
        needed = {domain[u] for u in q["uses"]}
        for role in q["roles"]:
            granted = policy[role]["domains"]
            assert granted == "all" or needed <= set(granted), f"{role} can't see all of {q['id']}: {needed - set(granted)}"

