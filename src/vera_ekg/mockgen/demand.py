"""Demand truth: assortment, promotions, prices, demand history, sell-out, forecasts, open orders."""

from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd

from . import catalog as cat
from .calendar import (
    CURRENT_WEEK,
    HIST_END,
    N_WEEKS,
    TODAY,
    WEEK_BY_ID,
    WEEKS,
    month_ids,
    weeks_in_month,
    wid,
)
from .context import Context, channel_id, sfdc_id

# Promotion events: (code, name, weeks of year, lift for key accounts)
EVENTS = [
    ("PD", "Presidents' Day", (7, 8), 0.35),
    ("MEM", "Memorial Day", (21, 22), 0.40),
    ("J4", "Fourth of July", (27,), 0.25),
    ("LAB", "Labor Day", (36, 37), 0.30),
    ("BF", "Black Friday", (47, 48), 1.10),
]
SEASON = {
    "REF": lambda w: 1 + 0.18 * np.sin(2 * np.pi * (w - 14) / 52),
    "LAU": lambda w: 1 + 0.05 * np.sin(2 * np.pi * (w - 10) / 52),
    "COOK": lambda w: 1 + 0.22 * np.cos(2 * np.pi * (w - 50) / 52),
}
TREND = {"REF": 0.03, "LAU": 0.02, "COOK": -0.03}
CUSTOMER_SCALE = {"10": 29.0, "20": 3.5, "30": 7.0, "40": 9.0}
GALAXY_SCALE = 12.0
NET_FACTOR = {"10": 0.74, "20": 0.80, "30": 0.70, "40": 0.83}
BUILDER_ITEMS = ["HV-TF30-WH", "HV-TF30-SS", "HV-BF30-WH", "HV-SXS36-WH", "HV-FD33-WH", "HV-ER30-CL", "HV-ER30-ST",
                 "HV-GR30-WH", "HV-GR30-SS", "HV-TLW45-WH", "HV-TLW48-WH", "HV-DRE74-WH", "HV-DRG74-WH",
                 "HV-WO30S-SS", "HV-GC30-SS", "HV-EC30-BK"]
LAUNCH_IDX = WEEK_BY_ID[cat.LAUNCH_WEEK_ID].index
# French door line models are Black Friday door-busters at key accounts: extra lift on top of the event lift
DOOR_BUSTERS = [m for m, _n, _f, res, *_ in cat.FINISHED_GOODS if res == "REF-A"]
DOOR_BUSTER_EXTRA_LIFT = 1.6
PHASE_OUT_IDX = WEEK_BY_ID[cat.PHASE_OUT_END_WEEK_ID].index


def _assortment(ctx: Context) -> pd.DataFrame:
    rng = ctx.rng
    fg_codes = [m for m, *_ in cat.FINISHED_GOODS if m != cat.LAUNCH_MODEL]
    rows = []
    for c in ctx.leaf_customers:
        vt = c["vtweg"]
        if c["customer_type"] == "builder":
            pool, n = BUILDER_ITEMS, int(rng.integers(8, 12))
        elif c["customer_type"] == "key_account_ship_to" and vt == "10":
            pool, n = fg_codes, int(rng.integers(28, 35))
        elif c["customer_type"] == "ecommerce":
            pool, n = fg_codes, int(rng.integers(15, 25))
        else:
            pool, n = fg_codes, int(rng.integers(12, 21))
        chosen = list(rng.choice(pool, size=min(n, len(pool)), replace=False))
        if c["customer_type"] == "key_account_ship_to" and cat.PHASE_OUT_MODEL not in chosen:
            chosen.append(cat.PHASE_OUT_MODEL)
        if cat.PHASE_OUT_MODEL in chosen:
            chosen.append(cat.LAUNCH_MODEL)
        scale = GALAXY_SCALE if (c.get("parent_key") == "galaxy") else CUSTOMER_SCALE[vt]
        for code in chosen:
            it = ctx.item_by_code[code]
            weight = ctx.item_by_code[cat.PHASE_OUT_MODEL]["rate"] if code == cat.LAUNCH_MODEL else it["rate"]
            rows.append(dict(customer_key=c["key"], customer_id=c["id"], parent_key=c.get("parent_key"),
                             customer_type=c["customer_type"], vtweg=vt, dc=c["dc"], code=code, item_id=it["id"],
                             family=it["family"], base=weight * scale * float(rng.lognormal(0, 0.25))))
    df = pd.DataFrame(rows)
    df["parent_key"] = df["parent_key"].where(df["parent_key"].notna(), None)
    df["account_key"] = [p if isinstance(p, str) else c for p, c in zip(df["parent_key"], df["customer_key"])]
    return df


