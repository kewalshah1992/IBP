"""Insights: the competency questions as ready-made analyses in the app.

Each insight is one competency question (validation/competency/CQ*.sql), so the app shows exactly the answers the
tests check. This module says how each answer is presented: its planning area, a one-line headline, and which
fields to show in which format. A role sees an insight only if it can see every ontology domain the question uses.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import yaml

from ..ontology import REPO_ROOT, load_ontology

AREAS = ["Supply risk", "Finance", "Demand and portfolio", "Decisions and value", "Data quality"]


def usd(x) -> str:
    x = float(x)
    sign, x = ("-" if x < 0 else ""), abs(x)
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if x >= div:
            return f"{sign}${x / div:,.{2 if div == 1e6 and x < 1e7 else 1}f}{unit}"
    return f"{sign}${x:,.0f}"


def pct(x, digits: int = 1) -> str:
    return f"{100 * float(x):.{digits}f}%"


def num(x, digits: int = 0) -> str:
    return f"{float(x):,.{digits}f}"


@dataclass
class Field:
    key: str
    label: str
    fmt: str  # usd, pct, pct100, int, units, hours, text, entity, entities, weeks, bars_usd, bars_pct, table, kv
    columns: list[tuple[str, str, str]] = field(default_factory=list)  # for tables and kv: (key, label, fmt)


@dataclass
class Insight:
    id: str
    area: str
    title: str
    tone: str  # risk, watch, info
    headline: Callable[[dict, Callable[[str], str]], str]
    fields: list[Field]
    attention: bool = False  # shown on the home page's "needs attention" list


F = Field
INSIGHTS: list[Insight] = [
    Insight("CQ01", "Supply risk", "Single-sourced parts with the widest reach", "risk",
            lambda a, n: f"{n(a['top_component'])} comes from one supplier, {n(a['top_supplier'])}, and goes into "
                         f"{a['finished_goods']} products with {usd(a['open_order_value_usd'])} of open orders.",
            [F("top_component", "Most exposed part", "entity"), F("top_supplier", "Its only supplier", "entity"),
             F("finished_goods", "Products using it", "int"), F("open_order_lines", "Open order lines", "int"),
             F("open_order_value_usd", "Open order value", "usd"),
             F("ranking", "Single-sourced parts by number of products", "table",
               [("component", "Part", "entity"), ("finished_goods", "Products using it", "int")])], attention=True),
    Insight("CQ02", "Supply risk", "Port of Long Beach closure", "risk",
            lambda a, n: f"A two-week closure delays {len(a['delayed_shipments'])} shipments and exposes "
                         f"{usd(a['open_order_value_exposed_usd'])} of customer orders; {usd(a['scenario_revenue_at_risk_usd'])} "
                         "of revenue is at risk.",
            [F("scenario_revenue_at_risk_usd", "Revenue at risk (scenario)", "usd"),
             F("scenario_margin_at_risk_usd", "Gross margin at risk (scenario)", "usd"),
             F("open_order_value_exposed_usd", "Customer orders exposed", "usd"), F("open_orders_exposed", "Order lines exposed", "int"),
             F("finished_goods", "Products affected", "int"), F("delayed_purchase_orders", "Purchase orders delayed", "int"),
             F("components", "Parts on delayed shipments", "entities"), F("delayed_shipments", "Delayed shipments", "entities")],
            attention=True),
    Insight("CQ03", "Supply risk", "Suppliers that share a parent company", "risk",
            lambda a, n: f"{n(a['parent'])} owns {len(a['children'])} of our tier-2 suppliers, which feed "
                         f"{len(a['tier1_fed'])} direct suppliers and {usd(a['open_po_value_usd'])} of open purchase orders.",
            [F("parent", "Parent company", "entity"), F("open_po_value_usd", "Open purchase orders exposed", "usd"),
             F("region", "Where the subsidiaries are", "entity"), F("children", "Subsidiaries (tier 2)", "entities"),
             F("tier1_fed", "Direct suppliers they feed", "entities"), F("items", "Parts affected", "entities")]),
    Insight("CQ04", "Decisions and value", "Air-freight expedite for control boards", "info",
            lambda a, n: f"{n(a['approved_by'])} approved air freight proposed by {n(a['proposed_by_agent'])}; it cost "
                         f"{usd(-a['chosen_ebitda_impact_usd'])} and protected {usd(a['net_value_usd'])} of net value.",
            [F("net_value_usd", "Net value delivered", "usd"), F("chosen_ebitda_impact_usd", "EBITDA cost of the option", "usd"),
             F("boards", "Boards flown", "units"), F("approved_by", "Approved by", "entity"),
             F("proposed_by_agent", "Proposed by", "entity"), F("action", "Agent action", "entity"),
             F("chosen_option", "Option chosen", "entity"), F("rejected_options", "Options rejected", "entities")]),
    Insight("CQ05", "Finance", "New steel tariff", "risk",
            lambda a, n: f"The new tariff on {n(a['commodity']).lower()} from {n(a['origin'])} adds "
                         f"{usd(a['total_impact_usd'])} of cost across {len(a['vietnam_steel_items'])} parts.",
            [F("total_impact_usd", "Cost impact", "usd"), F("tariff", "Tariff", "entity"), F("origin", "Origin", "entity"),
             F("commodity", "Commodity", "entity"), F("impact_by_family_usd", "Cost impact by product family", "bars_usd"),
             F("vietnam_steel_items", "Parts affected", "entities")], attention=True),
    Insight("CQ06", "Finance", "EBITDA gap to budget", "risk",
            lambda a, n: f"The consensus plan is {usd(a['ebitda_gap_usd'])} below budget EBITDA; "
                         f"{n(a['largest_family'])} accounts for most of it.",
            [F("ebitda_gap_usd", "Gap to budget EBITDA", "usd"), F("largest_family", "Largest contributor", "entity"),
             F("plan_version", "Plan", "entity"), F("by_family_usd", "Gap by product family", "bars_usd"),
             F("budget_minus_plan_by_line_usd", "Budget minus plan, by P&L line", "bars_usd")], attention=True),
    Insight("CQ07", "Finance", "Scenario P&L comparison", "info",
            lambda a, n: f"Consensus plan EBITDA is {usd(a['cons_fin']['PNL-EBITDA'])}; the port-strike scenario takes it to "
                         f"{usd(a['port_fin']['PNL-EBITDA'])} and the tariff scenario to {usd(a['tariff_fin']['PNL-EBITDA'])}.",
            [F("scenarios", "P&L by scenario", "scenario_table")]),
    Insight("CQ08", "Finance", "Why next quarter's margin changed", "info",
            lambda a, n: f"Next quarter's gross margin is {usd(a['q1_gm_change_usd'])} higher than last cycle's plan: a new price "
                         f"assumption, and steel cost up from {a['assumption_changed']['from_pct']:g}% to "
                         f"{a['assumption_changed']['to_pct']:g}%.",
            [F("q1_gm_change_usd", "Change in gross margin", "usd"), F("q1_gm_previous_usd", "Last cycle's plan", "usd"),
             F("q1_gm_current_usd", "This cycle's plan", "usd"), F("assumptions_added", "Assumptions added", "entities"),
             F("assumption_changed", "Assumption changed", "kv",
               [("previous", "Last cycle", "entity"), ("current", "This cycle", "entity"), ("from_pct", "From", "pct100"),
                ("to_pct", "To", "pct100")]),
             F("decisions", "Decisions behind the changes", "entities")]),
    Insight("CQ09", "Demand and portfolio", "New washer launch and phase-out stock", "watch",
            lambda a, n: f"{n(a['launch_item'])} will take {pct(a['transfer_rate'], 0)} of {n(a['phase_out_item'])}'s demand; "
                         f"{num(a['dc_on_hand_units'])} units sit in DCs against {num(a['forecast_until_phase_out_units'])} "
                         "forecast before phase-out.",
            [F("launch_item", "New product", "entity"), F("phase_out_item", "Product being phased out", "entity"),
             F("transfer_rate", "Demand transferred", "pct"), F("dc_on_hand_units", "Units in DCs", "units"),
             F("forecast_until_phase_out_units", "Forecast until phase-out", "units"), F("as_of_week", "Inventory as of", "text")]),
    Insight("CQ10", "Demand and portfolio", "Sales input bias by account", "watch",
            lambda a, n: f"{n(a['most_biased_account'])}'s sales inputs run {pct(a['bias_by_account'][a['most_biased_account']])} "
                         "above what was actually ordered.",
            [F("most_biased_account", "Most biased account", "entity"),
             F("bias_by_account", "Forecast bias by account (sales input vs orders)", "bars_pct")], attention=True),
    Insight("CQ11", "Supply risk", "Capacity overload before Black Friday", "risk",
            lambda a, n: f"{n(a['resource'])} is over capacity in {len(a['weeks_over'])} weeks, peaking at "
                         f"{pct(a['peak_utilization'])} ({num(a['hours_over'], 1)} hours over).",
            [F("peak_utilization", "Peak utilization", "pct"), F("hours_over", "Hours over capacity", "hours"),
             F("resource", "Resource", "entity"), F("site", "Plant", "entity"), F("weeks_over", "Weeks over capacity", "weeks"),
             F("gap", "Open gap", "entity"), F("products", "Products made on it", "entities")], attention=True),
    Insight("CQ12", "Data quality", "Master data conflicts across systems", "watch",
            lambda a, n: f"{len(a['duplicate_vendors'])} duplicate vendor records, {len(a['duplicate_crm_accounts'])} duplicate "
                         f"CRM accounts and {len(a['lead_time_conflicts'])} lead-time conflicts between the ERP and planning sheets.",
            [F("duplicate_vendors", "Duplicate vendor records (merged into)", "map_text"),
             F("duplicate_crm_accounts", "Duplicate CRM accounts (merged into)", "map_text"),
             F("lead_time_conflicts", "Lead-time conflicts", "table",
               [("supplier", "Supplier", "entity"), ("item", "Part", "entity"), ("erp_days", "ERP (days)", "int"),
                ("sheet_days", "Planning sheet (days)", "int")]),
             F("uom_conflict", "Unit-of-measure conflict", "kv",
               [("item", "Part", "entity"), ("supplier", "Supplier", "entity"), ("order_unit", "Ordered in", "text"),
                ("factor", "Units per order unit", "int")])], attention=True),
    Insight("CQ13", "Decisions and value", "Value delivered by agents", "info",
            lambda a, n: f"Agent actions delivered {usd(a['total_usd'])} this cycle; {usd(a['verified_usd'])} is verified by finance.",
            [F("total_usd", "Value delivered", "usd"), F("verified_usd", "Verified by finance", "usd"),
             F("entries", "Value ledger", "table",
               [("entry", "Entry", "text"), ("agent", "Agent", "entity"), ("action", "Action", "entity"), ("kpi", "KPI moved", "entity"),
                ("amount_usd", "Value", "usd"), ("autonomy", "Autonomy", "text"), ("verified", "Verified", "bool")])]),
    Insight("CQ14", "Decisions and value", "Where the plan's numbers come from", "info",
            lambda a, n: f"The consensus financial plan was produced by run {a['run']} from data snapshot {a['snapshot_tag']}, "
                         f"and is owned by {n(a['owner'])}.",
            [F("plan_version", "Plan", "entity"), F("run", "Produced by run", "entity"), F("snapshot_tag", "Data snapshot", "text"),
             F("cycle", "Planning cycle", "entity"), F("owner", "Owner", "entity"), F("derived_from", "Built from", "entities")]),
    Insight("CQ15", "Demand and portfolio", "Key accounts at risk from the port strike", "risk",
            lambda a, n: f"{n(a['ranking'][0]['account'])} has the most Presidents' Day orders at risk: "
                         f"{usd(a['ranking'][0]['open_order_value_usd'])}.",
            [F("ranking", "Open orders at risk by key account", "table",
               [("account", "Account", "entity"), ("open_order_value_usd", "Orders at risk", "usd")])], attention=True),
]
BY_ID = {i.id: i for i in INSIGHTS}
ATTENTION_ORDER = ["CQ02", "CQ06", "CQ11", "CQ15", "CQ01", "CQ05", "CQ10", "CQ12"]


def questions() -> dict[str, dict]:
    return {q["id"]: q for q in yaml.safe_load((REPO_ROOT / "spec" / "competency_questions.yaml").read_text(encoding="utf-8"))["questions"]}


def domains_needed() -> dict[str, set[str]]:
    domain = {c.name: c.domain for c in load_ontology().classes.values()}
    return {cq: {domain[u] for u in q["uses"]} for cq, q in questions().items()}


def visible(persona_domains: set[str]) -> list[str]:
    """The insights a role can see: those whose question uses only domains the role can see."""
    need = domains_needed()
    return [i.id for i in INSIGHTS if need[i.id] <= persona_domains]


def collect_ids(value) -> set[str]:
    """Every string that looks like a graph ID in an answer, so names can be looked up in one query."""
    out: set[str] = set()
    if isinstance(value, str):
        if "-" in value and value.split("-")[0].isupper():
            out.add(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            out |= collect_ids(k) | collect_ids(v)
    elif isinstance(value, list):
        for v in value:
            out |= collect_ids(v)
    return out


def render(insight: Insight, answer: dict, names: dict[str, tuple[str, str]]) -> dict:
    """An answer as display blocks the frontend draws: figures, entity lists, bars, tables and key-value lists."""

    def ent(i):
        name, kind = names.get(i, (i, None))
        return dict(id=i, name=name, kind=kind)

    def cell(v, fmt):
        if fmt == "entity":
            return dict(entity=ent(v))
        return dict(text=fmtv(v, fmt))

    def fmtv(v, fmt):
        if v is None:
            return "—"
        return {"usd": usd, "pct": pct, "pct100": lambda x: f"{float(x):g}%", "int": lambda x: f"{int(x):,}",
                "units": lambda x: f"{num(x)} units", "hours": lambda x: f"{num(x, 1)} hours",
                "bool": lambda x: "Yes" if x else "No"}.get(fmt, str)(v)

    blocks = []
    for f in insight.fields:
        if f.fmt == "scenario_table":
            pv = answer["plan_versions"]
            labels = {"por_fin": "Last cycle's plan", "cons_fin": "Consensus plan", "port_fin": "Port-strike scenario",
                      "tariff_fin": "Tariff scenario"}
            lines = [("PNL-REV", "Revenue"), ("PNL-COGS", "Cost of goods"), ("PNL-GM", "Gross margin"), ("PNL-EBITDA", "EBITDA")]
            blocks.append(dict(type="table", label=f.label, columns=["Plan"] + [x[1] for x in lines],
                               rows=[[dict(entity=dict(ent(pv[k]), name=labels[k]))] + [dict(text=usd(answer[k][line])) for line, _ in lines]
                                     for k in labels]))
            continue
        v = answer.get(f.key)
        if f.fmt in ("usd", "pct", "pct100", "int", "units", "hours", "text"):
            blocks.append(dict(type="figure", label=f.label, value=fmtv(v, f.fmt)))
        elif f.fmt == "entity":
            blocks.append(dict(type="figure", label=f.label, entity=ent(v)))
        elif f.fmt == "entities":
            blocks.append(dict(type="entities", label=f.label, items=[ent(x) for x in v]))
        elif f.fmt == "weeks":
            blocks.append(dict(type="figure", label=f.label, value=", ".join(v)))
        elif f.fmt in ("bars_usd", "bars_pct"):
            fn = usd if f.fmt == "bars_usd" else pct
            items = sorted(v.items(), key=lambda kv: -abs(kv[1]))
            blocks.append(dict(type="bars", label=f.label,
                               items=[dict(entity=ent(k), value=float(x), display=fn(x)) for k, x in items]))
        elif f.fmt == "map_text":
            blocks.append(dict(type="table", label=f.label, columns=["Kept as", "Duplicate record"],
                               rows=[[dict(entity=ent(k)), dict(text=x)] for k, x in v.items()]))
        elif f.fmt == "table":
            blocks.append(dict(type="table", label=f.label, columns=[c[1] for c in f.columns],
                               rows=[[cell(r.get(c[0]), c[2]) for c in f.columns] for r in v]))
        elif f.fmt == "kv":
            blocks.append(dict(type="kv", label=f.label, items=[dict(label=c[1], **cell(v.get(c[0]), c[2])) for c in f.columns]))
    figures = [b for b in blocks if b["type"] == "figure"]
    others = [b for b in blocks if b["type"] != "figure"]
    return dict(figures=figures, details=others)
