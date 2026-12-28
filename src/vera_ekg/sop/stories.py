"""The demo stories, planted on top of the base data, with an answer key (data/sop/stories.json) the demo can check
itself against. Each story names the requirements it exercises."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .common import AS_OF, FIRM_END, Gen, season_n, week_id

LAUNCH = date(2027, 3, 1)
GEN1_LAST_BUILD = date(2027, 2, 26)


def _sku(g: Gen) -> pd.DataFrame:
    return g.tables["sku"]


def _pick_models(g: Gen) -> dict:
    """Choose the SKUs each story uses, deterministically from the generated data."""
    sku = g.work["sku"]
    act = sku[(sku.lifecycle_status == "active") & ~sku.is_bundle]
    af = act[act.family_id == "AF"]
    by_model = af.groupby("model_id").agg(units=("plan_units", "sum"), regions=("region_id", lambda r: set(r)))
    both = by_model[by_model.regions.map(lambda r: {"NA", "EU"} <= r)].sort_values("units", ascending=False)
    s1_model = both.index[0]
    gen1 = both.index[1]
    gen2 = by_model[(~by_model.index.isin([s1_model, gen1])) & by_model.regions.map(lambda r: "NA" in r)].sort_values("units").index[len(by_model) // 3]
    kt = act[(act.family_id == "KT") & (act.region_id == "NA")].groupby("model_id").plan_units.sum().sort_values()
    eol = kt.index[len(kt) // 2]
    return dict(s1_model=s1_model, gen1=gen1, gen2=gen2, eol=eol)


# ---------------------------------------------------------------------------------------------- before orders are written
def plant_demand_stories(g: Gen) -> None:
    rng = g.rng
    picks = _pick_models(g)
    g.work["picks"] = picks
    sku = g.work["sku"]
    orders = g.work["orders"]
    cust = g.tables["customer"]

    # S4a: launch of an air fryer "Gen 2" on 1 March 2027, replacing the "Gen 1" model.
    gen2_skus = sku[sku.model_id == picks["gen2"]].sku_id.tolist()
    gen1_skus = sku[sku.model_id == picks["gen1"]].sku_id.tolist()
    idx = sku.model_id == picks["gen2"]
    sku.loc[idx, "lifecycle_status"] = "pre_launch"
    sku.loc[idx, "launch_date"] = LAUNCH
    sku.loc[idx, "description"] = sku.loc[idx, "description"].str.replace(" Air Fryer", " Air Fryer Gen 2", regex=False)
    idx1 = sku.model_id == picks["gen1"]
    sku.loc[idx1, "lifecycle_status"] = "phase_out"
    sku.loc[idx1, "end_of_life_date"] = date(2027, 4, 30)
    # Nothing has shipped or been ordered for an unlaunched product.
    orders = orders.drop(orders[orders.sku_id.isin(gen2_skus) & ((orders.requested_date < LAUNCH) | (orders.status != "open"))].index)
    g.work["orders"] = orders
    for t in ("pos_sales", "retailer_inventory", "dtc_order", "promotion"):
        df = g.tables[t]
        g.tables[t] = df[~df.sku_id.isin(gen2_skus)].reset_index(drop=True)
    lf = g.tables["locked_forecast"]
    lf = lf[~(lf.sku_id.isin(gen2_skus) & (lf.month < "2027-03"))].copy()
    ramp = {"2027-03": 0.35, "2027-04": 0.6, "2027-05": 0.85}
    m = lf.sku_id.isin(gen2_skus)
    lf.loc[m, "forecast_units"] = (lf.loc[m, "forecast_units"] * lf.loc[m, "month"].map(ramp).fillna(1.0)).astype(int)
    m1 = lf.sku_id.isin(gen1_skus)
    taper = {"2027-03": 0.6, "2027-04": 0.25}
    lf.loc[m1 & (lf.month >= "2027-03"), "forecast_units"] = (
        lf.loc[m1 & (lf.month >= "2027-03"), "forecast_units"] * lf.loc[m1 & (lf.month >= "2027-03"), "month"].map(taper).fillna(0.0)
    ).astype(int)
    g.tables["locked_forecast"] = lf.reset_index(drop=True)

    # S4b: an electric kettle model at end of life: last buy done, stock left to sell through.
    eol_skus = sku[sku.model_id == picks["eol"]].sku_id.tolist()
    sku.loc[sku.model_id == picks["eol"], ["lifecycle_status", "end_of_life_date"]] = ["phase_out", date(2027, 3, 31)]

    # S2: lost sales vs. order-timing shifts at one POS-sharing retailer in December.
    pos_cust = cust[(cust.shares_pos) & (cust.level == "sold_to")].customer_id.tolist()
    a = g.work["assort"]
    cand = a[a.customer_id.isin(pos_cust) & ~a.sku_id.isin(gen1_skus + gen2_skus + eol_skus)]
    retailer = cand.groupby("customer_id").annual_units.sum().idxmax()
    carried = cand[cand.customer_id == retailer].sort_values("annual_units", ascending=False).sku_id.tolist()
    lost, timing = carried[0:10:2][:5], carried[1:11:2][:5]
    dec = (orders.sold_to_id == retailer) & (orders.requested_date >= date(2026, 12, 7)) & (orders.requested_date <= date(2026, 12, 27))
    orders["reason_override"] = None
    lost_rows = orders[dec & orders.sku_id.isin(lost)]
    orders.loc[lost_rows.index, ["status", "shipped_qty", "ship_date", "reason_override"]] = ["cancelled", 0, None, "no_stock"]
    timing_rows = orders[dec & orders.sku_id.isin(timing)]
    changes = g.work["changes"]
    for r in timing_rows.itertuples():
        new = r.requested_date + timedelta(days=int(rng.integers(28, 36)))
        changes.append(
            (
                r.order_id,
                r.line_no,
                pd.Timestamp(r.requested_date - timedelta(days=4)) + pd.Timedelta(hours=10),
                "requested_date",
                str(r.requested_date),
                str(new),
                "customer_requested_date_change",
            )
        )
        orders.loc[r.Index, ["requested_date", "status", "shipped_qty", "ship_date"]] = [new, "open", 0, None]
    for r in lost_rows.itertuples():
        changes.append(
            (
                r.order_id,
                r.line_no,
                pd.Timestamp(r.requested_date - timedelta(days=1)) + pd.Timedelta(hours=16),
                "status",
                "open",
                "cancelled",
                "supplier_cannot_fill",
            )
        )
    # The retailer ran out of the "lost" SKUs on shelf (POS collapses); it had plenty of the "timing" SKUs.
    pos, inv = g.tables["pos_sales"], g.tables["retailer_inventory"]
    win = (pos.customer_id == retailer) & (pos.week_start >= date(2026, 12, 7)) & (pos.week_start <= date(2026, 12, 28))
    pos.loc[win & pos.sku_id.isin(lost), "units_sold"] = (pos.loc[win & pos.sku_id.isin(lost), "units_sold"] * 0.15).astype(int)
    iw = (inv.customer_id == retailer) & (inv.week_start >= date(2026, 12, 7)) & (inv.week_start <= date(2026, 12, 28))
    inv.loc[iw & inv.sku_id.isin(lost), ["on_hand_units", "weeks_of_supply"]] = [0, 0.0]
    inv.loc[iw & inv.sku_id.isin(timing), "weeks_of_supply"] = inv.loc[iw & inv.sku_id.isin(timing), "weeks_of_supply"].clip(lower=7.5)
    inv.loc[iw & inv.sku_id.isin(timing), "on_hand_units"] = (inv.loc[iw & inv.sku_id.isin(timing), "on_hand_units"] * 2.2).astype(int)
    g.stories["S2_lost_vs_timing"] = dict(
        requirements=["R6", "R7"],
        retailer_id=retailer,
        retailer=cust.set_index("customer_id").name[retailer],
        window="2026-12-07 to 2026-12-27",
        lost_skus=lost,
        lost_units=int(lost_rows.order_qty.sum()),
        lost_order_lines=int(len(lost_rows)),
        timing_skus=timing,
        shifted_units=int(timing_rows.order_qty.sum()),
        shifted_order_lines=int(len(timing_rows)),
        how_to_tell="Lost: lines cancelled for no stock while the retailer's shelf stock hit zero and POS collapsed. "
        "Timing: lines moved into January at the customer's request while shelf stock stayed above 7 weeks of supply.",
    )

    # S1: a short-notice domestic priority order in the firm window, on lines committed to export production.
    m1 = picks["s1_model"]
    na_sku = sku[(sku.model_id == m1) & (sku.region_id == "NA")].sort_values("plan_units", ascending=False).sku_id.iloc[0]
    eu_sku = sku[(sku.model_id == m1) & (sku.region_id == "EU")].sort_values("plan_units", ascending=False).sku_id.iloc[0]
    club = cust[(cust.region_id == "NA") & (cust.channel == "club") & (cust.level == "sold_to")].customer_id.iloc[0]
    ship_to = cust[cust.parent_customer_id == club].customer_id.iloc[0]
    pack = int(sku.set_index("sku_id").case_pack[na_sku])
    rush = int(round(16000 / pack) * pack)
    n = len(orders)
    orders.loc[n] = dict(
        order_id="SO3999001",
        line_no=10,
        sold_to_id=club,
        customer_id=ship_to,
        sku_id=na_sku,
        order_qty=rush,
        order_date=date(2026, 12, 21),
        requested_date=date(2027, 1, 13),
        status="open",
        shipped_qty=0,
        ship_date=None,
        ship_from_location_id=cust.set_index("customer_id").served_from_location[ship_to],
        reason_override=None,
    )
    orders["order_type"] = None
    orders.loc[n, "order_type"] = "rush"
    changes.append(
        (
            "SO3999001",
            10,
            pd.Timestamp(date(2027, 1, 3)) + pd.Timedelta(hours=18, minutes=42),
            "order_qty",
            str(int(round(2400 / pack) * pack)),
            str(rush),
            "promotion_pull_forward",
        )
    )
    g.work["s1"] = dict(na_sku=na_sku, eu_sku=eu_sku, rush=rush, customer=club, ship_to=ship_to)
    g.work["eol_skus"] = eol_skus
    g.work["gen"] = dict(gen1=gen1_skus, gen2=gen2_skus)


# ---------------------------------------------------------------------------------------------- after supply is built
def plant_supply_stories(g: Gen) -> None:
    rng = g.rng
    s1 = g.work["s1"]
    sched = g.work["schedule"]
    elig = g.tables["line_eligibility"]
    lines = g.tables["assembly_line"].set_index("line_id")
    cal = g.tables["factory_calendar"].set_index(["line_id", "date"])
    inv = g.work["inv"]
    sku = g.tables["sku"].set_index("sku_id")

    # S1 (continued): the export SKU runs on the lines that could make the priority SKU, and those lines are full.
    s1_lines = elig[elig.sku_id == s1["na_sku"]].line_id.tolist()
    export_line = elig[(elig.sku_id == s1["eu_sku"]) & elig.preferred].line_id.iloc[0]
    if export_line not in s1_lines:
        s1_lines.append(export_line)
    firm = (sched.date >= AS_OF) & (sched.date <= FIRM_END)
    export_units = 0
    for d in sorted(sched[firm].date.unique()):
        if d.weekday() >= 5:
            continue
        rate = int(elig[(elig.sku_id == s1["eu_sku"]) & (elig.line_id == export_line)].rate_units_per_hour.iloc[0])
        q = int(rate * lines.efficiency_pct[export_line] / 100 * 6)
        sched.loc[len(sched)] = dict(
            line_id=export_line, date=d, shift="A", sku_id=s1["eu_sku"], planned_units=q, planned_hours=6.0, status="firm", schedule_version="SCH-2027-01-04"
        )
        export_units += q
    # The lines are full: any spare firm hours carry export pre-build of the line's own non-NA SKUs.
    for ln in s1_lines:
        live = set(g.tables["sku"].query("lifecycle_status == 'active'").sku_id)
        fillers = elig[(elig.line_id == ln) & ~elig.sku_id.str.contains("-NA-") & elig.sku_id.isin(live)].sort_values("rate_units_per_hour")
        for d in pd.date_range(AS_OF, FIRM_END).date:
            avail = float(cal.loc[(ln, d), "available_hours"]) if (ln, d) in cal.index else 0.0
            if avail <= 0:
                continue
            m = firm & (sched.line_id == ln) & (sched.date == d)
            gap = avail * 0.985 - sched.loc[m, "planned_hours"].sum()
            if gap > 0.25 and len(fillers):
                f = fillers.iloc[d.toordinal() % len(fillers)]
                q = int(f.rate_units_per_hour * lines.efficiency_pct[ln] / 100 * gap)
                sched.loc[len(sched)] = dict(
                    line_id=ln,
                    date=d,
                    shift="B",
                    sku_id=f.sku_id,
                    planned_units=q,
                    planned_hours=round(gap, 2),
                    status="firm",
                    schedule_version="SCH-2027-01-04",
                )
                if f.sku_id != s1["eu_sku"]:
                    export_units += 0
            elif gap < 0:
                mm = m.copy()
                fac = avail * 0.985 / sched.loc[m, "planned_hours"].sum()
                sched.loc[mm, "planned_hours"] = (sched.loc[mm, "planned_hours"] * fac).round(2)
                sched.loc[mm, "planned_units"] = (sched.loc[mm, "planned_units"] * fac).astype(int)
            firm = (sched.date >= AS_OF) & (sched.date <= FIRM_END)
    for ln in s1_lines:  # never more than the line can do
        for d in pd.date_range(AS_OF, FIRM_END).date:
            avail = float(cal.loc[(ln, d), "available_hours"]) if (ln, d) in cal.index else 0.0
            m = (sched.date == d) & (sched.line_id == ln)
            used = sched.loc[m, "planned_hours"].sum()
            if used > avail * 0.985 and used > 0:
                fac = avail * 0.985 / used
                sched.loc[m, "planned_hours"] = (sched.loc[m, "planned_hours"] * fac).round(2)
                sched.loc[m, "planned_units"] = (sched.loc[m, "planned_units"] * fac).astype(int)
    export_units = int(sched[(sched.sku_id == s1["eu_sku"]) & (sched.date >= AS_OF) & (sched.date <= FIRM_END)].planned_units.sum())
    pc = g.tables["priority_commitment"]
    for wk, share in [(AS_OF, 0.5), (AS_OF + timedelta(weeks=1), 0.5)]:
        pc.loc[len(pc)] = dict(
            commitment_id=f"CMT-S1-{week_id(wk)}",
            commitment_type="export_commitment",
            sku_id=s1["eu_sku"],
            region_id="EU",
            period=week_id(wk),
            committed_units=int(export_units * share),
            source_location_id="LOC-PLT-QRO",
            status="committed",
            approved_by="USR-SC-01",
            approved_on=date(2026, 12, 14),
        )
    if not ((pc.commitment_type == "domestic_priority_sku") & (pc.sku_id == s1["na_sku"])).any():
        pc.loc[len(pc)] = dict(
            commitment_id="CMT-S1-PRIO",
            commitment_type="domestic_priority_sku",
            sku_id=s1["na_sku"],
            region_id="NA",
            period="2027",
            committed_units=int(g.work["units"][s1["na_sku"]]),
            source_location_id="LOC-PLT-QRO",
            status="approved",
            approved_by="USR-EX-01",
            approved_on=date(2026, 12, 10),
        )
    na_now = (inv.snapshot_date == AS_OF) & (inv.sku_id == s1["na_sku"]) & inv.location_id.str.startswith("LOC-DC-NA")
    inv.loc[na_now, "quantity"] = (inv.loc[na_now, "quantity"] * 0 + rng.integers(500, 1300, na_now.sum())).astype(int)
    load = {}
    for ln in s1_lines:
        m = firm & (sched.line_id == ln)
        hrs = sum(float(cal.loc[(ln, d), "available_hours"]) for d in pd.date_range(AS_OF, FIRM_END).date if (ln, d) in cal.index)
        load[ln] = round(100 * sched.loc[m, "planned_hours"].sum() / hrs, 1) if hrs else None
    price = g.tables["net_price"]
    cost = g.work["cost"]
    fx = g.work["fx"]

    def margin(sid):
        p = price[price.sku_id == sid]
        unit = (p.net_price * p.currency.map(fx)).mean()
        return round(float(unit - cost[sid]), 2)

    g.stories["S1_priority_vs_export"] = dict(
        requirements=["R4", "R5", "R2", "R3"],
        order_id="SO3999001",
        customer_id=s1["customer"],
        priority_sku=s1["na_sku"],
        rush_units=s1["rush"],
        requested_date="2027-01-13",
        raised_at="2027-01-03 18:42",
        na_dc_stock_units=int(inv.loc[na_now, "quantity"].sum()),
        eligible_lines=sorted(s1_lines),
        export_line=export_line,
        export_sku=s1["eu_sku"],
        export_units_in_firm_window=int(export_units),
        firm_window="2027-01-04 to 2027-01-17",
        firm_load_pct_by_line=load,
        gross_margin_per_unit_usd={s1["na_sku"]: margin(s1["na_sku"]), s1["eu_sku"]: margin(s1["eu_sku"])},
        expected_outcome="Cannot be absorbed in regular hours without displacing committed EU export production; options are "
        "Saturday shifts (see disruption_cost and labor_shift), partial fill from DC stock, or an approved, margin-ranked displacement.",
    )

    # S3a: a container rolled over at Yantian: 9 days late into the West DC.
    it = g.tables["in_transit"]
    yt = it[(it.origin_location_id == "PORT-CNYTN") & it.destination_location_id.str.startswith("LOC-DC-NA")]
    cont = yt.groupby("container_id").quantity.sum().sort_values(ascending=False).index[0]
    m = it.container_id == cont
    it.loc[m, "current_eta"] = it.loc[m, "original_eta"] + timedelta(days=9)
    it.loc[m, "last_event"] = "rolled over at Yantian, rebooked on next sailing"
    it.loc[m, "last_event_at"] = pd.Timestamp(AS_OF - timedelta(days=2)) + pd.Timedelta(hours=9)
    po = g.work["po"]
    po.loc[po.po_id.isin(it.loc[m, "po_id"]), "requested_delivery_date"] = po.loc[po.po_id.isin(it.loc[m, "po_id"]), "requested_delivery_date"]
    g.stories["S3a_late_container"] = dict(
        requirements=["R20", "R14"],
        container_id=cont,
        skus=sorted(it.loc[m, "sku_id"].unique().tolist()),
        units=int(it.loc[m, "quantity"].sum()),
        destination=it.loc[m, "destination_location_id"].iloc[0],
        original_eta=str(it.loc[m, "original_eta"].iloc[0]),
        new_eta=str(it.loc[m, "current_eta"].iloc[0]),
        delay_days=9,
        external_event="EXT-001",
    )

    # S3b: Ningbo Ever-Rise cannot cover February (Lunar New Year) for its main family.
    cap = g.tables["supplier_capacity"]
    sa = g.tables["sourcing_agreement"]
    lf = g.tables["locked_forecast"]
    fam = cap[cap.supplier_id == "SUP-CM02"].groupby("family_id").committed_capacity_units.sum().idxmax()
    skus = sa[(sa.supplier_id == "SUP-CM02") & sa.sku_id.map(sku.family_id).eq(fam)]
    feb = lf[(lf.month == "2027-02") & lf.sku_id.isin(skus.sku_id)].groupby("sku_id").forecast_units.sum()
    need = int((feb * skus.set_index("sku_id").allocation_pct.reindex(feb.index).fillna(1)).sum())
    row = (cap.supplier_id == "SUP-CM02") & (cap.family_id == fam) & (cap.month == "2027-02")
    cap.loc[row, "committed_capacity_units"] = int(need * 0.58)
    cap.loc[row, "max_capacity_units"] = int(need * 0.64)
    g.stories["S3b_supplier_capacity_limit"] = dict(
        requirements=["R15", "R12"],
        supplier_id="SUP-CM02",
        family_id=fam,
        month="2027-02",
        requirement_units=need,
        max_capacity_units=int(need * 0.64),
        shortfall_units=need - int(need * 0.64),
        parent_company="SUP-PAR1",
        note="SUP-CM07 shares the same parent (Ever-Rise Group); moving volume there does not diversify risk.",
    )

    # S3c: a control-board lot on quality hold at the plant, needed by the coffee-maker schedule next week.
    holds = g.work["holds"]
    need_daily = g.work["comp_daily"]
    pcb = "CMP-CM-PCB-1"
    w2 = need_daily.loc[pcb] if pcb in need_daily.index.get_level_values(0) else pd.Series(dtype=float)
    need_w2 = int(w2[[d for d in w2.index if AS_OF + timedelta(days=7) <= d <= FIRM_END]].sum()) if len(w2) else 0
    holds.append(
        dict(
            lot_id="QH270104PCB",
            item_id=pcb,
            item_type="component",
            location_id="LOC-PLT-QRO",
            quantity=max(need_w2, 3000),
            hold_reason="solder voids found in incoming inspection",
            hold_date=AS_OF,
            expected_release_date=date(2027, 1, 12),
            disposition="100% inspection by supplier",
        )
    )
    g.stories["S3c_quality_hold"] = dict(
        requirements=["R18", "R20"],
        lot_id="QH270104PCB",
        component_id=pcb,
        quantity=max(need_w2, 3000),
        expected_release="2027-01-12",
        firm_week2_requirement_units=need_w2,
    )

    # S3d: the motor for blenders is short at the VMI hub two hours from the plant.
    vmi = g.work["vmi"]
    motor = "CMP-BL-MOT-1"
    w = need_daily.loc[motor] if motor in need_daily.index.get_level_values(0) else pd.Series(dtype=float)
    firm_need = int(w[[d for d in w.index if d <= FIRM_END]].sum()) if len(w) else 0
    last = (vmi.component_id == motor) & (vmi.snapshot_date == AS_OF)
    vmi.loc[last, "on_hand_units"] = int(firm_need * 0.42)
    vmi.loc[last, "in_transit_to_plant_units"] = 0
    g.stories["S3d_vmi_shortage"] = dict(
        requirements=["R18"],
        component_id=motor,
        location_id="LOC-VMI-SLP",
        on_hand_units=int(firm_need * 0.42),
        firm_window_requirement_units=firm_need,
        shortfall_units=firm_need - int(firm_need * 0.42),
    )

    # S3e: coffee-maker line L07 broke down this morning.
    ev = g.work["factory_events"]
    rate = int(lines.nominal_rate_units_per_hour["L07"])
    ev.append(
        dict(
            event_id="FEV-2701",
            line_id="L07",
            event_type="breakdown",
            started_at=pd.Timestamp(AS_OF) + pd.Timedelta(hours=7, minutes=30),
            ended_at=None,
            duration_hours=None,
            units_lost_estimate=int(rate * 16 * 0.85),
            status="open",
            note="Conveyor gearbox failure; part arriving 2027-01-05 08:00; expected 16 hours down",
        )
    )
    g.stories["S3e_line_breakdown"] = dict(
        requirements=["R20", "R17"], event_id="FEV-2701", line_id="L07", expected_down_hours=16, units_lost_estimate=int(rate * 16 * 0.85)
    )

    # S4c: about 10% of stock value is slow-moving, excess or discontinued.
    cost = g.work["cost"]
    cur = inv.snapshot_date == AS_OF
    act = g.tables["sku"]
    cands = act[(act.lifecycle_status == "active") & ~act.is_bundle].sku_id
    slow = pd.Series(sorted(cands)).sample(frac=0.03, random_state=11).tolist()
    for sid in slow:
        m = cur & (inv.sku_id == sid) & inv.location_id.str.startswith("LOC-DC")
        wk = g.work["units"].get(sid, 0) / 52
        inv.loc[m, "quantity"] = (wk * rng.uniform(27, 36, m.sum())).astype(int)
    eol = g.work["eol_skus"]
    m = cur & inv.sku_id.isin(eol)
    inv.loc[m, "quantity"] = (inv.loc[m, "quantity"] * 3.5).astype(int)
    disc = act[act.lifecycle_status == "discontinued"].sku_id
    val = inv[cur].assign(v=lambda d: d.quantity * d.sku_id.map(cost).fillna(0))
    # Bring flagged stock to about 10% of value: scale discontinued and end-of-life stock first, then slow movers up or down
    # (slow movers stay above 180 days of supply either way).
    other = val[~val.sku_id.isin(set(slow) | set(eol) | set(disc))].v.sum()
    old_v = val[val.sku_id.isin(set(eol) | set(disc))].v.sum()
    slow_v = val[val.sku_id.isin(slow)].v.sum()
    target = 0.10 / 0.90 * other
    want_old = min(old_v, target * 0.45)
    if old_v > 0:
        mo = cur & inv.sku_id.isin(set(eol) | set(disc))
        inv.loc[mo, "quantity"] = (inv.loc[mo, "quantity"] * want_old / old_v).astype(int)
    if slow_v > 0:
        ms = cur & inv.sku_id.isin(slow) & inv.location_id.str.startswith("LOC-DC")
        inv.loc[ms, "quantity"] = (inv.loc[ms, "quantity"] * max(1.0, (target - want_old) / slow_v)).astype(int)
        val2 = inv[cur].assign(v=lambda d: d.quantity * d.sku_id.map(cost).fillna(0))
        cur_slow = val2[val2.sku_id.isin(slow)].v.sum()
        if cur_slow > target - want_old:
            keep = (target - want_old) / cur_slow
            n_keep = int(len(slow) * keep)
            dropped = slow[n_keep:]
            for sid in dropped:
                md = cur & (inv.sku_id == sid) & inv.location_id.str.startswith("LOC-DC")
                inv.loc[md, "quantity"] = (g.work["units"].get(sid, 0) / 52 * 5).__int__()
            slow = slow[:n_keep]
    g.work["slow"] = slow
    g.stories["S4_portfolio"] = dict(
        requirements=["R16", "R21", "R22"],
        launch_model=g.work["picks"]["gen2"],
        launch_skus=g.work["gen"]["gen2"],
        launch_date=str(LAUNCH),
        replaces_model=g.work["picks"]["gen1"],
        replaced_skus=g.work["gen"]["gen1"],
        gen1_last_build_date=str(GEN1_LAST_BUILD),
        end_of_life_model=g.work["picks"]["eol"],
        end_of_life_skus=eol,
        slow_moving_skus_planted=len(slow),
        target_flagged_share_of_stock_value_pct=10,
    )
    _ = (np, season_n, sku)


def transitions(g: Gen) -> None:
    """Product transitions: the planted launch and phase-out plus ordinary ones across the portfolio."""
    rng = g.rng
    sku = g.tables["sku"]
    gen = g.work["gen"]
    rows, n = [], 0
    pairs = list(zip(sorted(gen["gen1"]), sorted(gen["gen2"])))
    g1 = sku.set_index("sku_id")
    for a, b in pairs:
        if g1.region_id[a] != g1.region_id[b]:
            continue
        n += 1
        rows.append(
            dict(
                transition_id=f"TRN-{n:04d}",
                from_sku_id=a,
                to_sku_id=b,
                transition_type="successor_launch",
                launch_date=LAUNCH,
                last_build_or_buy_date=GEN1_LAST_BUILD,
                run_out_rule="sell through, then stop",
                ramp_week1_pct=25,
                ramp_week4_pct=60,
                ramp_week8_pct=100,
                status="approved",
            )
        )
    gen2_by_region = {g1.region_id[b]: b for b in gen["gen2"]}
    for a in gen["gen1"]:
        if not any(r["from_sku_id"] == a for r in rows) and g1.region_id[a] in gen2_by_region:
            n += 1
            rows.append(
                dict(
                    transition_id=f"TRN-{n:04d}",
                    from_sku_id=a,
                    to_sku_id=gen2_by_region[g1.region_id[a]],
                    transition_type="successor_launch",
                    launch_date=LAUNCH,
                    last_build_or_buy_date=GEN1_LAST_BUILD,
                    run_out_rule="sell through, then stop",
                    ramp_week1_pct=25,
                    ramp_week4_pct=60,
                    ramp_week8_pct=100,
                    status="approved",
                )
            )
    for a in g.work["eol_skus"]:
        n += 1
        rows.append(
            dict(
                transition_id=f"TRN-{n:04d}",
                from_sku_id=a,
                to_sku_id=None,
                transition_type="end_of_life",
                launch_date=None,
                last_build_or_buy_date=date(2026, 11, 30),
                run_out_rule="sell through by 2027-03-31, then liquidate",
                ramp_week1_pct=None,
                ramp_week4_pct=None,
                ramp_week8_pct=None,
                status="approved",
            )
        )
    act = sku[(sku.lifecycle_status == "active") & ~sku.is_bundle]
    for fam, grp in act.groupby("family_id"):
        for _ in range(2):
            a, b = grp.sample(2, random_state=int(rng.integers(1e9))).sku_id
            n += 1
            when = date(2027, int(rng.integers(4, 11)), 1)
            rows.append(
                dict(
                    transition_id=f"TRN-{n:04d}",
                    from_sku_id=a,
                    to_sku_id=b,
                    transition_type=rng.choice(["successor_launch", "supersession"]),
                    launch_date=when,
                    last_build_or_buy_date=when - timedelta(days=int(rng.integers(14, 60))),
                    run_out_rule="sell through, then stop",
                    ramp_week1_pct=int(rng.choice([20, 30])),
                    ramp_week4_pct=int(rng.choice([50, 70])),
                    ramp_week8_pct=100,
                    status="planned",
                )
            )
    g.put("product_transition", pd.DataFrame(rows))


def finish_story_tables(g: Gen) -> None:
    g.put("vmi_stock", g.work["vmi"])
    g.put("quality_hold", pd.DataFrame(g.work["holds"]))
    g.put("factory_event", pd.DataFrame(g.work["factory_events"]))
    g.put("in_transit", g.tables["in_transit"])
