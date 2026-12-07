"""The property graph, derived from the ontology.

Every node class becomes a node element keyed by `id`. Every edge class becomes
one edge element keyed by (source_id, target_id); an edge whose target can be
several node types (a polymorphic edge, such as a decision that affects items,
suppliers or sites) becomes one element per target type, backed by a view that
keeps only the rows whose target is that type. SQL/PGQ engines (BigQuery Graph,
Spanner Graph, DuckPGQ) need each edge element to reference exactly one source
and one destination node table, which is why the split is needed.

Labels: an edge whose ontology label is used by no other element carries that
label with all its columns (SUPPLIES). Where several elements share a label
(LOCATED_IN for customers, sites and suppliers; AFFECTS for each target type of
a decision), each element also gets its own label with all its columns
(SupplierInRegion), and the shared label exposes only the columns every element
with it has in common. That satisfies the rule that a label must expose the
same properties wherever it is used. Labels are case-insensitive in GQL, so the
two kinds of label never coincide.

Facts and dimensions are not graph elements. Facts stay tables keyed by node
IDs and are reached through metrics; dimensions are lookups.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

from ..ontology import ClassDef, Ontology, load_ontology


def pascal(snake: str) -> str:
    return "".join(p.capitalize() for p in snake.split("_"))


@dataclass(frozen=True)
class NodeElement:
    name: str  # element name and label, e.g. Supplier
    table: str  # gold table, e.g. supplier
    columns: tuple[tuple[str, str], ...]  # (column, ontology range)
    has_name: bool


@dataclass(frozen=True)
class EdgeElement:
    name: str  # unique element name and label, e.g. DecisionAffectsItem
    label: str  # shared ontology label, e.g. AFFECTS
    edge_class: str  # ontology class, e.g. DecisionAffects
    table: str  # gold table, e.g. decision_affects
    view: str  # graph view or table backing the element, e.g. decision_affects__item
    source: str  # source node element name
    target: str  # target node element name
    columns: tuple[tuple[str, str], ...]
    split: bool  # True when this is one target type of a polymorphic edge
    labels: tuple[tuple[str, tuple[str, ...] | None], ...] = ()  # (label, columns; None = all columns)

    key = ("source_id", "target_id")


@dataclass(frozen=True)
class GraphSpec:
    nodes: tuple[NodeElement, ...]
    edges: tuple[EdgeElement, ...]
    shared_labels: dict[str, tuple[str, ...]]  # label -> columns common to every element carrying it

    def node(self, name: str) -> NodeElement:
        return next(n for n in self.nodes if n.name == name)


def _columns(cls: ClassDef) -> tuple[tuple[str, str], ...]:
    return tuple((a.name, a.range) for a in cls.attributes)


def build_spec(onto: Ontology | None = None) -> GraphSpec:
    onto = onto or load_ontology()
    classes = sorted(onto.classes.values(), key=lambda c: (c.domain, c.name))
    nodes = tuple(NodeElement(c.name, c.table_name, _columns(c), any(a.name == "name" for a in c.attributes))
                  for c in classes if c.role == "node")
    table_of = {c.name: c.table_name for c in classes}
    edges = []
    for c in classes:
        if c.role != "edge":
            continue
        pairs = [(s, t) for s in c.source for t in c.target]
        for s, t in pairs:
            split = len(pairs) > 1
            suffix = (table_of[t] if len(c.source) == 1 else f"{table_of[s]}__{table_of[t]}") if split else ""
            edges.append(EdgeElement(
                name=c.name + (t if len(c.source) == 1 else s + t) * split, label=c.label or c.name.upper(),
                edge_class=c.name, table=c.table_name, view=c.table_name + (f"__{suffix}" if split else ""),
                source=s, target=t, columns=_columns(c), split=split))
    shared: dict[str, tuple[str, ...]] = {}
    for label in sorted({e.label for e in edges}):
        sets = [[col for col, _ in e.columns] for e in edges if e.label == label]
        if len(sets) > 1:
            shared[label] = tuple(col for col in sets[0] if all(col in s for s in sets))
    edges = [replace(e, labels=((e.name, None), (e.label, shared[e.label])) if e.label in shared else ((e.label, None),))
             for e in edges]
    return GraphSpec(nodes, tuple(edges), shared)


@lru_cache(maxsize=1)
def spec() -> GraphSpec:
    return build_spec()
