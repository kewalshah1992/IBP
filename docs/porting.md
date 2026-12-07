# Porting notes: from the local prototype to Google Cloud

The prototype runs on one machine: Iceberg tables in a local catalog, DuckDB for SQL, Python for entity
resolution and the access layer. This page maps each piece to Google Cloud, lists the SQL that has to change,
and says what has been checked and what still needs testing in a client sandbox.

Nothing here has been run on Google Cloud yet. Where a statement comes from Google's documentation, the
source is listed at the end; everything else is a recommendation to test.

## What stays the same

Most of the repository is engine-neutral and moves unchanged:

- the ontology (`ontology/`), the metric definitions, competency questions, source catalog, quality rules,
  steward decisions and access policy (`spec/`);
- the generators: table schemas, docs, the data dictionary and the graph DDL (`graph/bigquery.sql`,
  `graph/spanner.sql`) all come from the ontology;
- the logic of every transform, metric and competency query. Only the SQL dialect changes (below).

## Component by component

| Prototype | Google Cloud | Notes |
|---|---|---|
| Source extracts in `data/raw/` | Cloud Storage landing bucket, or a zero-copy share where the source offers one | Bronze can be a view over a shared dataset instead of a copy |
| PyIceberg with a SQLite catalog | BigLake metastore, with gold as BigLake Iceberg tables in BigQuery | See "Choosing the catalog" below |
| DuckDB running `transforms/silver` and `transforms/gold` | BigQuery running the same transforms, translated to GoogleSQL | One SQL file per table stays the unit of work |
| Entity resolution in Python (`vera_ekg.resolution`) | The same code as a Cloud Run job, reading silver from BigQuery and writing the `mdm__*` crosswalks back | It runs between silver and gold, as here |
| Steward decisions in `spec/steward_decisions.yaml` | The same file under version control, or a small table the steward edits through an app | Decisions must stay replayable on every build |
| Graph views in DuckDB (`graph/duckdb_views.sql`) | BigQuery Graph over the gold tables (`graph/bigquery.sql`) | Reads gold in place: no copy |
| — | Spanner Graph (`graph/spanner.sql`) for low-latency lookups | Holds a loaded copy; refresh it from gold after each build |
| Validation (`make validate`) | The same queries and checks as BigQuery jobs, run as a gate in the pipeline | A failed check stops the cycle from opening |
| `make build` | Cloud Composer (Airflow) or Workflows, one task per make target | Same order: land, silver, resolve, gold, graph, validate |
| Access layer (`vera_ekg.access`) | A Cloud Run service exposing the tool definitions over MCP | Swap the DuckDB connection for BigQuery (metrics, explanations) and Spanner (lookups, traversal) |
| Personas in `spec/access_policy.yaml` | The caller's identity (IAM) mapped to a persona; row-level rules as BigQuery row access policies | Never take the persona from tool arguments |

## Choosing the catalog

BigLake metastore offers two ways to hold Iceberg tables, and the choice matters for this design:

- **BigLake Iceberg tables in BigQuery.** BigQuery manages the tables, the data stays in your own Cloud
  Storage bucket, and other engines can read the same files through Iceberg libraries.
- **The Iceberg REST catalog.** This is the open, engine-neutral interface that Spark and PyIceberg can write
  to directly. It is the closest match to the prototype's PyIceberg code.

**The catch:** BigQuery cannot create views over tables managed by the REST catalog. This design relies on
views in three places:
- BigQuery Graph uses views to split polymorphic edges by target type;
- metric and validation macros become table functions over gold;
- bronze may be a view over shared data.

**Recommendation:** keep gold (and the split edge views) as BigLake Iceberg tables in BigQuery, and run the gold
transforms in BigQuery. If gold must live in the REST catalog for other engines, write the split edges as tables
(as the Spanner DDL already does) and test the table functions before relying on them.

**Snapshots, branches and tags.** The prototype tags each cycle's silver snapshot, builds what-if scenarios on
Iceberg branches and tags approved plans. Check in the sandbox which of these the chosen catalog supports from
BigQuery. Where branches are not available, keep scenario rows in main, which the prototype already does after
publishing each branch. Where tags are not available, record the snapshot ID or a timestamp per cycle and per
approved plan, and query with time travel.

## SQL dialect: DuckDB to GoogleSQL

The constructs below are the ones this repository uses, with a count of where they appear.

