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
  { id: "home", label: "Home", icon: "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" },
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
  const items = NAV.filter((n) => (n.id === "compare" ? canCompare() : n.id === "metrics" ? (S.metrics || []).length : true));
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
    else await home();
  } catch (err) {
    if (err.status === 403) denied(err.message);
    else view(h("div", { class: "notice" }, err.message));
  }
}

// ------------------------------------------------------------------ home
function greeting() { const hr = new Date().getHours(); return hr < 12 ? "Good morning" : hr < 18 ? "Good afternoon" : "Good evening"; }

async function home() {
  const d = await api("/api/home");
  const first = S.me.person.name.split(" ")[0];
  view(
    h("div", { class: "page-head" }, h("h1", null, `${greeting()}, ${first}`),
      h("p", null, `Here is where the ${S.me.cycle.month} planning cycle stands for you as ${S.me.role_label.toLowerCase()}.`)),
    d.kpis.length ? h("div", { class: "grid kpis" }, d.kpis.map((k) => h("a", { class: "card kpi", href: `#/metrics/${k.metric}`, style: "color:inherit" },
      h("div", { class: "label" }, k.label), h("div", { class: "value" }, k.value),
      h("div", { class: `delta tone-${k.tone}` }, k.delta), h("div", { class: "src" }, k.source)))) : null,
    h("div", { class: "grid two" },
      h("div", { class: "card" }, h("h2", null, "Needs your attention"),
        d.attention.length ? d.attention.map(alertCard) : h("div", { class: "empty" }, "Nothing flagged for your role this cycle."),
        h("a", { href: "#/insights" }, `See all ${d.insight_count} insights for your role →`)),
      h("div", { class: "grid" },
        h("div", { class: "card" }, h("h2", null, `This cycle's scenarios`),
          d.cycle.scenarios.map((s) => h("div", { class: "scenario" }, h("strong", null, s.name), " ", h("span", { class: "fine" }, s.type.replace(/_/g, " ")),
            h("div", { class: "plans" }, s.plans.map((p) => h("a", { class: `pill ${p.status}`, href: `#/entity/${p.id}`, title: p.id }, `${planKind(p)} · ${p.status.replace("_", " ")}`)))))),
        d.metrics_missing.length ? h("div", { class: "card" }, h("h2", null, "Data still needed"),
          h("p", { class: "muted", style: "margin:0" }, `${d.metrics_missing.join(", ")} can't be calculated until the missing source data is connected.`),
          h("a", { href: "#/metrics" }, "See what's missing →")) : null)));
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
