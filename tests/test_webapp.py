"""The Vera IBP web app: every role gets a working app, and nobody sees what their role can't."""

from __future__ import annotations

import pytest
import yaml
from fastapi.testclient import TestClient

from vera_ekg.ontology import REPO_ROOT
from vera_ekg.webapp.app import create_app
from vera_ekg.webapp.insights import INSIGHTS, visible

POLICY = yaml.safe_load((REPO_ROOT / "spec" / "access_policy.yaml").read_text(encoding="utf-8"))["personas"]
ROLES = list(POLICY)
ALL_CQS = {i.id for i in INSIGHTS}


@pytest.fixture(scope="module")
def client(built):
    return TestClient(create_app(built["cat"]))


def get(client, path, role, **params):
    r = client.get(path, params={"role": role, **params})
    assert r.status_code == 200, (path, role, r.text)
    return r.json()


def test_sign_in_lists_one_person_per_role(client):
    people = client.get("/api/people").json()
    assert sorted(p["role"] for p in people) == sorted(ROLES)
    assert all(p["person"]["name"] for p in people)


def test_the_page_and_its_assets_are_served(client):
    assert "Vera IBP" in client.get("/").text
    for asset in ("app.js", "app.css", "vendor/cytoscape.min.js"):
        assert client.get(f"/static/{asset}").status_code == 200


@pytest.mark.parametrize("role", ROLES)
def test_every_role_gets_a_home_page_and_its_own_insights(client, role):
    me = get(client, "/api/me", role)
    expected = set(visible(set(me["domains"])))
    assert set(me["insights"]) == expected
    home = get(client, "/api/home", role)
    assert {a["id"] for a in home["attention"]} <= expected
    listed = {i["id"] for g in get(client, "/api/insights", role)["groups"] for i in g["items"]}
    assert listed == expected


@pytest.mark.parametrize("role", ROLES)
def test_hidden_insights_are_refused_not_just_hidden(client, role):
    shown = set(get(client, "/api/me", role)["insights"])
    for cq in sorted(ALL_CQS - shown):
        assert client.get(f"/api/insights/{cq}", params={"role": role}).status_code == 403
    for cq in sorted(shown):
        assert get(client, f"/api/insights/{cq}", role)["id"] == cq


def test_roles_see_different_sets(client):
    sets = {r: set(get(client, "/api/me", r)["insights"]) for r in ROLES}
    assert sets["executive"] == ALL_CQS
    assert sets["sales"] < ALL_CQS and "CQ06" not in sets["sales"]
    assert sets["data_steward"] == {"CQ03", "CQ12"}


def test_insight_numbers_come_from_the_validated_answers(client):
    answers = client.app.state.workspace.answers
    cq02 = get(client, "/api/insights/CQ02", "executive")
    assert str(len(answers["CQ02"]["delayed_shipments"])) in cq02["headline"]
    assert cq02["source"]["validated"] is True
    cq12 = get(client, "/api/insights/CQ12", "data_steward")
    assert cq12["details"], "CQ12 should list the conflicting records"


def test_entity_page_respects_access(client):
    sup = get(client, "/api/entities/SUP-100001", "executive")
    assert sup["title"] == "Lumen Controls Ltd" and sup["graph"]["nodes"][0]["center"]
    assert sup["connections"]
    # Sales has no supplier domain, so the supplier page is refused.
    assert client.get("/api/entities/SUP-100001", params={"role": "sales"}).status_code in (403, 404)


def test_search_only_returns_what_the_role_can_see(client):
    exec_hits = get(client, "/api/search", "executive", q="Lumen")["matches"]
    assert any(m["id"] == "SUP-100001" for m in exec_hits)
    sales_hits = get(client, "/api/search", "sales", q="Lumen")["matches"]
    assert not any(m["label"] == "Supplier" for m in sales_hits)


def test_metrics_and_plan_comparison(client):
    metrics = {m["id"]: m for m in get(client, "/api/metrics", "fpa")}
    assert metrics["KPI-EBITDA"]["available"]
    r = get(client, "/api/metrics/KPI-EBITDA", "fpa", by="product_family_id", plan="PV-FY26M12-CONS-FIN")
    assert r["rows"] and r["total"]
    c = get(client, "/api/compare", "fpa", metric="KPI-GM-PCT", base="PV-FY26M11-POR-FIN", compare="PV-FY26M12-CONS-FIN", period="FY27-Q1")
    assert c["change"].startswith("+") and c["drivers"]["decisions"]
    assert all(p["name"] for d in c["drivers"]["decisions"] for p in d["approved_by"])


def test_unknown_role_is_rejected(client):
    assert client.get("/api/home", params={"role": "intruder"}).status_code in (400, 403, 404)


