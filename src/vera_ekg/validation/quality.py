"""Data quality checks on gold.

Generated from the ontology: node and edge keys are unique and not null, required attributes are filled,
fact rows are unique on their grain, enum attributes hold permissible values, and every reference resolves
(the conformance check from PR 4). Hand-authored business rules come from spec/quality_rules.yaml.
"""

from __future__ import annotations

import duckdb
import yaml

from ..lakehouse.conformance import check as conformance
from ..ontology import REPO_ROOT, load_ontology

RULES = REPO_ROOT / "spec" / "quality_rules.yaml"


def _count(con, sql: str) -> int:
    return con.execute(f"SELECT count(*) FROM ({sql})").fetchone()[0]


def generated_checks(con: duckdb.DuckDBPyConnection) -> list[dict]:
    onto = load_ontology()
    out = []

    def add(kind, table, detail, sql):
        out.append(dict(kind=kind, table=table, detail=detail, severity="error", failures=_count(con, sql)))

    for c in sorted(onto.classes.values(), key=lambda c: c.table_name):
        t = f"gold.{c.table_name}"
        key = {"node": ["id"], "edge": ["source_id", "target_id"], "fact": list(c.grain)}.get(c.role)
        if key:
            cols = ", ".join(key)
            add("key", c.table_name, f"unique ({cols})", f"SELECT {cols} FROM {t} GROUP BY ALL HAVING count(*) > 1")
        for a in c.attributes:
            if a.required or (key and a.name in key):
                add("required", c.table_name, a.name, f"SELECT 1 FROM {t} WHERE {a.name} IS NULL")
            if a.range in onto.enums:
                values = ", ".join(f"'{v}'" for v in onto.enums[a.range])
                add("enum", c.table_name, f"{a.name} in {a.range}",
                    f"SELECT 1 FROM {t} WHERE {a.name} IS NOT NULL AND {a.name} NOT IN ({values})")
    for f in conformance(con):
        out.append(dict(kind="reference", table=f["table"], detail=f"{f['column']} -> {f['references']}", severity="error",
                        failures=f["orphans"]))
    return out


def rule_checks(con: duckdb.DuckDBPyConnection) -> list[dict]:
    rules = yaml.safe_load(RULES.read_text(encoding="utf-8"))["rules"]
    out = []
    for r in rules:
        rows = con.execute(r["sql"]).fetchall()
        out.append(dict(kind="rule", table=r["id"], detail=r["description"], severity=r["severity"], failures=len(rows),
                        examples=[list(x) for x in rows[:3]]))
    return out


def run_quality(con: duckdb.DuckDBPyConnection) -> list[dict]:
    return generated_checks(con) + rule_checks(con)
