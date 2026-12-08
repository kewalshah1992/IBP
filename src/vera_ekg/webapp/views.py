"""Data for the control tower, the what-if simulator and the 'ERP vs. the graph' reveal.

Metrics go through the role's EKG, so the access policy applies. The few graph queries written here directly check
the role's domains first and leave out anything the role can't see: suppliers for a role without the supplier
domain, dollars for a role without finance.
"""

from __future__ import annotations

from functools import lru_cache

from ..access.ekg import EKG
from .insights import usd

CONSENSUS_FIN, BUDGET, CONSENSUS_SUP = "PV-FY26M12-CONS-FIN", "BUDGET", "PV-FY26M12-CONS-SUP"
# The planned disruption scenario: Long Beach closed in FY27 weeks 2 and 3 (competency question CQ02).
STRIKE_PORT, STRIKE_START, STRIKE_WEEKS = "SITE-USLGB", "FY27-W02", 2
# Orders exposed: those requested from two weeks after the disruption starts until seven weeks after it ends, which
# for the planned closure is CQ02's window (weeks 4 to 10).
ORDER_LAG, ORDER_WEEKS = 2, 7
CONTROL_BOARD = "ITM-30000001"

# Approximate country centers (longitude, latitude) for suppliers, which have a country but no address.
COUNTRY_CENTER = {
    "US": (-90.0, 38.5), "CN": (114.0, 27.5), "MX": (-101.5, 24.0), "TW": (121.0, 23.7), "BR": (-48.0, -20.0),
    "JP": (138.5, 36.0), "DE": (10.0, 51.0), "VN": (106.5, 13.0), "TH": (101.0, 15.0), "IT": (12.5, 43.0),
    "HK": (114.2, 22.3), "KR": (127.8, 36.5), "IN": (78.5, 21.0), "CL": (-71.0, -33.5),
}


def _rows(con, sql: str, params=None) -> list[dict]:
    cur = con.execute(sql, params or [])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _can(e: EKG, *domains: str) -> bool:
    return set(domains) <= set(e.domains)


@lru_cache(maxsize=4)
def _weeks(con) -> list[str]:
    return [r[0] for r in con.execute(
        "SELECT id FROM graph.fiscal_period WHERE regexp_matches(id, '^FY[0-9]{2}-W[0-9]{2}$') ORDER BY start_date").fetchall()]


def _offset(con, week: str, n: int) -> str:
    ws = _weeks(con)
    return ws[min(ws.index(week) + n, len(ws) - 1)]


