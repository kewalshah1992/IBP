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

## Status

| Phase | Scope | Status |
|---|---|---|
| 0 | Environment check, competency questions | Done |
| 1 | Ontology v0 (LinkML), metrics registry, docs, tests | Done |
| 2 | Mock data generator with planted stories, source catalog, answer key | **Done, in review** |
| 3 | Iceberg lakehouse (bronze/silver/gold, snapshots, branches) | Next |
| 4 | Entity resolution and shared dimensions | |
| 5 | Graph layer (node/edge views, DuckPGQ property graph) | |
| 6 | Validation: data quality and competency-question tests | |
| 7 | Access layer: `find_entity`, `traverse`, `get_metrics`, `explain_change` | |
| 8 | Docs, including porting notes for BigQuery Graph and Spanner Graph | |

See [`docs/plan.md`](docs/plan.md) for the plan and design decisions, and [`docs/playbook.md`](docs/playbook.md) for the step-by-step guide to doing this for a real client.

## Quick start

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
make setup   # create .venv and install
make data    # generate the Halvern mock dataset into data/ (about 10 seconds)
make test    # run the test suite
make docs    # regenerate docs/ontology.md and docs/sources.md from the specs
```

## Repository layout

```
ontology/                 The canonical model (single source of truth)
  ibp.yaml                Main schema; imports core and the ten domains
  core.yaml               Base classes (Node, Edge, Fact, Dimension), shared slots, enums
  domains/*.yaml          One file per canonical domain
  metrics.yaml            Metrics registry (each metric becomes a Kpi node)
spec/
  competency_questions.yaml  What the EKG must answer, tied to R1 features and planted stories
  sources.yaml            Source systems, tables, system of record, master ID rules, known quirks
src/vera_ekg/
  ontology.py             Loads the ontology into a typed model used by every generator
  gen_docs.py             Generates docs/ontology.md and docs/sources.md
  mockgen/                Mock data generator for Halvern Home Appliances (python -m vera_ekg.mockgen)
docs/
  ontology.md             Generated ontology reference
  sources.md              Generated source-system reference
  plan.md                 Execution plan and design decisions
  playbook.md             Step-by-step guide for doing this with a real client
tests/                    Ontology, generator, data-quirk and planted-story tests
data/                     Generated, not committed: raw/ (source systems), truth/ (answer key)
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

## Reading the ontology

Start with [`docs/ontology.md`](docs/ontology.md): a domain map, then every node
type, edge type, fact table and metric, plus the competency questions.
