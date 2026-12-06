# Implementation playbook: building the IBP knowledge graph for a client

This playbook explains, PR by PR, how to build the Vera IBP enterprise
knowledge graph (EKG) for a real client. Each section matches one pull request
in this prototype, says what was done here, and says what changes when the
data comes from a real client instead of the mock company.

It is a living document: each PR updates its own section with what was
learned. Sections for PRs that have not landed yet are marked *planned*.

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

**Goal:** get source data in the shape it really arrives, plus validation cases to test against.

**In this prototype:** a deterministic generator creates data for the fictional
Halvern Home Appliances as it would arrive from four source systems (an
SAP-like ERP, a Salesforce-like CRM, a planning spreadsheet and external
feeds) plus the Vera app itself (cycles, scenarios, decisions, agent actions).
Each source has its own IDs and naming quirks. The generator also writes an
**answer key** (the true, resolved data and the expected answer to each
planted story) that later tests check the pipeline against.

### Steps for a client

1. **System-of-record matrix:** for each node type, which system is the
   master (items from ERP, accounts from CRM).
2. **Source-to-target mapping:** for each source field, the ontology
   attribute it feeds and the transformation. This is hand-authored and
   reviewed with data owners.
3. **Security review:** PII, commercially sensitive fields, data residency.
4. **Extract samples and profile them:** row counts, null rates, key
   uniqueness, code values, date ranges. Expect surprises; record them.
5. **Land data unchanged** in the bronze zone, or read it in place where a
   zero-copy share exists (BigQuery datasets, SAP Business Data Cloud via Delta
   Sharing, Salesforce Data 360).
6. **Confirm the validation cases** from PR 1 are present in the data.

**Prototype vs client:** the generator replaces steps 4 and 5; the answer key
replaces expert judgment. With a client there is no answer key, so the
validation cases and expert review in PR 6 do that job.

**Exit:** data owners have reviewed the profiling; every validation case is in the data.

---

## PR 3: Lakehouse layers on Iceberg *(planned)*

**Goal:** organize data into bronze (as landed), silver (cleaned and
standardized per source) and gold (ontology-shaped) Iceberg tables.

Expected steps: generate gold table schemas from the ontology; write one
transformation per source following the PR 2 mappings; tag the silver
snapshot each planning cycle reads; create a branch per scenario and a tag
per approved plan. *Client:* the same layers in BigLake Iceberg tables or
BigQuery, reading sources in place where possible.

## PR 4: Entity resolution and shared dimensions *(planned)*

**Goal:** one master ID per real-world entity, and the shared dimensions every domain uses.

Expected steps: matching rules (exact keys, then fuzzy names and addresses),
survivorship rules (which source wins for each attribute), crosswalk tables
from source IDs to master IDs, and a review queue for uncertain matches. Build
the fiscal calendar, product, customer and geography hierarchies, and unit and
currency conversions. *Client:* data stewards approve merges above and below
agreed confidence thresholds; this runs every cycle, not once.

## PR 5: Graph layer *(planned)*

**Goal:** the property graph, as views over the gold tables.

Expected steps: generate node and edge views and the property graph DDL from
the ontology; nothing is hand-written. *Client:* the same generator emits
BigQuery Graph and Spanner Graph DDL.

## PR 6: Validation *(planned)*

**Goal:** prove the EKG answers the competency questions correctly.

Expected steps: data quality checks; one automated test per competency
question. *Client:* user acceptance with each persona, who ask their questions
and confirm the answers against what they know.

## PR 7: Access layer *(planned)*

**Goal:** the functions agents and apps will call: `find_entity`, `traverse`,
`get_metrics` (computed from the metrics registry) and `explain_change`.
*Client:* add row-level security by persona; later wrap the functions as MCP tools.

## PR 8: Documentation and handover *(planned)*

**Goal:** data dictionary, runbook and notes for porting to BigQuery Graph and Spanner Graph.

---

## Changing the model later

To add an entity or relationship after go-live:

1. Add or update the competency question that needs it.
2. Edit the ontology YAML.
3. `make test`, `make lint-ontology`, `make docs`.
4. Add the source mapping and transformation for the new data.
5. Regenerate tables and graph views.
6. Add or extend the competency-question test.
