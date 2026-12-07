"""The answer key: expected answers to the competency questions, computed from the truth.

Later phases run each competency question against the knowledge graph built
from the *source* data and compare the result with this file. A real client
has no answer key; validation cases and expert review do this job there.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd

from . import catalog as cat
from .calendar import HIST_END, WEEK_BY_ID, WEEKS
from .context import Context
from .finance import subtotals
from .supply import FG, STRIKE_WEEKS


def _r(x: float, n: int = 2) -> float:
    return round(float(x), n)


def answer_key(ctx: Context) -> dict:
    t, st, items = ctx.tables, ctx.stories, ctx.item_by_code
    pv = st["pv"]
    iid = {c: r["id"] for c, r in items.items()}
    so = t["sales_order"].merge(t["order_for_item"], left_on="id", right_on="source_id").rename(columns={"target_id": "item"})
    so = so.merge(t["ordered_by"], left_on="id", right_on="source_id").rename(columns={"target_id": "cust"})
    so["value"] = so.quantity * so.unit_price
    ak: dict[str, dict] = {}

    # CQ01 single-sourced components ranked by finished goods depending on them
    n_sup = defaultdict(set)
    for s in ctx.supplies:
        n_sup[s["code"]].add(s["supplier_key"])
    single = {c for c, ks in n_sup.items() if len(ks) == 1}
    dep = defaultdict(set)
    for fg, ex in ctx.exploded.items():
        for c in ex:
            if c in single:
                dep[c].add(fg)
    ranking = sorted(dep, key=lambda c: (-len(dep[c]), iid[c]))  # ties by item ID, reproducible from gold
    top = ranking[0]
    fgs = {iid[f] for f in dep[top]}
    ak["CQ01"] = dict(top_component=iid[top], top_component_code=top, top_supplier=ctx.supplier_by_key["lumen"]["id"],
                      finished_goods=len(fgs), open_order_lines=int(so.item.isin(fgs).sum()),
                      open_order_value_usd=_r(so[so.item.isin(fgs)].value.sum()),
                      ranking=[dict(component=iid[c], finished_goods=len(dep[c])) for c in ranking[:5]],
                      note="In raw ERP data the component has two vendor records (a duplicate), so it looks dual-sourced.")

    # CQ02 Long Beach strike exposure
    delayed = st["delayed_shipments"]
    car = t["shipment_carries"]
    pos = set(car[car.source_id.isin(delayed)].target_id)
    pof = t["po_for_item"]
    comps = sorted(set(pof[pof.source_id.isin(pos)].target_id))
    code_of = {r["id"]: c for c, r in items.items()}
    fg_aff = sorted({iid[f] for f in FG if any(code_of[c] in ctx.exploded[f] for c in comps)})
    lo, hi = WEEK_BY_ID["FY27-W04"].start, WEEK_BY_ID["FY27-W10"].end
    exp = so[so.item.isin(fg_aff) & (so.requested_date >= lo) & (so.requested_date <= hi)]
    ak["CQ02"] = dict(port="SITE-USLGB", strike_weeks=[WEEKS[w].id for w in STRIKE_WEEKS], delayed_shipments=delayed,
                      delayed_purchase_orders=len(pos), components=comps, finished_goods=len(fg_aff),
                      open_orders_exposed=len(exp), open_order_value_exposed_usd=_r(exp.value.sum()),
                      scenario_revenue_at_risk_usd=_r(st["lost_rev"]), scenario_margin_at_risk_usd=_r(st["lost_gm"]))

    # CQ03 shared parent
    par = ctx.supplier_by_key[cat.SHARED_PARENT]
    kids = [ctx.supplier_by_key[k] for k in par["children"]]
    fed = sorted({ctx.supplier_by_key[t1]["id"] for k in par["children"] for t1, _c in ctx.supplier_by_key[k]["feeds"]})
    fed_items = sorted({iid[c] for k in par["children"] for _t1, c in ctx.supplier_by_key[k]["feeds"]})
    po = t["purchase_order"].merge(t["po_to_supplier"], left_on="id", right_on="source_id").rename(columns={"target_id": "sup"})
    po = po.merge(pof, left_on="id", right_on="source_id", suffixes=("", "_i")).rename(columns={"target_id": "item"})
    exposed = po[po.sup.isin(fed) & po.item.isin(fed_items)]
    ak["CQ03"] = dict(parent=par["id"], children=sorted(k["id"] for k in kids), region="REG-CN-GD", tier1_fed=fed,
                      items=fed_items, open_po_value_usd=_r((exposed.quantity * exposed.unit_price).sum()))

    # CQ04 air-freight decision
    opts = t["decision_option"].set_index("id")
    ak["CQ04"] = dict(decision="DEC-FY26M12-001", approved_by="PER-001", proposed_by_agent="AGT-CT",
                      action="ACT-FY26M12-001", chosen_option="OPT-001-A",
                      chosen_ebitda_impact_usd=_r(opts.at["OPT-001-A", "ebitda_impact_usd"]),
                      rejected_options=["OPT-001-B", "OPT-001-C"], boards=int(st["boards_air"]),
                      net_value_usd=_r(st["lost_gm"] - st["air_premium"]))

    # CQ05 tariff
    fb = st["fin_by_family"]
    fams = ["PF-REF", "PF-LAU", "PF-COOK"]
    impact = {f: _r(fb[pv["tariff_fin"]][(f, "PNL-TARIFF")] - fb[pv["cons_fin"]][(f, "PNL-TARIFF")]) for f in fams}
    vn = sorted({s["target_id"] for s in ctx.supplies if ctx.supplier_by_key[s["supplier_key"]]["country"] == "VN"
                 and items[s["code"]].get("commodity") == "COM-CRS"})
    ak["CQ05"] = dict(tariff="TAR-2027-001", commodity="COM-CRS", origin="REG-VN", vietnam_steel_items=vn,
                      impact_by_family_usd=impact, total_impact_usd=_r(sum(impact.values())))

    # CQ06 EBITDA gap
    gap = {f: _r(fb["budget"][(f, "PNL-EBITDA")] - fb[pv["cons_fin"]][(f, "PNL-EBITDA")]) for f in fams}
    lines = {ln: _r(st["fin_totals"]["budget"][ln] - st["fin_totals"][pv["cons_fin"]][ln])
             for ln in ("PNL-REV", "PNL-COGS-MAT", "PNL-COGS-LAB", "PNL-COGS-OH", "PNL-FREIGHT")}
    ak["CQ06"] = dict(gap="GAP-FY26M12-EBITDA", plan_version=pv["cons_fin"], ebitda_gap_usd=_r(st["ebitda_gap"]),
                      by_family_usd=gap, largest_family=max(gap, key=gap.get), budget_minus_plan_by_line_usd=lines)

    # CQ07 scenario financials
    ak["CQ07"] = {k: {ln: _r(st["fin_totals"][pv[k]][ln]) for ln in ("PNL-REV", "PNL-COGS", "PNL-GM", "PNL-EBITDA")}
                  for k in ("por_fin", "cons_fin", "port_fin", "tariff_fin")}
    ak["CQ07"]["plan_versions"] = {k: pv[k] for k in ("por_fin", "cons_fin", "port_fin", "tariff_fin")}

    # CQ08 why next-quarter gross margin changed between cycles
    fpv = t["financial_plan_value"]
    q1 = [f"FY27-M0{m}" for m in (1, 2, 3)]

    def gm(pvid):
        d = subtotals(fpv[(fpv.plan_version_id == pvid) & fpv.fiscal_month.isin(q1)], ["product_family_id"])
        return float(d[d.pnl_line_id == "PNL-GM"].amount.sum())
    ak["CQ08"] = dict(previous=pv["por_fin"], current=pv["cons_fin"], q1_gm_previous_usd=_r(gm(pv["por_fin"])),
                      q1_gm_current_usd=_r(gm(pv["cons_fin"])), q1_gm_change_usd=_r(gm(pv["cons_fin"]) - gm(pv["por_fin"])),
                      assumptions_added=["A-PRICE-FY26M12"], assumption_changed=dict(previous="A-STEEL-FY26M11",
                      current="A-STEEL-FY26M12", from_pct=3.0, to_pct=8.0),
                      decisions=["DEC-FY26M12-002", "DEC-FY26M12-003"])

    # CQ09 cannibalization and phase-out stock
    old, new = iid[cat.PHASE_OUT_MODEL], iid[cat.LAUNCH_MODEL]
    inv = t["inventory_snapshot"]
    last = WEEKS[HIST_END].id
    dcs = {f"SITE-{d}" for d in cat.DCS}
    on_hand = float(inv[(inv.item_id == old) & (inv.fiscal_week == last) & inv.site_id.isin(dcs)].on_hand.sum())
    fv = t["forecast_value"]
    end = WEEK_BY_ID[cat.PHASE_OUT_END_WEEK_ID].index
    future = fv[(fv.plan_version_id == pv["cons_dem"]) & (fv.item_id == old)]
    remaining = float(future[future.fiscal_week.map(lambda w: WEEK_BY_ID[w].index <= end)].units.sum())
    ak["CQ09"] = dict(launch_item=new, phase_out_item=old, transfer_rate=cat.CANNIBALIZATION_RATE,
                      dc_on_hand_units=on_hand, as_of_week=last, forecast_until_phase_out_units=_r(remaining, 1))

    # CQ10 sales-input bias by key account, from the legacy history
    hist_pvs = [p for p in t["plan_version"].id if p.endswith("-POR-SI") and not p.startswith(("PV-FY26M11", "PV-FY26M12"))]
    si = fv[fv.plan_version_id.isin(hist_pvs)]
    dh = t["demand_history"][["item_id", "customer_id", "fiscal_week", "units_shipped", "units_ordered"]]
    m = si.merge(dh, on=["item_id", "customer_id", "fiscal_week"], how="left").fillna({"units_ordered": 0})
    parent = {c["id"]: (c["parent_key"] or c["key"]) for c in ctx.customer_by_key.values()}
    m["acct"] = m.customer_id.map(parent)
    g = m.groupby("acct").agg(si=("units", "sum"), actual=("units_ordered", "sum"))
    bias = ((g.si - g.actual) / g.actual).sort_values(ascending=False)
    ak["CQ10"] = dict(most_biased_account=ctx.customer_by_key[bias.index[0]]["id"],
                      bias_by_account={ctx.customer_by_key[k]["id"]: _r(v, 4) for k, v in bias.items()},
                      measure="sum(sales input - actual ordered) / sum(actual ordered), lag-1 monthly cycles")

    # CQ11 capacity
    refa = [iid[c] for c in FG if items[c]["resource"] == "REF-A"]
    ak["CQ11"] = dict(resource="RES-REF-A", site="SITE-1010", weeks_over=st["refa_over_weeks"],
                      peak_utilization=_r(max(st["refa_util"].values()), 3), hours_over=_r(st["refa_over_hours"], 1),
                      products=sorted(refa), gap="GAP-FY26M12-CAP-REFA")

    # CQ12 master data conflicts
    ak["CQ12"] = dict(duplicate_vendors={ctx.supplier_by_key[k]["id"]: v[0] for k, v in cat.ERP_DUPLICATE_VENDORS.items()},
                      duplicate_crm_accounts={ctx.customer_by_key[[c["key"] for c in ctx.customer_by_key.values() if c["name"] == o][0]]["id"]: v
                                              for o, v in cat.CRM_DUPLICATE_ACCOUNTS},
                      lead_time_conflicts=[dict(supplier=ctx.supplier_by_key[k]["id"], item=iid[c], erp_days=erp, sheet_days=erp + d)
                                           for k, c, d in cat.LEAD_TIME_CONFLICTS
                                           for erp in [[s["lead_time_days"] for s in ctx.supplies if s["supplier_key"] == k and s["code"] == c][0]]],
                      uom_conflict=dict(item=iid["FAST-KIT"], supplier=ctx.supplier_by_key["allied"]["id"], order_unit="BOX", factor=10))

    # CQ13 value ledger
    vl = t["value_ledger_entry"].merge(t["ledger_credits"], left_on="id", right_on="source_id").rename(columns={"target_id": "action"})
    vl = vl.merge(t["ledger_moved"], left_on="id", right_on="source_id", suffixes=("", "_k")).rename(columns={"target_id": "kpi"})
    acts = t["agent_action"].set_index("id")
    by = t["action_by"].set_index("source_id")["target_id"]
    ak["CQ13"] = dict(entries=[dict(entry=r.id, action=r.action, agent=by[r.action], kpi=r.kpi, amount_usd=_r(r.amount_usd),
                                    autonomy=acts.at[r.action, "autonomy_used"], verified=bool(r.verified_by_finance))
                               for r in vl.itertuples()],
                      total_usd=_r(vl.amount_usd.sum()), verified_usd=_r(vl[vl.verified_by_finance].amount_usd.sum()))

    # CQ14 lineage of the consensus financial plan
    ak["CQ14"] = dict(plan_version=pv["cons_fin"], run=pv["cons_fin"].replace("PV-", "RUN-"), cycle=pv["cycle_cur"],
                      snapshot_tag="cycle-fy26m12", owner="PER-003", derived_from=[pv["cons_dem"], pv["cons_sup"]])

    # CQ15 key accounts at risk under the strike
    ak["CQ15"] = dict(window="FY27-W06..FY27-W09", ranking=[dict(account=a, open_order_value_usd=v) for a, v in st["key_accounts_at_risk"]])
    return ak


def to_jsonable(o):
    if isinstance(o, dict):
        return {str(k): to_jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [to_jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (pd.Timestamp,)):
        return o.isoformat()
    return o
