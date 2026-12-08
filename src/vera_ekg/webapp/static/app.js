// Vera IBP: a single-page app over the local API. Hash routes: #/home, #/insights, #/insights/CQ02,
// #/explore, #/entity/ID, #/metrics, #/metrics/KPI-X, #/compare.
"use strict";

const KIND_COLORS = {
  Supplier: "#2563eb", Item: "#16a34a", Customer: "#db2777", Site: "#ea580c", ProductFamily: "#7c3aed",
  PlanVersion: "#0891b2", Scenario: "#0e7490", Assumption: "#d97706", Decision: "#dc2626", Person: "#475569",
  Run: "#6366f1", Shipment: "#0d9488", PurchaseOrder: "#64748b", SalesOrder: "#9333ea", Region: "#a16207",
  Kpi: "#be123c", Agent: "#4f46e5", AgentAction: "#4338ca", Gap: "#e11d48", Tariff: "#b45309", Commodity: "#854d0e",
  Resource: "#15803d", PnlLine: "#334155", Contract: "#57534e", DecisionOption: "#f97316", More: "#cbd5e1",
};
const KIND_NAMES = {
  Supplier: "Supplier", Item: "Product or part", Customer: "Customer", Site: "Site", ProductFamily: "Product family",
  PlanVersion: "Plan", Scenario: "Scenario", Assumption: "Assumption", Decision: "Decision", Person: "Person",
  Run: "Planning run", Shipment: "Shipment", PurchaseOrder: "Purchase order", SalesOrder: "Sales order", Region: "Region",
  Kpi: "KPI", Agent: "Agent", AgentAction: "Agent action", Gap: "Gap", Tariff: "Tariff", Commodity: "Commodity",
  Resource: "Resource", PnlLine: "P&L line", Contract: "Contract", DecisionOption: "Decision option", FiscalPeriod: "Period",
  PlanningCycle: "Planning cycle", Channel: "Channel", Promotion: "Promotion", ValueLedgerEntry: "Value ledger entry",
  Policy: "Policy", StrategicTarget: "Target", Lane: "Lane",
};
const NAV = [
  { id: "home", label: "Control tower", icon: "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" },
  { id: "simulate", label: "What-if", icon: "M13 2L4 14h7l-1 8 9-12h-7z" },
  { id: "reveal", label: "Hidden risks", icon: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z" },
  { id: "insights", label: "Insights", icon: "M12 3a6 6 0 0 0-3.5 10.9V17h7v-3.1A6 6 0 0 0 12 3zM9.5 20h5" },
  { id: "explore", label: "Explore", icon: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4" },
  { id: "metrics", label: "Metrics", icon: "M4 20V10M10 20V4M16 20v-7M22 20H2" },
  { id: "compare", label: "Compare plans", icon: "M7 4v16M17 4v16M3 8h8M13 16h8" },
];
const AVATAR_COLORS = ["#2563eb", "#7c3aed", "#db2777", "#ea580c", "#16a34a", "#0891b2", "#475569"];

const S = { role: null, me: null, metrics: null, plans: null, cy: null };

// ------------------------------------------------------------------ helpers
function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "style") e.style.cssText = v;
    else e.setAttribute(k, v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
}
const $ = (id) => document.getElementById(id);
const icon = (d) => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.innerHTML = `<path d="${d}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>`; return s; };
const initials = (n) => (n || "?").split(" ").map((w) => w[0]).slice(0, 2).join("");
const avatar = (name, i) => h("span", { class: "avatar", style: `background:${AVATAR_COLORS[i % AVATAR_COLORS.length]}` }, initials(name));
const kindName = (k) => KIND_NAMES[k] || k || "";

async function api(path, params = {}) {
  const q = new URLSearchParams({ ...params, role: S.role });
  const r = await fetch(`${path}?${q}`);
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(body.detail || r.statusText), { status: r.status });
  return body;
}

function entityLink(ent, cls = "chip") {
  if (!ent) return "—";
  return h("a", { class: cls, href: `#/entity/${encodeURIComponent(ent.id)}`, title: `${kindName(ent.kind)} · ${ent.id}` },
    h("i", { style: `background:${KIND_COLORS[ent.kind] || "#94a3b8"}` }), ent.name);
}

function bars(items, opts = {}) {
  const max = Math.max(...items.map((x) => Math.abs(x.value)), 1e-9);
  const center = items.some((x) => x.value < 0);
  return h("div", { class: `bars${center ? " center" : ""}` }, items.map((it) =>
    h("div", { class: "row" },
      it.entity ? entityLink(it.entity, "") : h("span", null, it.name),
      h("div", { class: "track" }, h("div", { class: `fill${it.value < 0 ? " neg" : ""}`, style: `width:${(Math.abs(it.value) / max) * (center ? 50 : 100)}%` })),
      h("span", { class: "amt" }, it.display))));
}

function footer(items) { return h("div", { class: "footer-src" }, items.map((x) => (x.nodeType ? x : h("span", null, x)))); }

const PLAN_KIND = { SI: "sales inputs", DEM: "demand plan", SUP: "supply plan", FIN: "financial plan" };
function planKind(p) { return PLAN_KIND[p.id.split("-").pop()] || p.type; }

function cellNode(c) { return c.entity ? entityLink(c.entity) : c.text; }

function view(...kids) { const v = $("view"); v.replaceChildren(...kids.flat(Infinity).filter((k) => k != null && k !== false)); v.scrollTop = 0; }

function denied(msg) {
  view(h("div", { class: "denied" }, h("h2", null, "Not available for your role"), h("p", null, msg || "Your role can't see this.")));
}