# ---------------------------------------------------------------------------------------------- control tower
def control_tower(e: EKG, name) -> dict:
    con = e.con
    out: dict = dict(sections=[])

    if _can(e, "network"):
        sites = _rows(con, "SELECT id, name, site_type AS type, latitude AS lat, longitude AS lon FROM graph.site")
        suppliers, shipments = [], []
        if _can(e, "supplier"):
            suppliers = _rows(con, """
                SELECT s.id, s.name, s.country_code AS country, s.tier, s.risk_score AS risk,
                       coalesce(sum(p.quantity * p.unit_price), 0) AS open_po_usd
                FROM graph.supplier s LEFT JOIN graph.po_to_supplier ps ON ps.target_id = s.id
                LEFT JOIN graph.purchase_order p ON p.id = ps.source_id
                WHERE s.tier IS NOT NULL GROUP BY ALL ORDER BY open_po_usd DESC""")
            for k, s in enumerate(suppliers):
                lon, lat = COUNTRY_CENTER.get(s["country"], (0, 0))
                # Spread suppliers in the same country around its center so they don't sit on one point.
                s["lon"], s["lat"] = lon + ((k * 37) % 9 - 4) * 0.9, lat + ((k * 53) % 7 - 3) * 0.8
                s["name"] = name(s["id"])
        if _can(e, "supply", "supplier"):
            start, end = STRIKE_START, _offset(con, STRIKE_START, STRIKE_WEEKS - 1)
            shipments = _rows(con, """
                SELECT sh.id, sh.eta, v.target_id AS port, min(ps.target_id) AS supplier,
                       sum(p.quantity * p.unit_price) AS value_usd,
                       v.target_id = ? AND sh.eta BETWEEN period_start(?) AND period_end(?) AS at_risk
                FROM graph.shipment sh JOIN graph.shipment_via_port v ON v.source_id = sh.id
                JOIN graph.shipment_carries c ON c.source_id = sh.id JOIN graph.purchase_order p ON p.id = c.target_id
                JOIN graph.po_to_supplier ps ON ps.source_id = p.id
                WHERE sh.status = 'in_transit' GROUP BY ALL ORDER BY sh.eta""", [STRIKE_PORT, start, end])
            for s in shipments:
                s["eta"] = str(s["eta"])
        at_risk = [s for s in shipments if s["at_risk"]]
        out["map"] = dict(
            sites=sites, suppliers=suppliers, shipments=shipments,
            summary=dict(suppliers=len(suppliers), countries=len({s["country"] for s in suppliers}),
                         in_transit=len(shipments), in_transit_usd=sum(s["value_usd"] for s in shipments),
                         at_risk=len(at_risk), at_risk_usd=sum(s["value_usd"] for s in at_risk),
                         risk_port=name(STRIKE_PORT), risk_window=f"{STRIKE_START} to {_offset(con, STRIKE_START, STRIKE_WEEKS - 1)}"))

    if _can(e, "plan", "network", "supply"):
        rows = e.get_metrics("KPI-CAP-UTIL", by=["resource_id", "fiscal_week"], where={"plan_version_id": CONSENSUS_SUP})["rows"]
        res: dict[str, list] = {}
        for r in rows:
            res.setdefault(r["resource_id"], []).append(dict(week=r["fiscal_week"], value=r["value"]))
        peak = max(rows, key=lambda r: r["value"])
        out["capacity"] = dict(series=[dict(id=k, name=name(k), peak=max(p["value"] for p in v), points=v)
                                       for k, v in sorted(res.items(), key=lambda kv: -max(p["value"] for p in kv[1]))],
                               peak=dict(site=name(peak["resource_id"]), week=peak["fiscal_week"], value=peak["value"]),
                               weeks_over=len({r["fiscal_week"] for r in rows if r["value"] > 1}), plan=CONSENSUS_SUP)

    if _can(e, "finance", "plan", "product"):
        rows = e.get_metrics("KPI-EBITDA", by=["plan_version_id", "product_family_id"],
                             where={"plan_version_id": [BUDGET, CONSENSUS_FIN]})["rows"]
        val = {(r["plan_version_id"], r["product_family_id"]): r["value"] for r in rows}
        fams = sorted({f for _, f in val})
        b, c = sum(val.get((BUDGET, f), 0) for f in fams), sum(val.get((CONSENSUS_FIN, f), 0) for f in fams)
        steps = [dict(name=name(f), value=val.get((CONSENSUS_FIN, f), 0) - val.get((BUDGET, f), 0)) for f in fams]
        out["bridge"] = dict(start=dict(name="Budget", value=b), steps=sorted(steps, key=lambda s: s["value"]),
                             end=dict(name="Consensus plan", value=c), metric="EBITDA, FY27")

    if _can(e, "product", "customer", "demand"):
        rows = _rows(con, """
            WITH o AS (SELECT o.value, f.product_family_id AS fam, ch.target_id AS channel, o.customer_id
                       FROM orders() o JOIN item_family() f USING (item_id)
                       LEFT JOIN graph.customer_in_channel ch ON ch.source_id = o.customer_id),
            top AS (SELECT customer_id FROM o GROUP BY 1 ORDER BY sum(value) DESC LIMIT 7)
            SELECT fam, channel, CASE WHEN customer_id IN (SELECT * FROM top) THEN customer_id ELSE 'OTHER' END AS customer,
                   sum(value) AS value FROM o GROUP BY ALL""")
        nodes, links = {}, {}

        def node(i, label, col):
            nodes.setdefault(i, dict(id=i, name=label, col=col))
            return i
        for r in rows:
            f = node(r["fam"], name(r["fam"]), 0)
            ch = node(r["channel"] or "CH-?", name(r["channel"]) if r["channel"] else "Unassigned", 1)
            cu = node(r["customer"], "All other customers" if r["customer"] == "OTHER" else name(r["customer"]), 2)
            for a, z in ((f, ch), (ch, cu)):
                links[(a, z)] = links.get((a, z), 0) + r["value"]
        out["flow"] = dict(nodes=list(nodes.values()), links=[dict(source=a, target=z, value=v) for (a, z), v in links.items()],
                           total=sum(r["value"] for r in rows), title="Open customer orders: product family → channel → customer")

    trends = {}
    try:
        rows = [r for r in e.get_metrics("KPI-FCST-ACC", by=["plan_version_id"])["rows"] if r["plan_version_id"].endswith("-DEM")]
        trends["accuracy"] = [dict(label=r["plan_version_id"].split("-")[1].replace("M", " P"), value=r["value"]) for r in rows]
    except Exception:  # noqa: BLE001 - the role may not see this metric
        pass
    try:
        rows = e.get_metrics("KPI-FILL-RATE", by=["fiscal_week"])["rows"][-26:]
        trends["fill"] = [dict(label=r["fiscal_week"], value=r["value"]) for r in rows]
    except Exception:  # noqa: BLE001
        pass
    out["trends"] = trends
    return out


