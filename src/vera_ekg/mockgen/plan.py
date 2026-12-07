"""Plan, decision and agent truth: cycles, scenarios, plan versions and their facts, gaps, decisions, agents, value.

This is where the planted stories come together: the plan of record from last
cycle, this cycle's consensus, the Long Beach strike and steel tariff
scenarios, the EBITDA gap against budget, the air-freight decision, and the
agent actions credited in the value ledger.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import yaml

from ..ontology import REPO_ROOT
from . import catalog as cat
from .calendar import CURRENT_WEEK, N_WEEKS, WEEK_BY_ID, WEEKS, month_ids, weeks_in_month
from .context import Context, resource_id, site_id
from .demand import forecast_fact
from .finance import FY27_MONTHS, engine, subtotals
from .supply import (
    FG,
    STRIKE_WEEKS,
    available_hours,
    build_purchasing,
    fg_info,
    item_demand,
    production_plan,
    rates_from,
    strike_adjusted,
    supply_plan_rows,
)

CUR = WEEKS[CURRENT_WEEK].month_id  # FY26-M12
MONTHS = month_ids()
PREV = MONTHS[MONTHS.index(CUR) - 1]  # FY26-M11
HISTORY_CYCLES = MONTHS[MONTHS.index(CUR) - 12: MONTHS.index(CUR) - 1]  # FY25-M12 .. FY26-M10
OWNER = {"STAT": "PER-004", "SI": "PER-007", "DEM": "PER-004", "SUP": "PER-005", "FIN": "PER-003"}
RUN_TYPE = {"STAT": ("forecast_model", "vera-statistical-forecast"), "SI": ("query", "planning-sheet-import"),
            "DEM": ("forecast_model", "vera-consensus-engine"), "SUP": ("solver", "vera-supply-solver"),
            "FIN": ("financial_engine", "vera-volume-to-value")}
PLAN_TYPE = {"STAT": "demand", "SI": "demand", "DEM": "demand", "SUP": "supply", "FIN": "financial"}
ASSUMPTIONS_PREV = dict(steel_pct=0.03, steel_from="FY27-M01", sga_factor=1.03)
ASSUMPTIONS_CUR = dict(steel_pct=0.08, steel_from="FY27-M01", price_pct=0.04, price_from="FY27-M02", sga_factor=1.03)
TARIFF = dict(tariff_pct=0.25, tariff_from="FY27-M07")
AIR_PREMIUM_PER_BOARD = 14.0
AIR_CHARTER_FIXED = 60_000.0


def cyc(m: str) -> str:
    return m.replace("-", "")


def ts(week_idx: int, day: int = 2, hour: int = 9) -> datetime:
    d = WEEKS[week_idx].start + timedelta(days=day)
    return datetime(d.year, d.month, d.day, hour, 0)


class PlanBuilder:
    def __init__(self, ctx: Context):
        self.ctx = ctx
        self.n = {k: [] for k in ("planning_cycle", "scenario", "plan_version", "run", "assumption", "gap", "decision",
                                  "decision_option", "person", "strategic_target", "agent", "policy", "agent_action",
                                  "kpi", "value_ledger_entry")}
        self.e = {k: [] for k in ("scenario_in_cycle", "scenario_uses", "version_of_scenario", "derived_from",
                                  "gap_found_in", "gap_scoped_to", "assumption_about", "decision_resolves",
                                  "decision_has_option", "decision_changes", "decision_affects", "approved_by",
                                  "plan_owned_by", "run_produced", "run_in_cycle", "target_measured_by", "action_by",
                                  "action_under_policy", "action_proposed", "action_used_run", "action_on_behalf_of",
                                  "agent_governed_by", "ledger_credits", "ledger_moved")}

    # ---------------------------------------------------------------- helpers
    def cycle(self, m: str, status: str) -> str:
        cid = f"PC-{m}"
        start = weeks_in_month(m)[0]
        self.n["planning_cycle"].append(dict(id=cid, name=f"IBP cycle {m}", cycle_month=m, status=status,
                                             data_snapshot_tag=f"cycle-{cyc(m).lower()}"))
        self.ctx.stories.setdefault("cycle_start", {})[cid] = start
        return cid

    def scenario(self, m: str, code: str, name: str, stype: str, status: str, cycle_id: str) -> str:
        sid = f"SCN-{cyc(m)}-{code}"
        self.n["scenario"].append(dict(id=sid, name=name, scenario_type=stype, status=status,
                                       iceberg_branch=None if stype == "plan_of_record" else f"scn-{cyc(m).lower()}-{code.lower()}"))
        self.e["scenario_in_cycle"].append(dict(source_id=sid, target_id=cycle_id))
        return sid

    def version(self, m: str, scn: str, code: str, kind: str, status: str, cycle_id: str, week_idx: int,
                derived: list[str] = (), version_no: int = 1) -> str:
        pv = f"PV-{cyc(m)}-{code}-{kind}"
        tag = f"pv-{cyc(m).lower()}-{code.lower()}-{kind.lower()}" if status == "approved" else None
        created = ts(week_idx, day=1 + len(self.n["plan_version"]) % 4)
        self.n["plan_version"].append(dict(id=pv, name=f"{code} {PLAN_TYPE[kind]} plan ({kind.lower()}) {m}",
                                           plan_type=PLAN_TYPE[kind], version_no=version_no, status=status,
                                           iceberg_tag=tag, created_at=created))
        self.e["version_of_scenario"].append(dict(source_id=pv, target_id=scn))
        self.e["plan_owned_by"].append(dict(source_id=pv, target_id=OWNER[kind]))
        for d in derived:
            self.e["derived_from"].append(dict(source_id=pv, target_id=d))
        run = f"RUN-{cyc(m)}-{code}-{kind}"
        rtype, tool = RUN_TYPE[kind]
        if cyc(m) not in ("FY26M11", "FY26M12"):  # cycles before the Vera app went live were migrated from spreadsheets
            rtype, tool = "query", "legacy-planning-sheet-migration"
        self.n["run"].append(dict(id=run, name=f"{tool} for {pv}", run_type=rtype, tool_name=tool,
                                  started_at=created - timedelta(minutes=40), input_snapshot_tag=f"cycle-{cyc(m).lower()}",
                                  parameters_json=json.dumps({"plan_version": pv, "scenario": scn})))
        self.e["run_produced"].append(dict(source_id=run, target_id=pv))
        self.e["run_in_cycle"].append(dict(source_id=run, target_id=cycle_id))
        return pv

    def assumption(self, aid, name, atype, statement, value, unit, valid_from, about: list[str], scenarios: list[str]):
        self.n["assumption"].append(dict(id=aid, name=name, assumption_type=atype, statement=statement, value=value,
                                         unit=unit, valid_from=valid_from, valid_to=None))
        for a in about:
            self.e["assumption_about"].append(dict(source_id=aid, target_id=a))
        for s in scenarios:
            self.e["scenario_uses"].append(dict(source_id=s, target_id=aid))

    # ---------------------------------------------------------------- build
    def build(self) -> None:
        ctx = self.ctx
        fc = ctx.arrays["forecasts"]
        pv_ids: dict[tuple[str, str], str] = {}

        # history cycles: plan of record with sales input and consensus (lag-1 forecasts)
        for m in HISTORY_CYCLES:
            c = self.cycle(m, "closed")
            s = self.scenario(m, "POR", f"Plan of record {m}", "plan_of_record", "approved", c)
            w = weeks_in_month(m)[1]
            si = self.version(m, s, "POR", "SI", "approved", c, w)
            dem = self.version(m, s, "POR", "DEM", "approved", c, w, derived=[si])
            pv_ids[(m, "si")] = si
            pv_ids[(m, "cons")] = dem

        # previous cycle: full plan of record
        c_prev = self.cycle(PREV, "closed")
        s_por = self.scenario(PREV, "POR", f"Plan of record {PREV}", "plan_of_record", "approved", c_prev)
        w = weeks_in_month(PREV)[1]
        p_stat = self.version(PREV, s_por, "POR", "STAT", "approved", c_prev, w)
        p_si = self.version(PREV, s_por, "POR", "SI", "approved", c_prev, w)
        p_dem = self.version(PREV, s_por, "POR", "DEM", "approved", c_prev, w, derived=[p_stat, p_si])
        p_sup = self.version(PREV, s_por, "POR", "SUP", "approved", c_prev, w + 1, derived=[p_dem])
        p_fin = self.version(PREV, s_por, "POR", "FIN", "approved", c_prev, w + 1, derived=[p_dem, p_sup])
        pv_ids.update({(PREV, "stat"): p_stat, (PREV, "si"): p_si, (PREV, "cons"): p_dem})

        # current cycle
        c_cur = self.cycle(CUR, "in_progress")
        w = CURRENT_WEEK
        s_base = self.scenario(CUR, "BASE", f"Statistical baseline {CUR}", "baseline", "draft", c_cur)
        s_cons = self.scenario(CUR, "CONS", f"Consensus {CUR}", "consensus", "in_review", c_cur)
        s_port = self.scenario(CUR, "PORT", "What-if: Port of Long Beach closed two weeks", "what_if", "in_review", c_cur)
        s_tar = self.scenario(CUR, "TARIFF", "What-if: 25% tariff on Vietnamese cold-rolled steel", "what_if", "draft", c_cur)
        b_stat = self.version(CUR, s_base, "BASE", "STAT", "draft", c_cur, w)
        c_si = self.version(CUR, s_cons, "CONS", "SI", "in_review", c_cur, w)
        c_dem = self.version(CUR, s_cons, "CONS", "DEM", "in_review", c_cur, w, derived=[b_stat, c_si])
        c_sup = self.version(CUR, s_cons, "CONS", "SUP", "in_review", c_cur, w, derived=[c_dem])
        c_fin = self.version(CUR, s_cons, "CONS", "FIN", "in_review", c_cur, w, derived=[c_dem, c_sup])
        x_sup = self.version(CUR, s_port, "PORT", "SUP", "in_review", c_cur, w, derived=[c_dem, c_sup])
        x_fin = self.version(CUR, s_port, "PORT", "FIN", "in_review", c_cur, w, derived=[x_sup, c_fin])
        t_fin = self.version(CUR, s_tar, "TARIFF", "FIN", "draft", c_cur, w, derived=[c_fin])
        pv_ids.update({(CUR, "stat"): b_stat, (CUR, "si"): c_si, (CUR, "cons"): c_dem})
        ctx.put("forecast_value", forecast_fact(ctx, pv_ids))
        ctx.stories["pv"] = dict(por_dem=p_dem, por_sup=p_sup, por_fin=p_fin, cons_dem=c_dem, cons_sup=c_sup,
                                 cons_fin=c_fin, port_sup=x_sup, port_fin=x_fin, tariff_fin=t_fin, cons_si=c_si,
                                 base_stat=b_stat, scn_cons=s_cons, scn_port=s_port, scn_tariff=s_tar, scn_por=s_por,
                                 cycle_cur=c_cur, cycle_prev=c_prev)

        # supply plans
        def pair_units(m):
            u = np.zeros((len(ctx.assortment), N_WEEKS))
            u[:, fc[m]["weeks"]] = fc[m]["cons"]
            return u
        u_cons, u_por = pair_units(CUR), pair_units(PREV)
        d_cons = item_demand(ctx, fc[CUR]["cons"], fc[CUR]["weeks"])
        d_por = item_demand(ctx, fc[PREV]["cons"], fc[PREV]["weeks"])
        prod_cons = production_plan(d_cons, CURRENT_WEEK)
        prod_por = production_plan(d_por, fc[PREV]["weeks"][0])
        rates = rates_from(ctx, prod_cons, CURRENT_WEEK)
        prod_port, d_port, lost = strike_adjusted(ctx, prod_cons, d_cons)
        sp = (supply_plan_rows(ctx, p_sup, prod_por, d_por, fc[PREV]["weeks"][0], rates)
              + supply_plan_rows(ctx, c_sup, prod_cons, d_cons, CURRENT_WEEK, rates)
              + supply_plan_rows(ctx, x_sup, prod_port, d_port, CURRENT_WEEK, rates))
        ctx.put("supply_plan_value", sp)
        po = ctx.tables["produced_on"]
        po["units_per_hour"] = [round(rates[fg_info(ctx, c)["resource"]], 3) for c in FG]
        build_purchasing(ctx, prod_cons)

        # financial plans and budget
        u_port = u_cons.copy()
        for code, grp in ctx.assortment.groupby("code"):
            idx = grp.index.values
            tot = u_cons[idx].sum(axis=0)
            with np.errstate(divide="ignore", invalid="ignore"):
                keep = np.where(tot > 0, 1 - lost[code] / np.where(tot > 0, tot, 1), 1.0)
            u_port[idx] *= np.clip(keep, 0, 1)[None, :]
        fin = {
            p_fin: engine(ctx, u_por, ASSUMPTIONS_PREV),
            c_fin: engine(ctx, u_cons, ASSUMPTIONS_CUR),
            x_fin: engine(ctx, u_port, ASSUMPTIONS_CUR),
            t_fin: engine(ctx, u_cons, dict(ASSUMPTIONS_CUR, **TARIFF)),
        }
        ctx.put("financial_plan_value", pd.concat([df.assign(plan_version_id=pv) for pv, df in fin.items()],
                                                  ignore_index=True))
        budget = engine(ctx, u_cons, dict(price_pct=0.04, price_from="FY27-M02", sga_factor=1.03),
                        volume_factor={"PF-COOK": 1.07})
        ctx.put("budget_value", budget)
        totals = {pv: subtotals(df, ["product_family_id"]) for pv, df in fin.items()}
        totals["budget"] = subtotals(budget, ["product_family_id"])
        ctx.stories["fin_totals"] = {k: v.groupby("pnl_line_id")["amount"].sum().to_dict() for k, v in totals.items()}
        ctx.stories["fin_by_family"] = {k: v.set_index(["product_family_id", "pnl_line_id"])["amount"].to_dict()
                                        for k, v in totals.items()}

        # capacity overload on the French door line
        hours = available_hours()
        refa = [c for c in FG if fg_info(ctx, c)["resource"] == "REF-A"]
        used = sum(prod_cons[c] for c in refa) / rates["REF-A"]
        util = used / hours["REF-A"]
        over = [t for t in range(CURRENT_WEEK, N_WEEKS) if util[t] > 1.0]
        ctx.stories["refa_over_weeks"] = [WEEKS[t].id for t in over]
        ctx.stories["refa_util"] = {WEEKS[t].id: float(util[t]) for t in range(CURRENT_WEEK, N_WEEKS)}
        over_hours = float(sum(max(0.0, used[t] - hours["REF-A"][t]) for t in over))

        self._assumptions(s_por, [s_cons, s_port, s_tar], s_port, s_tar)
        self._people_agents()
        self._gaps_decisions(c_fin, c_sup, x_sup, x_fin, over, over_hours, lost, totals)
        self._kpis_targets()
        for k, rows in self.n.items():
            ctx.put(k, rows)
        for k, rows in self.e.items():
            ctx.put(k, rows)

    def _assumptions(self, s_por, cur_scns, s_port, s_tar):
        m01 = WEEK_BY_ID["FY27-W01"].start
        all_scn = [s_por] + cur_scns
        self.assumption("A-STEEL-FY26M11", "Steel cost (previous cycle)", "cost",
                        "Cold-rolled steel cost up 3% from FY27-M01", 3.0, "pct", m01, ["COM-CRS"], [s_por])
        self.assumption("A-STEEL-FY26M12", "Steel cost (current cycle)", "cost",
                        "Cold-rolled steel cost up 8% from FY27-M01, after the tariff notice and index rise", 8.0, "pct",
                        m01, ["COM-CRS"], cur_scns)
        self.assumption("A-PRICE-FY26M12", "List price increase", "price", "List prices up 4% from FY27-M02", 4.0, "pct",
                        WEEK_BY_ID["FY27-W05"].start, ["PF-REF", "PF-LAU", "PF-COOK"], cur_scns)
        launch, old = self.ctx.item_by_code[cat.LAUNCH_MODEL]["id"], self.ctx.item_by_code[cat.PHASE_OUT_MODEL]["id"]
        self.assumption("A-LAUNCH-FLW52", "Front-load washer launch", "demand",
                        "5.2 cu ft front-load washer launches in FY27-W09 and replaces the 4.5 cu ft model by FY27-W30; 70% of its demand transfers",
                        70.0, "pct", WEEK_BY_ID[cat.LAUNCH_WEEK_ID].start, [launch, old], all_scn)
        bf = [self.ctx.customer_by_key[k]["id"] for k, *_ in cat.KEY_ACCOUNTS]
        self.assumption("A-BF-LIFT", "Black Friday lift", "demand",
                        "Black Friday promotions lift promoted items 110% at key accounts in weeks 47-48", 110.0, "pct",
                        WEEK_BY_ID["FY27-W47"].start, bf, all_scn)
        self.assumption("A-STRIKE-LGB", "Long Beach closure", "disruption",
                        "Port of Long Beach closed FY27-W02 to FY27-W03 (labor strike); inbound ocean freight delayed about three weeks",
                        2.0, "weeks", WEEKS[STRIKE_WEEKS[0]].start, [site_id("USLGB")], [s_port])
        self.assumption("A-TARIFF-CRS-VN", "Steel tariff", "tariff",
                        "25% tariff on cold-rolled steel from Vietnam from FY27-M07", 25.0, "pct",
                        WEEK_BY_ID["FY27-W27"].start, ["COM-CRS", "REG-VN"], [s_tar])

    def _people_agents(self):
        for pid, name, persona, fn in cat.PERSONS:
            self.n["person"].append(dict(id=pid, name=name, persona=persona, function=fn))
        for aid, name, atype, step, auto in cat.AGENTS:
            self.n["agent"].append(dict(id=aid, name=name, agent_type=atype, ibp_step=step, default_autonomy=auto))
        for pid, rule, thr, unit, max_auto, agents in cat.POLICIES:
            self.n["policy"].append(dict(id=pid, name=pid.replace("POL-", "").title() + " policy", rule=rule,
                                         threshold_value=thr, threshold_unit=unit, max_autonomy=max_auto,
                                         currency_code="USD" if unit == "USD" else None))
            for a in agents:
                self.e["agent_governed_by"].append(dict(source_id=a, target_id=pid))

    def _gaps_decisions(self, c_fin, c_sup, x_sup, x_fin, over, over_hours, lost, totals):
        ctx = self.ctx
        st = ctx.stories
        ft = st["fin_totals"]
        ebitda_gap = ft["budget"]["PNL-EBITDA"] - ft[c_fin]["PNL-EBITDA"]
        lost_gm = ft[c_fin]["PNL-GM"] - ft[x_fin]["PNL-GM"]
        lost_rev = ft[c_fin]["PNL-REV"] - ft[x_fin]["PNL-REV"]
        # boards on delayed Long Beach shipments
        shp, car, pof = ctx.tables["shipment"], ctx.tables["shipment_carries"], ctx.tables["po_for_item"]
        pos = ctx.tables["purchase_order"].set_index("id")
        strike_dates = (WEEKS[STRIKE_WEEKS[0]].start, WEEKS[STRIKE_WEEKS[1]].end)
        via = ctx.tables["shipment_via_port"]
        lgb = set(via[via.target_id == site_id("USLGB")].source_id)
        delayed = shp[shp.id.isin(lgb) & (shp.eta >= strike_dates[0]) & (shp.eta <= strike_dates[1])]
        cb = ctx.item_by_code["CB-MAIN"]["id"]
        cb_pos = set(pof[pof.target_id == cb].source_id)
        delayed_pos = set(car[car.source_id.isin(delayed.id)].target_id)
        boards = float(pos.loc[sorted(delayed_pos & cb_pos), "quantity"].sum())
        premium = boards * AIR_PREMIUM_PER_BOARD + AIR_CHARTER_FIXED
        st.update(dict(ebitda_gap=ebitda_gap, lost_gm=lost_gm, lost_rev=lost_rev, boards_air=boards, air_premium=premium,
                       delayed_shipments=sorted(delayed.id), delayed_board_pos=sorted(delayed_pos & cb_pos),
                       refa_over_hours=over_hours))
        cur_w = CURRENT_WEEK
        g = self.n["gap"]
        g.append(dict(id="GAP-FY26M12-EBITDA", name="FY27 EBITDA below budget", gap_type="ebitda",
                      amount=round(ebitda_gap, 2), unit="USD", period_id="FY27"))
        self.e["gap_found_in"].append(dict(source_id="GAP-FY26M12-EBITDA", target_id=c_fin))
        for t in ("PF-COOK", "PF-REF", "PNL-REV", "PNL-COGS-MAT"):
            self.e["gap_scoped_to"].append(dict(source_id="GAP-FY26M12-EBITDA", target_id=t))
        peak = max(over, key=lambda t: st["refa_util"][WEEKS[t].id]) if over else CURRENT_WEEK
        g.append(dict(id="GAP-FY26M12-CAP-REFA", name="French door line over capacity in Black Friday build",
                      gap_type="capacity", amount=round(over_hours, 1), unit="hours", period_id=WEEKS[peak].month_id))
        self.e["gap_found_in"].append(dict(source_id="GAP-FY26M12-CAP-REFA", target_id=c_sup))
        for t in (resource_id("REF-A"), site_id("1010")):
            self.e["gap_scoped_to"].append(dict(source_id="GAP-FY26M12-CAP-REFA", target_id=t))
        g.append(dict(id="GAP-FY26M12-SVC-PORT", name="Service risk from Long Beach closure", gap_type="service",
                      amount=round(lost_rev, 2), unit="USD", period_id="FY27-Q1"))
        self.e["gap_found_in"].append(dict(source_id="GAP-FY26M12-SVC-PORT", target_id=x_sup))
        st["key_accounts_at_risk"] = self._accounts_at_risk()
        for t in [site_id("USLGB")] + [a for a, _v in st["key_accounts_at_risk"][:2]]:
            self.e["gap_scoped_to"].append(dict(source_id="GAP-FY26M12-SVC-PORT", target_id=t))

        d, o = self.n["decision"], self.n["decision_option"]
        d.append(dict(id="DEC-FY26M12-001", name="Air-freight main control boards",
                      statement=f"Air-freight {int(boards):,} main control boards from Taiwan to Jackson and Saltillo during the Long Beach closure",
                      status="approved", decided_at=ts(cur_w, 3, 15),
                      rationale="Protects Presidents' Day orders at key accounts; premium freight is far below the margin at risk."))
        opts = [("OPT-001-A", "Air-freight the delayed boards", -premium, 0.0, True),
                ("OPT-001-B", "Wait for ocean freight after the port reopens", -lost_gm, -6.5, False),
                ("OPT-001-C", "Prioritize boards to key-account products only", -0.55 * lost_gm, -3.0, False)]
        for oid, desc, eb, svc, chosen in opts:
            o.append(dict(id=oid, name=desc, description=desc, ebitda_impact_usd=round(eb, 2), service_impact_pct=svc,
                          chosen=chosen))
            self.e["decision_has_option"].append(dict(source_id="DEC-FY26M12-001", target_id=oid))
        self.e["decision_resolves"].append(dict(source_id="DEC-FY26M12-001", target_id="GAP-FY26M12-SVC-PORT"))
        self.e["approved_by"].append(dict(source_id="DEC-FY26M12-001", target_id="PER-001"))
        lumen = ctx.supplier_by_key["lumen"]["id"]
        for t in [cb, lumen, site_id("1010"), site_id("1020")] + st["delayed_board_pos"]:
            self.e["decision_affects"].append(dict(source_id="DEC-FY26M12-001", target_id=t))

        d.append(dict(id="DEC-FY26M12-002", name="List price increase", statement="Raise list prices 4% from FY27-M02",
                      status="approved", decided_at=ts(cur_w, 1, 16), rationale="Recovers part of the steel cost increase and the EBITDA gap."))
        self.e["decision_resolves"].append(dict(source_id="DEC-FY26M12-002", target_id="GAP-FY26M12-EBITDA"))
        self.e["decision_changes"].append(dict(source_id="DEC-FY26M12-002", target_id="A-PRICE-FY26M12"))
        self.e["approved_by"].append(dict(source_id="DEC-FY26M12-002", target_id="PER-007"))
        self.e["approved_by"].append(dict(source_id="DEC-FY26M12-002", target_id="PER-002"))
        d.append(dict(id="DEC-FY26M12-003", name="Update steel cost assumption",
                      statement="Plan cold-rolled steel at +8% from FY27-M01 (was +3%)", status="approved",
                      decided_at=ts(cur_w, 1, 11), rationale="Steel index up and Vietnam tariff notice published."))
        self.e["decision_changes"].append(dict(source_id="DEC-FY26M12-003", target_id="A-STEEL-FY26M12"))
        self.e["approved_by"].append(dict(source_id="DEC-FY26M12-003", target_id="PER-002"))
        d.append(dict(id="DEC-FY26M12-004", name="Saturday shifts on the French door line",
                      statement="Add Saturday shifts on line REF-A in the Black Friday build weeks", status="proposed",
                      decided_at=None, rationale="Covers the capacity gap without moving build earlier."))
        self.e["decision_resolves"].append(dict(source_id="DEC-FY26M12-004", target_id="GAP-FY26M12-CAP-REFA"))
        self.e["decision_affects"].append(dict(source_id="DEC-FY26M12-004", target_id=site_id("1010")))

        # agent actions and the value ledger
        a, v = self.n["agent_action"], self.n["value_ledger_entry"]
        runs = {r["id"]: r for r in self.n["run"]}
        flw45 = ctx.item_by_code[cat.PHASE_OUT_MODEL]["id"]
        acts = [
            ("ACT-FY26M12-001", "AGT-CT", "propose_expedite", "L2", "approved", "POL-EXPEDITE", "PER-001",
             "DEC-FY26M12-001", f"RUN-{cyc(CUR)}-PORT-SUP",
             "Long Beach closure delays main control boards; air freight costs far less than the margin at risk."),
            ("ACT-FY26M12-002", "AGT-INV", "rebalance_inventory", "L3", "auto_executed", "POL-REBAL", "PER-005", None,
             None, f"Moved 180 units of {flw45} from Dallas to Atlanta ahead of the phase-out; within the $50k limit."),
            ("ACT-FY26M12-003", "AGT-MDM", "merge_master_data", "L3", "auto_executed", "POL-MDM", "PER-008", None, None,
             "Merged duplicate vendor records for Lumen Controls (match confidence 0.99)."),
            ("ACT-FY26M12-004", "AGT-SENSE", "recommend_forecast_change", "L1", "approved", "POL-FCST", "PER-004", None,
             f"RUN-{cyc(CUR)}-CONS-DEM", "Brightline sales inputs run about 15% above actuals; recommend a 12% reduction."),
            ("ACT-FY26M12-005", "AGT-FIN", "propose_price_change", "L1", "approved", "POL-PRICE", "PER-003",
             "DEC-FY26M12-002", f"RUN-{cyc(CUR)}-CONS-FIN", "A 4% list increase from FY27-M02 closes part of the EBITDA gap."),
        ]
        for i, (aid, agent, atype, auto, status, pol, person, dec, run, why) in enumerate(acts):
            a.append(dict(id=aid, name=atype.replace("_", " ").capitalize(), action_type=atype, autonomy_used=auto,
                          status=status, created_at=ts(cur_w, 1 + i % 3, 10 + i), reasoning_summary=why))
            self.e["action_by"].append(dict(source_id=aid, target_id=agent))
            self.e["action_under_policy"].append(dict(source_id=aid, target_id=pol))
            self.e["action_on_behalf_of"].append(dict(source_id=aid, target_id=person))
            if dec:
                self.e["action_proposed"].append(dict(source_id=aid, target_id=dec))
            if run and run in runs:
                self.e["action_used_run"].append(dict(source_id=aid, target_id=run))
        ledger = [("VL-FY26M12-001", "ACT-FY26M12-001", "KPI-EBITDA", lost_gm - premium, lost_gm - premium, True),
                  ("VL-FY26M12-002", "ACT-FY26M12-002", "KPI-FILL-RATE", 41_500.0, 0.004, True),
                  ("VL-FY26M12-003", "ACT-FY26M12-004", "KPI-FCST-ACC", 118_000.0, 0.03, False)]
        for vid, act, kpi, usd, delta, verified in ledger:
            v.append(dict(id=vid, name=f"Value from {act}", amount_usd=round(usd, 2), kpi_delta=round(delta, 4),
                          period_id=CUR, verified_by_finance=verified))
            self.e["ledger_credits"].append(dict(source_id=vid, target_id=act))
            self.e["ledger_moved"].append(dict(source_id=vid, target_id=kpi))

    def _accounts_at_risk(self) -> list[tuple[str, float]]:
        """Key-account parents ranked by open order value for control-board products shipping in FY27-W06 to W09."""
        ctx = self.ctx
        t = ctx.tables
        affected = {ctx.item_by_code[c]["id"] for c in FG if "CB-MAIN" in ctx.exploded[c]}
        lo, hi = WEEK_BY_ID["FY27-W06"].start, WEEK_BY_ID["FY27-W09"].end
        so = t["sales_order"].merge(t["order_for_item"], left_on="id", right_on="source_id").rename(columns={"target_id": "item"})
        so = so.merge(t["ordered_by"], left_on="id", right_on="source_id").rename(columns={"target_id": "cust"})
        so = so[so.item.isin(affected) & (so.requested_date >= lo) & (so.requested_date <= hi)]
        parent = {c["id"]: ctx.customer_by_key[c["parent_key"]]["id"] for c in ctx.customer_by_key.values() if c.get("parent_key")}
        so = so[so.cust.isin(parent)]
        val = (so.quantity * so.unit_price).groupby(so.cust.map(parent)).sum().sort_values(ascending=False)
        return [(k, round(float(v), 2)) for k, v in val.items()]

    def _kpis_targets(self):
        metrics = yaml.safe_load((REPO_ROOT / "ontology" / "metrics.yaml").read_text(encoding="utf-8"))["metrics"]
        for m in metrics:
            self.n["kpi"].append(dict(id=m["id"], name=m["name"], definition=m["definition"], unit=m["unit"],
                                      direction=m["direction"]))
        self.n["strategic_target"].append(dict(id="ST-FY27-EBITDA-PCT", name="FY27 EBITDA margin target",
                                               target_value=0.12, fiscal_year=2027))
        self.e["target_measured_by"].append(dict(source_id="ST-FY27-EBITDA-PCT", target_id="KPI-EBITDA-PCT"))


def build_plans(ctx: Context) -> None:
    PlanBuilder(ctx).build()


_ = FY27_MONTHS