// ------------------------------------------------------------------ sign-in and shell
async function showSignin() {
  $("shell").hidden = true; $("signin").hidden = false;
  const people = await (await fetch("/api/people")).json();
  $("people").replaceChildren(...people.map((p, i) => h("button", { class: "person", onclick: () => signIn(p.role) },
    avatar(p.person.name, i), h("div", null, h("strong", null, p.person.name), h("span", null, `${p.person.title} · ${p.role_label}`)))));
}

async function signIn(role) {
  S.role = role; S.metrics = null; S.plans = null;
  try { localStorage.setItem("vera-role", role); } catch (e) { /* storage may be unavailable */ }
  S.me = await api("/api/me");
  S.metrics = await api("/api/metrics");
  $("signin").hidden = true; $("shell").hidden = false;
  const people = await (await fetch("/api/people")).json();
  const idx = people.findIndex((p) => p.role === role);
  $("me").replaceChildren(avatar(S.me.person.name, idx), h("div", null, h("strong", null, S.me.person.name), h("span", null, S.me.person.title)),
    h("button", { onclick: signOut, title: "Switch account" }, "Switch"));
  $("cycle").replaceChildren(h("span", { class: "dot" }), `Planning cycle ${S.me.cycle.month} · ${S.me.cycle.status.replace("_", " ")} · data snapshot ${S.me.cycle.snapshot}`);
  buildNav();
  if (!location.hash || location.hash === "#/" || location.hash.startsWith("#/signin")) location.hash = "#/home";
  else route();
}

function signOut() {
  try { localStorage.removeItem("vera-role"); } catch (e) { /* ignore */ }
  S.role = null; location.hash = "#/signin"; showSignin();
}

function canCompare() { return (S.metrics || []).some((m) => m.id === "KPI-GM-PCT" && m.available); }

function buildNav() {
  const f = S.me.features || {};
  const items = NAV.filter((n) => (n.id === "compare" ? canCompare() : n.id === "metrics" ? (S.metrics || []).length
    : n.id === "simulate" ? f.simulate : n.id === "reveal" ? f.reveal : true));
  $("nav").replaceChildren(...items.map((n) => h("a", { href: `#/${n.id}`, "data-id": n.id }, icon(n.icon), n.label,
    n.id === "insights" ? h("span", { class: "count" }, S.me.insights.length) : null)));
}

function setActive(id) { for (const a of $("nav").querySelectorAll("a")) a.classList.toggle("active", a.dataset.id === id); }

// ------------------------------------------------------------------ search
let searchTimer = null, searchSel = -1;
function setupSearch() {
  const input = $("search"), box = $("search-results");
  input.addEventListener("input", () => {
    clearTimeout(searchTimer);
    const q = input.value.trim();
    if (q.length < 2) { box.hidden = true; return; }
    searchTimer = setTimeout(async () => {
      const r = await api("/api/search", { q });
      searchSel = -1;
      box.replaceChildren(...(r.matches.length ? r.matches.map((m) => h("a", { href: `#/entity/${encodeURIComponent(m.id)}`, onclick: () => { box.hidden = true; input.value = ""; } },
        h("i", { class: "chip-dot", style: `width:8px;height:8px;border-radius:50%;background:${KIND_COLORS[m.label] || "#94a3b8"}` }),
        h("span", null, m.name || m.id), h("span", { class: "fine", style: "margin-left:auto" }, kindName(m.label))))
        : [h("div", { class: "none" }, "Nothing you can see matches.")]));
      box.hidden = false;
    }, 180);
  });
  input.addEventListener("keydown", (e) => {
    const links = [...box.querySelectorAll("a")];
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); searchSel = Math.max(0, Math.min(links.length - 1, searchSel + (e.key === "ArrowDown" ? 1 : -1)));
      links.forEach((l, i) => l.classList.toggle("sel", i === searchSel));
    } else if (e.key === "Enter" && links.length) { (links[searchSel] || links[0]).click(); location.hash = (links[searchSel] || links[0]).getAttribute("href"); }
    else if (e.key === "Escape") { box.hidden = true; }
  });
  document.addEventListener("click", (e) => { if (!e.target.closest(".search")) box.hidden = true; });
}

// ------------------------------------------------------------------ router
async function route() {
  if (!S.role) return showSignin();
  const [, page, arg] = location.hash.split("/");
  const name = decodeURIComponent(arg || "");
  setActive(page === "entity" ? "explore" : page);
  view(h("div", { class: "empty" }, "Loading…"));
  try {
    if (page === "home" || !page) await home();
    else if (page === "insights" && name) await insight(name);
    else if (page === "insights") await insights();
    else if (page === "explore") await explore();
    else if (page === "entity") await entity(name);
    else if (page === "metrics") await metrics(name);
    else if (page === "compare") await compare();
    else if (page === "simulate") await simulate();
    else if (page === "reveal") await reveal();
    else await home();
  } catch (err) {
    if (err.status === 403) denied(err.message);
    else view(h("div", { class: "notice" }, err.message));
  }
}

// ------------------------------------------------------------------ home
function greeting() { const hr = new Date().getHours(); return hr < 12 ? "Good morning" : hr < 18 ? "Good afternoon" : "Good evening"; }