# ---------------------------------------------------------------------------------------------- simulator
def events(e: EKG, name) -> dict:
    """What can be simulated for this role."""
    con = e.con
    ws = _weeks(con)
    starts = ws[ws.index("FY27-W01"):][:3]
    dates = con.execute("""SELECT id, strftime(start_date, '%b %-d') FROM graph.fiscal_period
                           WHERE list_contains(?, id) ORDER BY start_date""", [starts]).fetchall()
    out = dict(port=None, supplier=None, starts=[dict(id=w, label=f"{w.split('-')[1].replace('W', 'Week ')}, from {d}") for w, d in dates])
    if _can(e, "network", "supply", "product"):
        out["port"] = [dict(id=r["id"], name=r["name"]) for r in _rows(con, """
            SELECT DISTINCT s.id, s.name FROM graph.site s JOIN graph.shipment_via_port v ON v.target_id = s.id ORDER BY 2""")]
    if _can(e, "supplier", "supply", "product"):
        out["supplier"] = [dict(id=r["id"], name=name(r["id"])) for r in _rows(con, """
            SELECT s.id FROM graph.supplier s JOIN graph.po_to_supplier ps ON ps.target_id = s.id
            JOIN graph.purchase_order p ON p.id = ps.source_id GROUP BY 1 ORDER BY sum(p.quantity * p.unit_price) DESC LIMIT 20""")]
    out["default"] = dict(kind="port", target=STRIKE_PORT, start=STRIKE_START, weeks=STRIKE_WEEKS)
    return out


