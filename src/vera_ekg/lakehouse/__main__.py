"""Build the lakehouse from data/raw and compare gold with the truth.

    python -m vera_ekg.lakehouse        # bronze -> silver -> gold in warehouse/, then data/reports/gold_vs_truth.md

Exits with status 1 when gold differs from the truth without a known reason or a gold reference does not resolve,
so `make build` stops there. Pending steward reviews are reported but do not stop the build.
"""

from __future__ import annotations

import sys

import duckdb

from .build import build_all
from .catalog import expose, get_catalog
from .compare import compare, write_master_data_report, write_report
from .conformance import check


def main() -> int:
    cat = get_catalog(fresh=True)
    summary = build_all(cat)
    results = compare(cat)
    path = write_report(results)
    con = duckdb.connect()
    expose(con, cat, "gold")
    conformance = check(con)
    md_path = write_master_data_report(summary["mdm"], conformance)
    gold = summary["gold"]
    by_source = {s: sum(1 for v in gold.values() if v["source"] == s) for s in ("sql", "vera_app", "pending")}
    n_match = sum(1 for v in results.values() if v["status"] == "match")
    print(f"bronze {len(summary['bronze'])} tables, silver {len(summary['silver'])} tables "
          f"(tagged {summary['cycle_tag']}), gold {len(gold)} tables "
          f"({by_source['sql']} from SQL, {by_source['vera_app']} from the Vera app, {by_source['pending']} pending) "
          f"in {summary['seconds']}s")
    print(f"gold vs truth: {n_match} of {len(results)} tables match exactly; report in {path}")
    mdm = summary["mdm"]
    merged = int(((mdm["mdm__supplier_xref"].system == "erp") & (mdm["mdm__supplier_xref"].status != "survivor")).sum())
    queue = mdm["mdm__review_queue"]
    orphans = sum(f["orphans"] for f in conformance)
    print(f"master data: {merged} duplicate suppliers merged, {len(queue)} matches reviewed by the steward "
          f"({int((queue.decision == 'pending').sum())} pending), {len(mdm['mdm__lead_time_conflicts'])} lead-time conflicts; "
          f"conformance: {len(conformance)} references checked, {orphans} unresolved values; report in {md_path}")
    unexpected = [k for k, v in results.items() if v["status"] != "match" and not v["pending_reason"]]
    if unexpected:
        print("UNEXPECTED differences:", ", ".join(unexpected))
    pending = int((queue.decision == "pending").sum())
    unresolved = int(mdm["mdm__supplier_xref"].master_id.isna().sum() + mdm["mdm__customer_xref"].master_id.isna().sum())
    if pending or unresolved:
        print(f"for the data steward: {pending} matches to review, {unresolved} unresolved records (see {md_path})")
    return 1 if unexpected or orphans else 0


if __name__ == "__main__":
    sys.exit(main())
