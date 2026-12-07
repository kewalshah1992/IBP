# Vera IBP — Enterprise Knowledge Graph prototype

A local, laptop-sized prototype of the **enterprise knowledge graph (EKG)** at the
core of Vera IBP (agentic Integrated Business Planning). It runs on a mock
dataset for a fictional home appliance maker, **Halvern Home Appliances**, and
is the foundation the IBP tools and agents will be built on.

The design follows the *Agentic IBP — Product Plan (Draft v0.1)*:

- **One canonical model**, defined once as an ontology (`ontology/`), organized
  in the plan's ten canonical domains.
- **Open tables, no copies.** Data lands as Apache Iceberg tables (bronze,
  silver, gold). The graph is a set of views over those tables, not a separate
  store, matching how BigQuery Graph and Spanner Graph work.
- **Scenarios are Iceberg branches; approved plans are tagged snapshots.**
- **Grounded numbers.** Every plan version links to the run that produced it
  and the data snapshot it read.

## Where it stands

All eight phases of the prototype are done. On the mock data:

- **15 of 15** competency questions are answered from the graph and match the answer key.
- **108 of 108** gold tables match the generator's truth.
- **518** data quality checks run with no errors.
- **9 of 12** KPIs can be computed; the other three record which data no source holds yet.

| Phase | Scope | Status |
|---|---|---|
| 1 | Competency questions, metrics registry, ontology (LinkML), generated docs | Done |
| 2 | Mock data generator with planted stories, source catalog, answer key | Done |
| 3 | Iceberg lakehouse (bronze/silver/gold, cycle tags, scenario branches, plan tags) | Done |
| 4 | Entity resolution, crosswalks, steward review, conformance | Done |
| 5 | Graph layer: views and property graph DDL for DuckDB, DuckPGQ, BigQuery Graph and Spanner Graph | Done |
| 6 | Validation: competency questions answered from the graph, data quality checks | Done |
| 7 | Access layer: find, traverse, metrics, explanations, personas, tool definitions | Done |
| 8 | Data dictionary, runbook, porting notes | **Done, in review** |

## Documentation

| Document | For | Kind |
|---|---|---|
| [`docs/demo.md`](docs/demo.md) | Starting and presenting the click-through demo, with a talk track | Hand-written |
| [`docs/playbook-simple.md`](docs/playbook-simple.md) | The playbook in plain language, for non-engineers | Hand-written |
| [`docs/playbook.md`](docs/playbook.md) | Doing this for a real client, PR by PR | Hand-written |
| [`docs/runbook.md`](docs/runbook.md) | Running the graph each planning cycle, and what to do when a step fails | Hand-written |
| [`docs/porting.md`](docs/porting.md) | Moving to BigQuery, BigQuery Graph and Spanner Graph | Hand-written |
| [`docs/plan.md`](docs/plan.md) | The plan and the design decisions behind it | Hand-written |
| [`docs/ontology.md`](docs/ontology.md) | The model: domains, node and edge types, facts, metrics, competency questions | Generated |
| [`docs/data_dictionary.md`](docs/data_dictionary.md) | Every gold table: key, columns, types, sources, graph element | Generated |
| [`docs/sources.md`](docs/sources.md) | Source systems, tables, system of record, known quirks | Generated |
| [`docs/mappings.md`](docs/mappings.md) | Which source tables each gold table is built from | Generated |
| [`docs/graph.md`](docs/graph.md) | Graph elements, labels and example queries | Generated |

Generated documents are rewritten by `make docs`; a test fails if any is out of date.