def _impact(con, kind: str, target: str, start: str, weeks: int) -> dict:
    end = _offset(con, start, weeks - 1)
    o_start, o_end = _offset(con, start, ORDER_LAG), _offset(con, end, ORDER_WEEKS)
    if kind == "port":
        con.execute("""CREATE OR REPLACE TEMP TABLE sim_po AS
            SELECT DISTINCT c.target_id AS po, sh.id AS shipment FROM graph.shipment sh
            JOIN graph.shipment_via_port v ON v.source_id = sh.id JOIN graph.shipment_carries c ON c.source_id = sh.id
            WHERE v.target_id = ? AND sh.eta BETWEEN period_start(?) AND period_end(?)""", [target, start, end])
    else:
        con.execute("""CREATE OR REPLACE TEMP TABLE sim_po AS
            SELECT p.id AS po, NULL AS shipment FROM graph.purchase_order p JOIN graph.po_to_supplier s ON s.source_id = p.id
            WHERE s.target_id = ? AND p.due_date BETWEEN period_start(?) AND period_end(?)""", [target, start, end])
    parts = _rows(con, """
        WITH c AS (SELECT DISTINCT i.target_id AS item FROM sim_po JOIN graph.po_for_item i ON i.source_id = sim_po.po),
        alt AS (SELECT target_id AS item, count(DISTINCT source_id) AS n FROM graph.supplies GROUP BY 1)
        SELECT c.item, coalesce(alt.n, 0) AS suppliers FROM c LEFT JOIN alt USING (item) ORDER BY 1""")
    # A supplier outage only stops parts nobody else supplies; a port closure stops everything that was on board.
    hit = [p["item"] for p in parts if kind == "port" or p["suppliers"] <= 1]
    con.execute("CREATE OR REPLACE TEMP TABLE sim_part AS SELECT unnest(?::VARCHAR[]) AS item", [hit])
    con.execute("""CREATE OR REPLACE TEMP TABLE sim_fg AS
        SELECT DISTINCT b.finished_good, b.component FROM bom_exploded() b JOIN sim_part p ON p.item = b.component""")
    con.execute("""CREATE OR REPLACE TEMP TABLE sim_order AS
        SELECT o.* FROM orders() o WHERE o.item_id IN (SELECT finished_good FROM sim_fg)
        AND o.requested_date BETWEEN period_start(?) AND period_end(?)""", [o_start, o_end])
    shipments = _rows(con, """
        SELECT s.shipment AS id, min(ps.target_id) AS supplier, sum(p.quantity * p.unit_price) AS value,
               list(DISTINCT i.target_id) AS parts
        FROM sim_po s JOIN graph.purchase_order p ON p.id = s.po JOIN graph.po_to_supplier ps ON ps.source_id = p.id
        JOIN graph.po_for_item i ON i.source_id = p.id WHERE s.shipment IS NOT NULL GROUP BY 1 ORDER BY value DESC""")
    pos = _rows(con, """SELECT count(DISTINCT po) AS n, sum(p.quantity * p.unit_price) AS value FROM sim_po
                        JOIN graph.purchase_order p ON p.id = sim_po.po""")[0]
    # Inbound value of the parts that are actually short (all of it for a port; sole-sourced parts for a supplier).
    short_value = _rows(con, """SELECT coalesce(sum(p.quantity * p.unit_price), 0) AS v FROM sim_po
                                JOIN graph.purchase_order p ON p.id = sim_po.po JOIN graph.po_for_item i ON i.source_id = p.id
                                WHERE i.target_id IN (SELECT item FROM sim_part)""")[0]["v"]
    part_rows = _rows(con, "SELECT component AS id, count(DISTINCT finished_good) AS products FROM sim_fg GROUP BY 1 ORDER BY 2 DESC, 1")
    products = _rows(con, """
        SELECT f.finished_good AS id, coalesce(sum(o.value), 0) AS value, count(DISTINCT o.id) AS orders,
               list(DISTINCT f.component) AS parts
        FROM sim_fg f LEFT JOIN sim_order o ON o.item_id = f.finished_good GROUP BY 1 ORDER BY value DESC, 1""")
    customers = _rows(con, """
        SELECT customer_id AS id, sum(value) AS value, count(*) AS orders, list(DISTINCT item_id) AS products
        FROM sim_order GROUP BY 1 ORDER BY value DESC""")
    total = _rows(con, "SELECT count(*) AS n, coalesce(sum(value), 0) AS value FROM sim_order")[0]
    return dict(end=end, order_window=[o_start, o_end], pos=pos, short_value=short_value, parts_all=parts, hit=hit, shipments=shipments,
                parts=part_rows, products=products, customers=customers, orders=total)


@lru_cache(maxsize=2)
def _scenario_ratio(con) -> dict:
    """Revenue and margin at risk per dollar of parts held up, from the planned 2-week Long Beach scenario."""
    base = _impact(con, "port", STRIKE_PORT, STRIKE_START, STRIKE_WEEKS)["short_value"]
    rev, gm = con.execute("""
        WITH v AS (SELECT current_version('consensus', 'financial') AS cons, scenario_version('disruption', 'financial') AS port)
        SELECT pnl_total(cons, 'PNL-REV') - pnl_total(port, 'PNL-REV'), pnl_total(cons, 'PNL-GM') - pnl_total(port, 'PNL-GM') FROM v""").fetchone()
    return dict(base_orders=base, revenue=rev, margin=gm, rev_ratio=rev / base, gm_ratio=gm / base)


