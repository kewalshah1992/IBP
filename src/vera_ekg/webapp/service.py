"""What the app's screens need, computed from the access layer for the signed-in role.

Nothing here bypasses the access policy: entity, traversal and metric calls go through EKG for the role, and an
insight is only computed for a role that can see every domain its question uses.
"""

from __future__ import annotations

import threading
from functools import cached_property

import yaml

from ..access import AccessDenied, open_ekg
from ..access.ekg import EKG, POLICY
from ..validation.competency import run_all
from . import insights as ins
from . import views
from .insights import pct, usd

CONSENSUS_FIN, LAST_CYCLE_FIN, CONSENSUS_SUP = "PV-FY26M12-CONS-FIN", "PV-FY26M11-POR-FIN", "PV-FY26M12-CONS-SUP"
QUARTERS = {"FY27-Q1": ["FY27-M01", "FY27-M02", "FY27-M03"], "FY27-Q2": ["FY27-M04", "FY27-M05", "FY27-M06"],
            "FY27-Q3": ["FY27-M07", "FY27-M08", "FY27-M09"], "FY27-Q4": ["FY27-M10", "FY27-M11", "FY27-M12"]}
ROLE_LABELS = {"executive": "Executive", "fpa": "FP&A", "demand_planner": "Demand planner", "supply_planner": "Supply planner",
               "sourcing": "Sourcing", "sales": "Sales", "data_steward": "Data steward"}
UNIT_FMT = {"USD": usd, "ratio": pct, "days": lambda x: f"{x:,.1f} days"}


class Forbidden(Exception):
    pass


def display_name(name: str | None) -> str | None:
    """Names some systems keep in capitals ('MAIN CONTROL BOARD') shown the way people write them."""
    if name and name.isupper() and len(name) > 4:
        small = {"And", "Of", "For", "With"}
        words = [w.capitalize() for w in name.split()]
        return " ".join(w.lower() if w in small and k else w for k, w in enumerate(words)).replace("Lcd", "LCD").replace("Led", "LED")
    return name


