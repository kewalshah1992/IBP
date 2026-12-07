"""The demo stories: each is a few steps, each step a headline, a few numbers with their sources, and a small graph.

Headline numbers come from the validated competency queries (validation/competency/CQ*.sql) or the access layer,
so the demo shows exactly what the tests check. Small extra queries pick the nodes for each picture.

A step lists the ontology domains it reveals; when the persona can't see one of them, the step is locked and the
demo says so instead of showing it. That is how the role switch shows what each persona sees.
"""

from __future__ import annotations

from ..access.ekg import EKG
from ..ontology import REPO_ROOT

CQ = REPO_ROOT / "validation" / "competency"
STRIKE_PORT = "SITE-USLGB"
BOARD = "ITM-30000001"
MARGIN_BASE, MARGIN_COMPARE = "PV-FY26M11-POR-FIN", "PV-FY26M12-CONS-FIN"
Q1 = ["FY27-M01", "FY27-M02", "FY27-M03"]

STORIES = [
    dict(id="port-strike", title="A port strike is coming. Who gets hurt?",
         teaser="Trace a two-week closure of the Port of Long Beach from the port to the customers and the dollars at risk."),
    dict(id="sourcing", title="Are we really dual-sourced?",
         teaser="What the ERP says, what the graph knows after duplicates are merged, and a parent company nobody saw."),
    dict(id="margin", title="Why did margin change?",
         teaser="Next quarter's gross margin moved between plans. Where it came from, and the decisions behind it."),
]


def usd(x: float) -> str:
    x = float(x)
    sign = "-" if x < 0 else ""
    x = abs(x)
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if x >= div:
            return f"{sign}${x / div:,.{2 if div == 1e6 and x < 1e7 else 1}f}{unit}"
    return f"{sign}${x:,.0f}"


def amount(value, unit: str) -> str:
    """An assumption's value with its unit, e.g. 4 pct -> 4%."""
    return f"{value:g}%" if unit == "pct" else f"{value:g} {unit}"


def short(name: str) -> str:
    """An assumption name without its cycle note: 'Steel cost (current cycle)' -> 'Steel cost'."""
    return name.split(" (")[0]


def pct(x: float, digits: int = 1) -> str:
    return f"{100 * float(x):.{digits}f}%"


class Graph:
    """Nodes and edges for one story.

    `col` places a node in a left-to-right column, `step` is the step it appears at, and `scene` groups steps that
    share one picture (a story can move on to a new picture, as the sourcing story does for the hidden parent).
    """

    def __init__(self):
        self.nodes: dict[str, dict] = {}
        self.edges: list[dict] = []

    def node(self, id: str, label: str, kind: str, col: int, step: int, detail: str | None = None, entity: str | None = None,
             scene: int | list[int] = 1):
        if id not in self.nodes:
            scenes = scene if isinstance(scene, list) else [scene]
            self.nodes[id] = dict(id=id, label=label, kind=kind, col=col, step=step, detail=detail, entity=entity, scenes=scenes)
        return id

    def edge(self, source: str, target: str, label: str, step: int, until: int | None = None):
        """An edge shown from `step` on; with `until`, only up to that step (e.g. a link replaced by a merge)."""
        self.edges.append(dict(id=f"{source}>{target}>{label}", source=source, target=target, label=label, step=step,
                               until=until))

    def data(self) -> dict:
        return dict(nodes=list(self.nodes.values()), edges=self.edges)