def _by_supplier(shipments: list[dict], name, show_suppliers: bool) -> list[dict]:
    """Delayed shipments grouped by the supplier that sent them, largest first."""
    groups: dict[str, dict] = {}
    for s in shipments:
        g = groups.setdefault(s["supplier"], dict(n=0, value=0.0, parts=set(), ids=[]))
        g["n"] += 1
        g["value"] += s["value"]
        g["parts"].update(s["parts"])
        g["ids"].append(s["id"])
    out = []
    for sup, g in sorted(groups.items(), key=lambda kv: -kv[1]["value"]):
        label = name(sup) if show_suppliers else f"{g['n']} shipment{'s' if g['n'] > 1 else ''}"
        out.append(dict(id=sup if show_suppliers else g["ids"][0], name=label, kind="Shipment", value=usd(g["value"]),
                        detail=f"{g['n']} shipment{'s' if g['n'] > 1 else ''}: {', '.join(g['ids'])}", links=sorted(g["parts"])))
    return out


def simulate(e: EKG, name, kind: str, target: str, start: str) -> dict:
    """The impact of a disruption for 1, 2 and 3 weeks, so the duration slider is instant."""
    con = e.con
    need = ("network", "supply", "product") if kind == "port" else ("supplier", "supply", "product")
    if kind not in ("port", "supplier") or not _can(e, *need):
        raise PermissionError("Your role can't run this simulation.")
    if start not in _weeks(con):
        raise ValueError(f"unknown week {start!r}")
    show_customers, show_money, show_suppliers = _can(e, "customer", "demand"), _can(e, "finance"), _can(e, "supplier")
    ratio = _scenario_ratio(con) if show_money else None
    results = []
    for weeks in (1, 2, 3):
        x = _impact(con, kind, target, start, weeks)
        exact = kind == "port" and target == STRIKE_PORT and start == STRIKE_START and weeks == STRIKE_WEEKS
        money = None
        if show_money:
            v = x["short_value"]
            money = dict(revenue=ratio["revenue"] if exact else v * ratio["rev_ratio"],
                         margin=ratio["margin"] if exact else v * ratio["gm_ratio"], exact=exact)

        def ent(i, kind_, **extra):
            return dict(id=i, name=name(i), kind=kind_, **extra)
        layers = []
        if kind == "port":
            layers.append(dict(key="shipments", label="Shipments delayed", count=len(x["shipments"]),
                               value=usd(sum(s["value"] for s in x["shipments"])),
                               items=_by_supplier(x["shipments"], name, show_suppliers)))
        else:
            covered = [p for p in x["parts_all"] if p["suppliers"] > 1]
            layers.append(dict(key="orders", label="Purchase orders stuck", count=x["pos"]["n"], value=usd(x["pos"]["value"] or 0),
                               note=f"{len(covered)} part{'s' if len(covered) != 1 else ''} covered by another supplier" if covered else None,
                               items=[]))
        layers.append(dict(key="parts", label="Parts short", count=len(x["parts"]),
                           items=[ent(p["id"], "Item", detail=f"in {p['products']} products") for p in x["parts"]]))
        layers.append(dict(key="products", label="Products that can't be built", count=len(x["products"]),
                           items=[ent(p["id"], "Item", detail=f"{p['orders']} orders", links=p["parts"],
                                      value=usd(p["value"]) if show_customers else None) for p in x["products"]]))
        if show_customers:
            layers.append(dict(key="customers", label="Customers affected", count=len(x["customers"]),
                               value=usd(x["orders"]["value"]),
                               items=[ent(c["id"], "Customer", detail=f"{c['orders']} orders", value=usd(c["value"]), value_usd=c["value"], links=c["products"])
                                      for c in x["customers"]]))
        results.append(dict(weeks=weeks, end=x["end"], held_up=x["short_value"], order_window=x["order_window"], layers=layers,
                            orders=dict(count=x["orders"]["n"], value=x["orders"]["value"]) if show_customers else None,
                            money=money))
    label = name(target)
    return dict(kind=kind, target=dict(id=target, name=label), start=start, results=results,
                hidden=[w for w, ok in (("suppliers", show_suppliers), ("customers and orders", show_customers),
                                        ("revenue and margin", show_money)) if not ok],
                method=(f"Orders counted: those for affected products requested from {ORDER_LAG} weeks after the disruption starts "
                        f"to {ORDER_WEEKS} weeks after it ends. "
                        "Revenue and margin for the planned 2-week Long Beach closure come from the scenario plan; every other case "
                        "is estimated from it, in proportion to the value of the parts held up."))


