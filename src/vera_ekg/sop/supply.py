"""Supply side: standard costs, inventory and targets, purchase orders and containers in transit, supplier terms and
capacity, the factory (calendar, labor, changeovers, schedule, actuals, events) and component stock incl. the VMI hub."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .common import AS_OF, FIRM_END, REGIONS, Gen, round_to, season_n, week_id
from .master import DEST_PORT, REGION_DCS

DC_SPLIT = {"LOC-DC-NAE": 0.45, "LOC-DC-NAW": 0.33, "LOC-DC-NAS": 0.22}
MX_HOLIDAYS = {date(2027, 1, 1), date(2027, 2, 1), date(2027, 3, 15), date(2027, 3, 25), date(2027, 3, 26), date(2027, 5, 1)}
HOURS_PER_SHIFT = 8.0
CONTAINERS_M3 = 68.0  # 40ft high-cube


def weekly(g: Gen, sku_id: str, wk: date) -> float:
    return g.work["units"].get(sku_id, 0.0) / 52.0 * season_n(wk)


def costs(g: Gen) -> None:
    rng = g.rng
    sku = g.work["sku"]
    g.work["units"] = sku.set_index("sku_id")["plan_units"].to_dict()
    sa = g.tables["sourcing_agreement"]
    fob = sa.groupby("sku_id").fob_price_usd.mean()
    bom = g.tables["bom"]
    comp_cost = g.work["components"].set_index("component_id")["unit_cost"]
    mat = (bom.component_id.map(comp_cost) * bom.quantity_per).groupby(bom.parent_sku_id).sum()
    rows = []
    for s in sku.itertuples():
        if s.make_or_buy == "buy":
            m = fob.get(s.sku_id, s.price_usd * 0.3)
            lab, oh = 0.0, 0.0
            frt = m * rng.uniform(0.06, 0.11)
            duty = m * (0.275 if s.region_id == "NA" else 0.03)
            src = sa[sa.sku_id == s.sku_id].supplier_id.iloc[0] if s.sku_id in fob.index else None
        else:
            base = s.sku_id
            if s.make_or_buy == "kit":
                base = g.tables["bundle_component"].query("bundle_sku_id == @s.sku_id and component_type == 'sku'").component_id.iloc[0]
            m = float(mat.get(base, s.price_usd * 0.22)) + (2.5 if s.make_or_buy == "kit" else 0)
            lab = s.price_usd * rng.uniform(0.035, 0.06)
            oh = s.price_usd * rng.uniform(0.04, 0.07)
            frt = (m + lab + oh) * rng.uniform(0.03, 0.08) * (1.5 if s.region_id in ("EU", "UK", "AP", "ME") else 1)
            duty = (m + lab + oh) * (0.0 if s.region_id == "NA" else 0.03)
            src = "LOC-PLT-QRO"
        total = m + lab + oh + frt + duty
        rows.append(
            dict(
                sku_id=s.sku_id,
                source_id=src,
                material_cost=round(m, 2),
                labor_cost=round(lab, 2),
                overhead_cost=round(oh, 2),
                inbound_freight_cost=round(frt, 2),
                duty_cost=round(duty, 2),
                standard_cost=round(total, 2),
                currency="USD",
                valid_from=date(2027, 1, 1),
            )
        )
    df = g.put("standard_cost", pd.DataFrame(rows))
    g.work["cost"] = df.set_index("sku_id")["standard_cost"].to_dict()


def inventory(g: Gen) -> None:
    rng = g.rng
    sl = g.tables["sku_location"]
    sku = g.work["sku"].set_index("sku_id")
    stock = sl[sl.role != "production"].copy()
    n_dcs = stock.groupby("sku_id").location_id.transform("count")
    split = np.where(stock.location_id.isin(DC_SPLIT), stock.location_id.map(DC_SPLIT), 1.0)
    na_tot = stock[stock.location_id.isin(DC_SPLIT)].assign(w=stock.location_id.map(DC_SPLIT)).groupby("sku_id").w.transform("sum")
    stock["split"] = split
    stock.loc[na_tot.index, "split"] = stock.loc[na_tot.index, "split"] / na_tot
    stock.loc[n_dcs == 1, "split"] = 1.0
    target_days = stock.abc_class.map({"A": 28, "B": 35, "C": 49})
    snaps = [AS_OF - timedelta(weeks=k) for k in range(12, -1, -1)]
    rows = []
    noise = rng.lognormal(0, 0.28, (len(stock), len(snaps)))
    for j, d in enumerate(snaps):
        wk = np.array([weekly(g, s, d) for s in stock.sku_id]) * stock.split.to_numpy()
        on = wk / 7 * target_days.to_numpy() * noise[:, j]
        rows.append(
            pd.DataFrame(
                dict(
                    snapshot_date=d, sku_id=stock.sku_id.to_numpy(), location_id=stock.location_id.to_numpy(), stock_status="available", quantity=on.astype(int)
                )
            )
        )
    inv = pd.concat(rows, ignore_index=True)
    # Make SKUs also sit at the plant for a few days before shipping.
    make = sl[sl.role == "production"]
    plant = [
        pd.DataFrame(
            dict(
                snapshot_date=d,
                sku_id=make.sku_id.to_numpy(),
                location_id="LOC-PLT-QRO",
                stock_status="available",
                quantity=(np.array([weekly(g, s, d) for s in make.sku_id]) * rng.uniform(0.3, 0.9, len(make))).astype(int),
            )
        )
        for d in snaps
    ]
    inv = pd.concat([inv] + plant, ignore_index=True)
    # Discontinued SKUs: stock that no longer sells.
    disc = sku[sku.lifecycle_status == "discontinued"]
    drows = []
    for s in disc.itertuples():
        q0 = int(rng.integers(800, 6000))
        for j, d in enumerate(snaps):
            drows.append(
                dict(snapshot_date=d, sku_id=s.Index, location_id=REGION_DCS[s.region_id][0], stock_status="available", quantity=int(q0 * (1 - 0.01 * j)))
            )
    inv = pd.concat([inv, pd.DataFrame(drows)], ignore_index=True)
    g.work["inv"] = inv
    g.work["stock_rows"] = stock


def finish_inventory(g: Gen) -> None:
    """Statuses, aging, slow-moving flags and reserves from the inventory built above (after the stories)."""
    rng = g.rng
    inv = g.work["inv"]
    cur = inv[inv.snapshot_date == AS_OF].copy()
    holds = cur.sample(frac=0.03, random_state=5)
    extra = holds.assign(stock_status="quality_hold", quantity=(holds.quantity * rng.uniform(0.02, 0.1, len(holds))).astype(int) + 1)
    dmg = cur.sample(frac=0.02, random_state=6)
    extra2 = dmg.assign(stock_status="damaged", quantity=(dmg.quantity * 0.01).astype(int) + 1)
    out = pd.concat([inv, extra, extra2], ignore_index=True)
    out = out[out.quantity > 0]
    erp = out.location_id.map(g.tables["location"].set_index("location_id")["source_erp"])
    out["source_erp"] = erp
    g.put("inventory_on_hand", out.sort_values(["snapshot_date", "location_id", "sku_id"]))

    cost = g.work["cost"]
    sku = g.work["sku"].set_index("sku_id")
    sales13 = _sales_13w(g)
    rows, res = [], []
    for r in cur.itertuples():
        if r.quantity <= 0:
            continue
        weekly_now = max(1e-6, g.work["units"].get(r.sku_id, 0) / 52)
        dos = r.quantity / weekly_now * 7 if weekly_now > 1e-5 else 9999
        status = sku.lifecycle_status.get(r.sku_id, "active")
        flag = (
            "discontinued"
            if status == "discontinued"
            else ("slow_moving" if sales13.get(r.sku_id, 0) == 0 or dos > 180 else ("excess" if dos > 120 else "none"))
        )
        n_lots = int(rng.integers(1, 4))
        ages = sorted(rng.integers(5, 420 if flag != "none" else 120, n_lots))
        q = rng.multinomial(int(r.quantity), np.ones(n_lots) / n_lots)
        for a, qq in zip(ages, q):
            if qq <= 0:
                continue
            rec = AS_OF - timedelta(days=int(a))
            rows.append(
                dict(
                    sku_id=r.sku_id,
                    location_id=r.location_id,
                    lot_id=f"LOT{rec:%y%m%d}-{abs(hash_s(r.sku_id)) % 997:03d}",
                    receipt_date=rec,
                    quantity=int(qq),
                    age_days=int(a),
                    age_bucket="0-90" if a <= 90 else "91-180" if a <= 180 else "181-365" if a <= 365 else "365+",
                    days_of_supply=round(min(dos, 9999), 0),
                    stock_flag=flag,
                    inventory_value_usd=round(qq * cost.get(r.sku_id, 0), 2),
                    disposition_plan={
                        "discontinued": "liquidate via off-price",
                        "slow_moving": "promote or transfer",
                        "excess": "hold, slow replenishment",
                    }.get(flag),
                )
            )
        if flag != "none":
            pct = {"discontinued": 0.5, "slow_moving": 0.25, "excess": 0.1}[flag]
            val = r.quantity * cost.get(r.sku_id, 0)
            res.append(
                dict(
                    sku_id=r.sku_id,
                    location_id=r.location_id,
                    month="2026-12",
                    stock_flag=flag,
                    inventory_value_usd=round(val, 2),
                    reserve_pct=pct * 100,
                    reserve_value_usd=round(val * pct, 2),
                    write_down_value_usd=0.0,
                )
            )
    g.put("inventory_aging", pd.DataFrame(rows))
    g.put("eo_reserve", pd.DataFrame(res))


def hash_s(s: str) -> int:
    return sum(ord(c) * 31 ** (i % 7) for i, c in enumerate(s))


def _sales_13w(g: Gen) -> dict:
    sh = g.tables["shipment_actual"]
    recent = sh[sh.ship_date >= AS_OF - timedelta(weeks=13)]
    return recent.groupby("sku_id").shipped_qty.sum().to_dict()


def targets(g: Gen) -> None:
    rng = g.rng
    stock = g.work["stock_rows"]
    xyz_cv = {"X": 0.15, "Y": 0.35, "Z": 0.7}
    rows = []
    for r in stock.itertuples():
        wk = g.work["units"].get(r.sku_id, 0) / 52 * r.split
        sl = {"A": 98.0, "B": 95.0, "C": 90.0}[r.abc_class]
        z = {98.0: 2.05, 95.0: 1.65, 90.0: 1.28}[sl]
        lt_weeks = 9 if r.make_or_buy == "buy" else 2
        ss = z * xyz_cv[r.xyz_class] * wk * np.sqrt(lt_weeks)
        tdays = {"A": 28, "B": 35, "C": 49}[r.abc_class]
        rows.append(
            dict(
                sku_id=r.sku_id,
                location_id=r.location_id,
                service_level_target_pct=sl,
                safety_stock_units=int(ss),
                target_days_of_supply=tdays,
                min_units=int(ss),
                max_units=int(ss + wk * tdays / 7 * 1.5),
                review_period_days=7,
                method=r.safety_stock_method,
                demand_cv=round(xyz_cv[r.xyz_class] * rng.uniform(0.8, 1.2), 2),
                effective_from=date(2027, 1, 1),
            )
        )
    g.put("inventory_target", pd.DataFrame(rows))


# ---------------------------------------------------------------------------------------------- purchase orders and containers
def route_days(g: Gen) -> dict:
    legs = g.tables["route_leg"]
    first = legs[legs.leg_seq == 1].set_index("route_id").from_location_id
    last = legs.sort_values("leg_seq").groupby("route_id").last().to_location_id
    days = legs.groupby("route_id").transit_days_mean.sum()
    return {(first[r], last[r]): (r, days[r]) for r in days.index}


def purchase_orders(g: Gen) -> None:
    rng = g.rng
    sl = g.tables["sku_location"]
    sa = g.tables["sourcing_agreement"]
    sku = g.work["sku"].set_index("sku_id")
    rd = route_days(g)
    g.work["route_days"] = rd
    recv = sl[sl.role == "receiving_and_stocking"]
    rows, n = [], 0
    for r in recv.itertuples():
        agreements = sa[sa.sku_id == r.sku_id]
        phase = int(rng.integers(0, 4))
        for k in range(-26, 17):
            if (k + phase) % 4:
                continue
            arrive = AS_OF + timedelta(weeks=k, days=int(rng.integers(0, 5)))
            region_weekly = g.work["units"].get(r.sku_id, 0) / 52 * season_n(arrive)
            share = 1.0 if r.sku_id.split("-")[1] != "NA" else 0.6
            for ag in agreements.itertuples():
                q = region_weekly * 4 * share * ag.allocation_pct * rng.uniform(0.85, 1.2)
                q = int(np.ceil(q / ag.order_multiple) * ag.order_multiple) if q > 0 else 0
                if q <= 0:
                    continue
                route, tdays = rd.get((ag.supplier_id, r.location_id), (None, 30))
                etd = arrive - timedelta(days=int(round(tdays)))
                order_date = etd - timedelta(days=int(ag.production_lead_time_days))
                n += 1
                if arrive < AS_OF - timedelta(days=3):
                    status = "received"
                elif etd < AS_OF:
                    status = "in_transit"
                elif etd < AS_OF + timedelta(days=21):
                    status = "confirmed"
                else:
                    status = "open"
                if order_date >= AS_OF:  # not yet placed: the platform will generate it
                    continue
                late = float(rng.normal(1.5, 3.0)) if status == "received" else 0.0
                rows.append(
                    dict(
                        po_id=f"PO{4500000 + n}",
                        po_line=10,
                        supplier_id=ag.supplier_id,
                        item_id=r.sku_id,
                        item_type="finished_good",
                        ship_to_location_id=r.location_id,
                        route_id=route,
                        order_qty=q,
                        unit_price=ag.fob_price_usd,
                        currency="USD",
                        order_date=order_date,
                        confirmed_ship_date=etd,
                        requested_delivery_date=arrive,
                        actual_receipt_date=arrive + timedelta(days=int(round(late))) if status == "received" else None,
                        status=status,
                        source_erp=sku.source_erp.get(r.sku_id, "ERP-NA"),
                    )
                )
    g.work["po"] = pd.DataFrame(rows)


def component_pos(g: Gen) -> None:
    """Weekly component buys for the plant (non-VMI parts): next four weeks open, previous eight received."""
    rng = g.rng
    comps = g.work["components"]
    need = g.work["comp_weekly"]
    rows, n = [], 0
    for c in comps[~comps.vmi].itertuples():
        wkq = need.get(c.component_id, 0)
        if wkq <= 0:
            continue
        for k in range(-8, 4):
            n += 1
            arrive = AS_OF + timedelta(weeks=k, days=int(rng.integers(0, 4)))
            q = int(np.ceil(wkq * rng.uniform(0.9, 1.15) / 50) * 50)
            rows.append(
                dict(
                    po_id=f"PO{4800000 + n}",
                    po_line=10,
                    supplier_id=c.supplier_id,
                    item_id=c.component_id,
                    item_type="component",
                    ship_to_location_id="LOC-PLT-QRO",
                    route_id=None,
                    order_qty=q,
                    unit_price=c.unit_cost,
                    currency="USD",
                    order_date=arrive - timedelta(days=14),
                    confirmed_ship_date=arrive - timedelta(days=2),
                    requested_delivery_date=arrive,
                    actual_receipt_date=arrive if arrive < AS_OF else None,
                    status="received" if arrive < AS_OF else "confirmed",
                    source_erp="ERP-NA",
                )
            )
    g.work["po"] = pd.concat([g.work["po"], pd.DataFrame(rows)], ignore_index=True)


def finish_pos(g: Gen) -> None:
    rng = g.rng
    po = g.work["po"]
    g.put("purchase_order", po.drop(columns=[c for c in po.columns if c.startswith("_")]))
    rec = po[(po.status == "received") & (po.item_type == "finished_good")]
    planned = (
        (rec.requested_delivery_date - rec.order_date).dt.days
        if hasattr(rec.requested_delivery_date, "dt")
        else [(a - b).days for a, b in zip(rec.requested_delivery_date, rec.order_date)]
    )
    actual = [(a - b).days for a, b in zip(rec.actual_receipt_date, rec.order_date)]
    g.put(
        "lead_time_actual",
        pd.DataFrame(
            dict(
                po_id=rec.po_id,
                supplier_id=rec.supplier_id,
                sku_id=rec.item_id,
                ship_to_location_id=rec.ship_to_location_id,
                route_id=rec.route_id,
                planned_lead_time_days=list(planned),
                actual_lead_time_days=actual,
                order_date=rec.order_date,
                receipt_date=rec.actual_receipt_date,
            )
        ),
    )
    # Containers: in-transit lines grouped by supplier, route and sailing, filled to about 85% of a 40ft high-cube.
    it = po[po.status == "in_transit"].copy()
    sku = g.work["sku"].set_index("sku_id")
    it["m3"] = it.order_qty * it.item_id.map(sku.unit_volume_m3) * 1.08
    rows = []
    vessels = ["Pacific Crest Aurora", "Meridian Jade", "BlueWake Horizon", "Orient Star Lotus", "Pacific Crest Vega", "Meridian Coral"]
    for (sup, route, etd), grp in it.groupby(["supplier_id", "route_id", "confirmed_ship_date"], dropna=False):
        cum, cno = 0.0, 1
        cid = f"CONT-{abs(hash_s(str(sup) + str(route) + str(etd))) % 10**7:07d}"
        vessel = vessels[abs(hash_s(str(route))) % len(vessels)]
        for r in grp.itertuples():
            if cum + r.m3 > CONTAINERS_M3 * 0.85 and cum > 0:
                cno += 1
                cum = 0.0
            cum += r.m3
            eta = r.requested_delivery_date
            rows.append(
                dict(
                    container_id=f"{cid}-{cno}",
                    shipment_id=f"SHP-{cid[5:]}",
                    po_id=r.po_id,
                    po_line=r.po_line,
                    sku_id=r.item_id,
                    quantity=r.order_qty,
                    supplier_id=sup,
                    route_id=route,
                    origin_location_id=_origin(g, route),
                    destination_location_id=r.ship_to_location_id,
                    vessel=vessel,
                    mode="ocean",
                    etd=etd,
                    original_eta=eta,
                    current_eta=eta,
                    last_event="departed origin port",
                    last_event_at=pd.Timestamp(etd) + pd.Timedelta(hours=8),
                )
            )
    g.put("in_transit", pd.DataFrame(rows))
    _ = rng


def _origin(g: Gen, route) -> str | None:
    legs = g.tables["route_leg"]
    oc = legs[(legs.route_id == route) & (legs["mode"] == "ocean")]
    return oc.from_location_id.iloc[0] if len(oc) else None


# ---------------------------------------------------------------------------------------------- suppliers
def supplier_tables(g: Gen) -> None:
    rng = g.rng
    sup = g.tables["supplier"]
    cms = sup[sup.supplier_type == "contract_manufacturer"]
    sa = g.tables["sourcing_agreement"]
    sku = g.work["sku"].set_index("sku_id")
    rows = []
    for c in cms.itertuples():
        for fam in c.families_supplied.split(","):
            fz = int(rng.choice([14, 21]))
            firm = int(rng.choice([28, 35, 42]))
            rows.append(
                dict(
                    supplier_id=c.supplier_id,
                    family_id=fam,
                    frozen_days=fz,
                    firm_days=firm,
                    flexible_days=int(rng.choice([60, 75, 90])),
                    max_change_pct_in_firm=float(rng.choice([0, 5, 10])),
                    max_change_pct_in_flexible=float(rng.choice([20, 25, 30])),
                    cancellation_window_days=firm,
                    raw_material_liability_days=int(rng.choice([45, 60, 90])),
                    agreement_ref=f"SCA-{c.supplier_id[-4:]}-2026",
                )
            )
    g.put("supplier_time_fence", pd.DataFrame(rows))

    months = pd.period_range("2027-01", "2028-06", freq="M")
    sa2 = sa.assign(units=sa.sku_id.map(g.work["units"]) * sa.allocation_pct, fam=sa.sku_id.map(sku.family_id))
    req = sa2.groupby(["supplier_id", "fam"]).units.sum()
    cap = []
    lny_hit = {"CN": 0.55, "VN": 0.7}
    for (s, fam), annual in req.items():
        country = cms.set_index("supplier_id").country_code[s]
        base = annual / 12 * rng.uniform(1.08, 1.25)
        for m in months:
            f = np.mean([season_n(d.date()) for d in pd.date_range(m.start_time, m.end_time, freq="7D")])
            commit = base * max(f, 0.9)
            if m.month == 2:
                commit *= lny_hit.get(country, 1.0)
            cap.append(
                dict(
                    supplier_id=s,
                    family_id=fam,
                    month=str(m),
                    committed_capacity_units=int(commit),
                    max_capacity_units=int(commit * rng.uniform(1.08, 1.2)),
                    flex_pct=float(rng.choice([5, 10, 15])),
                    hard_limit=True,
                    note="Lunar New Year shutdown" if m.month == 2 and country in lny_hit else None,
                )
            )
    g.put("supplier_capacity", pd.DataFrame(cap))

    fc = []
    for v, vdate in enumerate([AS_OF - timedelta(weeks=2), AS_OF - timedelta(weeks=1), AS_OF]):
        for r in sa2.itertuples():
            for m in months[:6]:
                u = r.units / 12 * rng.uniform(0.85, 1.15)
                commit = u if rng.random() > 0.08 else u * rng.uniform(0.6, 0.95)
                fc.append(
                    (
                        f"SF-{vdate:%Y%m%d}",
                        vdate,
                        r.supplier_id,
                        r.sku_id,
                        str(m),
                        int(u),
                        int(commit),
                        "confirmed" if commit >= u * 0.999 else "partially_confirmed",
                    )
                )
    g.put(
        "supplier_forecast_commit",
        pd.DataFrame(fc, columns=["version_id", "version_date", "supplier_id", "sku_id", "month", "forecast_units", "committed_units", "response_status"]),
    )

    perf = []
    for c in cms.itertuples():
        q = rng.uniform(0.85, 0.97)
        for m in pd.period_range("2026-01", "2026-12", freq="M"):
            perf.append(
                dict(
                    supplier_id=c.supplier_id,
                    month=str(m),
                    otif_pct=round(min(99.5, q * 100 + rng.normal(0, 3)), 1),
                    avg_lead_time_variance_days=round(float(rng.normal(2, 2.5)), 1),
                    quality_ppm=int(rng.integers(150, 2500)),
                    avg_response_hours=round(float(rng.uniform(4, 48)), 1),
                    units_received=int(req.get(c.supplier_id, pd.Series([0])).sum() / 12) if c.supplier_id in req.index.get_level_values(0) else 0,
                )
            )
    g.put("supplier_performance", pd.DataFrame(perf))

    hol = {
        "CN": [
            ("2027-02-06", "2027-02-21", "Lunar New Year factory shutdown"),
            ("2027-04-05", "2027-04-05", "Qingming"),
            ("2027-05-01", "2027-05-05", "Labour Day"),
            ("2027-06-09", "2027-06-09", "Dragon Boat"),
            ("2027-10-01", "2027-10-07", "National Day"),
        ],
        "VN": [
            ("2027-02-04", "2027-02-12", "Tet holiday"),
            ("2027-04-30", "2027-05-01", "Reunification and Labour Day"),
            ("2027-09-02", "2027-09-02", "National Day"),
        ],
        "TH": [("2027-04-13", "2027-04-15", "Songkran"), ("2027-12-05", "2027-12-05", "National Day")],
        "IN": [("2027-01-26", "2027-01-26", "Republic Day"), ("2027-10-29", "2027-11-01", "Diwali")],
        "MX": [("2027-02-01", "2027-02-01", "Constitution Day"), ("2027-03-25", "2027-03-26", "Holy week")],
    }
    cal = []
    for c in cms.itertuples():
        for a, b, name in hol.get(c.country_code, []):
            for d in pd.date_range(a, b):
                cal.append(dict(supplier_id=c.supplier_id, date=d.date(), working=False, reason=name))
    g.put("supplier_calendar", pd.DataFrame(cal))

    mats = {
        "KT": "Stainless kettle bodies",
        "TS": "Toaster heating elements",
        "SC": "Ceramic crocks",
        "ES": "Pump assemblies",
        "IR": "Soleplates",
        "HD": "Motor and heater assemblies",
    }
    ex = []
    for c in cms.itertuples():
        for fam in c.families_supplied.split(","):
            annual = req.get((c.supplier_id, fam), 0)
            ex.append(
                dict(
                    supplier_id=c.supplier_id,
                    material=mats[fam],
                    family_id=fam,
                    month="2027-01",
                    quantity=int(annual / 12 * 0.8),
                    value_usd=round(annual / 12 * 0.8 * rng.uniform(3, 9), 0),
                    covers_through=date(2027, 3, 31),
                    liability="ours if cancelled inside raw-material liability window",
                )
            )
    g.put("supplier_material_exposure", pd.DataFrame(ex))


# ---------------------------------------------------------------------------------------------- factory
def factory(g: Gen) -> None:
    rng = g.rng
    lines = g.tables["assembly_line"]
    elig = g.tables["line_eligibility"]
    pref = elig[elig.preferred]
    days = [AS_OF + timedelta(days=k) for k in range(0, 181)]
    # Calibrate line rates so an average week loads each family's lines to about 88% of two shifts.
    fam_units = {}
    for s in pref.itertuples():
        fam_units[s.sku_id[:2]] = fam_units.get(s.sku_id[:2], 0) + g.work["units"].get(s.sku_id, 0)
    for fam, units in fam_units.items():
        idx = lines.primary_family_id == fam
        need_per_hour = units / 52 / (lines[idx].efficiency_pct / 100).mean() / (2 * HOURS_PER_SHIFT * 5) / idx.sum() / 0.88
        f = need_per_hour / lines.loc[idx, "nominal_rate_units_per_hour"].mean()
        lines.loc[idx, "nominal_rate_units_per_hour"] = (lines.loc[idx, "nominal_rate_units_per_hour"] * f).round().astype(int)
        e_idx = elig.line_id.isin(lines[idx].line_id)
        elig.loc[e_idx, "rate_units_per_hour"] = (elig.loc[e_idx, "rate_units_per_hour"] * f).round().astype(int)
    g.put("assembly_line", lines)
    g.put("line_eligibility", elig)

    cal = []
    for ln in lines.itertuples():
        maint_day = int(rng.integers(0, 20))
        for d in days:
            working = d.weekday() < 5 and d not in MX_HOLIDAYS
            maint = 4.0 if working and (d.day - 1) == maint_day % 28 else 0.0
            cal.append(
                dict(
                    line_id=ln.line_id,
                    date=d,
                    working_day=working,
                    shifts=2 if working else 0,
                    available_hours=2 * HOURS_PER_SHIFT - maint if working else 0.0,
                    planned_maintenance_hours=maint,
                    holiday="Mexican public holiday" if d in MX_HOLIDAYS else None,
                )
            )
    g.put("factory_calendar", pd.DataFrame(cal))

    lab = []
    for k in range(26):
        wk = AS_OF + timedelta(weeks=k)
        for shift, hc in [("A", 310), ("B", 280), ("C", 60)]:
            lab.append(
                dict(
                    week_start=wk,
                    shift=shift,
                    headcount=int(hc * rng.uniform(0.95, 1.03)),
                    skilled_operators=int(hc * 0.35),
                    temp_workers_available=int(hc * 0.15),
                    max_overtime_hours=int(hc * 4),
                    regular_cost_per_hour_usd=6.8,
                    overtime_cost_per_hour_usd=13.6,
                    temp_cost_per_hour_usd=8.9,
                )
            )
    g.put("labor_shift", pd.DataFrame(lab))

    co = []
    for ln in lines.itertuples():
        groups = [f"{ln.primary_family_id}-{x}" for x in "ABCD"]
        for a in groups:
            for b in groups:
                same = a == b
                co.append(
                    dict(
                        line_id=ln.line_id,
                        from_group=a,
                        to_group=b,
                        changeover_minutes=int(rng.integers(15, 35) if same else rng.integers(60, 160)),
                        changeover_cost_usd=round(float(rng.uniform(80, 200) if same else rng.uniform(350, 1100)), 0),
                    )
                )
    g.put("changeover", pd.DataFrame(co))

    pb = []
    for fam in lines.primary_family_id.unique():
        pb.append(
            dict(
                family_id=fam,
                season="Holiday 2027",
                prebuild_allowed=True,
                earliest_start=date(2027, 7, 5),
                max_prebuild_weeks_of_demand=int(rng.choice([4, 6, 8])),
                storage_location_id="LOC-PLT-QRO",
                holding_cost_pct_per_month=round(float(rng.uniform(1.2, 2.0)), 2),
            )
        )
        pb.append(
            dict(
                family_id=fam,
                season="Spring 2027",
                prebuild_allowed=fam in ("AF", "BL"),
                earliest_start=date(2027, 2, 15),
                max_prebuild_weeks_of_demand=2,
                storage_location_id="LOC-PLT-QRO",
                holding_cost_pct_per_month=1.5,
            )
        )
    g.put("prebuild_policy", pd.DataFrame(pb))


def schedule(g: Gen) -> None:
    """The plant's current schedule: firm for two weeks, tentative for ten more (the platform takes this over)."""
    rng = g.rng
    lines = g.tables["assembly_line"].set_index("line_id")
    elig = g.tables["line_eligibility"]
    cal = g.tables["factory_calendar"].set_index(["line_id", "date"])
    pref = elig[elig.preferred]
    rows = []
    for k in range(-8, 12):
        wk = AS_OF + timedelta(weeks=k)
        for line_id, grp in pref.groupby("line_id"):
            ln = lines.loc[line_id]
            # Small SKUs run in batches every few weeks (at least about 4 hours of output per run), not a sliver each week.
            queue = []
            for s in grp.itertuples():
                wq = weekly(g, s.sku_id, wk)
                every = int(min(8, max(1, np.ceil(s.rate_units_per_hour * 4 / max(wq, 1e-6)))))
                if wq > 1 and (k + hash_s(s.sku_id)) % every == 0:
                    queue.append((s.sku_id, wq * every, s.rate_units_per_hour))
            rng.shuffle(queue)
            qi, left = 0, queue[0][1] if queue else 0
            for d in [wk + timedelta(days=i) for i in range(7)]:
                hrs = float(cal.loc[(line_id, d), "available_hours"]) if (line_id, d) in cal.index else (16.0 if d.weekday() < 5 else 0.0)
                for shift in ("A", "B"):
                    h = hrs / 2
                    while h > 0.05 and qi < len(queue):
                        sid, _, rate = queue[qi]
                        cap = rate * ln.efficiency_pct / 100 * h
                        take = min(left, cap)
                        if take >= 1:
                            rows.append(
                                dict(
                                    line_id=line_id,
                                    date=d,
                                    shift=shift,
                                    sku_id=sid,
                                    planned_units=int(take),
                                    planned_hours=round(take / (rate * ln.efficiency_pct / 100), 2),
                                )
                            )
                        h -= take / (rate * ln.efficiency_pct / 100)
                        left -= take
                        if left < 1:
                            qi += 1
                            left = queue[qi][1] if qi < len(queue) else 0
    df = pd.DataFrame(rows)
    df["status"] = np.where(df.date < AS_OF, "executed", np.where(df.date <= FIRM_END, "firm", "tentative"))
    df["schedule_version"] = "SCH-2027-01-04"
    g.work["schedule"] = df


