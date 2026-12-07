"""`python -m vera_ekg.validation`: answer the competency questions from the graph and run the quality checks.

Exits with status 1 when a competency answer differs from the answer key or an error-level check fails.
"""

from __future__ import annotations

import json
import sys

from ..graph import connect
from ..lakehouse.catalog import expose, get_catalog
from ..ontology import REPO_ROOT
from .competency import validate
from .quality import run_quality
from .report import write_report


def main() -> int:
    cat = get_catalog()
    con = connect(cat)
    expose(con, cat, "silver")
    key = json.loads((REPO_ROOT / "data" / "truth" / "answer_key.json").read_text(encoding="utf-8"))
    competency = validate(con, key)
    quality = run_quality(con)
    path = write_report(competency, quality)
    passed = sum(r["status"] == "pass" for r in competency.values())
    errors = sum(1 for q in quality if q["failures"] and q["severity"] == "error")
    warnings = sum(1 for q in quality if q["failures"] and q["severity"] == "warning")
    print(f"competency questions: {passed} of {len(competency)} match the answer key; "
          f"data quality: {len(quality)} checks, {errors} errors, {warnings} warnings; report in {path}")
    for cq, r in competency.items():
        for d in r["differences"][:5]:
            print("  ", d)
    return 0 if passed == len(competency) and not errors else 1


if __name__ == "__main__":
    sys.exit(main())
