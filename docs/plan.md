# EKG prototype: execution plan and design decisions

## Goal

Build the enterprise knowledge graph (EKG) for Vera IBP locally, on a mock
dataset for a fictional home appliance maker, as the base for the IBP tools,
agents and processes in the *Agentic IBP — Product Plan (Draft v0.1)*.
Scope is the EKG only: no agents, UI or planning engines yet.

**Done means** the EKG answers the competency questions in
`spec/competency_questions.yaml`, each checked by an automated test against a
planted story in the mock data.

## v1 scope

The ten canonical domains of the product plan: Product, Network, Customer and
channel, Supplier, Time, Demand, Supply, Finance, Plan and decision, Agent and
value. Strategy and portfolio are minimal: lifecycle stage, launch and
phase-out links, cannibalization and one strategic target.

Agent and value is in v1 because R1 includes the value ledger, the decision
log and the agent policy console, and because the plan requires every number
to trace to a stored query, model run or solver output (`Run` nodes).

## Mock company: Halvern Home Appliances (fictional)

- Product families: refrigeration, laundry, cooking.
- Network: plants in the US and Mexico, one Asian contract manufacturer,
  distribution centers, ports including Long Beach and Savannah.
- Channels: big-box retail, dealers, builder, e-commerce.
- 4-4-5 fiscal calendar; Black Friday and Memorial Day promotions.
- Source systems: data lands as if from an SAP-like ERP, a Salesforce-like CRM
  and a planning spreadsheet, each with its own IDs and naming quirks, so
  entity resolution has real work to do.
- Designed to be the "shared demo company dataset" from the plan's Wrap phase:
  it includes sell-out, disruption events, inventory policies, routings and
  capacity so existing Vera tools can plug in later.

### Planted stories

| Story | Competency questions | R1 feature |
|---|---|---|
| Single-sourced main control board used across many SKUs | CQ01, CQ04 | Control tower |
| Port of Long Beach strike in January, ahead of Presidents' Day orders | CQ02, CQ15 | Disruption response |
| Three "independent" tier-2 suppliers share a parent group | CQ03 | Supplier risk |
| Air-freight expedite decision with EBITDA impact | CQ04, CQ13 | Decision P&L impact |
| 25% tariff on cold-rolled steel from one origin | CQ05, CQ08 | Tariff scenarios |
| EBITDA gap against budget (cooking revenue, refrigeration margin) | CQ06 | Plan-to-budget |
| New front-load washer cannibalizes and replaces an older model | CQ09 | Portfolio |
| One retailer's sales inputs run about 15% high | CQ10 | Consensus bias |
| French door line over capacity in the Black Friday build (FY27 weeks 40-43) | CQ11 | Constrained supply |
| Duplicate suppliers and customers across source systems | CQ12 | Master data |

## Phases

| Phase | Output | Check |
|---|---|---|
| 0 Environment and questions | Toolchain verified; competency questions | Spike scripts run |
| 1 Ontology v0 | LinkML schema, metrics registry, generated docs | Structural tests |
| 2 Mock data | Deterministic generator writing source-shaped raw data | Row counts, referential integrity, stories present |
| 3 Lakehouse | Iceberg bronze/silver/gold on local disk; cycle snapshot tags; scenario branches | Snapshot and branch reads |
| 4 Semantic layer | Entity resolution to master IDs, crosswalks, shared dimensions | Duplicates resolved; crosswalk coverage |
| 5 Graph layer | Node and edge views generated from the ontology; DuckPGQ property graph | Every edge resolves to existing nodes |
| 6 Validation | Data quality checks; one test per competency question | All CQ tests pass |
| 7 Access layer | `find_entity`, `traverse`, `get_metrics`, `explain_change`; graph explorer | Function tests; explorer opens |
| 8 Docs | README, data dictionary, porting notes for BigQuery Graph and Spanner Graph | Review |

Each phase lands on the `feat/ekg-v1` branch for review.

## Design decisions

1. **The ontology is the single source of truth.** LinkML YAML generates the
   table schemas, the graph views and DDL, and the docs. Edges are first-class
   classes so they can carry properties (lead time, quantity per, share).
   Polymorphic edges (e.g. a gap scoped to a family, customer, site or P&L
   line) use `any_of`; the generator creates one view per target type.
2. **The graph is views over tables, not a copy.** Node and edge views read the
   gold Iceberg tables in place. This mirrors BigQuery Graph and Spanner
   Graph, and it directly tests the plan's open question "native graph
   database versus graph queries over Iceberg".
3. **DuckDB + DuckPGQ locally, with a fallback.** DuckPGQ implements SQL/PGQ
   (ISO SQL:2023) property graphs in DuckDB. It is a research extension, and
   it cannot be downloaded in the build workspace, so every traversal also has
   a plain-SQL (recursive CTE) implementation. Competency tests run on the
   plain-SQL path everywhere; DuckPGQ tests run when the extension is
   available.