async function home() {
  const [d, t] = await Promise.all([api("/api/home"), api("/api/tower")]);
  const first = S.me.person.name.split(" ")[0];
  const f = S.me.features || {};
  const m = t.map && t.map.summary;
  const pick = (id) => { location.hash = `#/entity/${encodeURIComponent(id)}`; };
  view(
    h("section", { class: "hero" },
      h("div", { class: "hero-head" },
        h("div", null, h("div", { class: "live" }, h("span", { class: "dot" }), `Live · planning cycle ${S.me.cycle.month}`),
          h("h1", null, `${greeting()}, ${first}`),
          h("p", null, m && m.at_risk ? `${m.at_risk} inbound shipments worth ${Viz.money(m.at_risk_usd)} are due at the ${m.risk_port} during the planned closure. Here's the business at a glance.`
            : `Here's where the business stands for you as ${S.me.role_label.toLowerCase()}.`)),
        f.simulate ? h("a", { class: "btn-hero", href: "#/simulate" }, "⚡ Run a what-if") : null),
      d.kpis.length ? h("div", { class: "hero-kpis" }, d.kpis.map((k) => h("a", { class: "hkpi", href: `#/metrics/${k.metric}` },
        h("div", { class: "label" }, k.label), h("div", { class: "value" }, k.value), h("div", { class: `delta tone-${k.tone}` }, k.delta)))) : null,
      t.map ? h("div", { class: "map-wrap" },
        h("div", { id: "map", class: "map-box" }),
        h("div", { class: "map-panel" },
          h("div", { class: "mp-title" }, "Supply network"),
          h("div", { class: "mp-stat" }, h("strong", null, m.suppliers), " suppliers in ", h("strong", null, m.countries), " countries"),
          m.in_transit ? h("div", { class: "mp-stat" }, h("strong", null, m.in_transit), " shipments on the water · ", h("strong", null, Viz.money(m.in_transit_usd))) : null,
          m.at_risk ? h("div", { class: "mp-alert" }, h("div", { class: "mp-k" }, "At risk"),
            h("div", { class: "mp-big" }, Viz.money(m.at_risk_usd)),
            h("div", null, `${m.at_risk} shipments due at ${m.risk_port}, ${m.risk_window}, while the port-strike scenario has it closed.`),
            f.simulate ? h("a", { href: "#/simulate" }, "See who gets hurt →") : null) : null,
          h("div", { class: "fine", style: "color:#64748b;margin-top:auto" }, "Hover for detail · click a supplier or site to open it"))) : null),
    h("div", { class: "grid two", style: "margin-top:18px" },
      t.capacity ? h("div", { class: "card chart" }, h("div", { class: "chart-head" }, h("h2", null, "Capacity vs. load, consensus supply plan"),
        h("span", { class: "tag bad" }, `${t.capacity.weeks_over} weeks over capacity`)),
        h("p", { class: "muted sub" }, `${t.capacity.peak.site} peaks at ${Viz.pct(t.capacity.peak.value)} in ${t.capacity.peak.week}, ahead of the holiday season.`),
        h("div", { id: "cap" })) : null,
      t.bridge ? h("div", { class: "card chart" }, h("div", { class: "chart-head" }, h("h2", null, `${t.bridge.metric}: budget to plan`),
        h("span", { class: `tag ${t.bridge.end.value < t.bridge.start.value ? "bad" : "good"}` }, `${Viz.money(t.bridge.end.value - t.bridge.start.value)} vs. budget`)),
        h("p", { class: "muted sub" }, `Where the consensus plan gains or loses EBITDA against budget, by product family.`), h("div", { id: "bridge" })) : null),
    t.flow ? h("div", { class: "card chart", style: "margin-top:14px" }, h("div", { class: "chart-head" }, h("h2", null, "Where the order book comes from"),
      h("span", { class: "tag" }, `${Viz.money(t.flow.total)} open orders`)),
      h("p", { class: "muted sub" }, "Product family → channel → customer. Hover a band for its value; click a customer to open it."), h("div", { id: "flow" })) : null,
    h("div", { class: "grid three", style: "margin-top:14px;align-items:start" },
      t.trends.accuracy ? h("div", { class: "card chart" }, h("h2", null, "Forecast accuracy by cycle"),
        h("div", { class: "big-mini" }, Viz.pct(t.trends.accuracy.at(-1).value, 1)), h("div", { id: "acc" })) : null,
      t.trends.fill ? h("div", { class: "card chart" }, h("h2", null, "Fill rate, last 26 weeks"),
        h("div", { class: "big-mini" }, Viz.pct(t.trends.fill.at(-1).value, 1)), h("div", { id: "fill" })) : null,
      h("div", { class: "card" }, h("h2", null, "This cycle's scenarios"),
        d.cycle.scenarios.map((s) => h("div", { class: "scenario" }, h("strong", null, s.name), " ", h("span", { class: "fine" }, s.type.replace(/_/g, " ")),
          h("div", { class: "plans" }, s.plans.map((p) => h("a", { class: `pill ${p.status}`, href: `#/entity/${p.id}`, title: p.id }, `${planKind(p)} · ${p.status.replace("_", " ")}`))))))),
    h("div", { class: "card", style: "margin-top:14px" }, h("h2", null, "Needs your attention"),
      d.attention.length ? h("div", { class: "grid cards3" }, d.attention.map(alertCard)) : h("div", { class: "empty" }, "Nothing flagged for your role this cycle."),
      h("a", { href: "#/insights" }, `See all ${d.insight_count} insights for your role →`)));
  if (t.map) await Viz.worldMap($("map"), t.map, pick);
  if (t.capacity) Viz.capacity($("cap"), t.capacity);
  if (t.bridge) Viz.bridge($("bridge"), t.bridge);
  if (t.flow) Viz.flow($("flow"), t.flow, pick);
  if (t.trends.accuracy) Viz.trend($("acc"), t.trends.accuracy, { color: "#7c3aed" });
  if (t.trends.fill) Viz.trend($("fill"), t.trends.fill, { color: "#16a34a", target: 0.95 });
}

