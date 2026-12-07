"""The property graph: generated files, element rules, and the graph over the built warehouse."""

from __future__ import annotations

import pytest

from vera_ekg.graph import connect
from vera_ekg.graph.docs import render_graph_doc
from vera_ekg.graph.examples import EXAMPLES
from vera_ekg.graph.generate import SPANNER_TYPES, render_all
from vera_ekg.graph.spec import spec
from vera_ekg.ontology import REPO_ROOT, load_ontology


def test_generated_files_are_up_to_date():
    files = render_all()
    files[REPO_ROOT / "docs" / "graph.md"] = render_graph_doc()
    stale = [str(p.relative_to(REPO_ROOT)) for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    assert stale == [], f"run `make graph`: {stale}"


def test_every_node_and_edge_class_is_in_the_graph():
    onto, g = load_ontology(), spec()
    assert {n.name for n in g.nodes} == {c.name for c in onto.classes.values() if c.role == "node"}
    for c in onto.classes.values():
        if c.role == "edge":
            elements = [e for e in g.edges if e.edge_class == c.name]
            assert len(elements) == len(c.source) * len(c.target), c.name


def test_element_names_are_unique_and_labels_do_not_collide():
    g = spec()
    names = [n.name for n in g.nodes] + [e.name for e in g.edges]
    assert len({n.lower() for n in names}) == len(names)
    full = [n.name.lower() for n in g.nodes] + [lbl.lower() for e in g.edges for lbl, cols in e.labels if cols is None]
    assert len(set(full)) == len(full), "a label with all columns must belong to one element"
    shared = {lbl.lower() for lbl in g.shared_labels}
    assert not shared & set(full)


def test_a_property_has_one_type_across_the_graph():
    types: dict[str, set[str]] = {}
    for el in [*spec().nodes, *spec().edges]:
        for col, rng in el.columns:
            types.setdefault(col, set()).add(SPANNER_TYPES.get(rng, "STRING(MAX)"))
    assert {c: t for c, t in types.items() if len(t) > 1} == {}


@pytest.fixture(scope="module")
def graph(built):
    return connect(built["cat"])


def test_node_ids_are_unique_across_the_graph(graph):
    n, distinct = graph.execute("SELECT count(*), count(DISTINCT id) FROM graph.node").fetchone()
    assert n == distinct > 10_000


def test_edge_keys_are_unique(graph):
    for e in spec().edges:
        n, distinct = graph.execute(f"SELECT count(*), count(DISTINCT (source_id, target_id)) FROM graph.{e.view}").fetchone()
        assert n == distinct, e.view


def test_splitting_a_polymorphic_edge_keeps_every_row_once(graph):
    for table in {e.table for e in spec().edges if e.split}:
        gold = graph.execute(f"SELECT count(*) FROM gold.{table}").fetchone()[0]
        parts = sum(graph.execute(f"SELECT count(*) FROM graph.{e.view}").fetchone()[0]
                    for e in spec().edges if e.table == table)
        assert parts == gold > 0, table


def test_every_edge_end_is_a_node_of_the_declared_type(graph):
    bad = graph.execute("""
        SELECT e.element, count(*) FROM graph.edge e
        LEFT JOIN graph.node s ON s.id = e.source_id AND s.label = e.source_label
        LEFT JOIN graph.node t ON t.id = e.target_id AND t.label = e.target_label
        WHERE s.id IS NULL OR t.id IS NULL GROUP BY 1""").fetchall()
    assert bad == []


def run(graph, name):
    return graph.execute(next(x["sql"] for x in EXAMPLES if x["name"] == name)).fetchall()


def test_the_control_board_has_one_supplier(graph):
    assert run(graph, "single_source") == [("SUP-100001", "Lumen Controls Ltd")]


def test_meridian_reaches_finished_goods_through_three_subsidiaries(graph):
    rows = run(graph, "parent_exposure")
    assert {r[0] for r in rows} == {"GOLDEN BAY RESINS CO", "PEARL RIVER POLYMERS LTD", "SOUTHCOAST STEEL STRIP CO"}


def test_the_air_freight_decision_spans_four_kinds_of_entity(graph):
    assert dict(run(graph, "decision_scope")) == {"Item": 1, "PurchaseOrder": 4, "Site": 2, "Supplier": 1}


def test_neighborhood_of_the_port_reaches_shipments_and_suppliers(graph):
    kinds = dict(run(graph, "neighborhood"))
    assert kinds["Shipment"] > 0 and kinds["Supplier"] > 0 and kinds["Decision"] > 0
