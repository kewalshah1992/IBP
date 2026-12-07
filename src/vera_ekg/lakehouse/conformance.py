"""Shared-dimension conformance: every reference in gold must resolve.

Checks every foreign key the ontology declares (an attribute whose range is a
node or reference class, such as fiscal_week -> FiscalPeriod or currency_code
-> Currency) and both ends of every edge (including polymorphic edges, whose
target may be any of several node types). Run on gold after every build; for
a client, run it every cycle.
"""

from __future__ import annotations

import duckdb

from ..ontology import load_ontology


def check(con: duckdb.DuckDBPyConnection) -> list[dict]:
    onto = load_ontology()
    key_of = {c.name: ("id" if c.role == "node" else "code") for c in onto.classes.values() if c.role in ("node", "dimension")}
    findings = []
    for cls in sorted(onto.classes.values(), key=lambda c: c.table_name):
        refs: dict[str, tuple[str, ...]] = {}
        for a in cls.attributes:
            if a.name == "id":
                continue
            if cls.role == "edge" and a.name in ("source_id", "target_id"):
                refs[a.name] = cls.source if a.name == "source_id" else cls.target
            elif a.references and a.references in key_of:
                refs[a.name] = (a.references,)
        for col, targets in refs.items():
            union = " UNION ALL ".join(f"SELECT {key_of[t]} AS k FROM gold.{onto.classes[t].table_name}" for t in targets)
            sql = f"""SELECT count(*) AS n, list(DISTINCT x.{col})[1:3] AS examples
                      FROM gold.{cls.table_name} x
                      WHERE x.{col} IS NOT NULL AND x.{col} NOT IN (SELECT k FROM ({union}))"""
            n, examples = con.execute(sql).fetchone()
            findings.append(dict(table=cls.table_name, column=col, references=" | ".join(targets), orphans=int(n),
                                 examples=examples or []))
    return findings
