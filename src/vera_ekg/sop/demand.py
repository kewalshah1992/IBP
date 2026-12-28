"""Demand side: prices, customer-SKU assortments, orders and shipments, point-of-sale and retailer stock,
the locked forecast, DTC orders, promotions, service agreements and priority commitments."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .common import AS_OF, FWD_WEEKS, HIST, REGIONS, Gen, month_id, round_to, season_n, week_id
from .master import REGION_DCS

DTC_SHARE = 0.05  # of NA units, sold through the company's own online store
OPEN_ORDER_WEEKS = 9  # customers' orders already placed cover the next 9 weeks, thinning out
PLACED = [0.97, 0.9, 0.78, 0.62, 0.45, 0.32, 0.2, 0.12, 0.07]


def weeks_all() -> list[date]:
    return HIST + [AS_OF + timedelta(weeks=k) for k in range(OPEN_ORDER_WEEKS)]


def prices(g: Gen) -> None:
    """Net price per SKU and sold-to customer (and the list price per SKU in its region's currency)."""
    rng, sku = g.rng, g.work["sku"]
    cust = g.tables["customer"]
    sold = cust[(cust.level == "sold_to")]
    disc = {
        "mass": 0.28,
        "club": 0.33,
        "home_improvement": 0.26,
        "online": 0.25,
        "department": 0.22,
        "specialty": 0.18,
        "off_price": 0.45,
        "grocery": 0.24,
        "drug": 0.22,
        "electronics": 0.24,
        "distributor": 0.38,
        "dtc": 0.0,
    }
    rows = []
    fx = g.work["fx"]
    for s in sku[sku.lifecycle_status != "discontinued"].itertuples():
        cur = REGIONS[s.region_id]["cur"]
        list_local = round(s.price_usd / fx[cur], 2)
        for c in sold[sold.region_id == s.region_id].itertuples():
            d = disc[c.channel] + rng.uniform(-0.03, 0.03)
            reb = 0.0 if c.channel == "dtc" else rng.uniform(0.01, 0.05)
            allow = 0.0 if c.channel == "dtc" else rng.uniform(0.0, 0.03)
            rows.append(
                dict(
                    sku_id=s.sku_id,
                    customer_id=c.customer_id,
                    region_id=s.region_id,
                    currency=cur,
                    list_price=list_local,
                    invoice_discount_pct=round(d * 100, 1),
                    rebate_pct=round(reb * 100, 1),
                    allowance_pct=round(allow * 100, 1),
                    net_price=round(list_local * (1 - d) * (1 - reb - allow), 2),
                    valid_from=date(2027, 1, 1),
                    valid_to=date(2027, 6, 30),
                )
            )
    df = pd.DataFrame(rows)
    g.put("net_price", df)
    g.work["price"] = {(r.sku_id, r.customer_id): r.net_price for r in df.itertuples()}


def assortments(g: Gen) -> pd.DataFrame:
    """Which sold-to customers carry each SKU, and each one's share of the SKU's trade demand."""
    rng, sku = g.rng, g.work["sku"]
    cust = g.tables["customer"]
    size = g.work["customer_size"]
    bundles = g.tables["bundle_component"].drop_duplicates("bundle_sku_id").set_index("bundle_sku_id")["exclusive_customer_id"]
    rows = []
    for s in sku[sku.lifecycle_status != "discontinued"].itertuples():
        if s.is_bundle:
            rows.append((s.sku_id, bundles[s.sku_id], 1.0))
            continue
        pool = cust[(cust.region_id == s.region_id) & (cust.level == "sold_to") & (cust.channel != "dtc")]
        w = pool.customer_id.map(size).to_numpy() + 0.05
        k = int(min(len(pool), rng.integers(2, 6) + (1 if s.region_id == "NA" else 0)))
        pick = rng.choice(len(pool), k, replace=False, p=w / w.sum())
        shares = rng.dirichlet(w[pick] * 3)
        for j, sh in zip(pick, shares):
            rows.append((s.sku_id, pool.customer_id.iloc[j], float(sh)))
    a = pd.DataFrame(rows, columns=["sku_id", "customer_id", "share"])
    units = sku.set_index("sku_id")["plan_units"]
    a["region_id"] = a.sku_id.map(sku.set_index("sku_id")["region_id"])
    a["annual_units"] = a.sku_id.map(units) * a.share * np.where(a.region_id == "NA", 1 - DTC_SHARE, 1.0)
    pos = set(cust[(cust.shares_pos) & (cust.level == "sold_to")].customer_id)
    a["pos"] = a.customer_id.isin(pos)
    g.work["assort"] = a
    return a


def orders(g: Gen) -> None:
    """Order lines for 52 weeks of history and the open order book, from weekly demand per customer and SKU.
    Retailers that share point-of-sale data order from their own stock position (simulated below)."""
    rng = g.rng
    a = g.work["assort"]
    cust = g.tables["customer"]
    sku = g.work["sku"].set_index("sku_id")
    wks = weeks_all()
    T = len(wks)
    seas = np.array([season_n(w) for w in wks])
    mean = (a.annual_units.to_numpy()[:, None] / 52.0) * seas[None, :]
    case = a.sku_id.map(sku.case_pack).to_numpy()
    qty = np.zeros_like(mean)

    # Trade partners without POS sharing: weekly or fortnightly orders with noise.
    npos = ~a.pos.to_numpy()
    size = a.customer_id.map(g.work["customer_size"]).to_numpy()
    every = np.where(size > 0.9, 1, 2)
    phase = rng.integers(0, 2, len(a))
    noise = rng.gamma(3.0, 1 / 3.0, mean.shape)
    for t in range(T):
        on = ((t + phase) % every) == 0
        qty[:, t] = np.where(npos & on, mean[:, t] * every * noise[:, t], 0.0)

    # POS-sharing retailers: consumer sales drive replenishment orders to a weeks-of-supply target.
    pidx = np.where(~npos)[0]
    pos_units = mean[pidx] * rng.gamma(8.0, 1 / 8.0, (len(pidx), T))
    target = rng.uniform(3.0, 6.0, len(pidx))
    lead = rng.integers(1, 3, len(pidx))
    inv = mean[pidx, 0] * target
    pipeline = np.zeros((len(pidx), T + 3))
    inv_hist = np.zeros((len(pidx), T))
    order_hist = np.zeros((len(pidx), T))
    for t in range(T):
        inv = np.maximum(0.0, inv + pipeline[:, t] - pos_units[:, t])
        inv_hist[:, t] = inv
        fc = mean[pidx, min(t + 1, T - 1)]
        onorder = pipeline[:, t + 1 : t + 3].sum(axis=1)
        o = np.maximum(0.0, fc * (target + lead) - inv - onorder)
        o = round_to(o, case[pidx])
        order_hist[:, t] = o
        for li in (1, 2):
            sel = lead == li
            pipeline[sel, t + li] += o[sel]
    qty[pidx] = order_hist
    g.work["pos"] = dict(idx=pidx, units=pos_units, inv=inv_hist, target=target, lead=lead, weeks=wks)

    qty = round_to(qty, case[:, None])
    rows = []
    ship_tos = cust[cust.level == "ship_to"].groupby("parent_customer_id").customer_id.apply(list).to_dict()
    sp = cust.set_index("customer_id")["served_from_location"].to_dict()
    nz = np.argwhere(qty > 0)
    off = rng.integers(0, 5, len(nz))
    lead_days = rng.integers(5, 11, len(nz))
    r_short = rng.random(len(nz))
    r_short_frac = rng.uniform(0.2, 0.9, len(nz))
    r_ship = rng.integers(0, 3, len(nz))
    placed_r = rng.random(len(nz))
    sids = a.sku_id.to_numpy()
    cids = a.customer_id.to_numpy()
    n = 0
    for (i, t), o, ld, rs, rf, rsh, pr in zip(nz, off, lead_days, r_short, r_short_frac, r_ship, placed_r):
        week = wks[t]
        fwd = t - len(HIST)
        if fwd >= 0 and pr > PLACED[fwd]:
            continue
        n += 1
        sid, cid = sids[i], cids[i]
        region = sid.split("-")[1]
        lt = int(ld) if region == "NA" else int(ld) + 5
        requested = week + timedelta(days=int(o))
        order_date = requested - timedelta(days=lt) if fwd < 0 else min(requested - timedelta(days=lt), AS_OF - timedelta(days=1))
        sts = ship_tos.get(cid, [cid])
        ship_to = sts[n % len(sts)]
        q = int(qty[i, t])
        if requested < AS_OF:
            if rs < 0.01:
                status, shipped = "cancelled", 0
            elif rs < 0.045:
                status, shipped = "shipped_short", int(round_to(q * rf, sku.case_pack[sid]))
            else:
                status, shipped = "shipped", q
            ship_date = requested - timedelta(days=int(rsh))
        else:
            status, shipped, ship_date = "open", 0, None
        rows.append((f"SO{3000000 + n}", 10, cid, ship_to, sid, q, order_date, requested, status, shipped, ship_date, sp.get(ship_to)))
    df = pd.DataFrame(
        rows,
        columns=[
            "order_id",
            "line_no",
            "sold_to_id",
            "customer_id",
            "sku_id",
            "order_qty",
            "order_date",
            "requested_date",
            "status",
            "shipped_qty",
            "ship_date",
            "ship_from_location_id",
        ],
    )
    # A few late-December lines are still unshipped: past-due backorders in the open book.
    late = df[(df.status == "shipped") & (df.requested_date >= AS_OF - timedelta(days=6))].sample(frac=0.08, random_state=2).index
    df.loc[late, ["status", "shipped_qty", "ship_date"]] = ["open", 0, None]
    g.work["orders"] = df


def finish_orders(g: Gen) -> None:
    """Write open orders, shipments and unfilled demand from the order lines (after the stories have edited them)."""
    rng = g.rng
    df = g.work["orders"]
    price = g.work["price"]
    erp = df.sku_id.map(g.tables["sku"].set_index("sku_id")["source_erp"])
    df["source_erp"] = erp
    df["source_key"] = [f"{e[-2:]}{oid[2:]}" for e, oid in zip(erp, df.order_id)]
    op = df[df.status == "open"].copy()
    op["confirmed_qty"] = op.order_qty
    op["confirmed_date"] = op.requested_date
    if "order_type" not in op:
        op["order_type"] = "standard"
    op["order_type"] = op.order_type.fillna("standard")
    op["priority"] = np.where(op.sold_to_id.isin(g.tables["customer"].query("key_account").customer_id), "high", "normal")
    g.put(
        "open_order",
        op[
            [
                "order_id",
                "line_no",
                "sold_to_id",
                "customer_id",
                "sku_id",
                "order_qty",
                "confirmed_qty",
                "order_date",
                "requested_date",
                "confirmed_date",
                "order_type",
                "priority",
                "ship_from_location_id",
                "source_erp",
                "source_key",
            ]
        ],
    )
    sh = df[df.status.isin(["shipped", "shipped_short"]) & (df.shipped_qty > 0)].copy()
    sh["shipment_id"] = ["DLV" + o[2:] for o in sh.order_id]
    sh["invoice_date"] = sh.ship_date + timedelta(days=1)
    sh["net_value"] = [round(q * price.get((s, c), 0.0), 2) for q, s, c in zip(sh.shipped_qty, sh.sku_id, sh.sold_to_id)]
    sh["currency"] = sh.sku_id.map(g.tables["sku"].set_index("sku_id")["region_id"]).map(lambda r: REGIONS[r]["cur"])
    g.put(
        "shipment_actual",
        sh[
            [
                "shipment_id",
                "order_id",
                "line_no",
                "sold_to_id",
                "customer_id",
                "sku_id",
                "ship_date",
                "shipped_qty",
                "invoice_date",
                "net_value",
                "currency",
                "ship_from_location_id",
                "source_erp",
            ]
        ],
    )
    un = df[df.status.isin(["cancelled", "shipped_short"])].copy()
    un["filled_qty"] = un.shipped_qty
    un["unfilled_qty"] = un.order_qty - un.shipped_qty
    reasons = ["no_stock", "allocation_cut", "customer_cancel", "late_shipment_cancel", "credit_hold"]
    un["reason_code"] = np.where(un.status == "cancelled", rng.choice(reasons[2:], len(un)), rng.choice(reasons[:2], len(un)))
    if "reason_override" in df:
        ov = df.loc[un.index, "reason_override"]
        un["reason_code"] = np.where(ov.notna(), ov, un.reason_code)
    un["event_date"] = un.requested_date
    g.put(
        "unfilled_demand",
        un[
            ["order_id", "line_no", "sold_to_id", "customer_id", "sku_id", "order_qty", "filled_qty", "unfilled_qty", "reason_code", "event_date", "source_erp"]
        ].rename(columns={"order_qty": "requested_qty"}),
    )


def change_log(g: Gen) -> None:
    rng = g.rng
    df = g.work["orders"]
    pick = df.sample(frac=0.05, random_state=3)
    rows = []
    for n, r in enumerate(pick.itertuples()):
        kind = rng.choice(["qty", "requested_date", "cancel"], p=[0.55, 0.35, 0.10])
        ts = pd.Timestamp(r.order_date) + pd.Timedelta(hours=int(rng.integers(24, 24 * 6)))
        if kind == "qty":
            old = int(r.order_qty * rng.uniform(0.7, 1.4))
            rows.append((r.order_id, r.line_no, ts, "order_qty", str(old), str(r.order_qty), rng.choice(["customer_revision", "edi_860"])))
        elif kind == "requested_date":
            old = r.requested_date - timedelta(days=int(rng.integers(-7, 8)) or 3)
            rows.append((r.order_id, r.line_no, ts, "requested_date", str(old), str(r.requested_date), "customer_requested_date_change"))
        elif r.status == "cancelled":
            rows.append((r.order_id, r.line_no, ts, "status", "open", "cancelled", "customer_cancel"))
    g.work["changes"] = rows


def finish_change_log(g: Gen) -> None:
    rows = g.work["changes"]
    df = pd.DataFrame(rows, columns=["order_id", "line_no", "changed_at", "field", "old_value", "new_value", "reason_code"])
    df.insert(0, "change_id", [f"CHG{100000 + i}" for i in range(len(df))])
    df["changed_by"] = np.where(df.reason_code.str.startswith("edi"), "EDI", "customer service")
    g.put("order_change_log", df.sort_values("changed_at"))


def pos_tables(g: Gen) -> None:
    p, a = g.work["pos"], g.work["assort"]
    rng = g.rng
    idx, wks = p["idx"], p["weeks"]
    hist_t = [t for t, w in enumerate(wks) if w < AS_OF]
    rows, inv_rows, par = [], [], []
    sid, cid = a.sku_id.to_numpy()[idx], a.customer_id.to_numpy()[idx]
    for k in range(len(idx)):
        for t in hist_t:
            u = int(round(p["units"][k, t]))
            rows.append((cid[k], sid[k], wks[t], week_id(wks[t]), u, round(u * g.work["price"].get((sid[k], cid[k]), 0) * 1.35, 2)))
            if t >= len(hist_t) - 26:
                inv = int(round(p["inv"][k, t]))
                wos = round(inv / max(1.0, p["units"][k, max(0, t - 4) : t + 1].mean()), 1)
                inv_rows.append((cid[k], sid[k], wks[t], week_id(wks[t]), inv, int(round(p["units"][k, t] * p["lead"][k])), wos))
        days = rng.choice(["Mon", "Mon,Thu", "Tue", "Wed", "Mon,Wed,Fri"])
        par.append(
            (
                cid[k],
                sid[k],
                days,
                int(p["lead"][k] * 7),
                round(float(p["target"][k]), 1),
                bool(rng.random() < 0.6),
                int(g.work["sku"].set_index("sku_id").case_pack[sid[k]]),
                "Nov 20 - Dec 2" if rng.random() < 0.4 else None,
            )
        )
    g.put("pos_sales", pd.DataFrame(rows, columns=["customer_id", "sku_id", "week_start", "week_id", "units_sold", "retail_sales_usd"]))
    g.put(
        "retailer_inventory",
        pd.DataFrame(inv_rows, columns=["customer_id", "sku_id", "week_start", "week_id", "on_hand_units", "on_order_units", "weeks_of_supply"]),
    )
    g.put(
        "retailer_order_param",
        pd.DataFrame(
            par,
            columns=[
                "customer_id",
                "sku_id",
                "order_days",
                "lead_time_days",
                "target_weeks_of_supply",
                "pallet_rounding",
                "order_multiple_units",
                "order_blackout",
            ],
        ),
    )


def locked_forecast(g: Gen) -> None:
    """The client's approved monthly forecast (an input: forecasting is out of scope). NA is at customer level."""
    rng = g.rng
    a = g.work["assort"]
    sku = g.work["sku"]
    months = pd.period_range("2026-01", "2028-06", freq="M")
    seas = {m: np.mean([season_n(d.date()) for d in pd.date_range(m.start_time, m.end_time, freq="7D")]) for m in months}
    rows = []
    act = sku[sku.lifecycle_status != "discontinued"]
    bias = rng.normal(0.03, 0.12, len(act))
    b = dict(zip(act.sku_id, bias))
    na = a[a.region_id == "NA"]
    for m in months:
        version = f"LOCK-{m.strftime('%Y-%m')}" if m < pd.Period("2027-01", "M") else "LOCK-2027-01"
        lock = (m - 1).end_time.date() - timedelta(days=12) if m < pd.Period("2027-01", "M") else date(2026, 12, 18)
        f = seas[m] * m.days_in_month / 7 / 52
        for s in act[act.region_id != "NA"].itertuples():
            u = s.plan_units * f * (1 + b[s.sku_id] + rng.normal(0, 0.05))
            rows.append((version, lock, s.sku_id, s.region_id, None, str(m), max(0, int(u))))
        for r in na.itertuples():
            u = r.annual_units * f * (1 + b[r.sku_id] + rng.normal(0, 0.08))
            rows.append((version, lock, r.sku_id, "NA", r.customer_id, str(m), max(0, int(u))))
    g.put("locked_forecast", pd.DataFrame(rows, columns=["forecast_version", "lock_date", "sku_id", "region_id", "customer_id", "month", "forecast_units"]))


def dtc(g: Gen) -> None:
    rng = g.rng
    sku = g.work["sku"]
    na = sku[(sku.region_id == "NA") & (sku.lifecycle_status != "discontinued") & ~sku.is_bundle]
    p = na.plan_units.to_numpy() * DTC_SHARE
    p = p / p.sum()
    zips = {
        "LOC-DC-NAE": ["100", "021", "191", "303", "331", "432", "481", "606"],
        "LOC-DC-NAW": ["900", "941", "981", "852", "802", "891", "972"],
        "LOC-DC-NAS": ["752", "770", "787", "731", "372", "701"],
    }
    rows, n = [], 0
    start = AS_OF - timedelta(weeks=13)
    for d in pd.date_range(start, AS_OF + timedelta(days=2)):
        d = d.date()
        per_day = DTC_SHARE * na.plan_units.sum() / 365 * season_n(d) / 1.12
        k = int(rng.poisson(per_day))
        picks = rng.choice(len(na), k, p=p)
        dcs = rng.choice(list(zips), k, p=[0.45, 0.33, 0.22])
        for j, dc in zip(picks, dcs):
            n += 1
            status = "open" if d >= AS_OF - timedelta(days=1) else ("cancelled" if rng.random() < 0.02 else "shipped")
            rows.append(
                (
                    f"WEB{7000000 + n}",
                    pd.Timestamp(d) + pd.Timedelta(minutes=int(rng.integers(0, 1440))),
                    na.sku_id.iloc[j],
                    int(rng.choice([1, 1, 1, 1, 2])),
                    rng.choice(zips[dc]),
                    dc.split("-")[-1][-1].replace("E", "East").replace("W", "West").replace("S", "South"),
                    d + timedelta(days=int(rng.integers(2, 6))),
                    status,
                    dc,
                )
            )
    g.put(
        "dtc_order",
        pd.DataFrame(
            rows,
            columns=["order_id", "ordered_at", "sku_id", "quantity", "ship_to_zip3", "zone", "promised_delivery_date", "status", "fulfilled_from_location_id"],
        ),
    )


def promotions(g: Gen) -> None:
    rng = g.rng
    a = g.work["assort"]
    rows, n = [], 0
    events = [
        ("Black Friday 2026", date(2026, 11, 23), date(2026, 12, 1), 0.9),
        ("Holiday gifting 2026", date(2026, 12, 2), date(2026, 12, 22), 0.4),
        ("New year kitchen refresh", date(2027, 1, 11), date(2027, 1, 31), 0.25),
        ("Spring cleaning", date(2027, 3, 15), date(2027, 4, 4), 0.2),
        ("Mother's Day 2027", date(2027, 4, 26), date(2027, 5, 9), 0.35),
        ("Summer savings", date(2026, 7, 7), date(2026, 7, 20), 0.3),
        ("Back to school 2026", date(2026, 8, 3), date(2026, 8, 30), 0.2),
        ("Father's Day 2027", date(2027, 6, 7), date(2027, 6, 20), 0.25),
    ]
    for name, s, e, lift in events:
        sample = a[a.share > 0.15].sample(min(len(a), 60), random_state=int(rng.integers(1e9)))
        for r in sample.itertuples():
            n += 1
            rows.append(
                (
                    f"PRM{n:05d}",
                    name,
                    rng.choice(["price_discount", "feature_display", "bundle_offer", "online_deal"]),
                    r.customer_id,
                    r.sku_id,
                    s,
                    e,
                    round(lift * rng.uniform(0.6, 1.4) * 100, 0),
                    "completed" if e < AS_OF else ("approved" if s < date(2027, 3, 1) else "planned"),
                )
            )
    g.put(
        "promotion",
        pd.DataFrame(
            rows, columns=["promotion_id", "event_name", "mechanic", "customer_id", "sku_id", "start_date", "end_date", "expected_lift_pct", "status"]
        ),
    )


def slas(g: Gen) -> None:
    rng = g.rng
    cust = g.tables["customer"]
    rows = []
    for c in cust[cust.level == "sold_to"].itertuples():
        big = c.key_account
        rows.append(
            dict(
                customer_id=c.customer_id,
                fill_rate_target_pct=98.0 if big else 95.0,
                otif_target_pct=95.0 if big else 90.0,
                otif_window_days=int(rng.choice([0, 1, 2])),
                chargeback_pct_of_invoice=round(float(rng.uniform(1, 3)) if big else 0.0, 1),
                order_commit_rule="commit within 24h, ship complete" if big else "commit within 48h",
                allocation_priority=1 if big else int(rng.integers(2, 5)),
                contract_end=date(2027, int(rng.integers(3, 13)), 1),
            )
        )
    g.put("customer_sla", pd.DataFrame(rows))


def commitments(g: Gen) -> None:
    """Domestic priority SKUs (NA, more than 1 million units a year together) and committed export volumes from the plant."""
    sku = g.work["sku"]
    act = sku[(sku.lifecycle_status == "active") & ~sku.is_bundle]
    na = act[act.region_id == "NA"].nlargest(40, "plan_units")
    keep = na[na.plan_units.cumsum() <= 1_300_000]
    rows, n = [], 0
    for s in keep.itertuples():
        n += 1
        rows.append(
            dict(
                commitment_id=f"CMT-{n:04d}",
                commitment_type="domestic_priority_sku",
                sku_id=s.sku_id,
                region_id="NA",
                period="2027",
                committed_units=int(s.plan_units),
                source_location_id="LOC-PLT-QRO" if s.make_or_buy == "make" else None,
                status="approved",
                approved_by="USR-EX-01",
                approved_on=date(2026, 12, 10),
            )
        )
    exp = act[(act.make_or_buy == "make") & (act.region_id != "NA")]
    for k in range(8):
        wk = AS_OF + timedelta(weeks=k)
        for s in exp.nlargest(120, "plan_units").itertuples():
            n += 1
            rows.append(
                dict(
                    commitment_id=f"CMT-{n:04d}",
                    commitment_type="export_commitment",
                    sku_id=s.sku_id,
                    region_id=s.region_id,
                    period=week_id(wk),
                    committed_units=int(round(s.plan_units / 52 * season_n(wk) * 1.1 / s.case_pack) * s.case_pack),
                    source_location_id="LOC-PLT-QRO",
                    status="committed" if k < 4 else "planned",
                    approved_by="USR-SC-01",
                    approved_on=AS_OF - timedelta(days=int(28 - 3 * k)) if k < 4 else None,
                )
            )
    g.put("priority_commitment", pd.DataFrame(rows))


def all_demand(g: Gen) -> None:
    prices(g)
    assortments(g)
    orders(g)
    change_log(g)
    pos_tables(g)
    locked_forecast(g)
    dtc(g)
    promotions(g)
    slas(g)
    commitments(g)


__all__ = ["all_demand", "finish_orders", "finish_change_log", "REGION_DCS", "month_id", "FWD_WEEKS"]