// ------------------------------------------------------------------ what-if simulator
async function simulate() {
  const ev = await api("/api/simulate/events");
  const kinds = [["port", "Port closure"], ["supplier", "Supplier outage"]].filter(([k]) => ev[k]);
  const st = S.sim || (S.sim = { kind: ev.port ? "port" : "supplier", target: ev.port ? ev.default.target : ev.supplier[0].id, start: ev.default.start, weeks: ev.default.weeks });
  if (!ev[st.kind]) Object.assign(st, { kind: kinds[0][0], target: ev[kinds[0][0]][0].id });
  const targetLbl = h("span", null, st.kind === "port" ? "Port" : "Supplier");
  const targetSel = h("select", { onchange: (e) => { st.target = e.target.value; load(); } });
  const fillTargets = () => targetSel.replaceChildren(...ev[st.kind].map((o) => { const x = h("option", { value: o.id }, o.name); if (o.id === st.target) x.selected = true; return x; }));
  fillTargets();
  const startSel = h("select", { onchange: (e) => { st.start = e.target.value; load(); } }, ev.starts.map((w) => { const x = h("option", { value: w.id }, w.label); if (w.id === st.start) x.selected = true; return x; }));
  const weeksLbl = h("strong", null, "");
  const slider = h("input", { type: "range", min: 1, max: 3, step: 1, value: st.weeks, oninput: (e) => { st.weeks = Number(e.target.value); render(); } });
  const seg = h("div", { class: "seg" }, kinds.map(([k, label]) => h("button", { class: k === st.kind ? "on" : "", onclick: (e) => {
    st.kind = k; st.target = ev[k][0].id; if (k === "port") st.target = ev.default.target;
    seg.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b === e.target)); targetLbl.textContent = k === "port" ? "Port" : "Supplier"; fillTargets(); load();
  } }, label)));
  const counters = [
    ["held", "Parts held up", (v) => Viz.money(v)],
    ["products", "Products that can't be built", (v) => Math.round(v).toLocaleString()],
    ["orders", "Customer orders exposed", (v) => Viz.money(v)],
    ["revenue", "Revenue at risk", (v) => Viz.money(v)],
    ["margin", "Gross margin at risk", (v) => Viz.money(v)],
  ].map(([k, label, fmt]) => ({ k, fmt, el: h("div", { class: "value" }, "—"), box: null, label, chip: h("span", { class: "chip-est" }) }));
  const cards = h("div", { class: "grid counters" }, counters.map((c) => (c.box = h("div", { class: `card counter c-${c.k}` }, h("div", { class: "label" }, c.label, " ", c.chip), c.el))));
  const rippleEl = h("div", { class: "ripple-box" });
  const custEl = h("div"), noteEl = h("div");
  view(
    h("div", { class: "page-head" }, h("h1", null, "What if…"), h("p", null, "Pick a disruption and watch it travel through the business: inbound shipments, parts, products, customers and money. Every link comes from the knowledge graph.")),
    h("div", { class: "card sim-controls" }, seg,
      h("label", null, targetLbl, targetSel), h("label", null, "Starting", startSel),
      h("label", { class: "slider" }, h("span", null, "Lasting ", weeksLbl), slider, h("span", { class: "ticks" }, h("i", null, "1 wk"), h("i", null, "2 wks"), h("i", null, "3 wks")))),
    cards,
    h("div", { class: "card" }, h("div", { class: "chart-head" }, h("h2", null, "How it ripples"), h("span", { class: "fine" }, "Largest items in each step · click a part, product or customer to open it")), rippleEl),
    h("div", { class: "grid two", style: "margin-top:14px" }, h("div", { class: "card" }, h("h2", null, "Customers most exposed"), custEl), h("div", { class: "card" }, h("h2", null, "How this is worked out"), noteEl)));
  let data = null;
  async function load() {
    rippleEl.replaceChildren(h("div", { class: "empty" }, "Tracing the graph…"));
    data = await api("/api/simulate", { kind: st.kind, target: st.target, start: st.start });
    render();
  }
  function render() {
    if (!data) return;
    const r = data.results[st.weeks - 1];
    weeksLbl.textContent = `${st.weeks} week${st.weeks > 1 ? "s" : ""}`;
    slider.value = st.weeks;
    const prods = r.layers.find((l) => l.key === "products");
    const vals = { held: r.held_up, products: prods ? prods.count : 0,
      orders: r.orders ? r.orders.value : null, revenue: r.money ? r.money.revenue : null, margin: r.money ? r.money.margin : null };
    for (const c of counters) {
      if (vals[c.k] == null) { c.box.classList.add("locked"); c.el.textContent = "Not for your role"; c.el.dataset.v = 0; continue; }
      c.box.classList.remove("locked");
      Viz.countTo(c.el, vals[c.k], c.fmt);
      if (c.k === "revenue" || c.k === "margin") { c.chip.textContent = r.money.exact ? "from scenario plan" : "estimate"; c.chip.className = `chip-est ${r.money.exact ? "exact" : ""}`; }
    }
    Viz.ripple(rippleEl, data, r, { onPick: (id) => { location.hash = `#/entity/${encodeURIComponent(id)}`; } });
    const cust = r.layers.find((l) => l.key === "customers");
    custEl.replaceChildren(cust ? bars(cust.items.slice(0, 10).map((c) => ({ entity: c, value: c.value_usd, display: `${c.value} · ${c.detail}` })))
      : h("div", { class: "empty" }, "Your role can't see customers."));
    noteEl.replaceChildren(...[
      h("p", { class: "muted" }, data.method),
      h("p", { class: "muted" }, `Orders counted: requested ${r.order_window[0]} to ${r.order_window[1]}.`),
      data.hidden.length ? h("div", { class: "notice" }, `Hidden for your role: ${data.hidden.join(", ")}.`) : null,
      st.kind === "port" && S.me.insights.includes("CQ02") ? h("a", { href: "#/insights/CQ02" }, "Open the validated answer for the planned closure →") : null].filter(Boolean));
  }
  await load();
}

