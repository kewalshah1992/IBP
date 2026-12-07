"""Supply truth: standard costs, inventory, capacity, supply plans, purchase orders, inbound shipments."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

import numpy as np

from . import catalog as cat
from .calendar import CURRENT_WEEK, HIST_END, N_WEEKS, TODAY, WEEK_BY_ID, WEEKS, week_index, wid
from .context import Context, resource_id, site_id

FG = [m for m, *_ in cat.FINISHED_GOODS]
PLANT_OF_RESOURCE = {a: w for a, _n, w, _t, _h in cat.RESOURCES}
CAPACITY = {a: h for a, _n, _w, _t, h in cat.RESOURCES}
TARGET_UTIL = {"REF-A": 0.72, "REF-B": 0.72, "LAU-W": 0.70, "LAU-D": 0.70, "COOK-R": 0.70, "COOK-O": 0.68, "CM-1": 0.70}
BF_EXCESS_WINDOW = range(WEEK_BY_ID["FY27-W42"].index, WEEK_BY_ID["FY27-W49"].index + 1)
BF_BUILD_WINDOW = range(WEEK_BY_ID["FY27-W40"].index, WEEK_BY_ID["FY27-W44"].index)
STRIKE_WEEKS = (WEEK_BY_ID["FY27-W02"].index, WEEK_BY_ID["FY27-W03"].index)
# share of production lost for products that use the main control board, by week after the strike
STRIKE_LOSS = {WEEK_BY_ID["FY27-W04"].index: 0.45, WEEK_BY_ID["FY27-W05"].index: 0.60,
               WEEK_BY_ID["FY27-W06"].index: 0.50, WEEK_BY_ID["FY27-W07"].index: 0.25}
CATCH_UP_WEEKS = [WEEK_BY_ID[f"FY27-W{w:02d}"].index for w in (8, 9, 10, 11)]
LOST_SHARE = 0.5  # share of the strike shortfall that becomes lost sales; the rest ships late
OCEAN_DAYS = 40  # supplier dispatch to arrival at the US port


def fg_info(ctx: Context, code: str) -> dict:
    return ctx.item_by_code[code]


def plant_of(ctx: Context, code: str) -> str:
    return PLANT_OF_RESOURCE[fg_info(ctx, code)["resource"]]


def weighted_price(ctx: Context) -> dict[str, float]:
    out: dict[str, float] = defaultdict(float)
    for s in ctx.supplies:
        out[s["code"]] += s["unit_price"] * s["share_pct"]
    return dict(out)


def crs_kg(ctx: Context, code: str, vn_only: bool = False) -> float:
    """Cold-rolled steel content of a finished good (kg), optionally only steel bought from Vietnam."""
    vn_share: dict[str, float] = defaultdict(float)
    for s in ctx.supplies:
        if ctx.supplier_by_key[s["supplier_key"]]["country"] == "VN":
            vn_share[s["code"]] += s["share_pct"]
    total = 0.0
    for c, q in ctx.exploded[code].items():
        it = ctx.item_by_code[c]
        if it.get("commodity") == "COM-CRS":
            kg = it["kg"] * q
            total += kg * (vn_share[c] if vn_only else 1.0)
    return total


# ------------------------------------------------------------------ standard cost
def build_standard_cost(ctx: Context) -> None:
    wp = weighted_price(ctx)
    lanes = ctx.tables["lane"]
    rows, std = [], {}
    for code in FG:
        p = plant_of(ctx, code)
        mat = sum(q * wp[c] for c, q in ctx.exploded[code].items())
        if p == "1040":
            mat += 120.0  # contract manufacturer conversion fee
        out_lanes = lanes[lanes.source_id == site_id(p)]
        freight = float(out_lanes.cost_per_unit.mean())
        base = dict(material_cost=mat, labor_cost=cat.LABOR_PER_UNIT[p], overhead_cost=cat.OVERHEAD_PER_UNIT[p],
                    freight_cost=freight)
        std[code] = base
        for fy, f in ((2025, 0.97), (2026, 1.0), (2027, 1.01)):
            rows.append(dict(item_id=ctx.item_by_code[code]["id"], site_id=site_id(p), fiscal_year=fy,
                             **{k: round(v * f, 2) for k, v in base.items()}, currency_code="USD"))
    used_at: dict[str, set] = defaultdict(set)
    for code in FG:
        for c in ctx.exploded[code]:
            used_at[c].add(plant_of(ctx, code))
    for c, plants in used_at.items():
        imported = any(ctx.supplier_by_key[s["supplier_key"]].get("port") for s in ctx.supplies if s["code"] == c)
        for p in sorted(plants):
            for fy, f in ((2025, 0.97), (2026, 1.0), (2027, 1.01)):
                rows.append(dict(item_id=ctx.item_by_code[c]["id"], site_id=site_id(p), fiscal_year=fy,
                                 material_cost=round(wp[c] * f, 2), labor_cost=0.0, overhead_cost=0.0,
                                 freight_cost=round(wp[c] * (0.08 if imported else 0.03) * f, 2), currency_code="USD"))
    ctx.put("standard_cost", rows)
    ctx.arrays["std"] = std


# ------------------------------------------------------------------ capacity and supply plans
def available_hours() -> dict[str, np.ndarray]:
    out = {}
    factor = np.ones(N_WEEKS)
    for w in WEEKS:
        if w.week == 52:
            factor[w.index] = 0.5
        elif w.week in (27, 48):
            factor[w.index] = 0.8
    for a, h in CAPACITY.items():
        out[a] = h * factor
    return out


def item_demand(ctx: Context, units: np.ndarray, weeks: list[int]) -> dict[str, np.ndarray]:
    """Sum pair-level units to item level on the full week axis."""
    pairs = ctx.assortment
    out = {code: np.zeros(N_WEEKS) for code in FG}
    for code, grp in pairs.groupby("code"):
        out[code][weeks] = units[grp.index.values].sum(axis=0)
    return out


def production_plan(demand: dict[str, np.ndarray], start: int) -> dict[str, np.ndarray]:
    """Produce two weeks ahead of demand, pre-build the Black Friday peak, and build ahead of holiday weeks."""
    factor = available_hours()["REF-A"] / CAPACITY["REF-A"]
    prod = {}
    for code, d in demand.items():
        p = np.zeros(N_WEEKS)
        for t in range(start, N_WEEKS):
            p[t] = d[min(t + 2, N_WEEKS - 1)]
        horizon = d[start:]
        baseline = float(np.median(horizon[horizon > 0])) if (horizon > 0).any() else 0.0
        excess = sum(max(0.0, p[t] - baseline) for t in BF_EXCESS_WINDOW)
        if excess > 0:
            for t in BF_EXCESS_WINDOW:
                p[t] -= max(0.0, p[t] - baseline)
            for t in BF_BUILD_WINDOW:
                p[t] += excess / len(BF_BUILD_WINDOW)
        for t in range(start + 2, N_WEEKS):  # holiday weeks: move the short capacity into the two weeks before
            if factor[t] < 1:
                moved = p[t] * (1 - factor[t])
                p[t] -= moved
                p[t - 1] += moved / 2
                p[t - 2] += moved / 2
        prod[code] = p
    return prod


def rates_from(ctx: Context, prod: dict[str, np.ndarray], start: int) -> dict[str, float]:
    """Units per hour by resource, set so the plan of record runs near each line's target utilization."""
    hours = available_hours()
    rates = {}
    for a in CAPACITY:
        codes = [c for c in FG if fg_info(ctx, c)["resource"] == a]
        units = sum(prod[c][start:] for c in codes)
        rates[a] = float(units.mean() / (TARGET_UTIL[a] * hours[a][start:].mean()))
    return rates


