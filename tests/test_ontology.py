"""Structural checks on the ontology, metrics registry and competency questions."""

from __future__ import annotations

import yaml

from vera_ekg.ontology import DOMAIN_ORDER, GRAPH_ROLES, REPO_ROOT, load_ontology

ONTO = load_ontology()


def test_every_class_has_a_domain_and_role():
    for c in ONTO.classes.values():
        assert c.domain in DOMAIN_ORDER, f"{c.name}: unknown domain {c.domain!r}"
        assert c.role in GRAPH_ROLES, f"{c.name}: unknown graph_role {c.role!r}"
        assert c.description, f"{c.name}: missing description"


def test_all_ten_domains_have_nodes():
    for d in DOMAIN_ORDER:
        assert any(c.role == "node" for c in ONTO.by_domain(d)), f"domain {d} has no node types"


def test_edges_connect_node_types():
    for e in ONTO.edges:
        assert e.label and e.label.isupper(), f"{e.name}: label must be UPPER_SNAKE"
        assert e.source and e.target, f"{e.name}: missing source or target"
        for cls in (*e.source, *e.target):
            assert cls in ONTO.classes, f"{e.name}: {cls} is not a class"
            assert ONTO.classes[cls].role == "node", f"{e.name}: {cls} is not a node type"


def test_edge_label_is_unique_per_endpoint_pair():
    seen = {}
    for e in ONTO.edges:
        for s in e.source:
            for t in e.target:
                key = (s, e.label, t)
                assert key not in seen, f"{key} defined by both {seen.get(key)} and {e.name}"
                seen[key] = e.name


def test_facts_have_grain_columns_that_exist():
    for f in ONTO.facts:
        assert f.grain, f"{f.name}: missing grain"
        cols = {a.name for a in f.attributes}
        for g in f.grain:
            assert g in cols, f"{f.name}: grain column {g} is not an attribute"


def test_every_node_is_reachable_by_an_edge():
    linked = {c for e in ONTO.edges for c in (*e.source, *e.target)}
    orphans = [n.name for n in ONTO.nodes if n.name not in linked]
    assert not orphans, f"node types with no edges: {orphans}"


def test_metrics_registry_ids_unique_and_complete():
    metrics = yaml.safe_load((REPO_ROOT / "ontology" / "metrics.yaml").read_text(encoding="utf-8"))["metrics"]
    ids = [m["id"] for m in metrics]
    assert len(ids) == len(set(ids))
    for m in metrics:
        for key in ("id", "name", "definition", "formula", "unit", "direction", "grain"):
            assert m.get(key), f"{m.get('id')}: missing {key}"


def test_competency_questions_reference_real_classes():
    cqs = yaml.safe_load((REPO_ROOT / "spec" / "competency_questions.yaml").read_text(encoding="utf-8"))["questions"]
    assert len(cqs) >= 12
    for q in cqs:
        for cls in q["uses"]:
            assert cls in ONTO.classes, f"{q['id']}: {cls} is not in the ontology"