// ------------------------------------------------------------------ hidden risks: what the ERP says vs. what the graph knows
async function reveal() {
  const d = await api("/api/reveal");
  const a1 = d.act1, a2 = d.act2, s = d.stats;
  const act = (n, title, ask, erpLine, truthLine, draw) => {
    const box = h("div", { class: "reveal-box" }), cap = h("div", { class: "reveal-cap" });
    const seg = h("div", { class: "seg" });
    const set = (truth) => {
      seg.querySelectorAll("button").forEach((b, i) => b.classList.toggle("on", (i === 1) === truth));
      cap.replaceChildren(truth ? truthLine : erpLine); cap.className = `reveal-cap ${truth ? "truth" : ""}`;
      draw(box, truth);
    };
    seg.append(h("button", { onclick: () => set(false) }, "What the ERP says"), h("button", { onclick: () => set(true) }, "What the graph knows"));
    const card = h("div", { class: "card reveal-card" }, h("div", { class: "chart-head" }, h("div", null, h("div", { class: "act" }, `Act ${n}`), h("h2", null, title), h("p", { class: "muted sub" }, ask)), seg), box, cap);
    return [card, set];
  };
  const [c1, set1] = act(1, `Is the ${a1.part.name.toLowerCase()} dual-sourced?`, "The ERP lists two vendors for it, splitting supply 60/40.",
    h("span", null, "Two vendors, two records, two shares of supply. Any risk report built on the ERP calls this part safe."),
    h("span", null, h("strong", null, "It's one company."), ` Both records share a tax ID, so the graph merged them: the part is single-sourced, and ${a1.products.length} products`,
      a1.orders ? ` and ${a1.orders.value} of open orders (${a1.orders.count.toLocaleString()} order lines)` : "", " depend on it."),
    (el, truth) => Viz.revealDuplicate(el, a1, truth));
  const [c2, set2] = act(2, "Are these three suppliers independent?", "Three tier-2 suppliers in China, with different names and no link between them in any system.",
    h("span", null, "Three suppliers, three risk scores. Spreading purchases across them looks like good risk management."),
    h("span", null, h("strong", null, `They share a parent: ${a2.parent.name}.`), ` Trouble there reaches ${a2.tier1.length} of our direct suppliers, ${a2.parts.length} parts and ${a2.products} finished products.`),
    (el, truth) => Viz.revealParent(el, a2, truth));
  const tiles = [[s.duplicates, "duplicate vendor records merged"], [s.sheet_names, "supplier names typed in spreadsheets, matched"],
    [s.steward, "uncertain matches decided by a data steward"], [s.single_sourced, "parts with only one real supplier"]];
  const tileEls = tiles.map(([v, label]) => { const el = h("div", { class: "value" }, "0"); return [h("div", { class: "card stat" }, el, h("div", { class: "label" }, label)), el, v]; });
  view(
    h("div", { class: "page-head" }, h("h1", null, "Hidden risks"), h("p", null, "Your systems each tell part of the story. Joined in the knowledge graph, records that look unrelated turn out to be the same company, or the same family. Flip each view to see what changes.")),
    c1, c2,
    h("div", { class: "area-title" }, "Act 3 · How common is this?"),
    h("div", { class: "grid stats4" }, tileEls.map((x) => x[0])),
    h("div", { class: "footer-src" }, h("span", null, "Matches come from the entity-resolution crosswalks (tax IDs, names, steward decisions)"), h("span", null, `Data snapshot ${S.me.cycle.snapshot}`)));
  set1(false); set2(false);
  tileEls.forEach(([, el, v], i) => setTimeout(() => Viz.countTo(el, v, (x) => Math.round(x).toLocaleString(), 1200), 300 + i * 150));
}

function alertCard(a) {
  return h("a", { class: `alert ${a.tone}`, href: `#/insights/${a.id}` }, h("span", { class: "area" }, a.area), h("strong", null, a.title), h("p", null, a.headline));
}

// ------------------------------------------------------------------ insights
async function insights() {
  const d = await api("/api/insights");
  view(
    h("div", { class: "page-head" }, h("h1", null, "Insights"),
      h("p", null, `${d.total} ready-made analyses for your role, answered live from the knowledge graph and checked on every data refresh.`)),
    d.groups.map((g) => [h("div", { class: "area-title" }, g.area),
      h("div", { class: "grid cards3" }, g.items.map((i) => h("a", { class: `card insight-card ${i.tone}`, href: `#/insights/${i.id}` },
        h("h3", null, i.title), h("div", { class: "q" }, i.question), h("p", null, i.headline))))]));
}