def _promotions(ctx: Context, pairs: pd.DataFrame) -> np.ndarray:
    """Promotion nodes and edges; returns the lift matrix [pairs, weeks]."""
    rng = ctx.rng
    lift = np.zeros((len(pairs), N_WEEKS))
    promos, promotes, runs_with = [], [], []
    fg = [m for m, *_ in cat.FINISHED_GOODS]
    accounts = [(k, ctx.customer_by_key[k]) for k, *_ in cat.KEY_ACCOUNTS] + [("ecom-1", ctx.customer_by_key["ecom-1"])]
    for fy in (2025, 2026, 2027):
        for code, name, woys, ev_lift in EVENTS:
            for acct_key, acct in accounts:
                if acct_key == "ecom-1" and code not in ("PD", "BF"):
                    continue
                pool = [m for m in fg if not (m == cat.LAUNCH_MODEL and fy < 2027)]
                if code == "BF" and acct_key != "ecom-1":
                    # Black Friday at key accounts always features the French door line, plus other deals
                    refa = [m for m in pool if ctx.item_by_code[m]["resource"] == "REF-A"]
                    others = [m for m in pool if m not in refa]
                    items = refa + list(rng.choice(others, size=6, replace=False))
                else:
                    items = list(rng.choice(pool, size=15 if code == "BF" else 9, replace=False))
                start = [w for w in WEEKS if w.fiscal_year == fy and w.week == woys[0]][0]
                end = [w for w in WEEKS if w.fiscal_year == fy and w.week == woys[-1]][0]
                pid = f"PROMO-{sfdc_id('a0P', len(promos) + 1)}"  # the CRM record is the system of record
                disc = round(0.10 + 0.05 * (code == "BF") + float(rng.uniform(0, 0.04)), 3)
                promos.append(dict(id=pid, name=f"{name} {fy} - {acct['name']}", start_week=start.id, end_week=end.id,
                                   promo_type="holiday_event", discount_pct=disc, expected_lift_pct=ev_lift))
                runs_with.append(dict(source_id=pid, target_id=acct["id"]))
                for m in items:
                    promotes.append(dict(source_id=pid, target_id=ctx.item_by_code[m]["id"]))
                mask = (pairs["account_key"] == acct_key) & pairs["code"].isin(items)
                door_buster = mask & pairs["code"].isin(DOOR_BUSTERS) if code == "BF" and acct_key != "ecom-1" else mask & False
                for w in range(start.index, end.index + 1):
                    lift[mask.values, w] += ev_lift * (0.8 if acct_key == "ecom-1" else 1.0)
                    lift[door_buster.values, w] += DOOR_BUSTER_EXTRA_LIFT
                if end.index + 1 < N_WEEKS:
                    lift[mask.values, end.index + 1] -= 0.10  # post-promotion dip
    ctx.put("promotion", promos)
    ctx.put("promotes_item", promotes)
    ctx.put("promotion_with", runs_with)
    return lift


def _expected(pairs: pd.DataFrame, lift: np.ndarray) -> np.ndarray:
    weeks = np.arange(N_WEEKS)
    woy = np.array([w.week for w in WEEKS])
    years = weeks / 52.0
    exp = np.zeros((len(pairs), N_WEEKS))
    for fam in ("REF", "LAU", "COOK"):
        m = (pairs["family"] == fam).values
        season = SEASON[fam](woy)
        trend = (1 + TREND[fam]) ** years
        exp[m] = pairs.loc[m, "base"].values[:, None] * season[None, :] * trend[None, :]
    exp *= np.clip(1 + lift, 0.0, None)
    # lifecycle: phase-out decays to zero; launch ramps up and takes 70% of the lost volume
    old = (pairs["code"] == cat.PHASE_OUT_MODEL).values
    new = (pairs["code"] == cat.LAUNCH_MODEL).values
    decay = np.ones(N_WEEKS)
    span = PHASE_OUT_IDX - LAUNCH_IDX
    for w in range(LAUNCH_IDX, N_WEEKS):
        decay[w] = max(0.0, 1 - (w - LAUNCH_IDX) / span)
    ramp = np.clip((weeks - LAUNCH_IDX + 1) / 8.0, 0, 1) * (weeks >= LAUNCH_IDX)
    exp_old_no_decay = exp[old].copy()
    exp[old] = exp[old] * decay[None, :]
    # launch pairs sit in the same rows order as their phase-out pair for each customer
    new_rows = np.where(new)[0]
    old_rows = np.where(old)[0]
    old_by_cust = dict(zip(pairs.loc[old_rows, "customer_key"], old_rows))
    for r in new_rows:
        o = old_by_cust[pairs.at[r, "customer_key"]]
        base_curve = exp_old_no_decay[list(old_rows).index(o)]
        exp[r] = (0.4 * ramp + cat.CANNIBALIZATION_RATE * (1 - decay)) * base_curve
    return exp


