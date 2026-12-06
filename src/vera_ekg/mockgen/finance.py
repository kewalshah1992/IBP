"""Finance truth: the volume-to-value engine, actuals, budget and FX."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd

from . import catalog as cat
from .calendar import HIST_END, N_WEEKS, WEEKS, month_ids
from .supply import FG, crs_kg, plant_of

LEAF_LINES = ["PNL-REV", "PNL-COGS-MAT", "PNL-COGS-LAB", "PNL-COGS-OH", "PNL-FREIGHT", "PNL-TARIFF", "PNL-SGA"]
FAMILY_ID = {k: f for f, _n, k in cat.FAMILIES}
STEEL_USD_PER_KG = 1.0
FY27_MONTHS = [m for m in month_ids() if m.startswith("FY27")]


def build_pnl_lines(ctx) -> None:
    ctx.put("pnl_line", [dict(id=i, name=n, line_type=t, sign=s, is_subtotal=sub, sort_order=o)
                         for i, n, t, s, sub, o, _p, _gl in cat.PNL_LINES])
    ctx.put("pnl_rolls_up", [dict(source_id=i, target_id=p) for i, _n, _t, _s, _sub, _o, p, _gl in cat.PNL_LINES if p])


def subtotals(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Add COGS, gross margin and EBITDA rows computed from the leaf lines (for checks and the answer key)."""
    w = df.pivot_table(index=keys, columns="pnl_line_id", values="amount", aggfunc="sum").fillna(0.0)
    w["PNL-COGS"] = w[["PNL-COGS-MAT", "PNL-COGS-LAB", "PNL-COGS-OH", "PNL-FREIGHT", "PNL-TARIFF"]].sum(axis=1)
    w["PNL-GM"] = w["PNL-REV"] - w["PNL-COGS"]
    w["PNL-EBITDA"] = w["PNL-GM"] - w["PNL-SGA"]
    return w.reset_index().melt(id_vars=keys, var_name="pnl_line_id", value_name="amount")


def engine(ctx, pair_units: np.ndarray, assumptions: dict, months: list[str] | None = None,
           volume_factor: dict[str, float] | None = None) -> pd.DataFrame:
    """Volume to value: units by customer x item x week -> P&L leaf lines by product family and month.

    assumptions: price_pct/price_from, steel_pct/steel_from, tariff_pct/tariff_from, sga_factor.
    """
    months = months or FY27_MONTHS
    pairs = ctx.assortment
    net = ctx.arrays["net_price"]
    std = ctx.arrays["std"]
    month_of = np.array([w.month_id for w in WEEKS])
    steel = {c: crs_kg(ctx, c) for c in FG}
    steel_vn = {c: crs_kg(ctx, c, vn_only=True) for c in FG}
    acc: dict[tuple[str, str, str], float] = defaultdict(float)
    for code, grp in pairs.groupby("code"):
        fam = FAMILY_ID[ctx.item_by_code[code]["family"]]
        vf = (volume_factor or {}).get(fam, 1.0)
        idx = grp.index.values
        cm = plant_of(ctx, code) == "1040"
        for m in months:
            wk = np.where(month_of == m)[0]
            u = pair_units[np.ix_(idx, wk)] * vf
            units = float(u.sum())
            if units <= 0:
                continue
            price_f = 1 + assumptions.get("price_pct", 0.0) if m >= assumptions.get("price_from", "FY99") else 1.0
            rev = float((u * net[np.ix_(idx, wk)]).sum()) * price_f
            s = std[code]
            fy_f = 1.01 if m.startswith("FY27") else 1.0
            mat = units * s["material_cost"] * fy_f
            if m >= assumptions.get("steel_from", "FY99"):
                mat += units * steel[code] * STEEL_USD_PER_KG * assumptions.get("steel_pct", 0.0)
            tariff = units * s["material_cost"] * 0.025 if cm else 0.0
            if m >= assumptions.get("tariff_from", "FY99"):
                tariff += units * steel_vn[code] * STEEL_USD_PER_KG * assumptions.get("tariff_pct", 0.0)
            acc[("PNL-REV", fam, m)] += rev
            acc[("PNL-COGS-MAT", fam, m)] += mat
            acc[("PNL-COGS-LAB", fam, m)] += units * s["labor_cost"] * fy_f
            acc[("PNL-COGS-OH", fam, m)] += units * s["overhead_cost"] * fy_f
            acc[("PNL-FREIGHT", fam, m)] += units * s["freight_cost"] * fy_f
            acc[("PNL-TARIFF", fam, m)] += tariff
    for fam in FAMILY_ID.values():
        for m in months:
            acc[("PNL-SGA", fam, m)] += cat.SGA_PER_MONTH[fam] * assumptions.get("sga_factor", 1.03)
    for key, amt in assumptions.get("extra", {}).items():
        acc[key] += amt
    return pd.DataFrame([dict(pnl_line_id=k[0], product_family_id=k[1], fiscal_month=k[2], amount=round(v, 2),
                              currency_code="USD") for k, v in acc.items()])


def build_actuals(ctx) -> None:
    rng = ctx.rng
    shipped = np.zeros((len(ctx.assortment), N_WEEKS))
    shipped[:, : HIST_END + 1] = ctx.arrays["shipped"]
    closed = [m for m in month_ids() if max(w.index for w in WEEKS if w.month_id == m) <= HIST_END]
    rows = []
    for fy_months in (closed,):
        df = engine(ctx, shipped, dict(sga_factor=1.0), months=fy_months)
        df.loc[df.fiscal_month.str.startswith("FY25"), "amount"] *= 0.97
        df["amount"] = (df["amount"] * rng.normal(1, 0.01, size=len(df))).round(2)
        rows.append(df)
    ctx.put("actual_pnl", pd.concat(rows, ignore_index=True))


def build_fx(ctx) -> None:
    rng = ctx.rng
    rows = []
    for cur, rate in cat.FX.items():
        r = rate
        for m in month_ids():
            if cur != "USD":
                r = r * float(rng.normal(1, 0.01))
            rows.append(dict(currency_code=cur, fiscal_month=m, rate_to_usd=round(r, 6)))
    ctx.put("fx_rate", rows)
    ctx.put("currency", [dict(code=c, description=c) for c in cat.FX])
    ctx.put("unit_of_measure", [dict(code="EA", description="Each"), dict(code="KG", description="Kilogram"),
                                dict(code="HR", description="Hour"), dict(code="BOX", description="Box of 10")])