async function insight(id) {
  const d = await api(`/api/insights/${id}`);
  const blocks = d.details.map((b) => {
    let body;
    if (b.type === "entities") body = h("div", { class: "chips" }, b.items.map((x) => entityLink(x)));
    else if (b.type === "bars") body = bars(b.items);
    else if (b.type === "table") body = h("table", null, h("thead", null, h("tr", null, b.columns.map((c) => h("th", null, c)))),
      h("tbody", null, b.rows.map((r) => h("tr", null, r.map((c) => h("td", null, cellNode(c)))))));
    else if (b.type === "kv") body = h("dl", { class: "kv" }, b.items.flatMap((x) => [h("dt", null, x.label), h("dd", null, cellNode(x))]));
    return h("div", { class: "card block" }, h("h3", null, b.label), body);
  });
  view(
    h("div", { class: "crumbs" }, h("a", { href: "#/insights" }, "Insights"), ` / ${d.area}`),
    h("div", { class: "page-head" }, h("h1", null, d.title), h("p", null, d.question)),
    h("div", { class: `callout ${d.tone}` }, d.headline),
    d.figures.length ? h("div", { class: "grid figures" }, d.figures.map((f) => h("div", { class: "card figure" },
      h("div", { class: "label" }, f.label), h("div", { class: "value" }, f.entity ? entityLink(f.entity, "") : f.value)))) : null,
    blocks,
    footer([h("span", { class: "ok" }, "✓ Validated answer"), `Planning cycle ${d.source.cycle}`, `Data snapshot ${d.source.snapshot}`, `Query ${d.source.query}`]));
}

// ------------------------------------------------------------------ explore and entity 360
async function explore() {
  const starters = ["Port of Long Beach", "Main control board", "Lumen Controls", "Meridian Industrial", "Brightline Home Stores", "Consensus financial plan"];
  const results = await Promise.all(starters.map((q) => api("/api/search", { q }).then((r) => r.matches[0]).catch(() => null)));
  view(
    h("div", { class: "page-head" }, h("h1", null, "Explore"), h("p", null, "Search for anything in the knowledge graph, or start from one of these. Each page shows what the graph holds and how it connects.")),
    h("div", { class: "card" }, h("h2", null, "Start here"),
      h("div", { class: "chips" }, results.filter((m) => m && m.score > 0.7).map((m) => entityLink({ id: m.id, name: m.name, kind: m.label })))));
  $("search").focus();
}

async function entity(id) {
  const d = await api(`/api/entities/${encodeURIComponent(id)}`);
  const props = Object.entries(d.properties).filter(([k, v]) => v !== null && v !== "" && k !== "name" && k !== "id");
  view(
    h("div", { class: "crumbs" }, h("a", { href: "#/explore" }, "Explore"), ` / ${kindName(d.label)}`),
    h("div", { class: "page-head ent-head" }, h("span", { class: "kind-badge", style: `background:${KIND_COLORS[d.label] || "#64748b"}` }, kindName(d.label)),
      h("h1", null, d.title), h("span", { class: "fine" }, d.id)),
    h("div", { class: "grid two" },
      h("div", { class: "card" }, h("h2", null, "Connections"), h("div", { id: "graph" })),
      h("div", { class: "card" }, h("h2", null, "Details"),
        props.length ? h("dl", { class: "kv" }, props.flatMap(([k, v]) => [h("dt", null, k.replace(/_/g, " ")), h("dd", null, String(v))])) : h("div", { class: "empty" }, "No other details."))),
    d.insights.length ? h("div", { class: "card", style: "margin-top:14px" }, h("h2", null, "Appears in these insights"), d.insights.map(alertCard)) : null,
    h("div", { class: "card", style: "margin-top:14px" }, h("h2", null, "All connections"),
      d.connections.map((c) => h("div", { class: "conn" },
        h("div", { class: "conn-head" }, h("strong", null, `${c.direction === "out" ? "→" : "←"} ${c.edge.replace(/_/g, " ").toLowerCase()} · ${kindName(c.kind)}`), h("span", null, `${c.count}`)),
        h("div", { class: "chips" }, c.items.map((x) => entityLink({ ...x, kind: c.kind })), c.count > c.items.length ? h("span", { class: "fine" }, `and ${c.count - c.items.length} more`) : null)))),
    footer([`Data snapshot ${d.as_of.snapshot_tag}`, `Planning cycle ${d.as_of.cycle}`]));
  drawGraph(d.graph);
}

// Center in the middle; neighbors on an ellipse, alternating two rings when crowded so labels don't collide.
function ringPositions(nodes) {
  const pos = {}, others = nodes.filter((n) => !n.center), n = others.length, crowded = n > 9;
  for (const c of nodes.filter((x) => x.center)) pos[c.id] = { x: 0, y: 0 };
  others.forEach((o, i) => {
    const a = (2 * Math.PI * i) / n - Math.PI / 2, r = crowded && i % 2 ? 0.62 : 1;
    pos[o.id] = { x: Math.cos(a) * 330 * r, y: Math.sin(a) * 190 * r };
  });
  return pos;
}