def build_demand(ctx: Context) -> None:
    rng = ctx.rng
    pairs = _assortment(ctx)
    ctx.assortment = pairs
    lift = _promotions(ctx, pairs)
    exp = _expected(pairs, lift)
    ctx.arrays["expected"] = exp

    # actual demand history with noise (gamma-Poisson)
    hist = slice(0, HIST_END + 1)
    noise = rng.gamma(25, 1 / 25, size=exp[:, hist].shape)
    ordered = rng.poisson(exp[:, hist] * noise).astype(float)
    fill = np.clip(rng.normal(0.965, 0.02, size=ordered.shape), 0.85, 1.0)
    shipped = rng.binomial(ordered.astype(np.int64), fill).astype(float)
    ctx.arrays["ordered"] = ordered
    ctx.arrays["shipped"] = shipped

    # prices: list by item, net by channel and month
    months = month_ids()
    price_rows = []
    for m, *_rest in cat.FINISHED_GOODS:
        lp = ctx.item_by_code[m]["price"]
        for mid in months:
            fy = int(mid[2:4])
            list_price = lp / 1.03 if fy == 25 else lp
            for vt, _n in cat.CHANNELS:
                price_rows.append(dict(item_id=ctx.item_by_code[m]["id"], channel_id=channel_id(vt), fiscal_month=mid,
                                       list_price=round(list_price, 2), net_price=round(list_price * NET_FACTOR[vt], 2),
                                       currency_code="USD"))
    prices = ctx.put("price_list_entry", price_rows)
    pidx = prices.set_index(["item_id", "channel_id", "fiscal_month"])["net_price"].to_dict()
    month_of = [w.month_id for w in WEEKS]
    net = np.array([[pidx[(r.item_id, channel_id(r.vtweg), month_of[w])] for w in range(N_WEEKS)]
                    for r in pairs.itertuples()])
    ctx.arrays["net_price"] = net

    # demand history fact
    p_idx, w_idx = np.nonzero(ordered > 0)
    ctx.put("demand_history", pd.DataFrame(dict(
        item_id=pairs["item_id"].values[p_idx], customer_id=pairs["customer_id"].values[p_idx],
        fiscal_week=[wid(w) for w in w_idx], units_shipped=shipped[p_idx, w_idx], units_ordered=ordered[p_idx, w_idx],
        gross_sales=np.round(shipped[p_idx, w_idx] * net[p_idx, w_idx], 2), currency_code="USD")))

    # sell-out at big-box ship-to accounts
    retail = (pairs["customer_type"] == "key_account_ship_to").values
    sold = 0.5 * shipped + 0.5 * np.concatenate([shipped[:, :1], shipped[:, :-1]], axis=1)
    sold = np.round(sold * rng.normal(1, 0.05, size=sold.shape)).clip(0)
    store_inv = np.round(np.maximum(sold, 1) * rng.uniform(2.5, 3.5, size=sold.shape))
    p_idx, w_idx = np.nonzero(retail[:, None] & (sold > 0))
    ctx.put("pos_sellout", pd.DataFrame(dict(
        item_id=pairs["item_id"].values[p_idx], customer_id=pairs["customer_id"].values[p_idx],
        fiscal_week=[wid(w) for w in w_idx], units_sold=sold[p_idx, w_idx], store_inventory=store_inv[p_idx, w_idx])))

    _forecasts(ctx, pairs, exp)
    _open_orders(ctx, pairs, net)


def _account_bias(ctx: Context, pairs: pd.DataFrame) -> np.ndarray:
    rng = ctx.rng
    bias_by_acct = {}
    for acct in pairs["account_key"]:
        if acct not in bias_by_acct:
            bias_by_acct[acct] = cat.SALES_INPUT_BIAS if acct == cat.BIASED_ACCOUNT else float(np.clip(rng.normal(0, 0.02), -0.04, 0.04))
    return np.array([bias_by_acct[a] for a in pairs["account_key"]])