def finish_schedule(g: Gen) -> None:
    rng = g.rng
    df = g.work["schedule"]
    fut = df[df.date >= AS_OF].copy()
    g.put("production_schedule", fut)
    past = df[df.date < AS_OF].copy()
    past["produced_units"] = (past.planned_units * rng.uniform(0.86, 1.02, len(past))).astype(int)
    past["scrap_units"] = (past.produced_units * rng.uniform(0.003, 0.02, len(past))).astype(int)
    short = past.planned_units - past.produced_units
    past["downtime_minutes"] = np.maximum(0, (short / np.maximum(1, past.planned_units) * past.planned_hours * 60)).round().astype(int)
    reasons = ["material_shortage", "changeover_overrun", "equipment", "quality_check", "labor"]
    past["downtime_reason"] = np.where(past.downtime_minutes > 10, rng.choice(reasons, len(past)), None)
    g.put("production_actual", past.drop(columns=["status", "schedule_version"]))
    # Component requirement from the firm and tentative schedule (used for VMI and plant component tables).
    bom = g.tables["bom"]
    wk = fut[fut.date < AS_OF + timedelta(weeks=4)].merge(bom, left_on="sku_id", right_on="parent_sku_id")
    wk["need"] = wk.planned_units * wk.quantity_per
    g.work["comp_weekly"] = (wk.groupby("component_id").need.sum() / 4).to_dict()
    g.work["comp_daily"] = wk.groupby(["component_id", "date"]).need.sum()


