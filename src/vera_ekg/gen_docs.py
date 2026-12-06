"""Generate docs/ontology.md from the ontology, metrics registry and competency questions.

Run with:  python -m vera_ekg.gen_docs
"""

from __future__ import annotations

from collections import Counter

import yaml

from vera_ekg.ontology import DOMAIN_ORDER, DOMAIN_TITLES, REPO_ROOT, load_ontology

DOCS = REPO_ROOT / "docs" / "ontology.md"
METRICS = REPO_ROOT / "ontology" / "metrics.yaml"
CQS = REPO_ROOT / "spec" / "competency_questions.yaml"

BASE_COLUMNS = {"id", "name", "source_id", "target_id"}


def _props(c) -> str:
    names = [a.name for a in c.attributes if a.name not in BASE_COLUMNS]
    return ", ".join(f"`{n}`" for n in names) or "-"


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def render() -> str:
    onto = load_ontology()
    metrics = yaml.safe_load(METRICS.read_text())["metrics"]
    cqs = yaml.safe_load(CQS.read_text())["questions"]

    out: list[str] = []
    w = out.append
    w("# Vera IBP ontology v0.1")
    w("")
    w("> Generated from `ontology/` by `python -m vera_ekg.gen_docs`. Do not edit by hand.")
    w("")
    w(
        f"**{len(onto.nodes)} node types, {len(onto.edges)} edge types, "
        f"{len(onto.facts)} fact tables, {len(onto.dimensions)} reference tables** "
        f"across the ten canonical domains of the product plan."
    )
    w("")
    w("- **Nodes** are business entities. One gold table per type, keyed by a master ID from entity resolution.")
    w("- **Edges** are typed, directed relationships with properties. One gold table per type.")
    w("- **Facts** are time-series values at a planning grain. They stay in tables; the graph points to them by key.")
    w("- **Reference tables** are shared lookups (units of measure, currencies).")
    w("- Shared dimensions (fiscal calendar, product, customer and geography hierarchies, P&L lines, KPIs) are marked ◆.")
    w("")

    # Domain map: count edges between domains
    w("## Domain map")
    w("")
    w("Arrows show edge types that connect node types in different domains (count in brackets).")
    w("")
    w("```mermaid")
    w("flowchart LR")
    for d in DOMAIN_ORDER:
        w(f'  {d}["{DOMAIN_TITLES[d]}"]')
    pairs: Counter = Counter()
    for e in onto.edges:
        for s in e.source:
            for t in e.target:
                sd, td = onto.classes[s].domain, onto.classes[t].domain
                if sd != td:
                    pairs[(sd, td)] += 1
    for (sd, td), n in sorted(pairs.items()):
        w(f"  {sd} -->|{n}| {td}")
    w("```")
    w("")

    for d in DOMAIN_ORDER:
        w(f"## {DOMAIN_TITLES[d]}")
        w("")
        nodes = [c for c in onto.by_domain(d) if c.role == "node"]
        edges = [c for c in onto.by_domain(d) if c.role == "edge"]
        facts = [c for c in onto.by_domain(d) if c.role == "fact"]
        dims = [c for c in onto.by_domain(d) if c.role == "dimension"]
        if nodes:
            w("**Nodes**")
            w("")
            w("| Node | Description | Properties |")
            w("|---|---|---|")
            for c in sorted(nodes, key=lambda c: c.name):
                mark = " ◆" if c.shared_dimension else ""
                maps = f" Maps to {', '.join(c.mappings)}." if c.mappings else ""
                w(f"| `{c.name}`{mark} | {_cell(c.description)}{maps} | {_props(c)} |")
            w("")
        if edges:
            w("**Edges**")
            w("")
            w("| Edge | Pattern | Description | Properties |")
            w("|---|---|---|---|")
            for c in sorted(edges, key=lambda c: c.name):
                src = " / ".join(c.source)
                tgt = " / ".join(c.target)
                w(f"| `{c.name}` | ({src})-[:{c.label}]->({tgt}) | {_cell(c.description)} | {_props(c)} |")
            w("")
        if facts:
            w("**Facts** (stay in tables)")
            w("")
            w("| Fact | Grain | Description | Measures |")
            w("|---|---|---|---|")
            for c in sorted(facts, key=lambda c: c.name):
                measures = [a.name for a in c.attributes if a.name not in c.grain and not a.references]
                w(
                    f"| `{c.name}` | {', '.join(c.grain)} | {_cell(c.description)} | "
                    f"{', '.join(f'`{m}`' for m in measures) or '-'} |"
                )
            w("")
        if dims:
            w("**Reference tables**")
            w("")
            for c in sorted(dims, key=lambda c: c.name):
                w(f"- `{c.name}`: {c.description}")
            w("")

    w("## Metrics registry")
    w("")
    w("Defined once in `ontology/metrics.yaml`; each metric becomes a `Kpi` node.")
    w("")
    w("| ID | Metric | Definition | Unit | Grain |")
    w("|---|---|---|---|---|")
    for m in metrics:
        w(f"| `{m['id']}` | {m['name']} | {_cell(m['definition'])} | {m['unit']} | {m['grain']} |")
    w("")

    w("## Competency questions")
    w("")
    w("What the EKG must answer, from the R1 features of the product plan. Each has a planted story in the mock data.")
    w("")
    w("| ID | Question | R1 feature | Planted story |")
    w("|---|---|---|---|")
    for q in cqs:
        w(f"| {q['id']} | {_cell(q['question'])} | {_cell(q['r1_feature'])} | {_cell(q['planted_story'])} |")
    w("")
    return "\n".join(out)


def main() -> None:
    DOCS.parent.mkdir(parents=True, exist_ok=True)
    DOCS.write_text(render())
    print(f"wrote {DOCS.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
