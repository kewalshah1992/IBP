# Runbook: running the knowledge graph each planning cycle

How to refresh, check and publish the Vera IBP knowledge graph, and what to do when a step fails. Written for
the prototype's commands; [`porting.md`](porting.md) maps each step to its Google Cloud equivalent.

## Who does what

| Role | In this runbook |
|---|---|
| Data engineer (operator) | Runs the build, reads the reports, fixes transforms, raises issues with owners |
| Data steward | Decides queued matches in `spec/steward_decisions.yaml` |
| Data owners | Fix data at the source when a quality rule fails |
| IBP process owner | Confirms the cycle can start once validation passes |
| Metric owners | Approve changes to `ontology/metrics.yaml` |

## Every cycle

The cycle starts when the source extracts for the new month have landed (in the prototype, `make data` stands in
for them). It runs before the demand review.

| Step | Command | Check | Who |
|---|---|---|---|
| 1. Land the sources | `make data` | Row counts in `data/manifest.json` look like last cycle's | Operator |
| 2. Build bronze, silver, gold | `make lakehouse` | Summary line: no gold table pending; gold-vs-truth report clean (prototype only) | Operator |
| 3. Review master data | open `data/reports/master_data.md` | Review queue has no pending items; no unresolved records; conflicts sent to owners | Steward |
| 4. Regenerate the graph | `make graph` | Node and edge counts in line with last cycle; example questions answer | Operator |
| 5. Validate | `make validate` | Exit code 0: every competency answer matches, no error-level quality check fails | Operator |
| 6. Open the cycle | — | Process owner confirms; agents and apps read the new cycle's tagged snapshot | Process owner |

`make build` runs steps 1, 2, 4 and 5 in order and stops at the first failure.

### Step 3 in detail: the review queue

Matches between 0.85 and the auto-merge threshold (0.97, from the MDM policy `POL-MDM` in the Vera app) are not
merged until the steward decides. To decide:

1. Open `data/reports/master_data.md`, section *Review queue*. Each row shows the name as typed, the
   suggested master record, the method and the confidence.
2. Add a decision to `spec/steward_decisions.yaml` for each pending row:
   ```yaml
   - {entity: customer, system: planning_sheet, source_key: "HOMESTEAD DEPOT CE", master_id: CUS-210012,
      decision: approve, decided_by: PER-008, decided_on: 2026-12-04, note: "CE = Central region"}
   ```
   Use `decision: reject` to keep the record apart; it is then reported as unresolved until a better match
   or a source fix.
3. Rebuild (`make lakehouse`). Decisions are replayed on every build, so they only need to be made once.

### What changes between cycles

- **Tags.** Silver is tagged with the new cycle's snapshot (`cycle-fy27m01`, say). Plans read that tag, so a
  plan can always be traced to the exact data it used.
- **Scenarios.** Each what-if scenario is built on its own Iceberg branch from the cycle's base snapshot,
  then published to main so scenarios can be compared.
- **Approvals.** When a plan version is approved in the Vera app, its snapshot is tagged (`pv-fy27m01-cons-fin`)
  on the next build. Approved plans are never rewritten.

## When something fails

| Symptom | Likely cause | What to do |
|---|---|---|
| `make lakehouse` fails on a silver transform | A source column was renamed, dropped or changed type | Compare the extract with `spec/sources.yaml`; fix the transform in `transforms/silver/`, or ask the data owner to restore the column |
| Gold load fails with "columns not in the ontology" | A gold transform outputs a column the ontology doesn't know | Fix the transform, or add the attribute to the ontology (see "Changing the model" in the playbook) |
| Review queue has pending items | New spellings in spreadsheets or a new account | Steward decides them (step 3) |
| Unresolved records in the master data report | A name that matches nothing above 0.85 | Steward checks whether the entity is new (create it at the source) or misspelled (fix at the source, or approve a match) |
| A key, required or reference check fails | Duplicates or orphans from a source or a transform | The report lists the table, column and examples; trace back through `docs/mappings.md` to the source |
| A business rule fails (DQ01 to DQ13) | Data that breaks an agreed rule, e.g. quotas not adding up to 100% | Send the examples to the rule's data owner; if the rule itself is wrong, change it with the owner, never quietly |
| A competency answer differs from the agreed answer | A transform change, a data change, or the agreed answer is out of date | Read the differences in `data/reports/validation.md`; check whether the business changed (then update the agreed answer with the persona expert) or the build did (then fix it) |
| An agent gets "needs a plan version" | It asked for a plan metric without choosing a plan | Expected: the agent should retry with a plan version, `BUDGET` or `ACTUAL` |
| An agent gets "cannot see" | The persona doesn't include that domain | Expected, unless the persona needs it: change `spec/access_policy.yaml` with the security reviewer |

Never edit generated files (`docs/ontology.md`, `docs/sources.md`, `docs/mappings.md`, `docs/data_dictionary.md`,
`docs/graph.md`, `graph/*.sql`) by hand: change their source and run `make docs`. A test fails if they are stale.

## Reports

| Report | Written by | What to look at |
|---|---|---|
| `data/reports/gold_vs_truth.md` | `make lakehouse` | Prototype only: gold compared with the generator's truth |
| `data/reports/master_data.md` | `make lakehouse` | Merges, review queue, unresolved records, conflicts, conformance |
| `data/reports/validation.md` | `make validate` | Competency answers and data quality results |

## Checking a build by hand

```bash
make tour                                   # the access layer on the current build
.venv/bin/python -m vera_ekg.graph          # graph counts and the example questions
.venv/bin/python -c "from vera_ekg.access import open_ekg; print(open_ekg().get_entity('SUP-100001'))"
```