def factory_events(g: Gen) -> None:
    rng = g.rng
    lines = g.tables["assembly_line"].line_id.tolist()
    rows = []
    for n in range(36):
        start = pd.Timestamp(AS_OF - timedelta(days=int(rng.integers(1, 56)))) + pd.Timedelta(hours=int(rng.integers(6, 22)))
        typ = rng.choice(["breakdown", "component_shortage", "quality_hold", "absenteeism", "changeover_overrun"], p=[0.35, 0.25, 0.15, 0.15, 0.1])
        dur = float(rng.uniform(0.5, 8))
        rows.append(
            dict(
                event_id=f"FEV-{n + 1:04d}",
                line_id=rng.choice(lines),
                event_type=typ,
                started_at=start,
                ended_at=start + pd.Timedelta(hours=dur),
                duration_hours=round(dur, 1),
                units_lost_estimate=int(dur * rng.uniform(30, 90)),
                status="closed",
                note=None,
            )
        )
    g.work["factory_events"] = rows


def components(g: Gen) -> None:
    rng = g.rng
    comps = g.work["components"]
    need_w = g.work["comp_weekly"]
    vmi_rows, plant_rows = [], []
    for c in comps.itertuples():
        wk = need_w.get(c.component_id, 0.0)
        if wk <= 0:
            continue
        if c.vmi:
            level = wk * rng.uniform(1.4, 2.2)
            for k in range(13, -1, -1):
                d = AS_OF - timedelta(days=k)
                vmi_rows.append(
                    dict(
                        snapshot_date=d,
                        component_id=c.component_id,
                        location_id="LOC-VMI-SLP",
                        supplier_id=c.supplier_id,
                        on_hand_units=int(level * rng.uniform(0.9, 1.1)),
                        consigned=True,
                        in_transit_to_plant_units=int(wk / 5 * rng.uniform(0, 1)),
                        min_trigger_units=int(wk * 1.0),
                        max_units=int(wk * 2.5),
                        pull_lead_time_hours=3.0,
                    )
                )
        else:
            for k in range(21):
                d = AS_OF + timedelta(days=k)
                if d.weekday() >= 5:
                    continue
                plant_rows.append(
                    dict(
                        component_id=c.component_id,
                        date=d,
                        location_id="LOC-PLT-QRO",
                        supplier_id=c.supplier_id,
                        on_hand_start_units=int(wk * rng.uniform(0.6, 1.3)) if k == 0 else None,
                        receipts_due_units=int(wk / 5 * rng.uniform(0.7, 1.4)) if rng.random() < 0.6 else 0,
                        source="supplier delivery",
                    )
                )
    g.work["vmi"] = pd.DataFrame(vmi_rows)
    g.put("plant_component_supply", pd.DataFrame(plant_rows))

    holds = []
    sku = g.tables["sku"]
    for n in range(18):
        item = rng.choice(sku[sku.lifecycle_status == "active"].sku_id)
        d = AS_OF - timedelta(days=int(rng.integers(1, 20)))
        holds.append(
            dict(
                lot_id=f"QH{d:%y%m%d}{n:02d}",
                item_id=item,
                item_type="finished_good",
                location_id=rng.choice(["LOC-DC-NAE", "LOC-DC-NAW", "LOC-DC-EUV", "LOC-PLT-QRO"]),
                quantity=int(rng.integers(50, 900)),
                hold_reason=rng.choice(["cosmetic defect", "packaging damage", "labeling error", "functional test failure"]),
                hold_date=d,
                expected_release_date=d + timedelta(days=int(rng.integers(5, 20))),
                disposition=rng.choice(["rework", "inspect and release", "scrap", None]),
            )
        )
    g.work["holds"] = holds


