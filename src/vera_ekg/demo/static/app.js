// Vera IBP knowledge graph demo: click-through stories over the local API.
"use strict";

const COLORS = {
  Site: "#e8590c", Supplier: "#1971c2", Item: "#2f9e44", ProductFamily: "#7048e8", Customer: "#c2255c",
  SourceRecord: "#868e96", More: "#adb5bd", PlanVersion: "#0c8599", Assumption: "#f08c00", Decision: "#e03131",
  Person: "#495057", Run: "#5c7cfa",
};
const KIND_NAMES = {
  Site: "Port or site", Supplier: "Supplier", Item: "Part", ProductFamily: "Product family", Customer: "Customer",
  SourceRecord: "Raw ERP record", More: "Group", PlanVersion: "Plan", Assumption: "Assumption", Decision: "Decision",
  Person: "Person", Run: "Planning run",
};

const state = { meta: null, persona: null, story: null, step: 0, cy: null };
const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

async function api(path) {
  const sep = path.includes("?") ? "&" : "?";
  const r = await fetch(`${path}${sep}persona=${encodeURIComponent(state.persona)}`);
  if (!r.ok) throw Object.assign(new Error((await r.json()).detail || r.statusText), { status: r.status });
  return r.json();
}

// ------------------------------------------------------------------ home
async function init() {
  state.meta = await (await fetch("/api/meta")).json();
  state.persona = localStorage.getItem("vera-persona") || state.meta.default_persona;
  const sel = $("persona");
  for (const p of state.meta.personas) {
    const o = el("option", null, label(p.id));
    o.value = p.id; o.title = p.description; sel.appendChild(o);
  }
  sel.value = state.persona;
  sel.onchange = () => { state.persona = sel.value; try { localStorage.setItem("vera-persona", sel.value); } catch (e) {} if (state.story) openStory(state.story.id, state.step); };
  $("asof").textContent = `Cycle ${state.meta.as_of.cycle} · snapshot ${state.meta.as_of.snapshot_tag}`;
  const cards = $("story-cards");
  state.meta.stories.forEach((s, i) => {
    const c = el("button", "card");
    c.append(el("span", "num", `Story ${i + 1}`), el("h3", null, s.title), el("p", null, s.teaser), el("span", "go", "Start →"));
    c.onclick = () => openStory(s.id, 0);
    cards.appendChild(c);
  });
  $("home-link").onclick = (e) => { e.preventDefault(); goHome(); };
  $("back").onclick = goHome;
  $("prev").onclick = () => go(state.step - 1);
  $("next").onclick = () => go(state.step + 1);
  $("drawer-close").onclick = () => ($("drawer").hidden = true);
  document.addEventListener("keydown", (e) => {
    if (!state.story || e.target.tagName === "SELECT") return;
    if (e.key === "ArrowRight") go(state.step + 1);
    if (e.key === "ArrowLeft") go(state.step - 1);
    if (e.key === "Escape") goHome();
  });
  window.addEventListener("hashchange", followHash);
  followHash();
}

// A link like #port-strike/3 opens that story at that step (handy for rehearsing a talk).
function followHash() {
  const m = location.hash.match(/^#(.+?)(?:\/(\d+))?$/);
  if (!m) return;
  const step = Number(m[2] || 1) - 1;
  if (state.story && state.story.id === m[1]) go(step);
  else openStory(m[1], step);
}

function label(id) { return id.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()).replace("Fpa", "FP&A"); }

function goHome() {
  state.story = null;
  $("story").hidden = true; $("home").hidden = false;
  history.replaceState(null, "", location.pathname);
}

// ------------------------------------------------------------------ story
async function openStory(id, step) {
  $("drawer").hidden = true;
  state.story = await api(`/api/stories/${id}`);
  $("home").hidden = true; $("story").hidden = false;
  $("story-title").textContent = state.story.title;
  buildGraph();
  go(Math.max(0, Math.min(step, state.story.steps.length - 1)), true);
}