def supply_plan_rows(ctx: Context, pv: str, prod: dict, demand: dict, start: int, rates: dict) -> list[dict]:
    rows = []
    for code in FG:
        a = fg_info(ctx, code)["resource"]
        inv = float(demand[code][start:start + 4].mean())
        for t in range(start, N_WEEKS):
            inv = max(0.0, inv + prod[code][t] - demand[code][t])
            if prod[code][t] <= 0 and demand[code][t] <= 0:
                continue
            rows.append(dict(plan_version_id=pv, item_id=fg_info(ctx, code)["id"], site_id=site_id(plant_of(ctx, code)),
                             fiscal_week=wid(t), planned_production=round(prod[code][t], 1), planned_receipts=0.0,
                             projected_inventory=round(inv, 1), resource_hours_used=round(prod[code][t] / rates[a], 2)))
    return rows


def strike_adjusted(ctx: Context, prod: dict, demand: dict) -> tuple[dict, dict, dict]:
    """Production and demand after the Long Beach strike delays the main control board."""
    affected = [c for c in FG if "CB-MAIN" in ctx.exploded[c]]
    prod2 = {c: p.copy() for c, p in prod.items()}
    lost_units = {c: np.zeros(N_WEEKS) for c in FG}
    for c in affected:
        short = 0.0
        for t, f in STRIKE_LOSS.items():
            s = prod2[c][t] * f
            prod2[c][t] -= s
            short += s
        for t in CATCH_UP_WEEKS:
            prod2[c][t] += short * (1 - LOST_SHARE) / len(CATCH_UP_WEEKS)
        # lost sales fall in the two weeks after each short production week
        for t, f in STRIKE_LOSS.items():
            lost_units[c][min(t + 2, N_WEEKS - 1)] += prod[c][t] * f * LOST_SHARE
    demand2 = {c: np.maximum(0.0, demand[c] - lost_units[c]) for c in FG}
    return prod2, demand2, lost_units