class Workspace:
    """One per running app: a connection per role, plus answers and names shared by all roles."""

    def __init__(self, cat=None):
        self.cat = cat
        self.policy = yaml.safe_load(POLICY.read_text(encoding="utf-8"))["personas"]
        self._ekg: dict[str, EKG] = {}
        self._cache: dict[tuple, dict] = {}
        # The DuckDB connections refuse a second call while one is running (they don't wait), and requests run on
        # several threads alongside the startup warm-up, so every use of the warehouse takes this lock.
        self.lock = threading.RLock()

    def ekg(self, persona: str) -> EKG:
        if persona not in self.policy:
            raise KeyError(f"unknown role {persona!r}")
        if persona not in self._ekg:
            self._ekg[persona] = open_ekg(self.cat, persona=persona)
        return self._ekg[persona]

    @cached_property
    def system(self) -> EKG:
        return open_ekg(self.cat)

    @cached_property
    def answers(self) -> dict[str, dict]:
        return run_all(self.system.con)

    def names(self, ids) -> dict[str, tuple[str, str]]:
        ids = sorted(set(ids))
        if not ids:
            return {}
        rows = self.system.con.execute("SELECT id, name, label FROM graph.node WHERE id IN (SELECT unnest(?))", [ids]).fetchall()
        return {i: (display_name(n) or i, lb) for i, n, lb in rows}

    def name(self, i: str) -> str:
        return self.names([i]).get(i, (i, None))[0]

    # ------------------------------------------------------------------ sign-in and shell
    def people(self) -> list[dict]:
        names = self.system.con.execute("SELECT id, name, persona, function FROM graph.person").fetchall()
        person = {i: dict(id=i, name=n, title=t, function=f) for i, n, t, f in names}
        return [dict(role=r, role_label=ROLE_LABELS.get(r, r.replace("_", " ").capitalize()),
                     description=v["description"], person=person.get(v.get("person"), {}))
                for r, v in self.policy.items()]

    def me(self, persona: str) -> dict:
        e = self.ekg(persona)
        p = next(x for x in self.people() if x["role"] == persona)
        cycle = e.con.execute("""SELECT id, cycle_month, status, data_snapshot_tag FROM graph.planning_cycle
                                 WHERE status = 'in_progress'""").fetchone()
        d = set(e.domains)
        features = dict(simulate=bool({"supply", "product"} <= d and ({"network"} <= d or {"supplier"} <= d)),
                        reveal={"supplier", "product"} <= d)
        return dict(p, domains=sorted(e.domains), insights=ins.visible(e.domains), features=features,
                    cycle=dict(id=cycle[0], month=cycle[1], status=cycle[2], snapshot=cycle[3]),
                    company="Halvern Home Appliances")

    # ------------------------------------------------------------------ control tower, simulator, reveal
    def _cached(self, key: tuple, build):
        with self.lock:
            if key not in self._cache:
                self._cache[key] = build()
            return self._cache[key]

    def tower(self, persona: str) -> dict:
        return self._cached(("tower", persona), lambda: views.control_tower(self.ekg(persona), self.name))

    def sim_events(self, persona: str) -> dict:
        return self._cached(("events", persona), lambda: views.events(self.ekg(persona), self.name))

    def simulate(self, persona: str, kind: str, target: str, start: str) -> dict:
        return self._cached(("sim", persona, kind, target, start),
                            lambda: views.simulate(self.ekg(persona), self.name, kind, target, start))

    def reveal(self, persona: str) -> dict:
        return self._cached(("reveal", persona), lambda: views.reveal(self.ekg(persona), self.name))

    # ------------------------------------------------------------------ home
    def home(self, persona: str) -> dict:
        e = self.ekg(persona)
        visible = ins.visible(e.domains)
        attention = [self._card(cq) for cq in ins.ATTENTION_ORDER if cq in visible]
        return dict(kpis=self._kpis(e), attention=attention[:6], cycle=self._cycle(e),
                    insight_count=len(visible), metrics_missing=[m["name"] for m in e.list_metrics() if not m["available"]])

    def _cycle(self, e: EKG) -> dict:
        rows = e.con.execute("""SELECT s.name, s.scenario_type, v.id, v.plan_type, v.status
                                FROM versions() x JOIN graph.scenario s ON s.id = x.scenario_id
                                JOIN graph.plan_version v ON v.id = x.plan_version_id
                                WHERE x.cycle_id = current_cycle() ORDER BY s.scenario_type, v.plan_type""").fetchall()
        scenarios: dict[str, dict] = {}
        for name, stype, vid, ptype, status in rows:
            s = scenarios.setdefault(name, dict(name=name, type=stype, plans=[]))
            s["plans"].append(dict(id=vid, type=ptype, status=status))
        return dict(scenarios=list(scenarios.values()))

    def _kpis(self, e: EKG) -> list[dict]:
        cards = []

        def add(metric_id, build):
            if metric_id not in {m["id"] for m in e.list_metrics() if m["available"]}:
                return
            try:
                cards.append(dict(metric=metric_id, **build()))
            except (AccessDenied, ValueError, LookupError, IndexError):
                pass

        def plan_vs(metric_id, label, base, base_label, better="up"):
            def build():
                rows = {r["plan_version_id"]: r["value"] for r in e.get_metrics(
                    metric_id, by=["plan_version_id"], where={"plan_version_id": [CONSENSUS_FIN, base]})["rows"]}
                cur, ref = rows[CONSENSUS_FIN], rows[base]
                fmt = usd if "PCT" not in metric_id else pct
                delta = cur - ref
                good = (delta >= 0) == (better == "up")
                shown = f"{100 * delta:+.1f} pts" if "PCT" in metric_id else ("+" if delta >= 0 else "") + usd(delta)
                return dict(label=label, value=fmt(cur), delta=f"{shown} vs {base_label}",
                            tone="good" if good else "bad", source=f"Plan {CONSENSUS_FIN} · {base}")
            return build

        add("KPI-REVENUE", plan_vs("KPI-REVENUE", "Revenue, FY27 plan", "BUDGET", "budget"))
        add("KPI-EBITDA", plan_vs("KPI-EBITDA", "EBITDA, FY27 plan", "BUDGET", "budget"))
        add("KPI-GM-PCT", plan_vs("KPI-GM-PCT", "Gross margin, FY27 plan", LAST_CYCLE_FIN, "last cycle"))

        def fill():
            weeks = [r["fiscal_week"] for r in e.get_metrics("KPI-FILL-RATE", by=["fiscal_week"])["rows"]][-13:]
            v = e.get_metrics("KPI-FILL-RATE", where={"fiscal_week": weeks})["rows"][0]["value"]
            return dict(label="Fill rate, last 13 weeks", value=pct(v), delta="target 95%", tone="good" if v >= 0.95 else "bad",
                        source=f"Demand history {weeks[0]} to {weeks[-1]}")

        def acc():
            rows = e.get_metrics("KPI-FCST-ACC", by=["plan_version_id"])["rows"]
            last, prev = rows[-1], rows[-2]
            d = last["value"] - prev["value"]
            return dict(label="Forecast accuracy, last closed cycle", value=pct(last["value"]),
                        delta=("+" if d >= 0 else "") + f"{100 * d:.1f} pts vs prior cycle", tone="good" if d >= 0 else "bad",
                        source=f"Plan {last['plan_version_id']} vs orders")

        def inv():
            v = e.get_metrics("KPI-INV-DAYS")["rows"][0]["value"]
            return dict(label="Inventory days of supply", value=f"{v:,.1f} days", delta="next 13 weeks of demand", tone="neutral",
                        source="Latest inventory snapshot vs consensus demand plan")

        def cap():
            rows = e.get_metrics("KPI-CAP-UTIL", by=["resource_id", "fiscal_week"], where={"plan_version_id": CONSENSUS_SUP})["rows"]
            peak = max(rows, key=lambda r: r["value"])
            return dict(label="Peak capacity utilization", value=pct(peak["value"]),
                        delta=f"{self.name(peak['resource_id'])}, {peak['fiscal_week']}", tone="bad" if peak["value"] > 1 else "good",
                        source=f"Plan {CONSENSUS_SUP}")

        add("KPI-FILL-RATE", fill)
        add("KPI-FCST-ACC", acc)
        add("KPI-INV-DAYS", inv)
        add("KPI-CAP-UTIL", cap)
        return cards

    # ------------------------------------------------------------------ insights
    def _card(self, cq: str) -> dict:
        i = ins.BY_ID[cq]
        return dict(id=cq, area=i.area, title=i.title, tone=i.tone, headline=i.headline(self.answers[cq], self.name))

    def insights(self, persona: str) -> dict:
        visible = ins.visible(self.ekg(persona).domains)
        qs = ins.questions()
        groups = []
        for area in ins.AREAS:
            items = [dict(self._card(cq), question=qs[cq]["question"]) for cq in visible if ins.BY_ID[cq].area == area]
            if items:
                groups.append(dict(area=area, items=items))
        return dict(groups=groups, total=len(visible))

    def insight(self, persona: str, cq: str) -> dict:
        if cq not in ins.BY_ID:
            raise KeyError(cq)
        if cq not in ins.visible(self.ekg(persona).domains):
            raise Forbidden(cq)
        i, a, q = ins.BY_ID[cq], self.answers[cq], ins.questions()[cq]
        body = ins.render(i, a, self.names(ins.collect_ids(a)))
        return dict(self._card(cq), question=q["question"], for_roles=q["roles"], **body,
                    source=dict(query=f"validation/competency/{cq}.sql", snapshot=self.system.as_of["snapshot_tag"],
                                cycle=self.system.as_of["cycle"], validated=True))

    # ------------------------------------------------------------------ explore
    def search(self, persona: str, q: str) -> dict:
        return self.ekg(persona).find_entity(q, limit=10)

    def entity(self, persona: str, entity_id: str) -> dict:
        e = self.ekg(persona)
        info = e.get_entity(entity_id)
        t = e.traverse(entity_id, hops=1, direction="both", limit=400)
        groups: dict[tuple[str, str, str], list] = {}
        for x in t["entities"]:
            step = x["path"][1]
            outward = step.startswith("-[")
            edge = step.strip("-<>[]")
            groups.setdefault((edge, "out" if outward else "in", x["label"]), []).append(
                dict(id=x["id"], name=display_name(x["name"]) or x["id"]))
        connections = [dict(edge=k[0], direction=k[1], kind=k[2], count=len(v), items=v[:12])
                       for k, v in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
        # a small neighborhood picture: up to 5 neighbors per connection type, the rest folded into one box
        title = display_name(info["properties"].get("name")) or entity_id
        nodes = [dict(id=entity_id, label=title, kind=info["label"], center=True)]
        edges = []
        for c in connections:
            for it in c["items"][:5]:
                nodes.append(dict(id=it["id"], label=it["name"], kind=c["kind"]))
                src, dst = (entity_id, it["id"]) if c["direction"] == "out" else (it["id"], entity_id)
                edges.append(dict(source=src, target=dst, label=c["edge"].replace("_", " ").lower()))
            if c["count"] > 5:
                more = f"more:{c['edge']}:{c['direction']}:{c['kind']}"
                nodes.append(dict(id=more, label=f"+{c['count'] - 5} more", kind="More"))
                src, dst = (entity_id, more) if c["direction"] == "out" else (more, entity_id)
                edges.append(dict(source=src, target=dst, label=c["edge"].replace("_", " ").lower()))
        seen, uniq = set(), []
        for n in nodes:
            if n["id"] not in seen:
                seen.add(n["id"])
                uniq.append(n)
        related = [self._card(cq) for cq in ins.visible(e.domains) if entity_id in ins.collect_ids(self.answers[cq])]
        return dict(info, title=title, connections=connections, graph=dict(nodes=uniq, edges=edges), insights=related)

    # ------------------------------------------------------------------ metrics and plans
    def metrics(self, persona: str) -> list[dict]:
        return self.ekg(persona).list_metrics()

    def plans(self, persona: str) -> list[dict]:
        e = self.ekg(persona)
        rows = e.con.execute("""SELECT x.plan_version_id, x.plan_type, x.cycle_id, x.cycle_month, s.name, v.status
                                FROM versions() x JOIN graph.scenario s ON s.id = x.scenario_id
                                JOIN graph.plan_version v ON v.id = x.plan_version_id
                                ORDER BY x.cycle_month DESC, s.name, x.plan_type""").fetchall()
        return [dict(id=i, type=t, cycle=c, month=m, scenario=s, status=st) for i, t, c, m, s, st in rows]

    def metric(self, persona: str, metric_id: str, by: str | None, plan: str | None, period: str | None) -> dict:
        e = self.ekg(persona)
        meta = next((m for m in e.list_metrics() if m["id"] == metric_id), None)
        if meta is None:
            raise Forbidden(metric_id)
        if not meta["available"]:
            return dict(metric=meta, rows=[], total=None)
        where: dict = {}
        dims = meta["dimensions"]
        if "plan_version_id" in dims:
            if plan:
                where["plan_version_id"] = plan
            elif by != "plan_version_id":
                by = "plan_version_id"
        if period in QUARTERS and "fiscal_month" in dims:
            where["fiscal_month"] = QUARTERS[period]
        fmt = UNIT_FMT.get(meta["unit"], lambda x: f"{x:,.2f}")
        res = e.get_metrics(metric_id, by=[by] if by else [], where=where)
        total = e.get_metrics(metric_id, where=where)["rows"][0]["value"] if "plan_version_id" in where or "plan_version_id" not in dims else None
        names = self.names(r[by] for r in res["rows"] if by and isinstance(r[by], str)) if by else {}
        rows = [dict(key=r.get(by), name=names.get(r.get(by), (r.get(by), None))[0] if by else "Total",
                     value=r["value"], display=fmt(r["value"]) if r["value"] is not None else "—") for r in res["rows"]]
        return dict(metric=meta, by=by, where=where, rows=rows, total=fmt(total) if total is not None else None,
                    lineage=res["lineage"], as_of=res["as_of"])

    def compare(self, persona: str, metric_id: str, base: str, compare: str, period: str | None) -> dict:
        e = self.ekg(persona)
        where = {"fiscal_month": QUARTERS[period]} if period in QUARTERS else {}
        x = e.explain_change(metric_id, base, compare, where=where)
        fmt = usd if x["unit"] == "USD" else pct
        fam = dict(e.con.execute("SELECT id, name FROM graph.product_family").fetchall())
        lines = dict(e.con.execute("SELECT id, name FROM graph.pnl_line").fetchall())
        is_ratio = x["unit"] != "USD"
        for dec in x["drivers"]["decisions"]:
            dec["approved_by"] = [dict(id=p, name=self.name(p)) for p in dec["approved_by"] or []]
        return dict(
            metric=metric_id, name=x["name"], base=base, compare=compare, period=period or "FY27",
            base_value=fmt(x["base_value"]), compare_value=fmt(x["compare_value"]),
            change=(f"{100 * x['change']:+.1f} pts" if is_ratio else ("+" if x["change"] >= 0 else "") + usd(x["change"])),
            contributions=[dict(name=fam.get(c["product_family_id"], c["product_family_id"]),
                                value=c["numerator_change"], display=usd(c["numerator_change"])) for c in x["contributions"]],
            pnl_lines=[dict(name=lines.get(r["pnl_line_id"], r["pnl_line_id"]), value=r["change"], display=usd(r["change"]))
                       for r in x["pnl_lines"] if r["change"] and abs(r["change"]) >= 1],
            drivers=x["drivers"], lineage=x["lineage"])
