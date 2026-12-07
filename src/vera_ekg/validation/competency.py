"""Answer every competency question from the graph and compare each answer with the answer key.

Each question is one SQL file in validation/competency/ that returns a single row; its column names are the
answer key's field names. Fields that are inputs to the question (the port, the week window) or free text are
listed in NOT_ANSWERS and not compared. A real client has no answer key: the expected values come from the
validation cases agreed with the persona experts in PR 1.
"""

from __future__ import annotations

import json
import math
from decimal import Decimal
from pathlib import Path

import duckdb
import yaml

from ..ontology import REPO_ROOT

QUERIES = REPO_ROOT / "validation" / "competency"
MACROS = REPO_ROOT / "semantic" / "macros.sql"
ORDERED = {"ranking"}  # lists whose order is part of the answer; other lists are compared as sets
NOT_ANSWERS = {  # answer key fields that are inputs to the question or explanations, not answers
    "CQ01": {"top_component_code": "source-system part code, not kept in gold", "note": "explanation"},
    "CQ02": {"port": "input", "strike_weeks": "input"},
    "CQ04": {"decision": "input"},
    "CQ10": {"measure": "explanation"},
    "CQ15": {"window": "input"},
}
ABS_TOL, REL_TOL = 0.011, 1e-6


def _plain(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    return v


def run_question(con: duckdb.DuckDBPyConnection, path: Path) -> dict:
    cur = con.execute(path.read_text(encoding="utf-8"))
    row = cur.fetchone()
    return {d[0]: _plain(v) for d, v in zip(cur.description, row)}


def run_all(con: duckdb.DuckDBPyConnection) -> dict[str, dict | Exception]:
    con.execute(MACROS.read_text(encoding="utf-8"))
    out: dict[str, dict | Exception] = {}
    for p in sorted(QUERIES.glob("CQ*.sql")):
        try:
            out[p.stem] = run_question(con, p)
        except duckdb.Error as exc:  # report the question as failed, keep going
            out[p.stem] = exc
    return out


def differences(expected, actual, path: str = "", ordered: bool = False) -> list[str]:
    """Human-readable differences between an expected and an actual answer (empty when they agree)."""
    if isinstance(expected, bool) or isinstance(actual, bool):
        same = type(expected) is type(actual) and expected == actual
        return [] if same else [f"{path}: expected {expected!r}, got {actual!r}"]
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        ok = math.isclose(expected, actual, rel_tol=REL_TOL, abs_tol=ABS_TOL)
        return [] if ok else [f"{path}: expected {expected}, got {actual}"]
    if isinstance(expected, dict) and isinstance(actual, dict):
        out = [f"{path}.{k}: missing" for k in expected if k not in actual]
        out += [f"{path}.{k}: unexpected" for k in actual if k not in expected]
        for k in expected:
            if k in actual:
                out += differences(expected[k], actual[k], f"{path}.{k}", k in ORDERED)
        return out
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            return [f"{path}: expected {len(expected)} items, got {len(actual)}"]
        if not ordered:
            key = lambda x: json.dumps(x, sort_keys=True, default=str)  # noqa: E731
            expected, actual = sorted(expected, key=key), sorted(actual, key=key)
        return [d for i, (e, a) in enumerate(zip(expected, actual)) for d in differences(e, a, f"{path}[{i}]")]
    return [] if expected == actual else [f"{path}: expected {expected!r}, got {actual!r}"]


def validate(con: duckdb.DuckDBPyConnection, answer_key: dict) -> dict[str, dict]:
    questions = {q["id"]: q for q in yaml.safe_load((REPO_ROOT / "spec" / "competency_questions.yaml").read_text(encoding="utf-8"))["questions"]}
    results = {}
    for cq, actual in run_all(con).items():
        skip = NOT_ANSWERS.get(cq, {})
        expected = {k: v for k, v in answer_key[cq].items() if k not in skip}
        if isinstance(actual, Exception):
            diffs, actual = [f"{cq}: query failed: {str(actual).splitlines()[0]}"], {}
        else:
            diffs = differences(expected, actual, cq)
        results[cq] = dict(question=questions[cq]["question"], persona=questions[cq]["persona"],
                           fields=len(expected), not_compared=sorted(skip), differences=diffs, answer=actual,
                           status="pass" if not diffs else "fail")
    return results