def build_capacity(ctx: Context) -> None:
    hours = available_hours()
    ctx.put("capacity_weekly", [dict(resource_id=resource_id(a), fiscal_week=wid(t), available_hours=float(hours[a][t]))
                                for a in CAPACITY for t in range(N_WEEKS)])


# ------------------------------------------------------------------ inventory
def build_inventory(ctx: Context) -> None:
    rng = ctx.rng
    pairs = ctx.assortment
    shipped = ctx.arrays["shipped"]
    weeks = list(range(HIST_END - 51, HIST_END + 1))
    rows, policy = [], []
    # finished goods at DCs
    for (code, dc), grp in pairs.groupby(["code", "dc"]):
        weekly = shipped[grp.index.values].sum(axis=0)
        avg = float(weekly[weeks].mean()) if weekly[weeks].any() else 0.0
        if code == cat.LAUNCH_MODEL:
            continue
        for k, t in enumerate(weeks):
            mult = 1.0
            if code == cat.PHASE_OUT_MODEL:
                mult = 1.0 + 2.0 * k / len(weeks)  # build-up ahead of the launch: stock at risk
            dem = max(float(weekly[max(t - 3, 0):t + 1].mean()), 0.2)
            on_hand = round(dem * 3.0 * mult * float(rng.normal(1, 0.12)))
            rows.append(dict(item_id=fg_info(ctx, code)["id"], site_id=site_id(dc), fiscal_week=wid(t),
                             on_hand=float(max(on_hand, 0)), in_transit=float(round(dem * 0.4)),
                             allocated=float(round(dem * 0.3))))
        policy.append(dict(item_id=fg_info(ctx, code)["id"], site_id=site_id(dc), valid_from=WEEKS[0].start,
                           safety_stock=round(2 * avg, 1), reorder_point=round(3 * avg, 1), target_days_of_supply=21.0))
    # components at plants, from finished-good shipments as a proxy for production
    usage: dict[tuple[str, str], np.ndarray] = defaultdict(lambda: np.zeros(N_WEEKS))
    for code, grp in pairs.groupby("code"):
        p = plant_of(ctx, code)
        if p == "1040":
            continue
        fg_weekly = np.zeros(N_WEEKS)
        fg_weekly[: HIST_END + 1] = shipped[grp.index.values].sum(axis=0)
        for c, q in ctx.exploded[code].items():
            usage[(c, p)] += fg_weekly * q
    lead = {s["code"]: s["lead_time_days"] for s in ctx.supplies}
    for (c, p), u in usage.items():
        dos = 2.0 if c == "CB-MAIN" else float(rng.uniform(2.5, 4.5))
        for t in weeks:
            avg_u = float(u[max(t - 3, 0):t + 1].mean())
            rows.append(dict(item_id=ctx.item_by_code[c]["id"], site_id=site_id(p), fiscal_week=wid(t),
                             on_hand=float(round(avg_u * dos * float(rng.normal(1, 0.08)))), in_transit=0.0, allocated=0.0))
        avg = float(u[weeks].mean())
        policy.append(dict(item_id=ctx.item_by_code[c]["id"], site_id=site_id(p), valid_from=WEEKS[0].start,
                           safety_stock=round(1.5 * avg, 1), reorder_point=round((lead[c] / 7 + 1.5) * avg, 1),
                           target_days_of_supply=28.0))
    ctx.put("inventory_snapshot", rows)
    ctx.put("inventory_policy", policy)