# ---------------------------------------------------------------------------------------------- the reveal
def reveal(e: EKG, name) -> dict:
    if not _can(e, "supplier", "product"):
        raise PermissionError("Your role can't see suppliers.")
    con = e.con
    money = _can(e, "customer", "demand")
    erp = _rows(con, """
        SELECT CAST(r.vendor_number AS VARCHAR) AS vendor, v.name, v.tax_id, v.country_code AS country, r.quota_share AS share,
               r.lead_time_days AS lead_time, r.unit_price AS price, x.master_id, x.method
        FROM silver.erp__purchasing_info_record r JOIN silver.erp__lfa1 v USING (vendor_number)
        LEFT JOIN silver.mdm__supplier_xref x ON x.system = 'erp' AND x.source_key = CAST(r.vendor_number AS VARCHAR)
        WHERE r.material_number = CAST(split_part(?, '-', 2) AS BIGINT) ORDER BY r.quota_share DESC""", [CONTROL_BOARD])
    fgs = [r[0] for r in con.execute("SELECT DISTINCT finished_good FROM bom_exploded() WHERE component = ? ORDER BY 1",
                                     [CONTROL_BOARD]).fetchall()]
    exp = _rows(con, "SELECT count(*) AS n, coalesce(sum(value), 0) AS value FROM orders() WHERE list_contains(?, item_id)", [fgs])[0]
    master = erp[0]["master_id"] if erp else None
    act1 = dict(part=dict(id=CONTROL_BOARD, name=name(CONTROL_BOARD)), erp=erp,
                master=dict(id=master, name=name(master)) if master else None,
                products=[dict(id=f, name=name(f)) for f in fgs],
                orders=dict(count=exp["n"], value=usd(exp["value"])) if money else None)

    parent = con.execute("""SELECT target_id FROM graph.supplier_owned_by GROUP BY 1 HAVING count(*) > 1
                            ORDER BY count(*) DESC, 1 LIMIT 1""").fetchone()[0]
    children = _rows(con, """SELECT s.id, s.country_code AS country, s.risk_score AS risk FROM graph.supplier_owned_by o
                             JOIN graph.supplier s ON s.id = o.source_id WHERE o.target_id = ? ORDER BY 1""", [parent])
    feeds = _rows(con, "SELECT source_id AS child, target_id AS tier1, item_id AS part FROM graph.feeds WHERE list_contains(?, source_id)",
                  [[c["id"] for c in children]])
    parts = sorted({f["part"] for f in feeds})
    fg2 = [r[0] for r in con.execute("SELECT DISTINCT finished_good FROM bom_exploded() WHERE list_contains(?, component)", [parts]).fetchall()]
    country = con.execute("SELECT country_code FROM graph.supplier WHERE id = ?", [parent]).fetchone()[0]
    act2 = dict(parent=dict(id=parent, name=name(parent), country=country),
                children=[dict(c, name=name(c["id"])) for c in children],
                feeds=[dict(f, child_name=name(f["child"]), tier1_name=name(f["tier1"]), part_name=name(f["part"])) for f in feeds],
                tier1=sorted({f["tier1"] for f in feeds}), parts=parts, products=len(fg2))

    stats = dict(
        duplicates=con.execute("SELECT count(*) FROM silver.mdm__supplier_xref WHERE system = 'erp' AND method <> 'system_of_record'").fetchone()[0],
        steward=con.execute("SELECT count(*) FROM silver.mdm__review_queue WHERE decision IS NOT NULL").fetchone()[0],
        single_sourced=con.execute("SELECT count(*) FROM (SELECT target_id FROM graph.supplies GROUP BY 1 HAVING count(DISTINCT source_id) = 1)").fetchone()[0],
        sheet_names=con.execute("SELECT count(*) FROM silver.mdm__supplier_xref WHERE system = 'planning_sheet'").fetchone()[0])
    return dict(act1=act1, act2=act2, stats=stats)
