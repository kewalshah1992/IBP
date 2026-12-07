"""The demo app: every story renders for every role, shows the validated numbers, and respects persona access."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from vera_ekg.demo.app import create_app
from vera_ekg.demo.stories import STORIES, usd


@pytest.fixture(scope="module")
def client(built):
    return TestClient(create_app(built["cat"]))


@pytest.fixture(scope="module")
def key(built):
    return json.loads((built["data"] / "truth" / "answer_key.json").read_text(encoding="utf-8"))


def metrics(story) -> dict[str, str]:
    return {m["label"]: m["value"] for s in story["steps"] for m in s["metrics"]}


def test_page_and_assets_are_served(client):
    assert "Vera IBP" in client.get("/").text
    for asset in ("app.js", "styles.css", "vendor/cytoscape.min.js"):
        assert client.get(f"/static/{asset}").status_code == 200


def test_meta_lists_stories_and_roles(client):
    meta = client.get("/api/meta").json()
    assert [s["id"] for s in meta["stories"]] == [s["id"] for s in STORIES]
    assert {"executive", "sales", "supply_planner"} <= {p["id"] for p in meta["personas"]}
    assert meta["as_of"] == {"cycle": "PC-FY26-M12", "snapshot_tag": "cycle-fy26m12"}


@pytest.mark.parametrize("persona", ["executive", "fpa", "demand_planner", "supply_planner", "sourcing", "sales", "data_steward"])
@pytest.mark.parametrize("story_id", [s["id"] for s in STORIES])
def test_every_story_renders_for_every_role(client, story_id, persona):
    r = client.get(f"/api/stories/{story_id}", params=dict(persona=persona))
    assert r.status_code == 200
    story = r.json()
    ids = {n["id"] for n in story["graph"]["nodes"]}
    assert all(e["source"] in ids and e["target"] in ids for e in story["graph"]["edges"])
    for n in story["graph"]["nodes"]:
        assert not story["steps"][n["step"] - 1]["locked"]
    for s in story["steps"]:
        assert s["title"] and s["narrative"] and (s["locked"] or s["metrics"])
        assert all(m["source"] for m in s["metrics"]), "every number needs a source"


def test_port_strike_shows_the_validated_numbers(client, key):
    m = metrics(client.get("/api/stories/port-strike").json())
    cq = key["CQ02"]
    assert m["Delayed shipments"] == str(len(cq["delayed_shipments"]))
    assert m["Orders at risk"] == f"{cq['open_orders_exposed']:,}"
    assert m["Order value at risk"] == usd(cq["open_order_value_exposed_usd"])
    assert m["Revenue at risk"] == usd(cq["scenario_revenue_at_risk_usd"])


def test_sourcing_shows_one_real_supplier_and_the_hidden_parent(client, key):
    story = client.get("/api/stories/sourcing").json()
    m = metrics(story)
    assert m["Vendors for the board"] == "2" and m["Real suppliers"] == "1"
    assert m["Products depending on it"] == str(key["CQ01"]["finished_goods"])
    assert m["Subsidiaries we depend on"] == str(len(key["CQ03"]["children"]))
    assert {n["scenes"][0] for n in story["graph"]["nodes"]} == {1, 2}


def test_margin_story_explains_the_change(client, key):
    m = metrics(client.get("/api/stories/margin").json())
    assert m["Change in gross margin"] == usd(key["CQ08"]["q1_gm_change_usd"])
    assert m["Changed assumption"] == "Steel cost: 3% → 8%"


def test_roles_see_only_their_domains(client):
    sales = client.get("/api/stories/port-strike", params=dict(persona="sales")).json()
    kinds = {n["kind"] for n in sales["graph"]["nodes"]}
    assert "Supplier" not in kinds and "Customer" in kinds
    assert [s["locked"] for s in sales["steps"]] == [True, True, True, False, False, True]
    assert all(s["locked"] for s in client.get("/api/stories/margin", params=dict(persona="sales")).json()["steps"])
    assert client.get("/api/entity/SUP-100001", params=dict(persona="sales")).status_code == 403
    assert client.get("/api/entity/SUP-100001", params=dict(persona="sourcing")).status_code == 200


def test_search_and_errors(client):
    assert client.get("/api/search", params=dict(q="main controll board")).json()["matches"][0]["id"] == "ITM-30000001"
    assert client.get("/api/stories/nope").status_code == 404
    assert client.get("/api/stories/margin", params=dict(persona="intern")).status_code == 404
