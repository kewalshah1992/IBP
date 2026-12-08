# Implementation playbook: building the IBP knowledge graph for a client

This playbook explains, PR by PR, how to build the Vera IBP enterprise
knowledge graph (EKG) for a real client. Each section matches one pull request
in this prototype, says what was done here, and says what changes when the
data comes from a real client instead of the mock company.

It is a living document: each PR updates its own section with what was
learned. Sections for PRs that have not landed yet are marked *planned*.

For a non-technical version, read [`playbook-simple.md`](playbook-simple.md).

## The one rule to remember

**People write the specification; scripts generate everything else.**

| Hand-authored (people decide) | Generated (never edit by hand) |
|---|---|
| Competency questions, metric definitions, the ontology, source mappings, transformation rules, validation cases | Documentation, table schemas, graph views, property graph DDL, data quality reports |

The ontology YAML files are the source of truth. They are **written by
people** (a data or ontology modeler working with business experts), not
generated. Scripts such as `gen_docs.py` *read* the ontology and produce
outputs from it. In PR 1 the only generated file is `docs/ontology.md`; later
PRs add generators for table schemas, graph views and DDL, all reading the
same ontology.

## Roles

| Role | Client or delivery | What they do |
|---|---|---|
| Business sponsor | Client | Owns scope and priorities; signs off each stage |
| Persona experts | Client | Planners, FP&A, sourcing, sales ops; supply questions and check answers |
| Metric owners | Client | Own the definition of each KPI (finance for EBITDA, supply chain for OTIF) |
| Data owners | Client | Own each source system; grant access; explain fields |
| Data stewards | Client | Approve entity merges and master data fixes |
| Ontology modeler | Delivery | Writes and maintains the ontology |
| Data engineer | Delivery | Builds extracts, transformations and generators |
| Security reviewer | Client | Approves data access, PII handling and agent permissions |

## Before PR 1: engagement setup (no code)

1. **Agree scope with the sponsor:** which IBP steps (demand review, supply
   review, financial reconciliation), business units, regions and planning
   horizon.
2. **Map stakeholders** to the product plan's personas and sub-personas.
3. **List source systems** and their owners (ERP, CRM, planning tools, spreadsheets, external feeds).
4. **Start access and security approvals early.** They are usually the
   longest lead time.
5. **Set up the environment:** a repository like this one, and the client's cloud project if deploying there.

**Exit:** signed scope, stakeholder map, system list, access requests filed.

---

## PR 1: Business questions, metrics and ontology

**Goal:** agree what the EKG must answer and model the business needed to answer it.

**In this prototype:** the competency questions and metrics came from the R1
features of the *Agentic IBP Product Plan*. The ontology started from the
plan's ten canonical domains.

### Steps

1. **Run persona workshops.** For each persona, capture the decisions they
   make in the IBP cycle, the questions they cannot answer today, and the cost
   of not knowing. Write each as a competency question in
   `spec/competency_questions.yaml`, with persona, IBP feature and a
   validation case.
   - *Prototype:* each question has a **planted story** in the mock data.
   - *Client:* use a **real past event** the experts remember (last year's
     port delay, a known margin miss), so they can judge whether the answer is right.
2. **Agree metric definitions with metric owners** in `ontology/metrics.yaml`:
   formula, grain, lag, exclusions and unit. Get each definition signed off;
   disagreements about definitions surface here, not in a dashboard later.