4. **Facts stay in tables.** Forecasts, plans, inventory, costs and budgets
   are referenced by key from graph nodes; their values are never copied into
   the graph.
5. **Iceberg for plan versions.** Verified with PyIceberg 0.12: tags and
   branches can be created, and appends can target a branch. Each planning
   cycle tags the silver snapshot it reads; each scenario is a branch of the
   plan tables; each approved plan version is a tag.
6. **Standards, lightly.** GS1-style GTINs for finished goods and an ISA-95
   style site and work-unit hierarchy, recorded as `close_mappings` in the
   ontology. Deeper alignment is an open question in the product plan.
7. **Gold before entity resolution.** PR 3 builds every gold table using only
   exact keys: system-of-record IDs and the cross-reference fields systems
   already hold (CRM ID in the ERP, tax ID in the registry). Anything that
   needs name matching or merging waits for PR 4, and the gold-vs-truth report
   lists exactly which tables that affects and why.
8. **SQL as the mapping.** Each silver and gold table is one SQL file, so the
   transformation is also the source-to-target documentation;
   `docs/mappings.md` is generated from it.
9. **Deterministic mock data.** A fixed seed, so every run produces the same
   data and the competency tests can assert exact answers.
10. **Entity resolution in Python, gold in SQL.** Matching (normalized names,
    abbreviations, fuzzy scores, union-find for duplicate groups) is easier to
    write and test in Python, so `vera_ekg.resolution` writes crosswalk tables
    to silver and the gold SQL joins them. The auto-merge threshold (0.97) is
    read from the MDM policy in the Vera app; matches from 0.85 up to the
    threshold wait for a data steward, whose decisions are kept in
    `spec/steward_decisions.yaml` so a rebuild repeats them. Below 0.85 a record
    stays unresolved and is reported. The crosswalks are tagged with the cycle
    like the rest of silver.
11. **Survivorship.** The oldest ERP vendor record survives a merge and keeps
    its master ID; quotas on duplicate records add up under it. The ERP is the
    system of record for customers; CRM accounts link by the cross-reference
    first, then by name within the same state.
12. **One graph definition, four renderings.** `vera_ekg.graph` builds the
    graph elements from the ontology and renders DuckDB views, DuckPGQ,
    BigQuery Graph and Spanner Graph DDL. BigQuery reads the gold Iceberg
    tables in place; Spanner holds a loaded copy for serving. Polymorphic edges
    are split into one element per target type, because SQL/PGQ edges must
    reference one node table at each end. Facts stay tables, reached through
    metrics, not graph elements.
13. **Plain SQL as the tested fallback.** The DuckPGQ extension can't be
    downloaded in the build environment, so the prototype queries the graph
    through generated views (`graph.node`, `graph.edge` and one view per
    element) with joins and recursive CTEs. The DuckPGQ, BigQuery and Spanner
    DDL is generated and checked for consistency (unique keys, labels and
    property types) but has not been run against those engines here.
14. **Competency questions as SQL over the graph.** Each question is one SQL
    file returning one row whose columns are the answer key's fields, so a
    question's answer and its test are the same artifact. Queries find plan
    versions through the graph (current cycle, scenario type, the assumption a
    what-if scenario uses) rather than by hard-coded IDs; only the inputs a
    person would type (the port, the decision, the week window) are literals.
15. **Quality checks mostly generated.** Keys, required attributes, fact
    grains, enum values and references follow from the ontology, so they are
    generated; only business rules are hand-written, each as a SQL query that
    returns the offending rows. Each rule has a severity: errors gate the
    build, warnings go to the data owner.
16. **Metrics as numerator and denominator.** Each metric's SQL returns rows
    at its finest grain with `num` and `den`; any slice is `sum(num) /
    sum(den)` (additive metrics use `sum(num)`). Averaging ratios is the
    classic dashboard error, and this makes it impossible. Metrics no source
    can compute yet record what data is missing instead of being estimated.
17. **One semantic layer.** `semantic/macros.sql` (BOM explosion, P&L
    subtotals, cycle and scenario lookups) is shared by the competency queries
    and the access layer, so a validated definition is the one agents use.
18. **Access by persona and domain.** Each persona sees a set of ontology
    domains; entities, traversals and metrics are filtered by them. Row-level
    rules (a manager's own accounts) belong in the warehouse's row-level
    security once entities carry ownership. The persona comes from the
    caller's identity, never from tool arguments.
19. **Documentation generated where it can be, tested where it can't.** The
    data dictionary, ontology reference, source catalog, lineage and graph docs
    are generated; the playbook, runbook and porting notes are written by
    people. Tests fail when a generated document is stale, a document names a
    file that doesn't exist, or an ontology column has no description.
