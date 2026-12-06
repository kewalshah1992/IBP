"""Build the canonical truth for Halvern Home Appliances and check it against the ontology."""

from __future__ import annotations

import pandas as pd

from ..ontology import load_ontology
from .calendar import WEEK_BY_ID, fiscal_periods
from .context import Context
from .demand import build_demand
from .finance import build_actuals, build_fx, build_pnl_lines
from .master import build_master
from .plan import build_plans
from .supply import build_capacity, build_inventory, build_standard_cost


def build_truth() -> Context:
    ctx = Context()
    periods, rollups = fiscal_periods()
    ctx.put("fiscal_period", periods)
    ctx.put("period_rolls_up", rollups)
    build_master(ctx)
    build_demand(ctx)
    build_standard_cost(ctx)
    build_capacity(ctx)
    build_inventory(ctx)
    build_pnl_lines(ctx)
    build_actuals(ctx)
    build_fx(ctx)
    ctx.put("tariff", [dict(id="TAR-2027-001", name="Cold-rolled steel duty, Vietnam origin", rate_pct=25.0,
                            effective_date=WEEK_BY_ID["FY27-W27"].start,
                            legal_reference="Trade notice 2026-118 (fictional)")])
    ctx.put("tariff_on_commodity", [dict(source_id="TAR-2027-001", target_id="COM-CRS")])
    ctx.put("tariff_from_origin", [dict(source_id="TAR-2027-001", target_id="REG-VN")])
    ctx.put("uom_conversion", [dict(from_uom="BOX", to_uom="EA", item_id=ctx.item_by_code["FAST-KIT"]["id"], factor=10.0)])
    build_plans(ctx)
    return ctx


def check_against_ontology(ctx: Context) -> list[str]:
    """Problems where truth tables do not match the ontology (empty list means all good)."""
    onto = load_ontology()
    by_table = {c.table_name: c for c in onto.classes.values()}
    problems = []
    for name, df in ctx.tables.items():
        cls = by_table.get(name)
        if cls is None:
            problems.append(f"{name}: no ontology class")
            continue
        allowed = {a.name for a in cls.attributes}
        extra = set(df.columns) - allowed
        if extra:
            problems.append(f"{name}: columns not in ontology {sorted(extra)}")
        for a in cls.attributes:
            if a.required and a.name in df.columns and df[a.name].isna().any():
                problems.append(f"{name}: required column {a.name} has nulls")
            if a.required and a.name not in df.columns:
                problems.append(f"{name}: missing required column {a.name}")
    missing = sorted(set(by_table) - set(ctx.tables))
    if missing:
        problems.append(f"ontology classes with no truth table: {missing}")
    # referential integrity of edges
    node_ids = {c.name: set(ctx.tables[c.table_name]["id"]) for c in onto.nodes if c.table_name in ctx.tables}
    for e in onto.edges:
        df = ctx.tables.get(e.table_name)
        if df is None or df.empty:
            continue
        for col, allowed in (("source_id", e.source), ("target_id", e.target)):
            ids = set().union(*(node_ids.get(c, set()) for c in allowed))
            bad = set(df[col]) - ids
            if bad:
                problems.append(f"{e.table_name}.{col}: {len(bad)} IDs not found in {allowed}, e.g. {sorted(bad)[:3]}")
    return problems


def summary(ctx: Context) -> pd.DataFrame:
    return pd.DataFrame([dict(table=k, rows=len(v)) for k, v in sorted(ctx.tables.items())])