3. **Model the business in the ontology** (`ontology/domains/*.yaml`). Start
   from the Vera base model and walk through each question:
   - the *things* in the question become **node types** (supplier, item, order);
   - the *relationships* become **edge types**, with properties where the
     relationship has its own data (a supplier's lead time for an item);
   - *amounts over time* become **fact tables** (forecast units by week);
   - *shared lookups* become **reference tables** (units, currencies).
   Add client-specific attributes; remove what the client will never have.
4. **Link every question to the classes it needs** (the `uses` list).
5. **Run the checks:** `make test` and `make lint-ontology`. The tests fail if
   an edge points to a type that does not exist, a fact has no grain, a node
   is not connected to anything, or a question uses a class that is missing.
6. **Generate the docs:** `make docs` rewrites `docs/ontology.md`.
7. **Review with stakeholders** using `docs/ontology.md`, then get sign-off.

### Files

| File | Who changes it | When |
|---|---|---|
| `spec/competency_questions.yaml` | Modeler, with persona experts | Always |
| `ontology/metrics.yaml` | Modeler, with metric owners | Always |
| `ontology/domains/*.yaml` | Modeler | Always: this is the model |
| `ontology/core.yaml` | Modeler | Only to add a shared enum or slot (e.g. a new source system) |
| `ontology/ibp.yaml` | Modeler | Only to add a new domain file |
| `src/vera_ekg/ontology.py` | Engineer | Only when adding a domain (`DOMAIN_ORDER`, `DOMAIN_TITLES`) |
| `docs/ontology.md` | Generated by `make docs` | Never by hand |
| `src/vera_ekg/gen_docs.py`, `tests/test_ontology.py` | Engineer | Rarely; they work for any ontology |

**Tip for client work:** keep client changes in their own files where
possible (a future `ontology/extensions/<client>.yaml`), so the Vera base
model can be upgraded without merging conflicts.

**Exit:** every question mapped to classes; metrics signed off; tests and
lint pass; stakeholders sign off `docs/ontology.md`.

---

## PR 2: Source data

**Goal:** get source data in the shape it really arrives, record what was found
about it, and have validation cases to test against.

**In this prototype:** a deterministic generator (`python -m vera_ekg.mockgen`,
or `make data`) creates data for the fictional Halvern Home Appliances as it
would arrive from five systems: an SAP-like ERP, a Salesforce-like CRM,
planning spreadsheets, external feeds and the Vera app itself. Each source has
its own keys, names, units and date conventions, with planted quirks such as
duplicate vendors, missing cross-references and credit-negative revenue. The
generator also writes the **truth** (the clean, resolved data in ontology
shape) and an **answer key** with the expected answer to every competency
question, which later PRs test against.

### Steps for a client

1. **System inventory:** list every system and table that feeds the model, with
   its owner, refresh frequency and access method.
2. **System-of-record matrix:** for each node type, which system is the master
   (items from ERP, account hierarchy from CRM), and how master IDs are minted
   from that system's keys. Agree this with the data owners; entity resolution
   in PR 4 must follow it.
3. **Security review:** PII, commercially sensitive fields, data residency.
4. **Extract samples and profile them:** row counts, null rates, key
   uniqueness, code values, date ranges, units. Record every surprise as a
   **quirk**, with the PR that will handle it.
5. **Land data unchanged** in the bronze zone, or read it in place where a
   zero-copy share exists (BigQuery datasets, SAP Business Data Cloud via Delta
   Sharing, Salesforce Data 360).
6. **Confirm the validation cases** from PR 1 are present in the data, and
   write down the expected answers the experts agree on: that is your answer key.

### Files

| File | Hand-authored or generated | Client equivalent |
|---|---|---|
| `spec/sources.yaml` | Hand-authored: systems, tables, keys, what each table feeds, system of record, master ID rules, quirks | **The main PR 2 deliverable**, written with data owners |
| `docs/sources.md` | Generated by `make docs` | Same |
| `src/vera_ekg/mockgen/` | Code (prototype only): `catalog.py` holds the company, `sources.py` renders each system | Replaced by extracts or zero-copy connections |
| `data/raw/` | Generated by `make data` (not committed) | Bronze landing zone |
| `data/truth/answer_key.json` | Generated by `make data` | Expected answers agreed with experts |
| `tests/test_mockgen.py` | Code | Profiling checks on real extracts |

### Lessons from building the prototype data

- **Check the stories with numbers, not by eye.** The first versions had
  unrealistic margins, shipments that never landed in the strike window and
  a capacity overload in the wrong season. Each story now has a test.
- **Make generation deterministic** (fixed seeds, no Python `hash()`), so the
  answer key never drifts and tests can assert exact results.
- **Keep the quirks honest.** The main control board only *looks* dual-sourced
  because of a duplicate vendor record; the competency question gets the right
  answer only after entity resolution. Real data hides answers the same way.

**Exit:** data owners have reviewed the profiling and the quirks list; every
validation case is in the data with an agreed expected answer.

---

## PR 3: Lakehouse layers on Iceberg

**Goal:** organize data into bronze (as landed), silver (cleaned per source)
and gold (one table per ontology class) Iceberg tables, with the snapshot,
branch and tag conventions the planning process relies on.

**In this prototype:** `make lakehouse` builds all three layers in a local
Iceberg catalog (PyIceberg with SQLite) in about 10 seconds, then compares
every gold table with the answer key. At the end of PR 3, 95 of 108 gold
tables matched exactly; the other 13 were the entity-resolution cases left for
PR 4, each with its reason.

### Steps for a client

1. **Bronze: land everything unchanged.** One table per source table, text
   columns left as text, plus the source file and load batch. Never fix data
   here; bronze is the evidence of what arrived. On Google Cloud, where a
   zero-copy share exists, bronze can be a view over the shared data instead.
2. **Silver: one transformation per source table.** Clean column names, types,
   calendar dates turned into fiscal periods, alternative units converted to
   base units, wide sheets unpivoted. Keep each source's own keys; do not
   join systems together here.
3. **Generate the gold schemas from the ontology.** The loader casts every
   gold table to that schema and fails on any column the ontology doesn't know,
   so gold cannot drift from the model.
4. **Gold: one transformation per ontology class.** Mint master IDs with the
   system-of-record rules from PR 2, written once as shared macros. Use only
   exact keys (system IDs and the cross-reference fields systems already hold);
   leave name matching and merges to PR 4.
5. **Snapshot conventions.** Tag the silver snapshot each planning cycle
   reads, so every plan in the cycle sees the same data. Build each what-if
   scenario on its own branch of the plan tables from a shared base snapshot,
   then publish it to main so scenarios can be compared. Tag each approved plan
   version.
6. **Reconcile gold with the validation cases.** With a client, compare the
   gold answers to the validation cases and the source systems' own reports
   (row counts, revenue by month, stock by site). Every difference needs a
   reason: a known quirk, an entity-resolution case, or a bug.

### Files

| File | Hand-authored or generated | Notes |
|---|---|---|
| `transforms/silver/<system>/<table>.sql` | Hand-authored | One per source table: the source-side mapping |
| `transforms/gold/<table>.sql` | Hand-authored | One per ontology class: the target-side mapping |
| `transforms/gold/_macros.sql` | Hand-authored | Master ID rules and exact-key cross-references, written once |
| Gold table schemas | Generated from the ontology at build time | Never edit by hand |
| `docs/mappings.md` | Generated by `make docs` | Source-to-target lineage for every gold table |
| `src/vera_ekg/lakehouse/` | Code | Catalog, layer builds, branches and tags, comparison |
| `warehouse/` | Generated by `make lakehouse` (not committed) | The Iceberg catalog and table files |
| `data/reports/gold_vs_truth.md` | Generated by `make lakehouse` | Prototype only: gold compared with the answer key |

### Lessons from building the prototype

- **Writing the gold mappings finds gaps in the sources.** Eight facts the
  model needs were in no source system (ports of entry, payment terms,
  delivering DCs, lifecycle stages, risk scores, retailer sell-out, product
  transitions, the P&L structure). With a client, each gap goes back to PR 2:
  find the system that holds it, or agree a new one with its owner.
- **Exact keys get you most of the way.** 95 of 108 tables match the truth
  before any matching or merging. The rest are where the business answers
  hide: the single-sourced control board still looks dual-sourced because of a
  duplicate vendor record.
- **Branch scenarios from a fixed base.** Branching each scenario after the
  previous one was published leaked one scenario into another.
- **Watch the column names.** PyIceberg encodes spaces in Parquet field names
  ("Registry ID" becomes "Registry_x20ID"), so anything reading the files
  directly must map names back from the Iceberg schema.

**Exit:** every source table is in bronze; every ontology class has a gold
table with the generated schema; differences from the validation cases are
all explained.

---

## PR 4: Entity resolution and shared dimensions

**Goal:** one master ID per real-world entity, so every fact about a supplier
or customer lands on the same node whichever system it came from, and every
reference in gold resolves to a node or a shared dimension.

**In this prototype:** `make lakehouse` now runs entity resolution between
silver and gold. Four duplicate vendor records were merged (three by tax ID,
one by name), all 79 supplier names typed into the planning sheets and all 8
tier-2 names were matched, and 10 customer names that only match by
abbreviation went to the review queue and were approved by the data steward.
Gold now matches the answer key in all 108 tables, and the control board shows
as single-sourced, as it really is.

### Steps for a client

1. **List the entities that need resolving and where each appears.** Start
   from the system-of-record table in PR 2. For each entity (supplier,
   customer, item, site), list every system that refers to it and how: a key,
   a cross-reference field, or a typed name. Typed names in spreadsheets are
   where most of the work is.
2. **Agree the matching rules and their confidence with the data owners.**
   Rank them: shared keys and tax IDs (certain), exact normalized names, names
   with legal words and punctuation removed, a typed name contained in the
   master name, abbreviations, then fuzzy scores. Limit candidates by
   something both sides share (country, state) to avoid false matches across
   regions. Write down which words to ignore (Ltd, Inc; channel words such as
   "online").
3. **Agree the thresholds and who decides.** Above the auto-merge threshold,
   merge automatically; between the review floor and the threshold, a named
   data steward approves or rejects; below the floor, report the record as
   unresolved. Keep the threshold in a policy the business owns (here the MDM
   policy in the Vera app), not in code.
4. **Agree survivorship.** When records merge, which one keeps the master ID
   (here the oldest), and which source wins for each attribute. Decide how
   facts on the duplicates combine (here quota shares add up).
5. **Write crosswalks, not merged copies.** One row per source record: system,
   source key, the name as typed, master ID, method, confidence and status.
   Gold joins the crosswalks; nothing in silver is overwritten, so any merge
   can be undone by changing one decision.
6. **Keep steward decisions as data.** Store each decision with who made it and
   when, and replay them on every build, so a rebuild repeats them and a
   decision can be audited. Review the queue every cycle; new spreadsheets
   bring new spellings.
7. **Report conflicts, don't hide them.** When two sources disagree about the
   same fact (here quoted lead times in the sheets vs the ERP), list them for
   the owner instead of silently picking one.
8. **Check conformance.** After gold is built, check that every foreign key and
   both ends of every edge resolve to a node or dimension. This should report
   zero problems every cycle.

### Files

| File | Hand-authored or generated | Notes |
|---|---|---|
| `src/vera_ekg/resolution/matching.py` | Code | Name normalization and the ranked matching rules |
| `src/vera_ekg/resolution/resolve.py` | Code | Candidates, duplicate groups, survivorship, steward decisions, crosswalks |
| `spec/steward_decisions.yaml` | Hand-authored by the data steward | Approve or reject decisions on queued matches |
| `transforms/gold/_macros.sql` | Hand-authored | Now reads master IDs from the crosswalks |
| `transforms/gold/*.sql` | Hand-authored | Supplier and customer tables rewritten on the crosswalks; new `feeds`, `pos_sellout`, `forecast_value` |
| `src/vera_ekg/lakehouse/conformance.py` | Code | Checks every reference in gold, driven by the ontology |
| `silver.mdm__*` tables | Generated by `make lakehouse` | Crosswalks, review queue, lead-time conflicts, tagged with the cycle |
| `data/reports/master_data.md` | Generated by `make lakehouse` | Merges, review queue, conflicts and conformance |

### Lessons from building the prototype

- **Containment must go one way.** Matching when either name contains the
  other linked the typed name "BRIGHTLINE HOME STORES" to the regional account
  "Brightline Home Stores - Central" instead of the parent account. Only a
  typed name contained in a master name counts.
- **Missing values are not equal values.** Empty tax IDs matched each other
  until missing values were turned into nulls before comparing.
- **Abbreviations need a person.** "HOMESTEAD DEPOT CE" is almost certainly
  the Central region account, but a two-letter suffix is too little to merge
  automatically. Ten such names went to the steward; this is the normal case,
  not a failure.
- **Entity resolution changes answers.** Before it, the main control board
  looked dual-sourced and three tier-2 suppliers appeared unrelated. After it,
  the board is single-sourced and the three share one parent. Show stakeholders
  these before-and-after answers; they explain why this step is worth doing.

**Exit:** every source record has a master ID or is reported as unresolved;
the review queue has no pending items; conformance reports zero unresolved
references; gold matches the validation cases.

---

## PR 5: Graph layer

**Goal:** the property graph, defined once from the ontology and generated for
every engine it will run on, as views over the gold tables wherever possible.

**In this prototype:** `make graph` turns the ontology into 33 node elements
and 73 edge elements and writes the DDL for DuckDB, DuckPGQ, BigQuery Graph
and Spanner Graph, plus `docs/graph.md`. Over the mock data the graph has about
12,500 nodes and 38,000 edges. Four example questions run as plain SQL over the
DuckDB views, and each is also written in GQL for BigQuery and Spanner.

### Steps for a client

1. **Decide where the graph lives.** For analysis and planning queries,
   BigQuery Graph over the gold tables reads the data in place (zero copy).
   For low-latency lookups by agents and apps, Spanner Graph serves a loaded
   copy. Many clients need both; both come from the same definition.
2. **Generate the graph from the ontology; write nothing by hand.** Node
   classes become node elements keyed by ID; edge classes become edge elements
   keyed by (source, target). Check that keys really are unique in the data
   before relying on them.
3. **Split polymorphic edges.** SQL/PGQ engines need each edge element to point
   at one node table at each end. An edge whose target can be several types
   (a decision affecting items, suppliers and sites) becomes one element per
   target type, backed by a filtered view in BigQuery or a separate table in
   Spanner. Check that the split keeps every row exactly once.
4. **Get labels and property types consistent.** A label shared by several
   elements must expose the same properties everywhere, and a property name
   must have one type across the graph. The generator handles both; the tests
   prove it.
5. **Keep facts out of the graph.** Weekly forecasts, inventory and P&L values
   stay tables keyed by node IDs and are reached through the metrics layer;
   putting millions of fact rows in the graph makes traversal slow and adds
   nothing.
6. **Test with the competency questions.** Write a few business questions as
   graph queries and check the answers with the experts: multi-hop questions
   (tier-2 exposure, decision scope) are where the graph earns its place.
7. **Deploy:** in BigQuery, create BigLake Iceberg tables over the gold files
   and run `graph/bigquery.sql`; in Spanner, run `graph/spanner.sql` and
   schedule a load from gold after each build.

### Files

| File | Hand-authored or generated | Notes |
|---|---|---|
| `src/vera_ekg/graph/spec.py` | Code | The rules that turn ontology classes into graph elements |
| `src/vera_ekg/graph/generate.py` | Code | Renders DuckDB, DuckPGQ, BigQuery and Spanner DDL |
| `src/vera_ekg/graph/examples.py` | Hand-authored | Example questions in GQL and SQL; the SQL is tested |
| `graph/*.sql` | Generated by `make graph` | Never edit by hand; a test fails if they are stale |
| `docs/graph.md` | Generated by `make graph` | Elements, labels and example queries |

### Lessons from building the prototype

- **GQL labels are case-insensitive.** Giving every edge both its own label
  (Supplies) and the ontology label (SUPPLIES) would define the same label
  twice. The unique label is only added where the ontology label is shared.
- **Shared labels need common properties.** LOCATED_IN is used by customers,
  sites and suppliers with different columns, so the shared label exposes only
  the columns all three have.
- **The graph answers what joins hide.** "Which finished goods depend on
  Meridian?" is five hops: parent, subsidiaries, the tier-1 suppliers they
  feed, the parts, the products. It finds 3 subsidiaries and 7 parts, including
  the door hinge set used in 29 products.
- **Test what you can run.** DuckPGQ could not be installed here, so the
  prototype tests the graph through plain SQL views, and the engine DDL is
  checked for consistency but not run. Run the BigQuery and Spanner DDL in a
  client sandbox before relying on it.

**Exit:** the generated DDL runs on the target engines; keys are unique; every
edge end resolves to a node of the declared type; the example questions return
the answers the experts expect.

---

## PR 6: Validation

**Goal:** prove the EKG answers the business questions correctly, and that the
data it is built on can be trusted, every time it is rebuilt.

**In this prototype:** `make validate` answers all 15 competency questions from
the graph and compares each field with the answer key: all 15 match. It also
runs 518 data quality checks on gold, 504 generated from the ontology and 14
business rules. There are no errors, and one warning lists the 35 single-sourced
parts.

### Steps for a client

1. **Write each competency question as a query.** One file per question, with
   the question as a comment and one result row whose columns are the fields the
   experts check. Build shared pieces once (BOM explosion, P&L subtotals, "the
   current cycle's consensus plan") so every question uses the same definitions.
2. **Look things up through the graph, not by ID.** Find the current cycle, the
   consensus plan or the port-strike scenario by following edges and types.
   Only the inputs a person would type (a port, a decision, a date window)
   should be literals; otherwise the queries break next cycle.
3. **Agree the expected answers with the persona experts.** For each validation
   case from PR 1, write down the answer they expect, field by field, and the
   tolerance (money to the cent, rankings in order, lists as sets). That is the
   client's answer key.
4. **Generate the structural quality checks from the ontology.** Unique keys,
   required attributes, fact grains, allowed values and references need no
   hand-writing and grow with the model.
5. **Write the business rules with the data owners.** Each rule is a query that
   returns the offending rows, with a severity: errors stop the build from being
   used for planning; warnings go to the owner as a to-do.
6. **Prove the checks can fail.** Plant a problem (a duplicate row, a merge
   undone) and confirm the checks catch it. A check that has never failed may
   not be checking anything.
7. **Run it on every build and gate on it.** `make validate` exits with an error
   when an answer changes or an error-level check fails.
8. **User acceptance.** Walk each persona through their questions and answers;
   anything they dispute becomes a new validation case or a fixed rule.

### Files

| File | Hand-authored or generated | Notes |
|---|---|---|
| `validation/competency/CQ*.sql` | Hand-authored | One query per competency question; a test checks each question has exactly one |
| `semantic/macros.sql` | Hand-authored | Shared definitions: BOM explosion, P&L subtotals, cycle and scenario lookups (moved here from `validation/competency/` in PR 7) |
| `spec/quality_rules.yaml` | Hand-authored, with data owners | Business rules as SQL with a severity |
| `src/vera_ekg/validation/` | Code | Runs the questions, compares answers, generates structural checks, writes the report |
| `data/reports/validation.md` | Generated by `make validate` | Competency results and data quality results |

### Lessons from building the prototype

- **Ties need a rule anyone can reproduce.** The answer key first broke ranking
  ties by an internal part code that is not in gold, so the graph could not
  reproduce the order. Agree tie-breaks on fields every system has.
- **Polymorphic edges only exist split in the graph.** A query about what an
  assumption is "about" has to read the combined edge view, not one split.
- **A scenario can have more than one plan of the same type.** The consensus
  scenario has two demand versions (sales inputs and the demand plan), so a
  lookup by scenario and plan type was ambiguous; the forecast type tells them
  apart.
- **Some rule failures are the rule's fault.** "Every approved decision has one
  chosen option" flagged two decisions that were assumption updates with no
  options. The rule was narrowed, not the data changed; with a client, agree
  that kind of change with the rule's owner.
- **The questions depend on entity resolution.** Putting the duplicate Lumen
  vendor back changes the answer to CQ01; the test suite proves it.
- **An answer that depends on row order is a bug.** CQ12 first picked "a
  supplier of the item" with `LIMIT 1`. The item has two suppliers, so the
  answer was right on Linux and wrong on one Windows machine. The query now
  identifies the supplier by what makes it the answer (it orders in boxes).
  Every `LIMIT 1` needs an `ORDER BY` or a condition that leaves one row.

**Exit:** every competency question matches the agreed answer; no error-level
quality check fails; each persona has accepted their answers.

---

## PR 7: Access layer

**Goal:** the small set of functions agents and apps use to work with the
knowledge graph, with metrics computed one way everywhere, answers that cite
their source, and access limited by persona.

**In this prototype:** `vera_ekg.access` provides `find_entity`, `get_entity`,
`traverse`, `list_metrics`, `get_metrics` and `explain_change`, plus the same
functions as tool definitions for agents. Nine of the twelve KPIs are computed
from SQL in the metrics registry. `explain_change` reproduces the CQ08 margin
story without being told the answer: the $5.25M rise in next quarter's gross
margin, by family and P&L line, with the price and steel assumptions and the
decisions behind them.

### Steps for a client

1. **Keep the function set small.** Find, look up, traverse, metrics, explain.
   Agents compose these; a tool per question does not scale and drifts from
   the validated definitions.
2. **Write each metric's SQL with the metric owner.** Return the finest grain
   with a numerator and a denominator, so any breakdown is computed correctly.
   Test the totals against finance's own reports before anyone relies on them.
3. **Say what is missing instead of estimating.** A KPI that no source can
   compute yet records the data it needs; each one goes back to PR 2 as a
   source to find.
4. **Share definitions with validation.** The macros the competency queries
   use are the ones the access layer uses, so validated answers and agent
   answers cannot drift apart.
5. **Ground every answer.** Return the cycle and data snapshot with every
   result, and for plan numbers the run, tool and owner, so an agent can cite
   where a number came from.
6. **Agree persona access with the security reviewer.** Start with domains
   per persona; add row-level rules (own accounts, own plants) in the
   warehouse's row-level security once entities carry ownership. Take the
   persona from the caller's identity, never from the request.
7. **Expose the functions as tools.** The tool definitions (name, description,
   JSON schema) can be served by an MCP server or any agent framework.
   Return errors as data so an agent can correct itself.
8. **Guard against misuse.** Refuse to add up alternatives (plan versions,
   budget and actuals), reject unknown dimensions, and cap traversal depth and
   size.

### Files

| File | Hand-authored or generated | Notes |
|---|---|---|
| `ontology/metrics.yaml` | Hand-authored, with metric owners | Now also holds each metric's SQL, dimensions and domain, or what data is missing |
| `semantic/macros.sql` | Hand-authored | Shared definitions, moved here from validation |
| `spec/access_policy.yaml` | Hand-authored, with the security reviewer | Domains each persona can see |
| `src/vera_ekg/access/ekg.py` | Code | The access functions |
| `src/vera_ekg/access/tools.py` | Code | Tool definitions with JSON schemas, and a dispatcher |

### Lessons from building the prototype

- **Additive and ratio metrics need different roll-ups.** With `sum(num) /
  sum(den)` for everything, revenue came out as an average per row. Additive
  metrics now declare `value: sum(num)`.
- **Unfiltered plan metrics are meaningless.** Summing EBITDA across plan
  versions, budget and actuals gave a large, wrong number. Plan metrics now
  require a plan version, as a filter or a breakdown.
- **Three of twelve KPIs have no data.** On-time-in-full needs proof of
  delivery, cash conversion needs receivables and payables, premium freight
  needs freight invoices. Finding this in the prototype is cheaper than finding
  it in a steering committee.
- **An explanation is a traversal plus arithmetic.** The numbers say where a
  change happened; the graph (scenario, assumptions, decisions, approvers)
  says why. Neither alone answers "why did margin change?".

**Exit:** every computable KPI agrees with finance's numbers; each persona sees
only what the security reviewer approved; the tools work from an agent.

---

## PR 8: Documentation and handover

**Goal:** the client's team can run, change and extend the knowledge graph
without the people who built it.

**In this prototype:**
- A **data dictionary** generated for every gold table.
- A **runbook** for each planning cycle.
- **Porting notes** for BigQuery, BigQuery Graph and Spanner Graph.
- A **README** rewritten as the front page.
- **Column descriptions:** all 171 columns that had none in the ontology were described, so the dictionary has no
  gaps and the ontology linter reports no problems.
- **Tests** that fail when a generated document is stale or a document points at a file that doesn't exist.

### Steps for a client

1. **Generate the data dictionary; don't write it.** Every gold table's key,
   columns, types, descriptions, sources and graph element come from the
   ontology, the transforms and the graph spec. A hand-written dictionary is
   out of date by the second cycle.
2. **Fill the descriptions in the ontology, with the data owners.** A column
   without a description is a question someone will ask in a meeting. Make
   the linter's description checks part of the build.
3. **Write the runbook with the people who will run it.** Each cycle's steps,
   who does each, what to check, and a table of symptoms, causes and actions.
   Walk through one cycle with the client's operator before handover.
4. **Write the porting or deployment notes against the client's platform.**
   Map each component, list the SQL that has to change, and say plainly what
   has been tested and what hasn't.
5. **Test the documentation.** Fail the build when a generated document is
   stale or a document names a file that doesn't exist.
6. **Hand over by doing.** The client's team runs a cycle, decides the review
   queue, fixes a planted quality failure and adds a column to the model
   (see "Changing the model later") while the delivery team watches.

### Files

| File | Hand-authored or generated | Notes |
|---|---|---|
| `docs/data_dictionary.md` | Generated by `make docs` | Every gold table: key, columns, types, descriptions, sources, graph element |
| `docs/runbook.md` | Hand-authored | Each cycle's steps, the review queue, failures and what to do |
| `docs/porting.md` | Hand-authored | Google Cloud mapping, SQL dialect changes, what has and hasn't been checked |
| `README.md` | Hand-authored | Front page: status, documentation index, quick start, layout |
| `ontology/domains/*.yaml`, `ontology/core.yaml` | Hand-authored | Every column now has a description |
| `tests/test_docs.py` | Code | Generated docs are current; documented paths exist; every column is described |

### Lessons from building the prototype

- **The dictionary exposed the gaps.** 171 of 411 columns had no description.
  Generating the dictionary made that visible at once; with a client, give the
  data owners the list in PR 1, not at handover.
- **Example values in descriptions go stale.** Several first drafts described
  values the data does not contain (order statuses, resource types). Check
  every example against the data before publishing.
- **Writing the runbook found a missing gate.** `make lakehouse` never failed,
  even on an unexplained difference, so `make build` could not stop there. It
  now exits with an error on unexplained differences or unresolved references.
- **A platform limit can change the design.** BigQuery cannot create views
  over tables in the Iceberg REST catalog, and the BigQuery graph uses views to
  split polymorphic edges. Gold should therefore be BigLake Iceberg tables in
  BigQuery, or the split edges written as tables. Check limits like this
  before choosing the catalog.

**Exit:** the client's team has run a full cycle from the runbook; the
dictionary has no undocumented columns; the porting notes have been checked in
the client's sandbox.

---

## The Vera IBP app

`docs/app.md` describes a small web app over the access layer, so business users
can see the graph the way they would use it: sign in as a person, see a
control tower (KPIs, a supply network map, capacity, EBITDA bridge, order
book), run what-if disruptions that ripple through the graph, see hidden risks
the ERP misses, open the insights their role can answer, explore any record and
its connections, and compare plans. It adds no new data path: every
screen calls `vera_ekg.access` with the signed-in persona, so access rules are
enforced in one place.

### Steps for a client

1. **Name real people for each persona** in `spec/access_policy.yaml`, and list
   which personas own each competency question (`roles:` in
   `spec/competency_questions.yaml`). A test fails if a role can't see a
   question it owns.
2. **Hide, don't grey out.** An insight is shown only when every domain its
   question uses is visible to the role, and the API refuses it otherwise.
   Check the list per role with the client's data owners before showing it.
3. **Write each headline with the business.** The one-line answer on every
   insight is the part people read; agree the wording and the figures shown.

### Lessons from building the prototype

- A click-through demo was the wrong shape: people asked "what would I see on
  Monday?" The rebuilt app starts from a named person and their home page.
- Charts alone didn't impress: what landed was what a dashboard can't do, a
  disruption tracing through the graph and the ERP's "two vendors" collapsing
  into one company. Lead with those.
- Tie every simulated number back to a validated one. The 2-week closure in
  What-if reproduces CQ02 exactly; other durations are labeled estimates.
- Several questions were first hidden from the very roles that ask them,
  because metric definitions live in another domain. Record question owners
  explicitly and test them.

---

## After the prototype

The prototype proves the approach on mock data. The next steps toward the
product in the *Agentic IBP Product Plan*:

1. **A sandbox on Google Cloud.** Follow the order of work in `docs/porting.md`
   with the mock data first, so the platform is proven before client data
   arrives.
2. **Serve the tools over MCP.** Wrap `vera_ekg.access.tools` in an MCP server
   on Cloud Run, with the caller's identity mapped to a persona, and connect
   the first IBP agents (control tower, financial reconciliation).
3. **Close the three data gaps.** Proof of delivery, receivables and payables,
   and freight invoices unlock on-time-in-full, cash conversion cycle and
   premium freight.
4. **A first client.** Start at "Before PR 1" with a real scope, real
   personas and a real past event as each validation case.

---

## Changing the model later

To add an entity or relationship after go-live:

1. Add or update the competency question that needs it.
2. Edit the ontology YAML.
3. `make test`, `make lint-ontology`, `make docs`.
4. Add the source mapping and transformation for the new data.
5. Regenerate tables and graph views.
6. Add or extend the competency-question test.