# ------------------------------------------------------------------ purchase orders and shipments
def build_purchasing(ctx: Context, prod: dict[str, np.ndarray]) -> None:
    rng = ctx.rng
    req: dict[tuple[str, str], np.ndarray] = defaultdict(lambda: np.zeros(N_WEEKS))
    for code in FG:
        p = plant_of(ctx, code)
        if p == "1040":
            continue
        for c, q in ctx.exploded[code].items():
            req[(c, p)] += prod[code] * q
    pos, to_sup, for_item, deliver = [], [], [], []
    shipments, carries, via = {}, [], []
    ebeln = 4_500_000_000
    sup_keys = sorted({s["supplier_key"] for s in ctx.supplies}, key=lambda k: ctx.supplier_by_key[k]["lifnr"])
    for key in sup_keys:
        sup = ctx.supplier_by_key[key]
        lines = [s for s in ctx.supplies if s["supplier_key"] == key]
        for h in range(10):
            due = CURRENT_WEEK + h
            due_date = WEEKS[due].start + timedelta(days=1)
            items = []
            for s in lines:
                for (c, p), r in req.items():
                    if c == s["code"]:
                        qty = float(np.ceil(r[due] * s["share_pct"]))
                        if s["code"] == "FAST-KIT" and key == "allied":  # ordered in boxes of 10
                            qty = float(np.ceil(qty / 10) * 10)
                        if qty > 0:
                            items.append((s, p, qty))
            if not items:
                continue
            ebeln += 1
            for pos_no, (s, p, qty) in enumerate(items, start=1):
                po = f"PO-{ebeln}-{pos_no * 10:05d}"
                pos.append(dict(id=po, name=f"PO {ebeln}/{pos_no * 10}", order_date=due_date - timedelta(days=s["lead_time_days"]),
                                due_date=due_date, status="open", quantity=qty, unit_price=s["unit_price"],
                                currency_code="USD"))
                to_sup.append(dict(source_id=po, target_id=sup["id"]))
                for_item.append(dict(source_id=po, target_id=s["target_id"]))
                deliver.append(dict(source_id=po, target_id=site_id(p)))
                if sup.get("port"):
                    eta = due_date - timedelta(days=6)  # arrival at the port; then rail or truck to the plant
                    departure = eta - timedelta(days=OCEAN_DAYS)
                    if departure <= TODAY <= eta:
                        shp = f"SHP-{sup['lifnr']}-{wid(week_index(eta))}"
                        if shp not in shipments:
                            shipments[shp] = dict(id=shp, name=f"Ocean shipment {sup['name']} ETA {eta}", mode="ocean",
                                                  departure_date=departure, eta=eta, status="in_transit")
                            via.append(dict(source_id=shp, target_id=site_id(sup["port"])))
                        carries.append(dict(source_id=shp, target_id=po))
    ctx.put("purchase_order", pos)
    ctx.put("po_to_supplier", to_sup)
    ctx.put("po_for_item", for_item)
    ctx.put("po_delivers_to", deliver)
    ctx.put("shipment", list(shipments.values()))
    ctx.put("shipment_carries", carries)
    ctx.put("shipment_via_port", via)
    _ = rng