function drawGraph(g) {
  if (S.cy) S.cy.destroy();
  const els = [...g.nodes.map((n) => ({ data: { ...n, short: n.label.length > 34 ? n.label.slice(0, 32) + "…" : n.label, color: KIND_COLORS[n.kind] || "#94a3b8" }, classes: n.center ? "center" : n.kind === "More" ? "more" : "" })),
    ...g.edges.map((e, i) => ({ data: { id: `e${i}`, ...e } }))];
  S.cy = cytoscape({
    container: $("graph"), elements: els, minZoom: 0.3, maxZoom: 1.6,
    layout: { name: "preset", positions: ringPositions(g.nodes) },
    style: [
      { selector: "node", style: { shape: "round-rectangle", "background-color": "data(color)", label: "data(short)", color: "#fff", "font-size": 12,
        "font-weight": 600, "text-valign": "center", "text-halign": "center", "text-wrap": "wrap", "text-max-width": 118, width: (n) => Math.min(132, n.data("short").length * 7 + 18), height: (n) => (n.data("short").length * 7 + 18 > 132 ? 40 : 26) } },
      { selector: "node.center", style: { "font-size": 14, width: (n) => Math.min(190, n.data("short").length * 8.5 + 26), height: 40, "border-width": 3, "border-color": "#fde047", "text-max-width": 176 } },
      { selector: "node.more", style: { "background-color": "#f1f5f9", color: "#475569", "border-width": 1, "border-color": "#cbd5e1", "border-style": "dashed" } },
      { selector: "edge", style: { width: 1.6, "line-color": "#94a3b8", "target-arrow-color": "#94a3b8", "target-arrow-shape": "triangle", "curve-style": "bezier",
        label: "data(label)", "font-size": 9, color: "#64748b", "text-rotation": "autorotate", "text-background-color": "#f8fafc", "text-background-opacity": 1, "text-background-padding": "2px" } },
    ],
  });
  // Cytoscape sometimes paints only part of a freshly built graph; a real nudge plus a resize forces a full redraw.
  const cy = S.cy;
  requestAnimationFrame(() => {
    cy.resize();
    cy.nodes().positions((n) => ({ x: n.position("x") + 0.01, y: n.position("y") }));
    cy.fit(undefined, 16);
  });
  S.cy.on("tap", "node", (e) => { const n = e.target.data(); if (!n.center && n.kind !== "More") location.hash = `#/entity/${encodeURIComponent(n.id)}`; });
}

// ------------------------------------------------------------------ metrics
const DIM_LABELS = { product_family_id: "Product family", fiscal_month: "Month", fiscal_week: "Week", item_id: "Product or part", customer_id: "Customer",
  resource_id: "Resource", site_id: "Plant", plan_version_id: "Plan" };

async function plansList() { if (!S.plans) S.plans = await api("/api/plans"); return S.plans; }

function planOptions(plans, type, extra = []) {
  return [...extra, ...plans.filter((p) => p.type === type).map((p) => ({ id: p.id, label: `${p.month} · ${p.scenario} (${p.status.replace("_", " ")})` }))];
}

async function metrics(id) {
  const list = S.metrics;
  const current = list.find((m) => m.id === id) || list.find((m) => m.available) || list[0];
  const side = h("div", { class: "card metric-list" }, list.map((m) => h("a", { href: `#/metrics/${m.id}`, class: m.id === current.id ? "active" : "" },
    h("strong", null, m.name), h("small", { class: m.available ? "" : "gap" }, m.available ? ({ ratio: "percent", USD: "dollars" }[m.unit] || m.unit) : "Data needed"))));
  const panel = h("div", { class: "card" });
  view(h("div", { class: "page-head" }, h("h1", null, "Metrics"), h("p", null, "Every KPI is defined once and calculated the same way everywhere, from the knowledge graph.")),
    h("div", { class: "grid", style: "grid-template-columns: 260px minmax(0,1fr); align-items:start" }, side, panel));
  await metricPanel(panel, current);
}

async function metricPanel(panel, m) {
  panel.replaceChildren(h("h2", null, m.name), h("p", { class: "muted", style: "margin-top:-6px" }, m.definition));
  if (!m.available) { panel.append(h("div", { class: "notice" }, h("strong", null, "Data needed. "), m.missing)); return; }
  const plans = await plansList();
  const needsPlan = m.dimensions.includes("plan_version_id");
  const finance = ["KPI-REVENUE", "KPI-EBITDA", "KPI-GM-PCT", "KPI-EBITDA-PCT"].includes(m.id);
  const planChoices = finance ? planOptions(plans, "financial", [{ id: "BUDGET", label: "Budget" }, { id: "ACTUAL", label: "Actuals" }])
    : m.id === "KPI-CAP-UTIL" ? planOptions(plans, "supply") : [];
  const dims = m.dimensions.filter((d) => !(d === "plan_version_id" && planChoices.length));
  const ctl = { plan: planChoices[0] ? planChoices.find((p) => p.id.includes("FY26M12-CONS")) || planChoices[0] : null, by: dims.find((d) => d !== "item_id" && d !== "customer_id") || dims[0], period: "" };
  const out = h("div");
  const sel = (label, options, value, on) => h("label", null, label, h("select", { onchange: (e) => on(e.target.value) },
    options.map(([v, t]) => { const o = h("option", { value: v }, t); if (v === value) o.selected = true; return o; })));
  const controls = h("div", { class: "controls" },
    needsPlan && planChoices.length ? sel("Plan", planChoices.map((p) => [p.id, p.label]), ctl.plan && ctl.plan.id, (v) => { ctl.plan = { id: v }; load(); }) : null,
    sel("Break down by", dims.map((d) => [d, DIM_LABELS[d] || d]), ctl.by, (v) => { ctl.by = v; load(); }),
    m.dimensions.includes("fiscal_month") && finance ? sel("Period", [["", "Full year FY27"], ["FY27-Q1", "Q1 FY27"], ["FY27-Q2", "Q2 FY27"], ["FY27-Q3", "Q3 FY27"], ["FY27-Q4", "Q4 FY27"]], "", (v) => { ctl.period = v; load(); }) : null);
  panel.append(controls, out);
  async function load() {
    out.replaceChildren(h("div", { class: "empty" }, "Calculating…"));
    const params = { by: ctl.by };
    if (ctl.plan && planChoices.length) params.plan = ctl.plan.id;
    if (ctl.period) params.period = ctl.period;
    const r = await api(`/api/metrics/${m.id}`, params);
    const rows = r.rows.filter((x) => x.value != null);
    const shown = rows.length > 40 ? [...rows].sort((a, b) => Math.abs(b.value) - Math.abs(a.value)).slice(0, 25) : rows;
    out.replaceChildren(
      r.total ? h("div", null, h("div", { class: "fine" }, "Total"), h("div", { class: "big-number" }, r.total)) : null,
      h("div", { class: "block", style: "margin-top:14px" }, h("h3", null, `By ${(DIM_LABELS[r.by] || r.by || "").toLowerCase()}${rows.length > shown.length ? ` (largest ${shown.length} of ${rows.length})` : ""}`),
        bars(shown.map((x) => ({ name: x.name || x.key, value: x.value, display: x.display })))),
      footer([`Data snapshot ${r.as_of.snapshot_tag}`, ...(r.lineage || []).map((l) => `Plan ${l.plan_version} · produced by ${l.run} (${l.tool_name})`)]));
  }
  await load();
}

