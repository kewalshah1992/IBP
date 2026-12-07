"""data/reports/validation.md and .json: competency answers and data quality results."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ..ontology import REPO_ROOT

REPORTS = REPO_ROOT / "data" / "reports"


def write_report(competency: dict[str, dict], quality: list[dict], out: Path = REPORTS) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    passed = sum(r["status"] == "pass" for r in competency.values())
    errors = [q for q in quality if q["failures"] and q["severity"] == "error"]
    warnings = [q for q in quality if q["failures"] and q["severity"] == "warning"]
    lines = ["# Validation", "",
             f"- Competency questions: **{passed} of {len(competency)}** answered from the graph match the answer key.",
             f"- Data quality: {len(quality)} checks, **{len(errors)} errors**, {len(warnings)} warnings.", "",
             "## Competency questions", "",
             "| ID | Persona | Question | Fields compared | Result |", "|---|---|---|---|---|"]
    for cq, r in competency.items():
        lines.append(f"| {cq} | {r['persona']} | {r['question']} | {r['fields']} | {r['status']} |")
    failed = {cq: r for cq, r in competency.items() if r["differences"]}
    if failed:
        lines += ["", "### Differences", ""]
        for cq, r in failed.items():
            lines += [f"- {d}" for d in r["differences"][:10]]
    lines += ["", "## Data quality", "", "| Kind | Checks | Failing |", "|---|---|---|"]
    kinds, failing = Counter(q["kind"] for q in quality), Counter(q["kind"] for q in quality if q["failures"])
    lines += [f"| {k} | {n} | {failing.get(k, 0)} |" for k, n in kinds.items()]
    for title, rows in (("Errors", errors), ("Warnings", warnings)):
        if rows:
            lines += ["", f"### {title}", "", "| Check | Table or rule | Detail | Rows | Examples |", "|---|---|---|---|---|"]
            lines += [f"| {q['kind']} | {q['table']} | {q['detail']} | {q['failures']} | {q.get('examples', '')} |" for q in rows]
    path = out / "validation.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "validation.json").write_text(json.dumps(dict(competency=competency, quality=quality), indent=2, default=str), encoding="utf-8")
    return path