# ---------------------------------------------------------------------------------------------- control tower, what-if, reveal
@pytest.mark.parametrize("role", ROLES)
def test_control_tower_shows_only_what_the_role_can_see(client, role):
    t = get(client, "/api/tower", role)
    domains = set(get(client, "/api/me", role)["domains"])
    assert ("bridge" in t) == ({"finance", "plan", "product"} <= domains)
    if "map" in t:
        assert bool(t["map"]["suppliers"]) == ("supplier" in domains)


def test_control_tower_numbers_agree_with_the_validated_answers(client):
    answers = client.app.state.workspace.answers
    t = get(client, "/api/tower", "executive")
    assert t["map"]["summary"]["at_risk"] == len(answers["CQ02"]["delayed_shipments"])
    assert round(t["capacity"]["peak"]["value"], 3) == answers["CQ11"]["peak_utilization"]
    gap = t["bridge"]["start"]["value"] - t["bridge"]["end"]["value"]
    assert gap == pytest.approx(answers["CQ06"]["ebitda_gap_usd"], abs=1)
    assert t["flow"]["total"] == pytest.approx(sum(x["value"] for x in t["flow"]["links"]) / 2, rel=1e-6)


def test_planned_port_closure_reproduces_the_scenario(client):
    a = client.app.state.workspace.answers["CQ02"]
    s = get(client, "/api/simulate", "executive", kind="port", target="SITE-USLGB", start="FY27-W02")
    two = s["results"][1]
    layers = {x["key"]: x for x in two["layers"]}
    assert layers["shipments"]["count"] == len(a["delayed_shipments"])
    assert layers["parts"]["count"] == len(a["components"])
    assert layers["products"]["count"] == a["finished_goods"]
    assert two["orders"]["count"] == a["open_orders_exposed"]
    assert two["orders"]["value"] == pytest.approx(a["open_order_value_exposed_usd"], abs=1)
    assert two["money"]["exact"] and two["money"]["revenue"] == pytest.approx(a["scenario_revenue_at_risk_usd"], abs=1)
    one, three = s["results"][0], s["results"][2]
    assert not one["money"]["exact"] and one["money"]["revenue"] < two["money"]["revenue"] <= three["money"]["revenue"] + 1


def test_supplier_outage_only_stops_parts_nobody_else_supplies(client):
    s = get(client, "/api/simulate", "executive", kind="supplier", target="SUP-100001", start="FY27-W01")
    parts = {x["key"]: x for x in s["results"][1]["layers"]}["parts"]
    assert parts["count"] >= 1 and all(p["id"].startswith("ITM-") for p in parts["items"])


def test_what_if_and_reveal_respect_roles(client):
    assert client.get("/api/simulate", params={"role": "sales", "kind": "port"}).status_code == 403
    assert client.get("/api/reveal", params={"role": "sales"}).status_code == 403
    assert get(client, "/api/me", "sales")["features"] == {"simulate": False, "reveal": False}
    s = get(client, "/api/simulate", "sourcing", kind="supplier", target="SUP-100001", start="FY27-W01")
    # Sourcing sees suppliers and cost, but not customers or orders.
    assert s["hidden"] == ["customers and orders"]
    assert all(r["orders"] is None and r["money"] is not None for r in s["results"])
    assert all("customers" not in {x["key"] for x in r["layers"]} for r in s["results"])


def test_reveal_finds_the_duplicate_vendor_and_the_hidden_parent(client):
    answers = client.app.state.workspace.answers
    r = get(client, "/api/reveal", "supply_planner")
    a1, a2 = r["act1"], r["act2"]
    assert len(a1["erp"]) == 2 and len({v["tax_id"] for v in a1["erp"]}) == 1 and {v["master_id"] for v in a1["erp"]} == {"SUP-100001"}
    assert sorted(v["share"] for v in a1["erp"]) == [0.4, 0.6]
    assert a2["parent"]["id"] == answers["CQ03"]["parent"]
    assert sorted(c["id"] for c in a2["children"]) == sorted(answers["CQ03"]["children"])
    assert a2["parts"] == sorted(answers["CQ03"]["items"])
    assert r["stats"]["duplicates"] == 4 and r["stats"]["steward"] == 10


def test_requests_wait_their_turn_instead_of_failing(client):
    """The warehouse connections refuse overlapping calls; the app must queue them (the startup warm-up overlaps)."""
    from concurrent.futures import ThreadPoolExecutor

    paths = ["/api/people", "/api/me", "/api/home", "/api/search", "/api/metrics", "/api/insights"] * 4
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda p: client.get(p, params={"role": "executive", "q": "Lumen"}).status_code, paths))
    assert codes == [200] * len(paths)
