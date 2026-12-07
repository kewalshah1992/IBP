"""Generate docs/ontology.md, sources.md, mappings.md and data_dictionary.md from the ontology, metrics
registry, competency questions, source catalog and transforms.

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
    metrics = yaml.safe_load(METRICS.read_text(encoding="utf-8"))["metrics"]
    cqs = yaml.safe_load(CQS.read_text(encoding="utf-8"))["questions"]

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
    w("Defined once in `ontology/metrics.yaml`; each metric becomes a `Kpi` node, and its SQL is what "
      "`get_metrics` computes. A metric no source can compute yet says what data is missing.")
    w("")
    w("| ID | Metric | Definition | Unit | Grain | Computed |")
    w("|---|---|---|---|---|---|")
    for m in metrics:
        computed = "yes" if "sql" in m else f"no: {_cell(m.get('missing', ''))}"
        w(f"| `{m['id']}` | {m['name']} | {_cell(m['definition'])} | {m['unit']} | {m['grain']} | {computed} |")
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


SOURCES = REPO_ROOT / "spec" / "sources.yaml"
SOURCES_DOC = REPO_ROOT / "docs" / "sources.md"


def render_sources() -> str:
    spec = yaml.safe_load(SOURCES.read_text(encoding="utf-8"))
    out: list[str] = []
    w = out.append
    w("# Source systems for Halvern Home Appliances (fictional)")
    w("")
    w("> Generated from `spec/sources.yaml` by `python -m vera_ekg.gen_docs`. Do not edit by hand.")
    w("")
    w("Run `make data` to generate the data into `data/raw/<system>/` (source tables) and `data/truth/` "
      "(the resolved truth and `answer_key.json`).")
    w("")
    for key, sys in spec["systems"].items():
        w(f"## {sys['name']} (`{key}`, {sys['format']})")
        w("")
        w(" ".join(str(sys["description"]).split()))
        w("")
        if sys.get("ontology_native"):
            w("Tables (already ontology-shaped): " + ", ".join(f"`{t}`" for t in sys["tables"]))
            w("")
            continue
        w("| Table | Description | Key | Feeds |")
        w("|---|---|---|---|")
        for t, d in sys["tables"].items():
            w(f"| `{t}` | {_cell(d['description'])} | {', '.join(d['key'])} | {', '.join(f'`{f}`' for f in d['feeds'])} |")
        w("")
    w("## System of record and master IDs")
    w("")
    w("| Node type | System | Table | Key | Master ID |")
    w("|---|---|---|---|---|")
    for node, d in spec["system_of_record"].items():
        key = d["key"] if isinstance(d["key"], str) else ", ".join(d["key"])
        w(f"| `{node}` | {d['system']} | `{d['table']}` | {key} | {_cell(str(d['master_id']))} |")
    w("")
    w("## Known quirks")
    w("")
    w("| ID | Where | Quirk | Handled in |")
    w("|---|---|---|---|")
    for q in spec["quirks"]:
        w(f"| {q['id']} | {q['system']}.{q['table']} | {_cell(q['description'])} | {q['handled_in']} |")
    w("")
    return "\n".join(out)


TRANSFORMS = REPO_ROOT / "transforms"
MAPPINGS_DOC = REPO_ROOT / "docs" / "mappings.md"
DICTIONARY_DOC = REPO_ROOT / "docs" / "data_dictionary.md"
MACRO_SOURCES = {
    "vendor_master": ["mdm__supplier_xref"],
    "registry_master": ["mdm__supplier_xref"],
    "crm_master": ["mdm__customer_xref"],
    "customer_xref": ["erp__kna1", "crm__account", "mdm__customer_xref"],
    "shipment_master": ["erp__inbound_shipments", "erp__shipment_items", "erp__po_open", "mdm__supplier_xref"],
    "tariff_master": ["external__tariff_notices"],
}


def _silver_refs(sql: str) -> list[str]:
    import re
    refs = set(re.findall(r"silver\.(\w+)", sql))
    for macro, tables in MACRO_SOURCES.items():
        if f"{macro}()" in sql:
            refs |= set(tables)
    return sorted(refs)


def render_mappings() -> str:
    """Source-to-target lineage: which silver tables each gold table is built from."""
    onto = load_ontology()
    app_tables = set(yaml.safe_load(SOURCES.read_text(encoding="utf-8"))["systems"]["vera_app"]["tables"])
    out: list[str] = []
    w = out.append
    w("# Source-to-target mappings")
    w("")
    w("> Generated from `transforms/` by `python -m vera_ekg.gen_docs`. Do not edit by hand.")
    w("")
    w("Each gold table (one per ontology class) is built by `transforms/gold/<table>.sql` from silver tables, "
      "which are built by `transforms/silver/<system>/<table>.sql` from bronze. Master ID rules and exact-key "
      "cross-references are shared macros in `transforms/gold/_macros.sql`.")
    w("")
    for d in DOMAIN_ORDER:
        classes = sorted(onto.by_domain(d), key=lambda c: c.table_name)
        w(f"## {DOMAIN_TITLES[d]}")
        w("")
        w("| Gold table | Built from | Method |")
        w("|---|---|---|")
        for c in classes:
            f = TRANSFORMS / "gold" / f"{c.table_name}.sql"
            if f.exists():
                refs = ", ".join(f"`{r}`" for r in _silver_refs(f.read_text(encoding="utf-8")))
                method = f"SQL ([{f.name}](../transforms/gold/{f.name}))"
            elif c.table_name in app_tables:
                refs, method = f"`vera_app__{c.table_name}`", "Vera app, passed through"
            else:
                refs, method = "-", "Pending: no transform yet"
            w(f"| `{c.table_name}` | {refs} | {method} |")
        w("")
    return "\n".join(out)


def _lineage(c, app_tables) -> str:
    f = TRANSFORMS / "gold" / f"{c.table_name}.sql"
    if f.exists():
        return ", ".join(f"`{r}`" for r in _silver_refs(f.read_text(encoding="utf-8"))) + f" via `transforms/gold/{f.name}`"
    if c.table_name in app_tables:
        return f"`vera_app__{c.table_name}` (the Vera app, passed through)"
    return "-"


def render_data_dictionary() -> str:
    """One entry per gold table: what it holds, its key, its columns, where it comes from, its graph element."""
    from vera_ekg.graph.spec import spec

    onto = load_ontology()
    g = spec()
    app_tables = set(yaml.safe_load(SOURCES.read_text(encoding="utf-8"))["systems"]["vera_app"]["tables"])
    role_title = {"node": "Node", "edge": "Edge", "fact": "Fact", "dimension": "Dimension"}
    out: list[str] = []
    w = out.append
    w("# Data dictionary")
    w("")
    w("> Generated from the ontology, `transforms/` and the graph spec by `make docs`. Do not edit by hand.")
    w("")
    w(f"Every gold table, one per ontology class ({len(onto.classes)} in all), grouped by domain. Gold tables are "
      "Iceberg tables in the `gold` namespace; column types are the ontology's (string, integer, float, boolean, "
      "date, datetime). A column whose type is another class holds that class's ID or code. Descriptions come from "
      "the ontology: to change one, edit the ontology and run `make docs`.")
    w("")
    for d in DOMAIN_ORDER:
        classes = sorted(onto.by_domain(d), key=lambda c: c.table_name)
        if not classes:
            continue
        w(f"## {DOMAIN_TITLES[d]}")
        w("")
        for c in classes:
            key = {"node": "`id`", "edge": "`source_id`, `target_id`", "fact": ", ".join(f"`{x}`" for x in c.grain),
                   "dimension": "`code`" if any(a.name == "code" for a in c.attributes) else "-"}[c.role]
            elements = [n.name for n in g.nodes if n.name == c.name] + [e.name for e in g.edges if e.edge_class == c.name]
            w(f"### `{c.table_name}`")
            w("")
            w(f"{c.description}")
            w("")
            w(f"- **Kind:** {role_title[c.role]}" + (f", `{c.label}`: {' or '.join(c.source)} → {' or '.join(c.target)}"
                                                    if c.role == "edge" else ""))
            w(f"- **Key:** {key}")
            w(f"- **Built from:** {_lineage(c, app_tables)}")
            if elements:
                w(f"- **Graph element:** {', '.join(f'`{x}`' for x in elements)}")
            w("")
            w("| Column | Type | Required | Description |")
            w("|---|---|---|---|")
            for a in c.attributes:
                if c.role == "edge" and a.name in ("source_id", "target_id"):
                    typ = " or ".join(c.source if a.name == "source_id" else c.target)
                    desc = a.description or ("The " + ("source" if a.name == "source_id" else "target") + " of the relationship.")
                else:
                    typ = a.range
                    desc = a.description or ""
                w(f"| `{a.name}` | {typ} | {'yes' if a.required else ''} | {_cell(desc)} |")
            w("")
    return "\n".join(out)


def main() -> None:
    DOCS.parent.mkdir(parents=True, exist_ok=True)
    DOCS.write_text(render(), encoding="utf-8", newline="\n")
    SOURCES_DOC.write_text(render_sources(), encoding="utf-8", newline="\n")
    MAPPINGS_DOC.write_text(render_mappings(), encoding="utf-8", newline="\n")
    DICTIONARY_DOC.write_text(render_data_dictionary(), encoding="utf-8", newline="\n")
    print("wrote " + ", ".join(str(p.relative_to(REPO_ROOT)) for p in (DOCS, SOURCES_DOC, MAPPINGS_DOC, DICTIONARY_DOC)))


if __name__ == "__main__":
    main()