function go(i, force) {
  const steps = state.story.steps;
  if (i < 0 || i >= steps.length || (i === state.step && !force)) return;
  state.step = i;
  history.replaceState(null, "", `#${state.story.id}/${i + 1}`);
  const s = steps[i];
  const list = $("step-list"); list.innerHTML = "";
  steps.forEach((st, j) => {
    const li = el("li", j === i ? "current" : j < i ? "done" : "");
    if (st.locked) li.classList.add("locked");
    li.title = st.title; li.onclick = () => go(j);
    list.appendChild(li);
  });
  $("step-count").textContent = `Step ${i + 1} of ${steps.length}`;
  $("step-title").textContent = s.title;
  const n = $("step-narrative"); n.textContent = s.narrative; n.classList.toggle("locked", s.locked);
  const m = $("metrics"); m.innerHTML = "";
  for (const x of s.metrics) {
    const card = el("div", `metric ${x.tone}`);
    const t = el("button", "src-toggle", "Source");
    t.onclick = () => card.classList.toggle("show-source");
    card.append(el("div", "label", x.label), el("div", "value", x.value), t, el("div", "source", x.source));
    m.appendChild(card);
  }
  renderBars(s.extra && s.extra.bars);
  $("prev").disabled = i === 0;
  $("next").disabled = i === steps.length - 1;
  revealGraph(i + 1);
}

function renderBars(bars) {
  const box = $("bars"); box.innerHTML = "";
  if (!bars) return;
  for (const b of bars) {
    const wrap = el("div", "bars");
    wrap.appendChild(el("h4", null, b.title));
    const max = Math.max(...b.items.map((x) => Math.abs(x.value)), 1);
    for (const it of b.items) {
      const row = el("div", "bar");
      const track = el("div", "track");
      const fill = el("div", `fill ${it.value >= 0 ? "pos" : "neg"}`);
      fill.style.width = `${(Math.abs(it.value) / max) * 50}%`;
      track.appendChild(fill);
      row.append(el("span", null, it.label), track, el("span", "amt", it.display));
      wrap.appendChild(row);
    }
    box.appendChild(wrap);
  }
}

// ------------------------------------------------------------------ graph
function buildGraph() {
  if (state.cy) state.cy.destroy();
  const g = state.story.graph;
  $("empty").hidden = g.nodes.length > 0;
  // left-to-right columns; nodes spread evenly within their column
  const cols = {};
  for (const n of g.nodes) { const k = `${(n.scenes || [1])[0]}:${n.col}`; (cols[k] = cols[k] || []).push(n); }
  const colX = 260, rowY = 70;
  const elements = [];
  for (const [key, nodes] of Object.entries(cols)) {
    const col = Number(key.split(":")[1]);
    nodes.forEach((n, k) => {
      elements.push({
        group: "nodes",
        data: { ...n, color: COLORS[n.kind] || "#868e96" },
        position: { x: col * colX, y: (k - (nodes.length - 1) / 2) * rowY },
        classes: n.kind === "More" ? "more" : n.kind === "SourceRecord" ? "record" : "",
      });
    });
  }
  for (const e of g.edges) elements.push({ group: "edges", data: e });
  state.cy = cytoscape({
    container: $("cy"), elements, layout: { name: "preset" }, minZoom: 0.2, maxZoom: 1.15,
    style: [
      { selector: "node", style: {
        shape: "round-rectangle", "background-color": "data(color)", label: "data(label)", color: "#fff",
        "font-size": 12, "font-weight": 600, "text-valign": "center", "text-halign": "center", "text-wrap": "wrap",
        "text-max-width": 170, width: "label", height: "label", padding: "10px", "border-width": 0 } },
      { selector: "node.more", style: { "background-color": "#f1f3f5", color: "#495057", "border-width": 1, "border-color": "#ced4da", "border-style": "dashed" } },
      { selector: "node.record", style: { "background-color": "#fff", color: "#495057", "border-width": 2, "border-color": "#868e96", "border-style": "dashed" } },
      { selector: "node.now", style: { "border-width": 2, "border-color": "#ffd43b", "border-style": "solid" } },
      { selector: "edge", style: {
        width: 2, "line-color": "#9aa5b8", "target-arrow-color": "#9aa5b8", "target-arrow-shape": "triangle",
        "curve-style": "bezier", label: "data(label)", "font-size": 10, color: "#5c667a", "text-rotation": "autorotate",
        "text-background-color": "#f5f7fb", "text-background-opacity": 1, "text-background-padding": "2px" } },
      { selector: "edge.now", style: { width: 3, "line-color": "#1f6feb", "target-arrow-color": "#1f6feb", color: "#1f6feb" } },
      { selector: "edge.quiet", style: { label: "" } },
      { selector: ".hidden", style: { visibility: "hidden", events: "no" } },
      { selector: ".past", style: { opacity: 0.55 } },
    ],
  });
  state.cy.on("tap", "node", (evt) => showEntity(evt.target.data()));
  const kinds = [...new Set(g.nodes.map((n) => n.kind))].filter((k) => k !== "More");
  $("legend").hidden = kinds.length === 0;
  $("legend").innerHTML = kinds.map((k) => `<span style="--c:${COLORS[k]}">${KIND_NAMES[k] || k}</span>`).join("");
}