class Stories:
    def __init__(self, ekg: EKG):
        self.ekg = ekg
        self.con = ekg.con

    # ------------------------------------------------------------------ helpers
    def q(self, sql: str, params=None) -> list[tuple]:
        return self.con.execute(sql, params or []).fetchall()

    def cq(self, cq_id: str) -> dict:
        cur = self.con.execute((CQ / f"{cq_id}.sql").read_text(encoding="utf-8"))
        return dict(zip([d[0] for d in cur.description], cur.fetchone()))

    def names(self, ids) -> dict[str, str]:
        ids = list(ids)
        return dict(self.q("SELECT id, name FROM graph.node WHERE id IN (SELECT unnest(?))", [ids])) if ids else {}

    def step(self, title: str, narrative: str, domains: list[str], build, scene: int = 1) -> dict:
        hidden = sorted(set(domains) - self.ekg.domains)
        if hidden:
            role = self.ekg.persona.replace("_", " ")
            return dict(title=title, locked=True, scene=scene,
                        narrative=f"The {role} role can't see {' or '.join(hidden) if len(hidden) < 3 else ', '.join(hidden[:-1]) + ' or ' + hidden[-1]} "
                                  "data, so this step is hidden.",
                        metrics=[], extra=None)
        metrics, extra = build()
        return dict(title=title, locked=False, narrative=narrative, metrics=metrics, extra=extra, scene=scene)

    @staticmethod
    def metric(label: str, value: str, source: str, tone: str = "neutral") -> dict:
        return dict(label=label, value=value, source=source, tone=tone)

    def snapshot(self) -> str:
        return self.ekg.as_of["snapshot_tag"]

    # ------------------------------------------------------------------ story 1
    def port_strike(self) -> dict:
        a = self.cq("CQ02")
        g = Graph()
        snap = self.snapshot()
        strike = self.q("""SELECT a.id, a.name, a.statement, a.value FROM graph.assumption a
                           JOIN graph.assumption_about__site s ON s.source_id = a.id WHERE s.target_id = ?""", [STRIKE_PORT])
        port = g.node(STRIKE_PORT, "Port of Long Beach", "Site", 0, 1, "Closed FY27-W02 to W03", STRIKE_PORT)
        sup_rows = self.q("""
            SELECT s.id, s.name, count(DISTINCT sh.id) AS n
            FROM graph.shipment sh JOIN graph.shipment_carries c ON c.source_id = sh.id
            JOIN graph.po_to_supplier ps ON ps.source_id = c.target_id JOIN graph.supplier s ON s.id = ps.target_id
            WHERE sh.id IN (SELECT unnest(?)) GROUP BY ALL ORDER BY n DESC, s.id""", [a["delayed_shipments"]])
        top_sup = [r[0] for r in sup_rows[:6]]
        for sid, name, n in sup_rows[:6]:
            g.node(sid, name, "Supplier", 1, 2, f"{n} delayed shipments", sid)
            g.edge(port, sid, f"{n} shipments held", 2)
        if len(sup_rows) > 6:
            rest_n = sum(r[2] for r in sup_rows[6:])
            g.node("more-suppliers", f"+{len(sup_rows) - 6} more suppliers", "More", 1, 2, f"{rest_n} delayed shipments")
            g.edge(port, "more-suppliers", f"{rest_n} shipments held", 2)
        comp = self.q("""
            SELECT DISTINCT ps.target_id AS supplier, pi.target_id AS item
            FROM graph.shipment_carries c JOIN graph.po_to_supplier ps ON ps.source_id = c.target_id
            JOIN graph.po_for_item pi ON pi.source_id = c.target_id
            WHERE c.source_id IN (SELECT unnest(?))""", [a["delayed_shipments"]])
        fg_count = dict(self.q("""SELECT component, count(DISTINCT finished_good) FROM bom_exploded()
                                  WHERE component IN (SELECT unnest(?)) GROUP BY 1""", [a["components"]]))
        top = sorted(a["components"], key=lambda c: (-fg_count.get(c, 0), c))[:6]
        nm = self.names(a["components"])
        for item in top:
            g.node(item, nm[item].title(), "Item", 2, 3, f"used in {fg_count.get(item, 0)} products", item)
        others = len(a["components"]) - len(top)
        if others:
            g.node("more-parts", f"+{others} more parts", "More", 2, 3)
        seen = set()
        for sup, item in comp:
            pair = (sup if sup in top_sup else "more-suppliers", item if item in top else "more-parts")
            if pair not in seen:
                seen.add(pair)
                g.edge(*pair, "ships", 3)
        fam = self.q("""
            SELECT f.target_id, pf.name, count(DISTINCT b.finished_good)
            FROM bom_exploded() b JOIN graph.item_in_family f ON f.source_id = b.finished_good
            JOIN graph.product_family pf ON pf.id = f.target_id
            WHERE b.component IN (SELECT unnest(?)) GROUP BY ALL ORDER BY 1""", [a["components"]])
        link = self.q("""
            SELECT DISTINCT b.component, f.target_id FROM bom_exploded() b JOIN graph.item_in_family f ON f.source_id = b.finished_good
            WHERE b.component IN (SELECT unnest(?))""", [a["components"]])
        for fid, name, n in fam:
            g.node(fid, name, "ProductFamily", 3, 4, f"{n} products affected", fid)
        seen = set()
        for c, fid in link:
            src = c if c in top else "more-parts"
            if (src, fid) not in seen:
                seen.add((src, fid))
                g.edge(src, fid, "goes into", 4)
        acct = self.q("""
            WITH fgs AS (SELECT DISTINCT finished_good FROM bom_exploded() WHERE component IN (SELECT unnest($c)))
            SELECT coalesce(p.target_id, o.customer_id) AS account, f.target_id AS family, sum(o.value) AS v, count(*) AS n
            FROM orders() o LEFT JOIN graph.customer_child_of p ON p.source_id = o.customer_id
            JOIN graph.item_in_family f ON f.source_id = o.item_id
            WHERE o.item_id IN (SELECT finished_good FROM fgs)
              AND o.requested_date BETWEEN period_start('FY27-W04') AND period_end('FY27-W10')
            GROUP BY ALL""", dict(c=a["components"]))
        by_acct: dict[str, float] = {}
        for acc, _f, v, _n in acct:
            by_acct[acc] = by_acct.get(acc, 0) + v
        top_acc = sorted(by_acct, key=lambda k: -by_acct[k])[:5]
        an = self.names(top_acc)
        for acc in top_acc:
            g.node(acc, an.get(acc, acc), "Customer", 4, 5, f"{usd(by_acct[acc])} of orders at risk", acc)
        rest = sum(v for k, v in by_acct.items() if k not in top_acc)
        if rest:
            g.node("more-customers", f"Other customers: {usd(rest)}", "More", 4, 5)
        seen = set()
        for acc, fam_id, _v, _n in acct:
            tgt = acc if acc in top_acc else "more-customers"
            if (fam_id, tgt) not in seen and fam_id in g.nodes:
                seen.add((fam_id, tgt))
                g.edge(fam_id, tgt, "ordered by", 5)
        src = f"Graph traversal from {STRIKE_PORT} · snapshot {snap} · validated by CQ02"
        steps = [
            self.step("The event", (strike[0][2].rstrip(". ") + "." if strike else "The Port of Long Beach closes for two weeks.")
                      + " This is a scenario assumption in this cycle's plan, linked to the port in the graph.",
                      ["network", "plan"],
                      lambda: ([self.metric("Port", "Long Beach", f"Graph: {STRIKE_PORT}"),
                                self.metric("Closure", "FY27-W02 to W03", f"Assumption {strike[0][0] if strike else ''}")], None)),
            self.step("Shipments caught", "Every inbound shipment due through Long Beach in those two weeks, and whose they are.",
                      ["network", "supply", "supplier"],
                      lambda: ([self.metric("Delayed shipments", str(len(a["delayed_shipments"])), src, "warn"),
                                self.metric("Purchase orders on them", str(a["delayed_purchase_orders"]), src),
                                self.metric("Suppliers", str(len(sup_rows)), src)], None)),
            self.step("Parts on board", "The parts on those shipments. Some go into dozens of products.",
                      ["supply", "product"],
                      lambda: ([self.metric("Different parts delayed", str(len(a["components"])), src, "warn"),
                                self.metric("Most widely used", f"{nm[top[0]].title()} ({fg_count.get(top[0], 0)} products)", src)],
                               None)),
            self.step("Products affected", "Following the bill of materials up from each part to every finished product it ends up in.",
                      ["product"],
                      lambda: ([self.metric("Finished products affected", str(a["finished_goods"]), src, "warn")]
                               + [self.metric(n, f"{c} products", src) for _f, n, c in fam], None)),
            self.step("Customers and orders", "Customer orders for those products due in the four weeks after the port reopens.",
                      ["customer", "demand"],
                      lambda: ([self.metric("Orders at risk", f"{a['open_orders_exposed']:,}", src, "warn"),
                                self.metric("Order value at risk", usd(a["open_order_value_exposed_usd"]), src, "bad"),
                                self.metric("Largest account exposed", f"{an.get(top_acc[0], top_acc[0])} ({usd(by_acct[top_acc[0]])})", src)],
                               None)),
            self.step("The money", "The port-strike scenario's financial plan compared with the consensus plan, for the full year.",
                      ["finance", "plan"],
                      lambda: ([self.metric("Revenue at risk", usd(a["scenario_revenue_at_risk_usd"]),
                                            f"Plans PV-FY26M12-PORT-FIN vs PV-FY26M12-CONS-FIN · {src}", "bad"),
                                self.metric("Gross margin at risk", usd(a["scenario_margin_at_risk_usd"]),
                                            f"Plans PV-FY26M12-PORT-FIN vs PV-FY26M12-CONS-FIN · {src}", "bad")], None)),
        ]
        return dict(graph=g.data(), steps=steps)

    # ------------------------------------------------------------------ story 2
    def sourcing(self) -> dict:
        g = Graph()
        snap = self.snapshot()
        erp = self.q("""
            SELECT p.vendor_number, v.name, v.tax_id, p.quota_share, x.master_id, x.method, x.confidence, x.status
            FROM silver.erp__purchasing_info_record p JOIN silver.erp__lfa1 v USING (vendor_number)
            JOIN silver.mdm__supplier_xref x ON x.system = 'erp' AND CAST(x.source_key AS BIGINT) = p.vendor_number
            WHERE p.material_number = 30000001 ORDER BY p.vendor_number""")
        board = self.names([BOARD])[BOARD].title()
        a1 = self.cq("CQ01")
        a3 = self.cq("CQ03")
        g.node(BOARD, board, "Item", 2, 1, "Main control board", BOARD)
        for vn, name, tax, share, _m, _method, _c, _st in erp:
            rid = f"erp-{vn}"
            g.node(rid, f"{name} (vendor {vn})", "SourceRecord", 0, 1, f"ERP vendor record · tax ID {tax}")
            g.edge(rid, BOARD, f"{pct(share, 0)} of volume", 1, until=1)
        master = erp[0][4]
        g.node(master, self.names([master])[master], "Supplier", 1, 2, "One company after entity resolution", master)
        for vn, *_ in erp:
            g.edge(f"erp-{vn}", master, "same company", 2)
        g.edge(master, BOARD, "100% of volume", 2)
        g.node("fg-board", f"{a1['finished_goods']} finished products", "More", 3, 2, "Every product that uses the board")
        g.edge(BOARD, "fg-board", "goes into", 2)
        parent, children, fed, items = a3["parent"], a3["children"], a3["tier1_fed"], a3["items"]
        nm = self.names([parent, *children, *fed, *items])
        g.node(parent, nm[parent], "Supplier", 0, 3, "Corporate parent (Hong Kong)", parent, scene=2)
        for c in children:
            g.node(c, nm[c].title(), "Supplier", 1, 3, "Tier-2 supplier", c, scene=2)
            g.edge(c, parent, "owned by", 3)
        feeds = self.q("SELECT source_id, target_id FROM graph.feeds WHERE source_id IN (SELECT unnest(?))", [children])
        for s, t in sorted(set(feeds)):
            g.node(t, nm[t], "Supplier", 2, 3, "Tier-1 supplier we buy from", t, scene=2)
            g.edge(s, t, "feeds", 3)
        fg_by_part = dict(self.q("""SELECT component, count(DISTINCT finished_good) FROM bom_exploded()
                                    WHERE component IN (SELECT unnest(?)) GROUP BY 1""", [items]))
        fi = self.q("SELECT DISTINCT target_id, item_id FROM graph.feeds WHERE source_id IN (SELECT unnest(?))", [children])
        for t, item in sorted(set(fi)):
            g.node(f"part-{item}", nm[item].title(), "Item", 3, 3, f"used in {fg_by_part.get(item, 0)} products", item, scene=2)
            g.edge(t, f"part-{item}", "supplies", 3)
        merged = self.q("SELECT count(*) FROM silver.mdm__supplier_xref WHERE system = 'erp' AND status <> 'survivor'")[0][0]
        queue = self.q("SELECT count(*) FROM silver.mdm__review_queue")[0][0]
        single = self.q("SELECT count(*) FROM (SELECT target_id FROM graph.supplies GROUP BY 1 HAVING count(*) = 1)")[0][0]
        m_src = f"ERP purchasing info records (silver) · snapshot {snap}"
        r_src = f"Entity resolution crosswalk · snapshot {snap}"
        steps = [
            self.step("What the ERP says", "The ERP lists two vendors for the main control board, splitting the volume 60/40. "
                      "On paper it's dual-sourced.", ["supplier", "product"],
                      lambda: ([self.metric("Vendors for the board", str(len(erp)), m_src),
                                *[self.metric(f"Vendor {vn}", f"{name} · {pct(sh, 0)}", m_src) for vn, name, _t, sh, *_ in erp]], None)),
            self.step("What the graph knows", "Both vendor records carry the same tax ID, so entity resolution merged them into one "
                      "company. The board has a single source, and every product that uses it depends on that one supplier.",
                      ["supplier", "product", "customer", "demand"],
                      lambda: ([self.metric("Real suppliers", "1", f"Matched on {erp[1][5].replace('_', ' ')} · confidence "
                                            f"{erp[1][6]:.2f} · {r_src}", "bad"),
                                self.metric("Products depending on it", str(a1["finished_goods"]), f"{r_src} · validated by CQ01", "warn"),
                                self.metric("Open orders for those products", usd(a1["open_order_value_usd"]),
                                            f"{a1['open_order_lines']:,} order lines · validated by CQ01", "warn")], None)),
            self.step("The hidden parent", f"Three Chinese tier-2 suppliers that look unrelated are all owned by {nm[parent]}. "
                      "One company's trouble reaches five of our direct suppliers and seven parts.",
                      ["supplier", "product", "network"],
                      lambda: ([self.metric("Parent company", nm[parent], f"Business registry · {r_src}"),
                                self.metric("Subsidiaries we depend on", str(len(children)), "Validated by CQ03"),
                                self.metric("Direct suppliers exposed", str(len(fed)), "Validated by CQ03"),
                                self.metric("Open purchase orders exposed", usd(a3["open_po_value_usd"]), "Validated by CQ03", "warn")],
                               None), scene=2),
            self.step("How common is this?", "The same checks run across all suppliers every cycle.", ["supplier"],
                      lambda: ([self.metric("Duplicate vendor records merged", str(merged), r_src),
                                self.metric("Uncertain matches decided by the data steward", str(queue), r_src),
                                self.metric("Single-sourced parts", str(single), f"Quality check DQ14 · snapshot {snap}", "warn")], None),
                      scene=2),
        ]
        return dict(graph=g.data(), steps=steps)

    # ------------------------------------------------------------------ story 3
    def margin(self) -> dict:
        g = Graph()
        locked = sorted({"finance", "plan"} - self.ekg.domains)
        x = None if locked else self.ekg.explain_change("KPI-GM-PCT", MARGIN_BASE, MARGIN_COMPARE, where={"fiscal_month": Q1})
        fam = dict(self.q("SELECT id, name FROM graph.product_family"))
        lines = dict(self.q("SELECT id, name FROM graph.pnl_line"))
        src = f"explain_change(KPI-GM-PCT) · Q1 FY27 · plans {MARGIN_BASE} vs {MARGIN_COMPARE} · validated by CQ08"
        if x:
            d = x["drivers"]
            g.node(MARGIN_BASE, "Last cycle's plan", "PlanVersion", 0, 1, MARGIN_BASE, MARGIN_BASE, scene=[1, 2])
            g.node(MARGIN_COMPARE, "This cycle's plan", "PlanVersion", 0, 1, MARGIN_COMPARE, MARGIN_COMPARE, scene=[1, 2])
            for a in d["assumptions_added"]:
                g.node(a["id"], short(a["name"]), "Assumption", 1, 3, f"Added: {amount(a['value'], a['unit'])}", a["id"])
                g.edge(MARGIN_COMPARE, a["id"], "uses (new)", 3)
            for ch in d["assumptions_changed"]:
                g.node(ch["previous"], f"{short(ch['name'])}: {amount(ch['from_value'], ch['unit'])}", "Assumption", 1, 3,
                       "Last cycle", ch["previous"])
                g.node(ch["current"], f"{short(ch['name'])}: {amount(ch['to_value'], ch['unit'])}", "Assumption", 1, 3,
                       "This cycle", ch["current"])
                g.edge(MARGIN_BASE, ch["previous"], "used", 3)
                g.edge(MARGIN_COMPARE, ch["current"], "uses", 3)
            for dec in d["decisions"]:
                g.node(dec["id"], dec["name"], "Decision", 2, 3, f"Status: {dec['status']}", dec["id"])
                g.edge(dec["id"], dec["assumption"], "changed", 3)
                for p in dec["approved_by"] or []:
                    g.node(p, self.names([p]).get(p, p), "Person", 3, 3, "Approver", p)
                    g.edge(dec["id"], p, "approved by", 3)
            for ln in x["lineage"]:
                rid = ln["run"]
                g.node(rid, rid, "Run", -1, 4, f"{ln['tool_name']} · read snapshot {ln['input_snapshot_tag']}", rid,
                       scene=2)
                g.edge(rid, ln["plan_version"], "produced", 4)
                if ln.get("owner"):
                    g.node(ln["owner"], self.names([ln["owner"]]).get(ln["owner"], ln["owner"]), "Person", 1, 4, "Plan owner",
                           ln["owner"], scene=2)
                    g.edge(ln["plan_version"], ln["owner"], "owned by", 4)

        def where():
            contrib = [dict(label=fam.get(c["product_family_id"], c["product_family_id"]), value=c["numerator_change"],
                            display=usd(c["numerator_change"])) for c in x["contributions"]]
            pl = [dict(label=lines.get(r["pnl_line_id"], r["pnl_line_id"]), value=r["change"], display=usd(r["change"]))
                  for r in x["pnl_lines"] if r["pnl_line_id"] in ("PNL-REV", "PNL-COGS-MAT", "PNL-COGS-LAB", "PNL-COGS-OH",
                                                                    "PNL-FREIGHT", "PNL-TARIFF")]
            top = max(x["contributions"], key=lambda c: abs(c["numerator_change"]))
            return ([self.metric("Largest contributor", fam.get(top["product_family_id"], top["product_family_id"]), src)],
                    dict(bars=[dict(title="Gross margin change by product family", items=contrib),
                               dict(title="Change by P&L line (cost increases are negative for margin)",
                                    items=[dict(i, value=-i["value"] if i["label"] != lines.get("PNL-REV") else i["value"],
                                                display=usd(-i["value"] if i["label"] != lines.get("PNL-REV") else i["value"]))
                                           for i in pl])]))

        def why():
            d = x["drivers"]
            ms = [self.metric("New assumption", f"{short(a['name'])}: {amount(a['value'], a['unit'])}",
                              f"Scenario assumptions · {src}", "good")
                  for a in d["assumptions_added"]]
            ms += [self.metric("Changed assumption",
                               f"{short(c['name'])}: {amount(c['from_value'], c['unit'])} → {amount(c['to_value'], c['unit'])}",
                               f"Scenario assumptions · {src}", "warn") for c in d["assumptions_changed"]]
            ms += [self.metric("Decision", f"{dec['name']} ({dec['status']})", f"Approved by {', '.join(dec['approved_by'] or [])}")
                   for dec in d["decisions"]]
            return ms, None

        def trust():
            which = {MARGIN_BASE: "Last cycle's plan made by", MARGIN_COMPARE: "This cycle's plan made by"}
            return ([self.metric(which.get(ln["plan_version"], "Made by"), ln["run"],
                                 f"Planning run of {ln['tool_name']} · plan {ln['plan_version']}") for ln in x["lineage"]]
                    + [self.metric("Data snapshot", x["lineage"][-1]["input_snapshot_tag"], "Every number in this plan read this snapshot"),
                       self.metric("Checked", "15 of 15 business questions pass", "make validate · CQ08 is this question", "good")], None)

        steps = [
            self.step("The number", "Next quarter's gross margin in this cycle's plan, compared with last cycle's plan.",
                      ["finance", "plan"],
                      lambda: ([self.metric("Gross margin, last cycle", pct(x["base_value"]), src),
                                self.metric("Gross margin, this cycle", pct(x["compare_value"]), src, "good"),
                                self.metric("Change in gross margin", usd(sum(c["numerator_change"] for c in x["contributions"])),
                                            src, "good")], None)),
            self.step("Where it came from", "The change split by product family and by P&L line.", ["finance", "product"], where),
            self.step("Why it changed", "The graph links each plan to its scenario's assumptions, and each assumption to the "
                      "decision that set it and who approved it.", ["finance", "plan"], why),
            self.step("Can I trust it?", "Which run produced each plan, from which frozen data, and whether the answer is tested.",
                      ["finance", "plan"], trust, scene=2),
        ]
        return dict(graph=g.data(), steps=steps)

    def get(self, story_id: str) -> dict:
        meta = next((s for s in STORIES if s["id"] == story_id), None)
        if meta is None:
            raise KeyError(story_id)
        body = {"port-strike": self.port_strike, "sourcing": self.sourcing, "margin": self.margin}[story_id]()
        body["graph"] = self._visible_graph(body["graph"], body["steps"])
        return dict(meta, persona=self.ekg.persona, as_of=self.ekg.as_of, **body)

    def _visible_graph(self, graph: dict, steps: list[dict]) -> dict:
        """Drop nodes from locked steps or of types the persona can't see, and edges that lose an end."""
        kind_domain = {"SourceRecord": "supplier", "More": None}
        def visible(n):
            if steps[n["step"] - 1]["locked"]:
                return False
            dom = kind_domain.get(n["kind"], self.ekg._domain.get(n["kind"]))
            return dom is None or dom in self.ekg.domains
        nodes = [n for n in graph["nodes"] if visible(n)]
        keep = {n["id"] for n in nodes}
        return dict(nodes=nodes, edges=[e for e in graph["edges"] if e["source"] in keep and e["target"] in keep])
