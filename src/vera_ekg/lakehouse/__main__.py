"""Build the lakehouse from data/raw and compare gold with the truth.

    python -m vera_ekg.lakehouse        # bronze -> silver -> gold in warehouse/, then data/reports/gold_vs_truth.md
"""

from __future__ import annotations

from .build import build_all
from .catalog import get_catalog
from .compare import compare, write_report


def main() -> None:
    cat = get_catalog(fresh=True)
    summary = build_all(cat)
    results = compare(cat)
    path = write_report(results)
    gold = summary["gold"]
    by_source = {s: sum(1 for v in gold.values() if v["source"] == s) for s in ("sql", "vera_app", "pending")}
    n_match = sum(1 for v in results.values() if v["status"] == "match")
    print(f"bronze {len(summary['bronze'])} tables, silver {len(summary['silver'])} tables "
          f"(tagged {summary['cycle_tag']}), gold {len(gold)} tables "
          f"({by_source['sql']} from SQL, {by_source['vera_app']} from the Vera app, {by_source['pending']} pending) "
          f"in {summary['seconds']}s")
    print(f"gold vs truth: {n_match} of {len(results)} tables match exactly; report in {path}")
    unexpected = [k for k, v in results.items() if v["status"] != "match" and not v["pending_reason"]]
    if unexpected:
        print("UNEXPECTED differences:", ", ".join(unexpected))


if __name__ == "__main__":
    main()