function revealGraph(step) {
  const cy = state.cy;
  if (!cy) return;
  const scene = state.story.steps[step - 1].scene || 1;
  const inScene = (n) => (n.data("scenes") || [1]).includes(scene);
  const shown = (e) => (e.isNode() ? inScene(e) : inScene(e.source()) && inScene(e.target()));
  cy.batch(() => {
    cy.elements().forEach((e) => {
      const s = e.data("step");
      const until = e.isEdge() ? e.data("until") : null;
      e.toggleClass("hidden", s > step || !shown(e) || (until != null && step > until));
      e.toggleClass("now", s === step);
      e.toggleClass("past", s < step && step - s > 1);
    });
    // many new connections at once: hide their labels so the picture stays readable
    const fresh = cy.edges(".now");
    cy.edges().toggleClass("quiet", false);
    cy.edges().not(".now").toggleClass("quiet", true);
    if (fresh.length > 10) fresh.toggleClass("quiet", true);
  });
  // Cytoscape only works out edge geometry when a node moves; re-setting positions makes every edge draw.
  cy.nodes().positions((n) => ({ ...n.position() }));
  const visible = cy.elements().not(".hidden");
  if (visible.length) cy.animate({ fit: { eles: visible, padding: 50 } }, { duration: 350 });
}

// ------------------------------------------------------------------ details drawer
async function showEntity(node) {
  const body = $("drawer-body"); body.innerHTML = "";
  body.append(el("h4", null, node.label), el("div", "kind", `${KIND_NAMES[node.kind] || node.kind}${node.detail ? " · " + node.detail : ""}`));
  $("drawer").hidden = false;
  if (!node.entity) {
    body.appendChild(el("p", null, node.kind === "More" ? "A group of entities, folded together to keep the picture readable."
                                                         : "A raw source record, shown before entity resolution."));
    return;
  }
  try {
    const e = await api(`/api/entity/${encodeURIComponent(node.entity)}`);
    const t = el("table");
    for (const [k, v] of Object.entries(e.properties)) {
      if (v === null || v === "" || k === "name") continue;
      const tr = el("tr"); tr.append(el("td", null, k.replace(/_/g, " ")), el("td", null, String(v))); t.appendChild(tr);
    }
    body.append(el("h5", null, "What the graph holds"), t);
    if (e.relationships.length) {
      body.appendChild(el("h5", null, "Connections"));
      const r = el("table");
      for (const x of e.relationships.slice(0, 14)) {
        const tr = el("tr");
        tr.append(el("td", null, `${x.direction === "out" ? "→" : "←"} ${x.edge.replace(/_/g, " ").toLowerCase()}`),
                  el("td", null, `${x.count} ${KIND_NAMES[x.other] || x.other}`));
        r.appendChild(tr);
      }
      body.appendChild(r);
    }
    body.appendChild(el("div", "kind", `ID ${e.id} · snapshot ${e.as_of.snapshot_tag}`));
  } catch (err) {
    body.appendChild(el("p", "denied", err.status === 403 ? `The ${label(state.persona)} role can't see this.` : err.message));
  }
}

init();