| DuckDB (here) | Uses | GoogleSQL (BigQuery) |
|---|---|---|
| `list(x ORDER BY y)` | 45 | `ARRAY_AGG(x ORDER BY y)`; `list(...)[1:5]` becomes `ARRAY_AGG(... LIMIT 5)` |
| `CREATE MACRO name() AS TABLE ...` | 26 (with scalar macros) | `CREATE TABLE FUNCTION dataset.name(...) AS (...)`; scalar macros become SQL UDFs (`CREATE FUNCTION`) |
| `GROUP BY ALL` | 19 | List the grouping columns explicitly (always portable) |
| `x IN (SELECT unnest($p))` | 10 | `x IN UNNEST(@p)` with an array query parameter |
| `sum(x) FILTER (WHERE c)` | 9 | `SUM(IF(c, x, NULL))` (portable); `COUNTIF(c)` for counts |
| `map_from_entries(list((k, v)))` | 8 | BigQuery has no MAP type: return `ARRAY_AGG(STRUCT(k AS key, v AS value))` or a JSON object |
| `{'a': x, 'b': y}` struct literals | in competency queries | `STRUCT(x AS a, y AS b)` |
| `lpad(s, n, '0')` | 5 | `LPAD(s, n, '0')` |
| `read_parquet(...)`, views over files | 4 | Tables in the catalog (no file paths in SQL) |
| `row_number() OVER (...)` | 3 | Same; `QUALIFY` is available to filter on it |
| `WITH RECURSIVE` (BOM explosion, P&L roll-up) | 3 | `WITH RECURSIVE`; check support and iteration limits against the deepest BOM in the sandbox |
| `any_value(x)` | 2 | `ANY_VALUE(x)` |
| `LATERAL` subquery | 2 | A correlated subquery in `FROM` or a join to `UNNEST` |
| `UNPIVOT ... COLUMNS('FY27 P.*')` | 1 | `UNPIVOT (amount FOR period IN (...))` with the columns listed |
| `IS NOT DISTINCT FROM` | 1 | Check support; otherwise `(a = b OR (a IS NULL AND b IS NULL))` |
| `d + INTERVAL 91 DAY` | 1 | `DATE_ADD(d, INTERVAL 91 DAY)` |

Translate one layer at a time and compare row counts and the validation report with the prototype's after each
layer: silver, then gold, then the semantic macros, then the competency queries.

## The graph on Google Cloud

**BigQuery Graph.**
1. Create the gold tables as BigLake Iceberg tables in BigQuery.
2. Run `graph/bigquery.sql`, after replacing `vera_gold` and `vera_graph` with the client's dataset names. It
   creates the views that split polymorphic edges, then the property graph with an explicit `KEY` on every
   element. The DDL assumes that views can be element tables and that several elements can share a label when
   they expose the same properties.
3. Rewrite the four example questions in `docs/graph.md` in GQL and run them; the answers should match the
   prototype's SQL answers.

**Spanner Graph.**
1. Run `graph/spanner.sql`. It creates one table per node type and one per edge element (polymorphic edges are
   already split into separate tables), then the property graph.
2. Load from gold after each validated build, for example with a scheduled job that exports each gold table (and
   each split edge query) to its Spanner table.
3. Point the access layer's `find_entity`, `get_entity` and `traverse` at Spanner; keep `get_metrics` and
   `explain_change` on BigQuery, where the fact tables are.

**What has and hasn't been checked.** The prototype checks the generated DDL for unique element names, unique
keys, consistent labels and property types. The DDL has not been run on either engine. Run it in a sandbox
first.

## Order of work for a client port

1. Stand up the catalog and land one cycle of sources in Cloud Storage.
2. Translate and run silver; compare row counts with the source profiles.
3. Run entity resolution as a Cloud Run job; check `master_data.md` matches what the steward expects.
4. Translate and run gold; run the generated quality checks.
5. Create BigQuery Graph; run the example questions.
6. Translate the semantic macros and competency queries; run validation and get every answer agreed with the
   persona experts.
7. Deploy the access layer on Cloud Run with the client's identity provider; load Spanner if low-latency
   lookups are needed.
8. Put the pipeline in Composer or Workflows with validation as the gate, and hand over the runbook.

## Sources

- BigQuery aggregate function call syntax: https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/aggregate-function-calls
- BigQuery table functions: https://docs.cloud.google.com/bigquery/docs/table-functions
- BigLake metastore Iceberg REST catalog (including the limitation on views): https://docs.cloud.google.com/bigquery/docs/blms-rest-catalog
- Iceberg REST catalog in BigLake metastore, generally available (November 2025): https://cloud.google.com/blog/products/data-analytics/biglake-metastore-now-supports-iceberg-rest-catalog/
- BigLake Iceberg tables in BigQuery: https://docs.cloud.google.com/bigquery/docs/biglake-iceberg-tables-in-bigquery
- BigQuery Graph schema (views as element tables, keys): https://docs.cloud.google.com/bigquery/docs/graph-schema-overview
- Spanner Graph from SQL views: https://docs.cloud.google.com/spanner/docs/graph/graph-with-views-how-to
