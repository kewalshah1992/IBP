"""Load the LinkML ontology into a small, typed model that generators use.

The ontology (ontology/ibp.yaml) is the single source of truth. Everything
downstream - table schemas, graph views, property graph DDL and docs - is
generated from the model returned by `load_ontology()`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from linkml_runtime.utils.schemaview import SchemaView

REPO_ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY_PATH = REPO_ROOT / "ontology" / "ibp.yaml"

DOMAIN_ORDER = [
    "product",
    "network",
    "customer",
    "supplier",
    "time",
    "demand",
    "supply",
    "finance",
    "plan",
    "agent",
]

DOMAIN_TITLES = {
    "product": "Product",
    "network": "Network",
    "customer": "Customer and channel",
    "supplier": "Supplier",
    "time": "Time and shared reference data",
    "demand": "Demand",
    "supply": "Supply",
    "finance": "Finance",
    "plan": "Plan and decision",
    "agent": "Agent and value",
}

GRAPH_ROLES = {"node", "edge", "fact", "dimension"}


@dataclass(frozen=True)
class Attribute:
    name: str
    range: str
    required: bool
    description: str | None
    references: str | None  # class name when the attribute is a foreign key to a node


@dataclass(frozen=True)
class ClassDef:
    name: str
    domain: str
    role: str
    description: str
    attributes: tuple[Attribute, ...]
    label: str | None = None  # edges only
    source: tuple[str, ...] = ()  # edges only: allowed source node classes
    target: tuple[str, ...] = ()  # edges only: allowed target node classes
    grain: tuple[str, ...] = ()  # facts only
    shared_dimension: bool = False
    mappings: tuple[str, ...] = ()

    @property
    def table_name(self) -> str:
        """snake_case table name, e.g. BomComponent -> bom_component."""
        out = []
        for i, ch in enumerate(self.name):
            if ch.isupper() and i and not self.name[i - 1].isupper():
                out.append("_")
            out.append(ch.lower())
        return "".join(out)


@dataclass
class Ontology:
    classes: dict[str, ClassDef] = field(default_factory=dict)
    enums: dict[str, tuple[str, ...]] = field(default_factory=dict)  # enum name -> permissible values

    def by_role(self, role: str) -> list[ClassDef]:
        return [c for c in self.classes.values() if c.role == role]

    def by_domain(self, domain: str) -> list[ClassDef]:
        return [c for c in self.classes.values() if c.domain == domain]

    @property
    def nodes(self) -> list[ClassDef]:
        return self.by_role("node")

    @property
    def edges(self) -> list[ClassDef]:
        return self.by_role("edge")

    @property
    def facts(self) -> list[ClassDef]:
        return self.by_role("fact")

    @property
    def dimensions(self) -> list[ClassDef]:
        return self.by_role("dimension")


def _annotations(cls) -> dict[str, str]:
    return {k: str(v.value) for k, v in (cls.annotations or {}).items()}


def _ranges(slot) -> tuple[str, ...]:
    if slot.any_of:
        return tuple(x.range for x in slot.any_of)
    return (slot.range,)


@lru_cache(maxsize=4)
def load_ontology(path: str | Path = ONTOLOGY_PATH) -> Ontology:
    sv = SchemaView(str(path))
    all_classes = sv.all_classes()
    onto = Ontology(enums={n: tuple(e.permissible_values or ()) for n, e in sv.all_enums().items()})
    for name, cls in all_classes.items():
        if cls.abstract:
            continue
        ann = _annotations(cls)
        role = ann.get("graph_role", "")
        attrs = []
        source = target = ()
        for slot in sv.class_induced_slots(name):
            rng = slot.range or "string"
            is_node_ref = rng in all_classes and not all_classes[rng].abstract and (
                _annotations(all_classes[rng]).get("graph_role") in {"node", "dimension"}
            )
            if role == "edge" and slot.name == "source_id":
                source = _ranges(slot)
            elif role == "edge" and slot.name == "target_id":
                target = _ranges(slot)
            attrs.append(
                Attribute(
                    name=slot.name,
                    range=rng,
                    required=bool(slot.required or slot.identifier),
                    description=slot.description,
                    references=rng if is_node_ref else None,
                )
            )
        onto.classes[name] = ClassDef(
            name=name,
            domain=ann.get("domain", ""),
            role=role,
            description=" ".join((cls.description or "").split()),
            attributes=tuple(attrs),
            label=ann.get("label"),
            source=source,
            target=target,
            grain=tuple(g.strip() for g in ann.get("grain", "").split(",") if g.strip()),
            shared_dimension=ann.get("shared_dimension") == "true",
            mappings=tuple(cls.close_mappings or ()) + tuple(cls.exact_mappings or ()),
        )
    return onto
