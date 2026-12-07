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

# Tables that cannot match yet: they need entity resolution (PR 4). Each reason names the quirk.
PENDING_ENTITY_RESOLUTION = {
    "supplier": "Q01 duplicate vendor records stay separate; tier-2 status needs the sub-tier sheet (Q12)",
    "supplies": "Q02 the main control board's quota is split across a duplicate vendor",
    "po_to_supplier": "Q02 some Lumen purchase orders point at the duplicate vendor",
    "supplier_owned_by": "Q01 a registry company maps to two duplicate vendor records",
    "supplier_in_region": "Q01 duplicate vendors",
    "ships_through": "Q01 duplicate vendors",
    "shipment": "Q02 a shipment whose orders all sit on the duplicate Lumen vendor gets that vendor's number in its ID",
    "shipment_carries": "Q02 follows the shipment IDs",
    "shipment_via_port": "Q02 follows the shipment IDs",
    "feeds": "Q12 tier-1 names in the sub-tier sheet are retyped; tier-2 names must be matched to the registry",
    "customer": "Q03 accounts without a CRM cross-reference have no type, service level or payment terms",
    "pos_sellout": "Q14 retailer location names must be matched to accounts",
    "forecast_value": "Q05 sales inputs and legacy history are keyed by typed account names",
}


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
    (out / "gold_vs_truth.json").write_text(json.dumps(results, indent=2))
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
    path.write_text("\n".join(lines) + "\n")
    return path
