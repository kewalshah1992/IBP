"""Compare every gold table with the truth written by the mock generator.

For a real client there is no truth to compare with; this report is the
prototype's way of proving the pipeline. Values are normalized before
comparing: text is case-insensitive and trimmed, numbers are compared to six
significant digits, dates as ISO strings.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pandas as pd
from pyiceberg.catalog.sql import SqlCatalog

from ..ontology import REPO_ROOT, ClassDef, load_ontology

TRUTH = REPO_ROOT / "data" / "truth"
REPORTS = REPO_ROOT / "data" / "reports"

# Tables that are known not to match yet, with the reason. Each reason should name the quirk.
PENDING_ENTITY_RESOLUTION: dict[str, str] = {}  # empty since PR 4; kept so later gaps are reported with a reason


def key_columns(cls: ClassDef) -> list[str]:
    if cls.role == "node":
        return ["id"]
    if cls.role == "edge":
        return ["source_id", "target_id"]
    if cls.role == "fact":
        return list(cls.grain)
    names = [a.name for a in cls.attributes]
    return ["code"] if "code" in names else names[:3]


def _norm(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NaT:
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return f"{float(v):.6g}"
    if hasattr(v, "isoformat"):
        return v.isoformat()[:19]
    return str(v).strip().lower()


def _rows(df: pd.DataFrame, cols: list[str]) -> list[tuple]:
    if df.empty:
        return []
    return [tuple(_norm(v) for v in r) for r in df[cols].itertuples(index=False, name=None)]


def compare(cat: SqlCatalog, truth_dir: Path = TRUTH) -> dict:
    onto = load_ontology()
    results = {}
    for cls in sorted(onto.classes.values(), key=lambda c: c.table_name):
        name = cls.table_name
        cols = [a.name for a in cls.attributes]
        truth = pd.read_parquet(truth_dir / f"{name}.parquet")
        gold = cat.load_table(f"gold.{name}").scan().to_pandas()
        for c in cols:
            truth[c] = truth[c] if c in truth.columns else None
        t_rows, g_rows = Counter(_rows(truth, cols)), Counter(_rows(gold, cols))
        exact = sum((t_rows & g_rows).values())
        keys = key_columns(cls)
        kt = set(_rows(truth, keys))
        kg = set(_rows(gold, keys))
        status = "match" if exact == len(truth) == len(gold) else "differs"
        results[name] = dict(truth_rows=len(truth), gold_rows=len(gold), exact_rows=exact,
                             keys_missing=len(kt - kg), keys_extra=len(kg - kt), status=status,
                             pending_reason=PENDING_ENTITY_RESOLUTION.get(name))
    return results


def write_report(results: dict, out: Path = REPORTS) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    (out / "gold_vs_truth.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    match = [k for k, v in results.items() if v["status"] == "match"]
    lines = ["# Gold vs truth", "",
             f"{len(match)} of {len(results)} gold tables match the truth exactly.", "",
             "| Table | Truth rows | Gold rows | Exact rows | Keys missing | Keys extra | Status |",
             "|---|---|---|---|---|---|---|"]
    for k, v in sorted(results.items(), key=lambda kv: (kv[1]["status"] == "match", kv[0])):
        status = v["status"] if v["status"] == "match" else f"differs: {v['pending_reason'] or 'unexpected'}"
        lines.append(f"| `{k}` | {v['truth_rows']} | {v['gold_rows']} | {v['exact_rows']} | {v['keys_missing']} | "
                     f"{v['keys_extra']} | {status} |")
    path = out / "gold_vs_truth.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_master_data_report(mdm: dict, conformance: list[dict], out: Path = REPORTS) -> Path:
    """What entity resolution did, what the steward decided, and what conformance found."""
    out.mkdir(parents=True, exist_ok=True)
    sx, cx = mdm["mdm__supplier_xref"], mdm["mdm__customer_xref"]
    q, lt = mdm["mdm__review_queue"], mdm["mdm__lead_time_conflicts"]
    lines = ["# Master data", ""]
    lines += ["## Crosswalks", "", "| Entity | System | Method | Status | Records |", "|---|---|---|---|---|"]
    for entity, df in (("supplier", sx), ("customer", cx)):
        for (system, method, status), n in df.fillna({"method": "-"}).groupby(["system", "method", "status"]).size().items():
            lines.append(f"| {entity} | {system} | {method} | {status} | {n} |")
    merged = sx[(sx.system == "erp") & (sx.status != "survivor")]
    lines += ["", "## Merged duplicate supplier records", "", "| Record | Name | Merged into | Method | Confidence |",
              "|---|---|---|---|---|"]
    lines += [f"| {r.source_key} | {r.source_name} | {r.master_id} | {r.method} | {r.confidence:.2f} |" for r in merged.itertuples()]
    lines += ["", "## Review queue (below the auto-merge threshold)", "",
              "| Entity | System | Source | Candidate | Method | Confidence | Decision | By |", "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {r.entity} | {r.system} | {r.source_name} | {r.candidate_name} ({r.candidate_master_id}) | {r.method} | "
              f"{r.confidence:.2f} | {r.decision} | {r.decided_by or ''} |" for r in q.itertuples()]
    unresolved = pd.concat([sx[sx.master_id.isna()], cx[cx.master_id.isna()]])
    lines += ["", f"Unresolved records: {len(unresolved)}", "", "## Lead-time conflicts (sheet vs ERP)", "",
              "| Supplier | Item | ERP days | Sheet days |", "|---|---|---|---|"]
    lines += [f"| {r.supplier_id} | {r.item_id} | {r.erp_lead_time_days} | {r.sheet_lead_time_days} |" for r in lt.itertuples()]
    bad = [f for f in conformance if f["orphans"]]
    lines += ["", "## Shared-dimension conformance", "",
              f"{len(conformance)} references checked; {len(bad)} with unresolved values."]
    lines += [f"- `{f['table']}.{f['column']}` -> {f['references']}: {f['orphans']} unresolved, e.g. {f['examples']}" for f in bad]
    path = out / "master_data.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path