def mes_interface(g: Gen) -> None:
    rows = [
        ("schedule_version", "string", True, "Schedule version the dispatch belongs to", "SCH-2027-01-04"),
        ("line_id", "string", True, "Assembly line", "L03"),
        ("production_date", "date", True, "Local plant date", "2027-01-05"),
        ("shift", "string", True, "A (06:00-14:00) or B (14:00-22:00)", "A"),
        ("sequence", "integer", True, "Run order within the shift", "2"),
        ("sku_id", "string", True, "Global SKU", "AF004-EU-BK"),
        ("erp_material", "string", True, "ERP-NA material number for the plant", "000000000040000123"),
        ("planned_units", "integer", True, "Units to build", "640"),
        ("changeover_group", "string", False, "Changeover family on the line", "AF-B"),
        ("work_order_id", "string", True, "ERP production order", "1000456789"),
        ("priority", "string", False, "normal | rush | export_commitment", "normal"),
        ("released_at", "timestamp", True, "When the schedule was sent", "2027-01-04T05:00:00-06:00"),
        ("ack_status", "string", False, "Floor acknowledgement: received | accepted | rejected", "accepted"),
        ("ack_at", "timestamp", False, "Acknowledgement time", "2027-01-04T05:02:11-06:00"),
        ("reason_code", "string", False, "Why a run was rejected or changed", None),
    ]
    g.put("mes_dispatch_field", pd.DataFrame(rows, columns=["field_name", "data_type", "required", "description", "example"]))


def all_supply(g: Gen) -> None:
    costs(g)
    inventory(g)
    targets(g)
    purchase_orders(g)
    supplier_tables(g)
    factory(g)
    schedule(g)
    finish_schedule(g)
    component_pos(g)
    factory_events(g)
    components(g)
    mes_interface(g)


__all__ = ["all_supply", "finish_inventory", "finish_pos", "REGIONS", "DEST_PORT", "round_to", "week_id"]