def _forecasts(ctx: Context, pairs: pd.DataFrame, exp: np.ndarray) -> None:
    """Forecast versions. Sales inputs exist for key accounts and e-commerce; consensus blends them with statistics."""
    rng = ctx.rng
    has_si = pairs["customer_type"].isin(["key_account_ship_to", "ecommerce"]).values
    bias = _account_bias(ctx, pairs)
    model_err = rng.normal(1, 0.06, size=(len(pairs), 1))

    def versions(weeks: list[int], drift: float = 0.0):
        e = exp[:, weeks] * (1 + drift)
        stat = np.round(e * model_err * rng.normal(1, 0.03, size=e.shape), 1)
        si = np.round(stat * (1 + bias[:, None] + rng.normal(0, 0.05, size=e.shape)), 1)
        cons = np.where(has_si[:, None], np.round(0.5 * stat + 0.5 * si, 1), stat)
        return stat, si, cons

    out = {}
    # 11 historical cycles: each cycle's forecast of the following month (lag 1), for bias tracking
    months = month_ids()
    cur = months.index(WEEKS[CURRENT_WEEK].month_id)
    for i in range(cur - 12, cur - 1):  # cycles FY25-M12 .. FY26-M10
        cycle, target = months[i], months[i + 1]
        stat, si, cons = versions(weeks_in_month(target))
        out[cycle] = dict(weeks=weeks_in_month(target), stat=stat, si=si, cons=cons)
    # previous cycle (FY26-M11): plan of record from FY26-M12 to the end of FY27
    prev = months[cur - 1]
    w_prev = list(range(weeks_in_month(months[cur])[0], N_WEEKS))
    stat, si, cons = versions(w_prev, drift=-0.015)
    out[prev] = dict(weeks=w_prev, stat=stat, si=si, cons=cons)
    # current cycle (FY26-M12): from the current week to the end of FY27
    w_cur = list(range(CURRENT_WEEK, N_WEEKS))
    stat, si, cons = versions(w_cur)
    out[months[cur]] = dict(weeks=w_cur, stat=stat, si=si, cons=cons)
    ctx.arrays["forecasts"] = out
    ctx.arrays["has_si"] = has_si
    ctx.stories["account_bias"] = dict(zip(pairs["account_key"], bias))


def _open_orders(ctx: Context, pairs: pd.DataFrame, net: np.ndarray) -> None:
    """Open order book for the next 12 weeks, booked from the current consensus forecast."""
    rng = ctx.rng
    fc = ctx.arrays["forecasts"][WEEKS[CURRENT_WEEK].month_id]
    cons = fc["cons"]
    key = pairs["customer_type"].isin(["key_account_ship_to", "ecommerce"]).values
    pd_weeks = {WEEK_BY_ID["FY27-W07"].index, WEEK_BY_ID["FY27-W08"].index}
    orders, ordered_by, for_item, ships_from = [], [], [], []
    vbeln = 5_000_000
    for h in range(12):
        w = CURRENT_WEEK + h
        frac_key = 0.9 if h < 4 or w in pd_weeks else 0.6 if h < 8 else 0.3
        frac_other = 0.8 if h < 2 else 0.4 if h < 4 else 0.0
        frac = np.where(key, frac_key, frac_other)
        qty = np.floor(cons[:, h] * frac * rng.uniform(0.9, 1.05, size=len(pairs)))
        req_date = WEEKS[w].start + timedelta(days=2)
        for cust, grp in pairs[qty > 0].groupby("customer_key", sort=False):
            vbeln += 1
            lead = int(rng.integers(1, 7))
            order_date = min(TODAY - timedelta(days=1), req_date - timedelta(weeks=lead))
            for posnr, r in enumerate(grp.itertuples(), start=1):
                i = r.Index
                so = f"SO-{vbeln}-{posnr * 10:06d}"
                orders.append(dict(id=so, name=f"Order {vbeln}/{posnr * 10}", order_date=order_date,
                                   requested_date=req_date, status="open", quantity=float(qty[i]),
                                   unit_price=float(net[i, w])))
                ordered_by.append(dict(source_id=so, target_id=r.customer_id))
                for_item.append(dict(source_id=so, target_id=r.item_id))
                ships_from.append(dict(source_id=so, target_id=f"SITE-{r.dc}"))
    ctx.put("sales_order", orders)
    ctx.put("ordered_by", ordered_by)
    ctx.put("order_for_item", for_item)
    ctx.put("order_ships_from", ships_from)


def forecast_fact(ctx: Context, pv_ids: dict) -> pd.DataFrame:
    """Turn forecast arrays into ForecastValue rows. pv_ids maps (cycle, kind) -> plan version ID."""
    pairs = ctx.assortment
    has_si = ctx.arrays["has_si"]
    frames = []
    for (cycle, kind), pv in pv_ids.items():
        fc = ctx.arrays["forecasts"][cycle]
        arr = fc[kind]
        rows_mask = has_si if kind == "si" else np.ones(len(pairs), dtype=bool)
        p_idx, h_idx = np.nonzero(rows_mask[:, None] & (arr > 0))
        frames.append(pd.DataFrame(dict(
            plan_version_id=pv, item_id=pairs["item_id"].values[p_idx], customer_id=pairs["customer_id"].values[p_idx],
            fiscal_week=[wid(fc["weeks"][h]) for h in h_idx],
            forecast_type={"stat": "statistical", "si": "sales_input", "cons": "consensus"}[kind],
            units=arr[p_idx, h_idx])))
    return pd.concat(frames, ignore_index=True)
