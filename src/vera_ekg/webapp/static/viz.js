// Charts for Vera IBP, drawn with d3 (vendored, offline): world map, capacity lines, bridge, flow, sparklines,
// the what-if ripple and the "ERP vs. the graph" reveal. Each function draws into a container element.
"use strict";

const Viz = (() => {
  const C = {
    ink: "#0f172a", ink2: "#475569", ink3: "#94a3b8", line: "#e2e8f0", accent: "#2563eb", good: "#16a34a", bad: "#dc2626",
    warn: "#f59e0b", sea: "#0b1324", land: "#1e293b", landLine: "#334155", glow: "#38bdf8",
  };
  const SERIES = ["#2563eb", "#dc2626", "#f59e0b", "#16a34a", "#7c3aed", "#0891b2", "#db2777", "#64748b"];
  const money = (v) => {
    const a = Math.abs(v), s = v < 0 ? "-" : "";
    return a >= 1e9 ? `${s}$${(a / 1e9).toFixed(2)}B` : a >= 1e6 ? `${s}$${(a / 1e6).toFixed(1)}M` : a >= 1e3 ? `${s}$${(a / 1e3).toFixed(0)}K` : `${s}$${a.toFixed(0)}`;
  };
  const pct = (v, d = 0) => `${(100 * v).toFixed(d)}%`;

  function svgIn(el, w, h) {
    el.replaceChildren();
    return d3.select(el).append("svg").attr("viewBox", `0 0 ${w} ${h}`).attr("width", "100%").attr("preserveAspectRatio", "xMidYMid meet");
  }

  // A floating tooltip shared by every chart.
  let tipEl = null;
  function tip(html, ev) {
    if (!tipEl) { tipEl = document.createElement("div"); tipEl.className = "viz-tip"; document.body.append(tipEl); }
    if (html == null) { tipEl.style.opacity = 0; return; }
    tipEl.innerHTML = html; tipEl.style.opacity = 1;
    const x = Math.min(ev.clientX + 14, window.innerWidth - tipEl.offsetWidth - 8);
    tipEl.style.left = `${x}px`; tipEl.style.top = `${ev.clientY + 14}px`;
  }
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  // Count a number up (or down) to its new value.
  function countTo(el, to, fmt, ms = 900) {
    const from = Number(el.dataset.v || 0);
    el.dataset.v = to;
    d3.select(el).transition().duration(ms).ease(d3.easeCubicOut)
      .tween("text", () => { const i = d3.interpolateNumber(from, to); return (t) => { el.textContent = fmt(i(t)); }; });
  }

  // ------------------------------------------------------------------------------------------- world map
  let world = null;
  async function loadWorld() {
    if (!world) world = await (await fetch("/static/vendor/countries-110m.json")).json();
    return world;
  }

  async function worldMap(el, m, onPick) {
    const W = 1200, H = 520;
    const topo = await loadWorld();
    const land = topojson.feature(topo, topo.objects.countries);
    const proj = d3.geoNaturalEarth1().rotate([100, 0]).fitExtent([[10, 10], [W - 10, H - 10]], { type: "Sphere" });
    const path = d3.geoPath(proj);
    const svg = svgIn(el, W, H).attr("class", "map");
    const defs = svg.append("defs");
    const glow = defs.append("filter").attr("id", "glow").attr("x", "-50%").attr("y", "-50%").attr("width", "200%").attr("height", "200%");
    glow.append("feGaussianBlur").attr("stdDeviation", 3).attr("result", "b");
    const fm = glow.append("feMerge"); fm.append("feMergeNode").attr("in", "b"); fm.append("feMergeNode").attr("in", "SourceGraphic");

    svg.append("path").attr("d", path({ type: "Sphere" })).attr("fill", C.sea);
    svg.append("path").attr("d", path(d3.geoGraticule10())).attr("fill", "none").attr("stroke", "#16233b").attr("stroke-width", 0.6);
    svg.append("g").selectAll("path").data(land.features).join("path").attr("d", path).attr("fill", C.land).attr("stroke", C.landLine).attr("stroke-width", 0.5);

    const sup = Object.fromEntries((m.suppliers || []).map((s) => [s.id, s]));
    const site = Object.fromEntries(m.sites.map((s) => [s.id, s]));
    // Shipments: one great-circle arc from the supplier to the port, grouped by lane so the map stays readable.
    const lanes = d3.rollups(m.shipments || [], (v) => ({ n: v.length, value: d3.sum(v, (d) => d.value_usd), risk: v.filter((d) => d.at_risk).length, eta: v.map((d) => d.eta) }),
      (d) => d.supplier, (d) => d.port);
    const arcs = [];
    for (const [sid, ports] of lanes) for (const [pid, v] of ports) {
      const a = sup[sid], b = site[pid];
      if (a && b) arcs.push({ a, b, ...v });
    }
    const wScale = d3.scaleSqrt().domain([0, d3.max(arcs, (d) => d.value) || 1]).range([0.6, 3.2]);
    const gArcs = svg.append("g").attr("fill", "none");
    gArcs.selectAll("path").data(arcs).join("path")
      .attr("d", (d) => path({ type: "LineString", coordinates: [[d.a.lon, d.a.lat], [d.b.lon, d.b.lat]] }))
      .attr("stroke", (d) => (d.risk ? C.bad : C.glow)).attr("stroke-opacity", (d) => (d.risk ? 0.85 : 0.45))
      .attr("stroke-width", (d) => wScale(d.value)).attr("class", (d) => (d.risk ? "flow risk" : "flow"))
      .on("mousemove", (ev, d) => tip(`<b>${esc(d.a.name)} → ${esc(d.b.name)}</b><br>${d.n} shipment${d.n > 1 ? "s" : ""} in transit · ${money(d.value)}${d.risk ? `<br><span class="r">${d.risk} arriving during the planned port closure</span>` : ""}`, ev))
      .on("mouseleave", () => tip(null));

    // Suppliers: dots sized by open purchase orders, colored by risk score.
    const rScale = d3.scaleSqrt().domain([0, d3.max(m.suppliers || [], (d) => d.open_po_usd) || 1]).range([2.5, 9]);
    const risk = d3.scaleLinear().domain([20, 45, 70]).range([C.good, C.warn, C.bad]).clamp(true);
    svg.append("g").selectAll("circle").data(m.suppliers || []).join("circle")
      .attr("cx", (d) => proj([d.lon, d.lat])[0]).attr("cy", (d) => proj([d.lon, d.lat])[1]).attr("r", 0)
      .attr("fill", (d) => risk(d.risk ?? 30)).attr("fill-opacity", 0.9).attr("stroke", "#0b1324").attr("stroke-width", 1)
      .style("cursor", "pointer")
      .on("mousemove", (ev, d) => tip(`<b>${esc(d.name)}</b><br>${d.country} · tier ${d.tier} · risk score ${d.risk ?? "—"}<br>Open purchase orders ${money(d.open_po_usd)}`, ev))
      .on("mouseleave", () => tip(null)).on("click", (ev, d) => onPick && onPick(d.id))
      .transition().delay((d, i) => 300 + i * 12).duration(500).attr("r", (d) => rScale(d.open_po_usd));

    // Halvern's own sites: ports as diamonds, plants as squares, distribution centers as small squares.
    const atRiskPorts = new Set((m.shipments || []).filter((s) => s.at_risk).map((s) => s.port));
    const gSites = svg.append("g");
    for (const s of m.sites) {
      const [x, y] = proj([s.lon, s.lat]);
      const g = gSites.append("g").attr("transform", `translate(${x},${y})`).style("cursor", "pointer")
        .on("mousemove", (ev) => tip(`<b>${esc(s.name)}</b><br>${s.type.replace(/_/g, " ")}`, ev)).on("mouseleave", () => tip(null))
        .on("click", () => onPick && onPick(s.id));
      if (s.type === "port") {
        if (atRiskPorts.has(s.id)) {
          g.append("circle").attr("r", 8).attr("fill", "none").attr("stroke", C.bad).attr("stroke-width", 2).attr("class", "pulse");
          g.append("circle").attr("r", 8).attr("fill", "none").attr("stroke", C.bad).attr("stroke-width", 2).attr("class", "pulse late");
        }
        g.append("rect").attr("x", -5).attr("y", -5).attr("width", 10).attr("height", 10).attr("transform", "rotate(45)")
          .attr("fill", atRiskPorts.has(s.id) ? C.bad : "#e2e8f0").attr("filter", "url(#glow)");
      } else {
        const z = s.type === "distribution_center" ? 6 : 9;
        g.append("rect").attr("x", -z / 2).attr("y", -z / 2).attr("width", z).attr("height", z).attr("rx", 1.5)
          .attr("fill", s.type === "distribution_center" ? "#93c5fd" : "#fde047").attr("stroke", "#0b1324");
      }
    }
    // Legend.
    const lg = svg.append("g").attr("transform", `translate(18,${H - 92})`).attr("class", "map-legend");
    lg.append("rect").attr("width", 196).attr("height", 80).attr("rx", 8).attr("fill", "rgba(11,19,36,.82)").attr("stroke", "#1e293b");
    const items = [["circle", C.warn, "Supplier (size = open orders)"], ["diamond", "#e2e8f0", "Port"], ["square", "#fde047", "Plant · ", "#93c5fd", "distribution center"], ["line", C.bad, "Shipments at risk"]];
    items.forEach(([shape, col, label, col2, label2], i) => {
      const g = lg.append("g").attr("transform", `translate(14,${16 + i * 17})`);
      if (shape === "circle") g.append("circle").attr("r", 4).attr("fill", col);
      else if (shape === "diamond") g.append("rect").attr("x", -3.5).attr("y", -3.5).attr("width", 7).attr("height", 7).attr("transform", "rotate(45)").attr("fill", col);
      else if (shape === "square") { g.append("rect").attr("x", -4).attr("y", -4).attr("width", 8).attr("height", 8).attr("fill", col); }
      else g.append("line").attr("x1", -6).attr("x2", 6).attr("stroke", col).attr("stroke-width", 2.4);
      const t = g.append("text").attr("x", 12).attr("y", 4).attr("fill", "#cbd5e1").attr("font-size", 11).text(label);
      if (label2) t.append("tspan").attr("fill", "#cbd5e1").text(label2);
    });
  }

  // ------------------------------------------------------------------------------------------- capacity lines
  function capacity(el, cap) {
    const W = 620, H = 300, M = { t: 18, r: 16, b: 34, l: 44 };
    const svg = svgIn(el, W, H);
    const weeks = cap.series[0].points.map((p) => p.week);
    const x = d3.scalePoint().domain(weeks).range([M.l, W - M.r]);
    const ymax = Math.max(1.2, d3.max(cap.series, (s) => s.peak) + 0.05);
    const y = d3.scaleLinear().domain([0.4, ymax]).range([H - M.b, M.t]);
    // Overload zone above 100%.
    svg.append("rect").attr("x", M.l).attr("y", y(ymax)).attr("width", W - M.l - M.r).attr("height", y(1) - y(ymax)).attr("fill", "#fef2f2");
    svg.append("line").attr("x1", M.l).attr("x2", W - M.r).attr("y1", y(1)).attr("y2", y(1)).attr("stroke", C.bad).attr("stroke-dasharray", "4 3");
    svg.append("text").attr("x", W - M.r - 4).attr("y", y(1) - 5).attr("text-anchor", "end").attr("fill", C.bad).attr("font-size", 11).text("100% of capacity");
    svg.append("g").attr("transform", `translate(0,${H - M.b})`).call(d3.axisBottom(x).tickValues(weeks.filter((w, i) => i % 8 === 0)).tickFormat((w) => w.replace("-W", " W")))
      .call((g) => g.selectAll("text").attr("fill", C.ink2)).call((g) => g.selectAll("line,path").attr("stroke", C.line));
    svg.append("g").attr("transform", `translate(${M.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((v) => pct(v)))
      .call((g) => g.select("path").remove()).call((g) => g.selectAll("line").attr("stroke", C.line)).call((g) => g.selectAll("text").attr("fill", C.ink2));
    const line = d3.line().x((p) => x(p.week)).y((p) => y(p.value)).curve(d3.curveMonotoneX);
    const top = cap.series.slice(0, 4);
    top.forEach((s, i) => {
      const p = svg.append("path").datum(s.points).attr("fill", "none").attr("stroke", SERIES[i]).attr("stroke-width", i === 0 ? 2.6 : 1.6).attr("d", line)
        .attr("opacity", i === 0 ? 1 : 0.75);
      const len = p.node().getTotalLength();
      p.attr("stroke-dasharray", `${len} ${len}`).attr("stroke-dashoffset", len).transition().delay(i * 150).duration(1200).attr("stroke-dashoffset", 0);
    });
    // Mark the peak.
    const s0 = top[0], pk = s0.points.reduce((a, b) => (b.value > a.value ? b : a));
    const g = svg.append("g").attr("transform", `translate(${x(pk.week)},${y(pk.value)})`).attr("opacity", 0);
    g.append("circle").attr("r", 5).attr("fill", C.bad).attr("stroke", "#fff").attr("stroke-width", 2);
    g.append("text").attr("x", -8).attr("y", -10).attr("text-anchor", "end").attr("font-size", 12).attr("font-weight", 600).attr("fill", C.bad).text(`${pct(pk.value)} in ${pk.week.replace("-W", " week ")}`);
    g.transition().delay(1300).duration(400).attr("opacity", 1);
    // Legend.
    const lg = d3.select(el).append("div").attr("class", "legend");
    top.forEach((s, i) => lg.append("span").html(`<i style="background:${SERIES[i]}"></i>${esc(s.name)} · peak ${pct(s.peak)}`));
    // Hover readout.
    const hover = svg.append("g").attr("opacity", 0);
    hover.append("line").attr("y1", M.t).attr("y2", H - M.b).attr("stroke", C.ink3);
    svg.append("rect").attr("x", M.l).attr("y", M.t).attr("width", W - M.l - M.r).attr("height", H - M.t - M.b).attr("fill", "transparent")
      .on("mousemove", (ev) => {
        const [mx] = d3.pointer(ev);
        const i = Math.max(0, Math.min(weeks.length - 1, Math.round((mx - M.l) / x.step())));
        hover.attr("opacity", 1).attr("transform", `translate(${x(weeks[i]) },0)`);
        tip(`<b>${weeks[i]}</b><br>${top.map((s, k) => `<span style="color:${SERIES[k]}">●</span> ${esc(s.name)}: ${pct(s.points[i].value)}`).join("<br>")}`, ev);
      }).on("mouseleave", () => { hover.attr("opacity", 0); tip(null); });
  }

  // ------------------------------------------------------------------------------------------- bridge (waterfall)
  function bridge(el, b) {
    const W = 480, H = 300, M = { t: 24, r: 12, b: 40, l: 56 };
    const svg = svgIn(el, W, H);
    const bars = [{ name: b.start.name, from: 0, to: b.start.value, kind: "total" }];
    let run = b.start.value;
    for (const s of b.steps) { bars.push({ name: s.name, from: run, to: run + s.value, kind: s.value < 0 ? "neg" : "pos", delta: s.value }); run += s.value; }
    bars.push({ name: b.end.name, from: 0, to: b.end.value, kind: "total" });
    const x = d3.scaleBand().domain(bars.map((d) => d.name)).range([M.l, W - M.r]).padding(0.32);
    const lo = d3.min(bars, (d) => Math.min(d.from, d.to)), hi = d3.max(bars, (d) => Math.max(d.from, d.to));
    const run_lo = d3.min(bars.slice(1, -1).flatMap((d) => [d.from, d.to]).concat([b.start.value, b.end.value]));
    const span = Math.max(hi - run_lo, Math.abs(hi) * 0.02);
    const y = d3.scaleLinear().domain([run_lo - span * 0.9, hi + span * 0.18]).range([H - M.b, M.t]);
    void lo;
    const base = y.domain()[0];
    svg.append("g").attr("transform", `translate(${M.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(money))
      .call((g) => g.select("path").remove()).call((g) => g.selectAll("line").attr("stroke", C.line)).call((g) => g.selectAll("text").attr("fill", C.ink2));
    svg.append("g").attr("transform", `translate(0,${H - M.b})`).call(d3.axisBottom(x)).call((g) => g.selectAll("line,path").attr("stroke", C.line)).call((g) => g.selectAll("text").attr("fill", C.ink2).attr("font-size", 12));
    const col = { total: "#334155", neg: C.bad, pos: C.good };
    const g = svg.append("g").selectAll("g").data(bars).join("g");
    g.append("rect").attr("x", (d) => x(d.name)).attr("width", x.bandwidth()).attr("rx", 3).attr("fill", (d) => col[d.kind])
      .attr("y", (d) => (d.kind === "total" ? y(base) : y(d.from))).attr("height", 0)
      .transition().delay((d, i) => i * 220).duration(500)
      .attr("y", (d) => (d.kind === "total" ? y(d.to) : y(Math.max(d.from, d.to))))
      .attr("height", (d) => (d.kind === "total" ? y(base) - y(d.to) : Math.max(2, Math.abs(y(d.from) - y(d.to)))));
    g.append("text").attr("x", (d) => x(d.name) + x.bandwidth() / 2).attr("text-anchor", "middle").attr("font-size", 12).attr("font-weight", 600)
      .attr("y", (d) => (d.kind === "total" ? y(d.to) - 6 : y(Math.max(d.from, d.to)) - 6)).attr("fill", (d) => col[d.kind]).attr("opacity", 0)
      .text((d) => (d.kind === "total" ? money(d.to) : (d.delta > 0 ? "+" : "") + money(d.delta)))
      .transition().delay((d, i) => i * 220 + 400).duration(300).attr("opacity", 1);
    // Connector lines between steps.
    svg.append("g").selectAll("line").data(bars.slice(0, -1)).join("line").attr("stroke", C.ink3).attr("stroke-dasharray", "2 2")
      .attr("x1", (d) => x(d.name) + x.bandwidth()).attr("x2", (d, i) => x(bars[i + 1].name)).attr("y1", (d) => y(d.to)).attr("y2", (d) => y(d.to));
  }

  // ------------------------------------------------------------------------------------------- flow (Sankey)
  function flow(el, f, onPick) {
    const W = 1200, H = 380;
    const svg = svgIn(el, W, H);
    const idx = new Map(f.nodes.map((n, i) => [n.id, i]));
    const graph = d3.sankey().nodeWidth(14).nodePadding(10).nodeAlign(d3.sankeyLeft).extent([[8, 10], [W - 300, H - 10]])
      .nodeSort((a, b) => b.value - a.value)({
        nodes: f.nodes.map((n) => ({ ...n })), links: f.links.map((l) => ({ source: idx.get(l.source), target: idx.get(l.target), value: l.value })),
      });
    const famCol = d3.scaleOrdinal(["#2563eb", "#16a34a", "#ea580c", "#7c3aed"]);
    const colorOf = (n) => (n.col === 0 ? famCol(n.id) : n.col === 1 ? "#64748b" : "#94a3b8");
    const famOf = (l) => { let n = l.source; while (n.col > 0 && n.targetLinks && n.targetLinks.length) n = n.targetLinks[0].source; return n; };
    svg.append("g").attr("fill", "none").selectAll("path").data(graph.links).join("path")
      .attr("d", d3.sankeyLinkHorizontal()).attr("stroke", (l) => (l.source.col === 0 ? famCol(l.source.id) : "#94a3b8"))
      .attr("stroke-opacity", 0.32).attr("stroke-width", (l) => Math.max(1, l.width))
      .on("mousemove", function (ev, l) { d3.select(this).attr("stroke-opacity", 0.6); tip(`<b>${esc(l.source.name)} → ${esc(l.target.name)}</b><br>${money(l.value)} of open orders`, ev); })
      .on("mouseleave", function () { d3.select(this).attr("stroke-opacity", 0.32); tip(null); })
      .attr("stroke-dasharray", function () { const n = this.getTotalLength(); return `${n} ${n}`; })
      .attr("stroke-dashoffset", function () { return this.getTotalLength(); })
      .transition().duration(1400).delay((l) => l.source.col * 500).attr("stroke-dashoffset", 0);
    const n = svg.append("g").selectAll("g").data(graph.nodes).join("g").style("cursor", (d) => (d.id.startsWith("CUS") ? "pointer" : "default"))
      .on("click", (ev, d) => d.id.startsWith("CUS") && onPick && onPick(d.id));
    n.append("rect").attr("x", (d) => d.x0).attr("y", (d) => d.y0).attr("height", (d) => Math.max(1, d.y1 - d.y0)).attr("width", (d) => d.x1 - d.x0).attr("rx", 2).attr("fill", colorOf);
    n.append("text").attr("x", (d) => d.x1 + 8).attr("y", (d) => (d.y0 + d.y1) / 2).attr("dy", "0.35em").attr("font-size", 12).attr("fill", C.ink)
      .text((d) => `${d.name}  ${money(d.value)}`);
    void famOf;
  }

  // ------------------------------------------------------------------------------------------- sparkline with area
  function trend(el, pts, opts = {}) {
    const W = 300, H = 90, M = { t: 10, r: 6, b: 18, l: 6 };
    const svg = svgIn(el, W, H);
    const x = d3.scalePoint().domain(pts.map((p) => p.label)).range([M.l, W - M.r]);
    const ext = d3.extent(pts, (p) => p.value), pad = (ext[1] - ext[0]) * 0.25 || 0.01;
    const lo = opts.target != null ? Math.min(ext[0], opts.target) : ext[0];
    const hi = opts.target != null ? Math.max(ext[1], opts.target) : ext[1];
    const y = d3.scaleLinear().domain([lo - pad, hi + pad]).range([H - M.b, M.t]);
    const col = opts.color || C.accent;
    const id = `g${Math.random().toString(36).slice(2, 8)}`;
    const grad = svg.append("defs").append("linearGradient").attr("id", id).attr("x1", 0).attr("x2", 0).attr("y1", 0).attr("y2", 1);
    grad.append("stop").attr("offset", "0%").attr("stop-color", col).attr("stop-opacity", 0.28);
    grad.append("stop").attr("offset", "100%").attr("stop-color", col).attr("stop-opacity", 0);
    if (opts.target != null) {
      svg.append("line").attr("x1", M.l).attr("x2", W - M.r).attr("y1", y(opts.target)).attr("y2", y(opts.target)).attr("stroke", C.ink3).attr("stroke-dasharray", "3 3");
      svg.append("text").attr("x", W - M.r).attr("y", y(opts.target) - 4).attr("text-anchor", "end").attr("font-size", 10).attr("fill", C.ink3).text(`target ${pct(opts.target)}`);
    }
    svg.append("path").datum(pts).attr("fill", `url(#${id})`).attr("d", d3.area().x((p) => x(p.label)).y0(H - M.b).y1((p) => y(p.value)).curve(d3.curveMonotoneX));
    const p = svg.append("path").datum(pts).attr("fill", "none").attr("stroke", col).attr("stroke-width", 2).attr("d", d3.line().x((q) => x(q.label)).y((q) => y(q.value)).curve(d3.curveMonotoneX));
    const len = p.node().getTotalLength();
    p.attr("stroke-dasharray", `${len} ${len}`).attr("stroke-dashoffset", len).transition().duration(1100).attr("stroke-dashoffset", 0);
    const last = pts[pts.length - 1];
    svg.append("circle").attr("cx", x(last.label)).attr("cy", y(last.value)).attr("r", 3.5).attr("fill", col);
    svg.append("text").attr("x", M.l).attr("y", H - 4).attr("font-size", 10).attr("fill", C.ink3).text(pts[0].label);
    svg.append("text").attr("x", W - M.r).attr("y", H - 4).attr("text-anchor", "end").attr("font-size", 10).attr("fill", C.ink3).text(last.label);
    svg.append("rect").attr("width", W).attr("height", H).attr("fill", "transparent").on("mousemove", (ev) => {
      const [mx] = d3.pointer(ev); const i = Math.max(0, Math.min(pts.length - 1, Math.round((mx - M.l) / x.step())));
      tip(`<b>${esc(pts[i].label)}</b> ${pct(pts[i].value, 1)}`, ev);
    }).on("mouseleave", () => tip(null));
  }

  // ------------------------------------------------------------------------------------------- ripple
  // Columns left to right: the event, then each impact layer. Each column shows its largest items and "+N more".
  const KIND_COL = { Shipment: "#0d9488", Item: "#16a34a", Customer: "#db2777", Order: "#64748b" };
  function ripple(el, sim, res, opts = {}) {
    const W = 1200, H = 470, cols = res.layers.length + 1, colW = W / cols, maxRows = 8;
    const svg = svgIn(el, W, H).attr("class", "ripple");
    const nodes = [], byId = new Map();
    const ev = { id: "EVENT", name: sim.target.name, sub: sim.kind === "port" ? `closed ${res.weeks} week${res.weeks > 1 ? "s" : ""}` : `out ${res.weeks} week${res.weeks > 1 ? "s" : ""}`, col: 0, x: colW / 2, y: H / 2, kind: "event" };
    nodes.push(ev); byId.set(ev.id, ev);
    res.layers.forEach((L, c) => {
      const shown = L.items.slice(0, maxRows), more = L.items.length - shown.length;
      const rows = shown.length + (more > 0 ? 1 : 0) || 1;
      const gap = Math.min(46, (H - 90) / rows), top = H / 2 - (gap * (rows - 1)) / 2 + 14;
      shown.forEach((it, r) => { const n = { ...it, col: c + 1, x: colW * (c + 1.5), y: top + r * gap, layer: L.key }; nodes.push(n); byId.set(`${L.key}:${it.id}`, n); });
      if (more > 0) nodes.push({ id: `more-${L.key}`, name: `+ ${more} more`, col: c + 1, x: colW * (c + 1.5), y: top + shown.length * gap, kind: "more", layer: L.key });
      if (!shown.length && !more) nodes.push({ id: `none-${L.key}`, name: L.key === "orders" ? `${L.count} orders` : "none", col: c + 1, x: colW * (c + 1.5), y: H / 2, kind: "more", layer: L.key });
    });
    // Links: each item to the items it touches in the previous column; anything unlinked hangs off the column's
    // first item so the chain stays visible.
    const links = [];
    res.layers.forEach((L, c) => {
      const prev = c === 0 ? null : res.layers[c - 1];
      for (const n of nodes.filter((x) => x.layer === L.key)) {
        let src = [];
        if (!prev) src = [ev];
        else if (L.key === "parts" && prev.key === "shipments") {
          src = nodes.filter((x) => x.layer === "shipments" && (x.links || []).includes(n.id));
        } else if (n.links) src = n.links.map((id) => byId.get(`${prev.key}:${id}`)).filter(Boolean);
        if (!src.length) src = nodes.filter((x) => x.layer === (prev ? prev.key : null)).slice(0, 1);
        if (!src.length && !prev) src = [ev];
        if (!src.length) src = [nodes.find((x) => x.col === c) || ev];
        for (const s of src.slice(0, 3)) links.push({ s, t: n, c });
      }
    });
    const head = svg.append("g");
    head.append("text").attr("x", colW / 2).attr("y", 22).attr("text-anchor", "middle").attr("class", "col-head").text(sim.kind === "port" ? "Port closure" : "Supplier outage");
    res.layers.forEach((L, c) => {
      const g = head.append("g").attr("transform", `translate(${colW * (c + 1.5)},0)`).attr("opacity", 0);
      g.append("text").attr("y", 22).attr("text-anchor", "middle").attr("class", "col-head").text(L.label);
      g.append("text").attr("y", 44).attr("text-anchor", "middle").attr("class", "col-count").text(`${L.count}${L.value ? ` · ${L.value}` : ""}`);
      g.transition().delay(350 + c * 450).duration(400).attr("opacity", 1);
    });
    const gl = svg.append("g").attr("fill", "none");
    gl.selectAll("path").data(links).join("path")
      .attr("d", (l) => `M${l.s.x + 62},${l.s.y} C${(l.s.x + l.t.x) / 2},${l.s.y} ${(l.s.x + l.t.x) / 2},${l.t.y} ${l.t.x - 62},${l.t.y}`)
      .attr("stroke", (l) => (l.c === 0 ? "#ef4444" : "#fca5a5")).attr("stroke-width", 1.4).attr("stroke-opacity", 0.75)
      .attr("stroke-dasharray", function () { const n = this.getTotalLength(); return `${n} ${n}`; })
      .attr("stroke-dashoffset", function () { return this.getTotalLength(); })
      .transition().delay((l) => 200 + l.c * 450).duration(450).attr("stroke-dashoffset", 0);
    const gn = svg.append("g").selectAll("g").data(nodes).join("g").attr("transform", (n) => `translate(${n.x},${n.y})`).attr("opacity", 0)
      .style("cursor", (n) => (n.kind === "more" || n.id === "EVENT" ? "default" : "pointer"))
      .on("click", (e2, n) => n.kind !== "more" && n.kind !== "event" && n.id !== "EVENT" && opts.onPick && opts.onPick(n.id))
      .on("mousemove", (e2, n) => n.kind !== "more" && n.id !== "EVENT" && tip(`<b>${esc(n.name)}</b>${n.detail ? `<br>${esc(n.detail)}` : ""}${n.value ? `<br>${esc(n.value)}` : ""}`, e2))
      .on("mouseleave", () => tip(null));
    gn.transition().delay((n) => (n.col === 0 ? 0 : 350 + (n.col - 1) * 450)).duration(350).attr("opacity", 1);
    gn.each(function (n) {
      const g = d3.select(this);
      if (n.kind === "event") {
        g.append("circle").attr("r", 46).attr("fill", "#fee2e2").attr("class", "pulse-soft");
        g.append("circle").attr("r", 38).attr("fill", "#dc2626");
        const words = n.name.replace(/^Port of /, "").split(" "), lines = [];
        for (const w of words) { if (lines.length && (lines.at(-1) + " " + w).length <= 11) lines[lines.length - 1] += " " + w; else lines.push(w); }
        lines.slice(0, 3).forEach((ln, i, arr) => g.append("text").attr("text-anchor", "middle").attr("y", 4 + (i - (arr.length - 1) / 2) * 14)
          .attr("fill", "#fff").attr("font-size", 12).attr("font-weight", 700).text(ln.length > 13 ? ln.slice(0, 12) + "…" : ln));
        g.append("text").attr("text-anchor", "middle").attr("y", 66).attr("fill", "#dc2626").attr("font-size", 12).attr("font-weight", 700).text(n.sub);
        return;
      }
      const label = n.name.length > 20 ? n.name.slice(0, 19) + "…" : n.name;
      g.append("rect").attr("x", -62).attr("y", -13).attr("width", 124).attr("height", 26).attr("rx", 7)
        .attr("fill", n.kind === "more" ? "#f1f5f9" : "#fff").attr("stroke", n.kind === "more" ? "#cbd5e1" : KIND_COL[n.kind] || "#64748b")
        .attr("stroke-width", n.kind === "more" ? 1 : 1.6).attr("stroke-dasharray", n.kind === "more" ? "3 2" : null);
      if (n.kind !== "more") g.append("circle").attr("cx", -52).attr("r", 3.5).attr("fill", KIND_COL[n.kind] || "#64748b");
      g.append("text").attr("x", n.kind === "more" ? 0 : -44).attr("y", 4).attr("text-anchor", n.kind === "more" ? "middle" : "start")
        .attr("font-size", 11).attr("fill", n.kind === "more" ? C.ink2 : C.ink).text(label);
    });
    if (sim.kind !== "port" && res.layers[0].note) {
      svg.append("text").attr("x", colW * 1.5).attr("y", H - 10).attr("text-anchor", "middle").attr("font-size", 11).attr("fill", C.good).text(`✓ ${res.layers[0].note}`);
    }
  }

  // ------------------------------------------------------------------------------------------- the reveal
  // Act 1: the ERP's two vendors become one company. Act 2: three unrelated suppliers share one parent.
  function revealDuplicate(el, a, truth) {
    const W = 1100, H = 360;
    const svg = svgIn(el, W, H).attr("class", "reveal");
    const part = { x: 560, y: 180 };
    const v = a.erp.slice(0, 2);
    const ys = [110, 250];
    const g = svg.append("g");
    // Part in the middle.
    const p = g.append("g").attr("transform", `translate(${part.x},${part.y})`);
    p.append("rect").attr("x", -90).attr("y", -26).attr("width", 180).attr("height", 52).attr("rx", 10).attr("fill", "#16a34a");
    p.append("text").attr("text-anchor", "middle").attr("y", -4).attr("fill", "#fff").attr("font-weight", 700).attr("font-size", 13).text(a.part.name);
    p.append("text").attr("text-anchor", "middle").attr("y", 14).attr("fill", "#dcfce7").attr("font-size", 11).text(a.part.id);
    const lines = g.append("g"), cards = g.append("g");
    v.forEach((r, i) => {
      const y0 = ys[i], x0 = 200, yT = truth ? 180 : y0;
      lines.append("path").attr("fill", "none").attr("stroke", truth ? "#dc2626" : "#64748b").attr("stroke-width", truth ? 3 : 2)
        .attr("d", `M${x0 + 130},${y0} C${x0 + 230},${y0} ${part.x - 190},${part.y} ${part.x - 90},${part.y}`)
        .transition().duration(900).attr("d", `M${x0 + 130},${yT} C${x0 + 230},${yT} ${part.x - 190},${part.y} ${part.x - 90},${part.y}`);
      lines.append("text").attr("x", 395).attr("y", y0 + (i ? 22 : -10)).attr("text-anchor", "middle").attr("font-size", 13).attr("font-weight", 700)
        .attr("fill", "#334155").text(`${Math.round(r.share * 100)}% of supply`).transition().duration(500).attr("opacity", truth ? 0 : 1);
      const c = cards.append("g").attr("transform", `translate(${x0},${y0})`);
      c.append("rect").attr("x", -130).attr("y", -42).attr("width", 260).attr("height", 84).attr("rx", 10).attr("fill", "#fff").attr("stroke", truth ? "#dc2626" : "#cbd5e1").attr("stroke-width", 1.5);
      c.append("text").attr("x", -114).attr("y", -16).attr("font-weight", 700).attr("font-size", 13).attr("fill", C.ink).text(r.name);
      c.append("text").attr("x", -114).attr("y", 4).attr("font-size", 11).attr("fill", C.ink2).text(`ERP vendor ${r.vendor} · ${r.country}`);
      const tx = c.append("text").attr("x", -114).attr("y", 24).attr("font-size", 11).attr("fill", truth ? "#dc2626" : C.ink2).attr("font-weight", truth ? 700 : 400).text(`Tax ID ${r.tax_id}`);
      if (truth) tx.transition().delay(200).duration(200).attr("font-size", 12);
      c.transition().delay(400).duration(900).ease(d3.easeCubicInOut).attr("transform", `translate(${x0},${truth ? 180 + (i ? 6 : -6) : y0})`)
        .attr("opacity", 1).transition().duration(300).attr("opacity", truth ? 0 : 1);
    });
    if (truth) {
      const m = cards.append("g").attr("transform", "translate(200,180)").attr("opacity", 0);
      m.append("rect").attr("x", -130).attr("y", -42).attr("width", 260).attr("height", 84).attr("rx", 10).attr("fill", "#fff").attr("stroke", "#dc2626").attr("stroke-width", 2.5);
      m.append("text").attr("x", -114).attr("y", -16).attr("font-weight", 700).attr("font-size", 14).attr("fill", C.ink).text(a.master.name);
      m.append("text").attr("x", -114).attr("y", 4).attr("font-size", 11).attr("fill", C.ink2).text(`One company: same tax ID, ${a.erp.length} ERP records`);
      m.append("text").attr("x", -114).attr("y", 26).attr("font-size", 13).attr("font-weight", 700).attr("fill", "#dc2626").text("100% · single source");
      m.transition().delay(1300).duration(500).attr("opacity", 1);
      // Products fan out on the right.
      const fx = 820, n = a.products.length, rows = Math.ceil(n / 3);
      const pg = svg.append("g");
      a.products.forEach((pr, i) => {
        const col = i % 3, row = Math.floor(i / 3), x = fx + col * 92, y = 34 + row * ((H - 60) / rows);
        pg.append("path").attr("fill", "none").attr("stroke", "#fca5a5").attr("stroke-width", 1).attr("opacity", 0)
          .attr("d", `M${part.x + 90},${part.y} C${part.x + 160},${part.y} ${x - 60},${y} ${x - 6},${y}`)
          .transition().delay(1700 + i * 35).duration(300).attr("opacity", 0.8);
        pg.append("circle").attr("cx", x).attr("cy", y).attr("r", 0).attr("fill", "#16a34a")
          .on("mousemove", (ev) => tip(`<b>${esc(pr.name)}</b>`, ev)).on("mouseleave", () => tip(null))
          .transition().delay(1700 + i * 35).duration(300).attr("r", 5);
        pg.append("text").attr("x", x + 8).attr("y", y + 4).attr("font-size", 9).attr("fill", C.ink2).attr("opacity", 0).text(pr.name.length > 12 ? pr.name.slice(0, 11) + "…" : pr.name)
          .transition().delay(1700 + i * 35).duration(300).attr("opacity", 1);
      });
    } else {
      svg.append("text").attr("x", 200).attr("y", 330).attr("text-anchor", "middle").attr("font-size", 12).attr("fill", C.good).attr("font-weight", 600).text("✓ Looks dual-sourced");
    }
  }

  function revealParent(el, a, truth) {
    const W = 1100, H = 380;
    const svg = svgIn(el, W, H).attr("class", "reveal");
    const kids = a.children, kx = (i) => 140 + i * 200, ky = 250;
    const tier1 = a.tier1, parts = a.parts;
    const t1x = 760, t1y = (i) => 60 + i * ((H - 100) / Math.max(1, tier1.length - 1));
    const prx = 990, pry = (i) => 30 + i * ((H - 60) / Math.max(1, parts.length - 1));
    const gLinks = svg.append("g").attr("fill", "none"), gNodes = svg.append("g");
    // Parent drops in from the top.
    if (truth) {
      const pg = gNodes.append("g").attr("transform", "translate(340,-60)");
      pg.append("rect").attr("x", -150).attr("y", -28).attr("width", 300).attr("height", 56).attr("rx", 10).attr("fill", "#7c3aed");
      pg.append("text").attr("text-anchor", "middle").attr("y", -4).attr("fill", "#fff").attr("font-weight", 700).attr("font-size", 14).text(a.parent.name);
      pg.append("text").attr("text-anchor", "middle").attr("y", 15).attr("fill", "#ede9fe").attr("font-size", 11).text(`Parent company · ${a.parent.country}`);
      pg.transition().duration(800).ease(d3.easeBackOut).attr("transform", "translate(340,70)");
      kids.forEach((k, i) => {
        gLinks.append("path").attr("stroke", "#7c3aed").attr("stroke-width", 2).attr("d", `M340,98 C340,170 ${kx(i)},170 ${kx(i)},${ky - 30}`)
          .attr("stroke-dasharray", "400 400").attr("stroke-dashoffset", 400).transition().delay(800 + i * 150).duration(500).attr("stroke-dashoffset", 0);
      });
    }
    kids.forEach((k, i) => {
      const g = gNodes.append("g").attr("transform", `translate(${kx(i)},${ky})`);
      g.append("rect").attr("x", -88).attr("y", -30).attr("width", 176).attr("height", 60).attr("rx", 10).attr("fill", "#fff").attr("stroke", truth ? "#7c3aed" : "#cbd5e1").attr("stroke-width", 1.5);
      g.append("text").attr("text-anchor", "middle").attr("y", -6).attr("font-size", 11).attr("font-weight", 700).attr("fill", C.ink).text(k.name.length > 26 ? k.name.slice(0, 25) + "…" : k.name);
      g.append("text").attr("text-anchor", "middle").attr("y", 13).attr("font-size", 11).attr("fill", C.ink2).text(`Tier 2 · ${k.country} · risk ${k.risk ?? "—"}`);
    });
    if (!truth) {
      svg.append("text").attr("x", 340).attr("y", 120).attr("text-anchor", "middle").attr("font-size", 13).attr("fill", C.good).attr("font-weight", 600).text("✓ Three independent suppliers: risk looks spread");
      return;
    }
    // Who they feed, and which parts.
    tier1.forEach((t, i) => {
      const g = gNodes.append("g").attr("transform", `translate(${t1x},${t1y(i)})`).attr("opacity", 0);
      g.append("rect").attr("x", -82).attr("y", -15).attr("width", 164).attr("height", 30).attr("rx", 8).attr("fill", "#eff6ff").attr("stroke", "#2563eb");
      const nm = (a.feeds.find((f) => f.tier1 === t) || {}).tier1_name || t;
      g.append("text").attr("text-anchor", "middle").attr("y", 4).attr("font-size", 11).attr("fill", C.ink).text(nm.length > 24 ? nm.slice(0, 23) + "…" : nm);
      g.transition().delay(1500 + i * 120).duration(300).attr("opacity", 1);
    });
    parts.forEach((p, i) => {
      const g = gNodes.append("g").attr("transform", `translate(${prx},${pry(i)})`).attr("opacity", 0);
      const nm = (a.feeds.find((f) => f.part === p) || {}).part_name || p;
      g.append("rect").attr("x", -70).attr("y", -13).attr("width", 140).attr("height", 26).attr("rx", 7).attr("fill", "#f0fdf4").attr("stroke", "#16a34a");
      g.append("text").attr("text-anchor", "middle").attr("y", 4).attr("font-size", 10).attr("fill", C.ink).text(nm.length > 22 ? nm.slice(0, 21) + "…" : nm);
      g.transition().delay(2100 + i * 90).duration(300).attr("opacity", 1);
    });
    a.feeds.forEach((f, i) => {
      const ci = kids.findIndex((k) => k.id === f.child), ti = tier1.indexOf(f.tier1), pi = parts.indexOf(f.part);
      gLinks.append("path").attr("stroke", "#93c5fd").attr("stroke-width", 1.4).attr("opacity", 0)
        .attr("d", `M${kx(ci) + 88},${ky} C${kx(ci) + 220},${ky} ${t1x - 200},${t1y(ti)} ${t1x - 82},${t1y(ti)}`)
        .transition().delay(1500 + i * 80).duration(400).attr("opacity", 0.9);
      gLinks.append("path").attr("stroke", "#86efac").attr("stroke-width", 1.4).attr("opacity", 0)
        .attr("d", `M${t1x + 82},${t1y(ti)} C${t1x + 120},${t1y(ti)} ${prx - 110},${pry(pi)} ${prx - 70},${pry(pi)}`)
        .transition().delay(2100 + i * 80).duration(400).attr("opacity", 0.9);
    });
  }

  return { money, pct, countTo, worldMap, capacity, bridge, flow, trend, ripple, revealDuplicate, revealParent, tip };
})();