// ------------------------------------------------------------------ compare plans
async function compare() {
  const plans = await plansList();
  const fin = planOptions(plans, "financial");
  const ctl = { metric: "KPI-GM-PCT", base: "PV-FY26M11-POR-FIN", compare: "PV-FY26M12-CONS-FIN", period: "FY27-Q1" };
  const out = h("div");
  const sel = (label, options, value, key) => h("label", null, label, h("select", { onchange: (e) => { ctl[key] = e.target.value; load(); } },
    options.map(([v, t]) => { const o = h("option", { value: v }, t); if (v === value) o.selected = true; return o; })));
  const metricsFin = S.metrics.filter((m) => ["KPI-GM-PCT", "KPI-EBITDA", "KPI-REVENUE", "KPI-EBITDA-PCT"].includes(m.id) && m.available);
  view(h("div", { class: "page-head" }, h("h1", null, "Compare plans"), h("p", null, "Pick two plans and a KPI: see how much it changed, where the change came from, and which assumptions and decisions are behind it.")),
    h("div", { class: "card" }, h("div", { class: "controls", style: "margin-top:0" },
      sel("KPI", metricsFin.map((m) => [m.id, m.name]), ctl.metric, "metric"),
      sel("From", fin.map((p) => [p.id, p.label]), ctl.base, "base"),
      sel("To", fin.map((p) => [p.id, p.label]), ctl.compare, "compare"),
      sel("Period", [["", "Full year FY27"], ["FY27-Q1", "Q1 FY27"], ["FY27-Q2", "Q2 FY27"], ["FY27-Q3", "Q3 FY27"], ["FY27-Q4", "Q4 FY27"]], ctl.period, "period")), out));
  async function load() {
    out.replaceChildren(h("div", { class: "empty" }, "Comparing…"));
    if (ctl.base === ctl.compare) { out.replaceChildren(h("div", { class: "empty" }, "Choose two different plans.")); return; }
    const d = await api("/api/compare", ctl);
    const dr = d.drivers;
    const driverCards = [
      ...dr.assumptions_added.map((a) => h("div", { class: "driver" }, h("div", { class: "tag" }, "Assumption added"), entityLink({ id: a.id, name: a.name, kind: "Assumption" }, ""), ` ${fmtAmount(a.value, a.unit)}`, h("div", { class: "fine" }, a.statement))),
      ...dr.assumptions_changed.map((a) => h("div", { class: "driver" }, h("div", { class: "tag" }, "Assumption changed"), h("strong", null, a.name.split(" (")[0]), ` ${fmtAmount(a.from_value, a.unit)} → ${fmtAmount(a.to_value, a.unit)}`)),
      ...dr.assumptions_removed.map((a) => h("div", { class: "driver" }, h("div", { class: "tag" }, "Assumption removed"), h("strong", null, a.name))),
      ...dr.decisions.map((x) => h("div", { class: "driver" }, h("div", { class: "tag" }, `Decision · ${x.status}`), entityLink({ id: x.id, name: x.name, kind: "Decision" }, ""),
        x.approved_by && x.approved_by.length ? h("div", { class: "fine" }, "Approved by ", ...x.approved_by.flatMap((p, i) => [i ? ", " : "", entityLink({ id: p.id, name: p.name, kind: "Person" }, "")])) : null)),
    ];
    out.replaceChildren(
      h("div", { class: "grid figures", style: "margin-top:6px" },
        h("div", { class: "card figure" }, h("div", { class: "label" }, "From"), h("div", { class: "value" }, d.base_value)),
        h("div", { class: "card figure" }, h("div", { class: "label" }, "To"), h("div", { class: "value" }, d.compare_value)),
        h("div", { class: "card figure" }, h("div", { class: "label" }, "Change"), h("div", { class: "value" }, d.change))),
      h("div", { class: "grid two" },
        h("div", null,
          h("div", { class: "block" }, h("h3", null, "Where it came from: by product family"), bars(d.contributions)),
          h("div", { class: "block" }, h("h3", null, "By P&L line"), bars(d.pnl_lines))),
        h("div", { class: "block" }, h("h3", null, "Why: what changed between the plans"), driverCards.length ? driverCards : h("div", { class: "empty" }, "The two plans use the same assumptions."))),
      footer(d.lineage.map((l) => `${l.plan_version}: produced by ${l.run} from snapshot ${l.input_snapshot_tag}`)));
  }
  await load();
}

function fmtAmount(v, unit) { return unit === "pct" ? `${v}%` : `${v} ${unit}`; }

// ------------------------------------------------------------------ start
window.addEventListener("hashchange", route);
setupSearch();
(async () => {
  let role = null;
  try { role = localStorage.getItem("vera-role"); } catch (e) { /* ignore */ }
  if (role) { try { await signIn(role); return; } catch (e) { /* fall through to sign-in */ } }
  showSignin();
})();