## Quick start

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
make setup      # create .venv and install
make build      # data, lakehouse, graph and validation, stopping at the first failure (about a minute)
make tour       # a short tour of the access layer
make demo       # the click-through demo in your browser (see docs/demo.md)
make test       # the test suite (about 70 seconds)
```

Or step by step:

```bash
make data       # generate the Halvern mock dataset into data/
make lakehouse  # bronze, silver, entity resolution and gold in warehouse/; reports in data/reports/
make graph      # regenerate the graph DDL and docs/graph.md, run the example graph questions
make validate   # answer the competency questions and run the quality checks
make docs       # regenerate every generated document
make lint lint-ontology
```

## Repository layout

```
ontology/                    The canonical model (single source of truth), hand-authored
  ibp.yaml, core.yaml        Main schema and base classes (Node, Edge, Fact, Dimension), shared slots, enums
  domains/*.yaml             One file per canonical domain
  metrics.yaml               KPI definitions and the SQL that computes each (numerator and denominator)
spec/                        Hand-authored specification
  competency_questions.yaml  What the EKG must answer
  sources.yaml               Source systems, tables, system of record, master ID rules, known quirks
  steward_decisions.yaml     The data steward's decisions on queued matches
  quality_rules.yaml         Business rules checked on gold
  access_policy.yaml         Which domains each persona can see
transforms/
  silver/<system>/*.sql      One SQL file per source table
  gold/*.sql                 One SQL file per ontology class; _macros.sql holds master ID rules and crosswalk joins
semantic/macros.sql          Shared definitions: BOM explosion, P&L subtotals, cycle and scenario lookups
validation/competency/       One SQL file per competency question
graph/                       Generated property graph DDL (DuckDB, DuckPGQ, BigQuery, Spanner)
src/vera_ekg/
  ontology.py                Loads the ontology into a typed model used by every generator
  gen_docs.py                Generates the reference docs and the data dictionary
  mockgen/                   Mock data generator (prototype only)
  lakehouse/                 Bronze, silver, gold; branches and tags; comparison; conformance
  resolution/                Entity resolution: matching, survivorship, crosswalks
  graph/                     Graph spec from the ontology, DDL renderers, example questions
  validation/                Competency answers vs the answer key; generated and rule-based quality checks
  access/                    find_entity, traverse, get_metrics, explain_change; personas; tool definitions
docs/                        See the table above
tests/                       One test file per layer
data/, warehouse/            Generated, not committed
```

## The demo company

Halvern Home Appliances is fictional: refrigeration, laundry and cooking, about $800M of planned FY27 revenue,
plants in Tennessee, Kentucky and Coahuila plus a contract manufacturer in Ningbo, six distribution
centers, 111 customer accounts, 50 suppliers (39 direct). "Today" is 6 December 2026 (FY26-W50), in the
middle of the FY26-M12 planning cycle.

`make data` writes the data the way it would arrive from five systems (an SAP-like ERP, a
Salesforce-like CRM, planning spreadsheets, external feeds and the Vera app), each with its own
keys and quirks, plus the resolved **truth** and an **answer key** with the expected answer to every
competency question. See [`docs/sources.md`](docs/sources.md).

## The lakehouse

`make lakehouse` lands every source table in **bronze** unchanged, cleans each one in **silver**
(still keyed by its own system), and builds **gold**: one Iceberg table per ontology class, with a
schema generated from the ontology and master IDs minted from each entity's system of record.

- Silver is tagged with the planning cycle's data snapshot (`cycle-fy26m12`).
- Each what-if scenario's plans are built on their own Iceberg branch (`scn-fy26m12-port`,
  `scn-fy26m12-tariff`) and then published to main; approved plan versions are tagged
  (`pv-fy26m11-por-fin`).
- DuckDB reads the Iceberg data files in place; nothing is copied.

Between silver and gold, **entity resolution** gives every real-world supplier and customer one
master ID. It writes crosswalks from each system's keys to master IDs (`silver.mdm__supplier_xref`,
`silver.mdm__customer_xref`), merges duplicate vendor records, matches names typed into the planning
sheets and retailer feeds, and sends low-confidence matches to a review queue that a data steward
decides (`spec/steward_decisions.yaml`). Gold is built on the crosswalks.

`make lakehouse` writes two reports:

- `data/reports/gold_vs_truth.md`: gold compared with the answer key. All 108 tables match exactly.
- `data/reports/master_data.md`: what was merged and how, the review queue, lead-time conflicts
  between the sheets and the ERP, and a conformance check that every reference in gold (178 of them)
  resolves to a node or dimension.

## The graph

`make graph` generates the property graph from the ontology: 33 node elements and 73 edge elements
(the three polymorphic edges are split into one element per target type). The same definition is
rendered four ways, all in `graph/`:

| File | Engine | Where the data is |
|---|---|---|
| `duckdb_views.sql` | DuckDB (this prototype) | Gold Iceberg files, read in place |
| `duckpgq.sql` | DuckDB with the DuckPGQ extension | Same views |
| `bigquery.sql` | BigQuery Graph | Gold Iceberg tables, read in place |
| `spanner.sql` | Spanner Graph | A loaded copy, for low-latency serving |

Over the mock data the graph has about 12,500 nodes and 38,000 edges. `docs/graph.md` lists every
element and four example questions, each in GQL and in the plain SQL the prototype runs, such as
"which finished goods depend on parts from suppliers owned by Meridian?". `vera_ekg.graph.connect()`
returns a DuckDB connection with the graph views ready to query.

## Validation

`make validate` answers every competency question from the graph and checks gold:

- **Competency questions.** One SQL file per question in `validation/competency/`, using the graph
  views and shared macros (BOM explosion, P&L subtotals, current cycle and scenario lookups). Each
  answer is compared field by field with the answer key. All 15 match.
- **Data quality.** 518 checks. Most are generated from the ontology: unique keys, required
  attributes, fact grains, enum values and references. The other 14 are business rules in
  `spec/quality_rules.yaml`, such as quota shares adding up to 100% or every approved decision
  having an approver. There are no errors, and one warning lists the 35 single-sourced parts for
  sourcing to review.

The report is in `data/reports/validation.md`. `make validate` exits with an error if any answer
differs from the answer key or any error-level check fails, so it can gate a build.

## The access layer

What agents and apps call (`vera_ekg.access`; `make tour` shows each one):

```python
from vera_ekg.access import open_ekg
ekg = open_ekg(persona="fpa")
ekg.find_entity("main controll board")                 # typo-tolerant lookup by name or ID
ekg.traverse("ITM-30000001", hops=4, direction="out", edges=["COMPONENT_OF"])   # every product using the board
ekg.get_metrics("KPI-CAP-UTIL", by=["resource_id"], where={"plan_version_id": "PV-FY26M12-CONS-SUP"})
ekg.explain_change("KPI-GM-PCT", "PV-FY26M11-POR-FIN", "PV-FY26M12-CONS-FIN", where={"fiscal_month": ["FY27-M01", "FY27-M02", "FY27-M03"]})
```

- **Metrics** are computed from the SQL in `ontology/metrics.yaml`, written as a numerator and a
  denominator, so ratios roll up correctly at any level. Nine of the twelve KPIs can be computed;
  the other three (on-time-in-full, cash conversion cycle, premium freight) say what data is missing.
- **`explain_change`** breaks a KPI change between two plans into product families and P&L lines,
  and names the assumptions that changed between the plans' scenarios and the decisions behind them.
- **Personas** (`spec/access_policy.yaml`) limit which domains a caller sees. A traversal never
  passes through a hidden entity.
- **Results** carry `as_of` (cycle and data snapshot) and, for plan numbers, the run that produced
  them.
- **Tools.** `vera_ekg.access.tools` describes the same functions as tool definitions with JSON
  schemas, ready to serve over MCP.

## Reading the ontology

Start with [`docs/ontology.md`](docs/ontology.md): a domain map, then every node
type, edge type, fact table and metric, plus the competency questions. For column-level
detail, see [`docs/data_dictionary.md`](docs/data_dictionary.md).

## The demo

`make demo` (on Windows: `.venv\Scripts\python -m vera_ekg.demo`) opens a click-through demo in your browser.
It has three stories: a port strike traced from the port to the dollars at risk; a part that looks dual-sourced but
isn't, plus a hidden parent company; and why next quarter's margin changed, with the decisions behind it. Every
number is computed live from the graph and shows its source, and a role switch shows what each persona can see.
It runs locally with no internet and no AI key. [`docs/demo.md`](docs/demo.md) has a 10-minute talk track.

## Moving to Google Cloud

[`docs/porting.md`](docs/porting.md) maps each piece to Google Cloud. In short: gold as BigLake Iceberg
tables in BigQuery, BigQuery Graph over gold (no copy), Spanner Graph as a loaded copy for low-latency
lookups, entity resolution and the access layer on Cloud Run, the pipeline in Composer or Workflows with
validation as the gate. The SQL needs translating from DuckDB to GoogleSQL; the notes list each construct.
