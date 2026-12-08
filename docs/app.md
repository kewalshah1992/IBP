# Vera IBP: the app

Vera IBP is the web app that planners, finance and leaders at Halvern use to work with the enterprise knowledge graph. It runs on your laptop, needs no internet connection and no AI key, and every number on screen comes from the same validated graph that the test suite checks.

## Start it

Build the warehouse once (see the [README](../README.md) quick start), then:

```bash
make app
```

On Windows, from the repository folder:

```
.venv\Scripts\python -m vera_ekg.webapp
```

It loads the knowledge graph (under a minute), prints `Vera IBP is running at http://127.0.0.1:8000` and opens your browser. Press Ctrl+C to stop it. Use `--port 8080` for another port and `--no-browser` to skip opening the browser.

## Sign in

Pick a person. Each person has a role in [`spec/access_policy.yaml`](../spec/access_policy.yaml), and the role decides what the app shows:

| Person | Role | What they see |
|---|---|---|
| Dana Whitfield, VP Supply Chain | Executive | Everything: all 15 insights, every metric, plan comparison |
| Priya Raman, FP&A manager | FP&A | Everything, with finance metrics up front |
| Luis Ortega | Demand planner | Demand, supply and plans, but not suppliers or finance (8 insights) |
| Hannah Brooks | Supply planner | Supply, suppliers, demand and plans, but not finance (11 insights) |
| Omar Haddad | Sourcing | Suppliers, parts and cost (2 insights) |
| Grace Kim, Chief Commercial Officer | Sales | Customers, demand and agent value, but not suppliers or finance (3 insights) |
| Ethan Novak | Data steward | Master data only (2 insights) |

In production, sign-in would come from the company's identity provider; the roles stay the same.

## The screens

**Control tower** (the home page). The cycle's KPIs across the top, then:

- **A live map of the supply network.** Suppliers sized by open purchase orders and colored by risk score, Halvern's plants, distribution centers and ports, and every shipment on the water as a moving line. Shipments due at the Port of Long Beach while the port-strike scenario has it closed are red, and the port pulses. Hover for detail; click to open.
- **Capacity vs. load by week** for each production line in the consensus supply plan, with the overload zone shaded and the peak marked.
- **EBITDA bridge** from budget to the consensus plan, by product family.
- **Where the order book comes from:** open orders flowing from product family to channel to customer.
- **Trends:** forecast accuracy by planning cycle, fill rate over the last 26 weeks.
- What needs attention, and this cycle's scenarios.

Each part only appears when the role can see the data behind it: Sales gets the order book and trends, but no supplier map or financials.

**What-if** (roles that can see the supply network). Pick a port closure or a supplier outage, a start week and a duration (1 to 3 weeks). The screen traces the disruption through the graph, step by step: shipments or purchase orders held up, parts short, products that can't be built, customers affected. Counters show the parts held up, products, orders exposed, and revenue and gross margin at risk. For the planned 2-week Long Beach closure the money comes straight from the scenario plan and is marked "from scenario plan"; every other case is marked "estimate" and scaled from it by the value of the parts held up. A supplier outage only stops parts nobody else supplies; the rest are shown as covered.

**Hidden risks** (roles that can see suppliers). Two side-by-side reveals of what the ERP says versus what the graph knows. Flip each one:

1. The ERP lists two vendors for the main control board, 60/40. They share a tax ID: one company, a single source, with 26 products and $59.4M of open orders behind it.
2. Three tier-2 suppliers in China look independent. They share a parent, Meridian Industrial Holdings, which reaches 5 direct suppliers, 7 parts and 39 products.

Then the totals: duplicate vendors merged, spreadsheet names matched, steward decisions and single-sourced parts.

**Insights.** Ready-made analyses, one per competency question, grouped by area. A person only sees the insights their role can answer: if a question needs data from a domain the role can't see, it doesn't appear in the list, and opening it directly is refused. Each insight shows a one-line answer, the key figures, the detail (parts, shipments, customers, tables), and a footer with the planning cycle, data snapshot and the query that produced it. Every name links to its page in Explore.

**Explore.** Search for any supplier, part, customer, plan, decision or person from the search box at the top. Each page shows the record's details, a map of what it connects to (click a box to move to it), every connection grouped by type, and the insights it appears in. Search and pages only include what the role can see.

**Metrics.** Every KPI, defined once. Pick a plan, a breakdown (product family, month, plant and so on) and a period. KPIs that can't be calculated yet say which source data is missing. The footer shows which planning run produced the plan.

**Compare plans** (executive and FP&A only). Pick a KPI and two plans. The app shows the change, where it came from by product family and by P&L line, and why: the assumptions added or changed and the decisions behind them, with who approved them.

## A short walkthrough

1. **Sign in as Dana Whitfield** (executive). The control tower opens with the map: $4.9M of shipments are heading into Long Beach during the planned closure. The capacity chart shows the French door line at 113% before the holidays, and the bridge shows EBITDA $5.7M under budget, mostly in Cooking.
2. **Click "Run a what-if".** The planned 2-week Long Beach closure ripples out: 26 shipments, 23 parts, 40 products, 21 customers and $9.5M of revenue at risk. Drag the duration to 1 week and watch it halve. Switch to Supplier outage and pick Lumen Controls.
3. **Open Hidden risks** and flip each view to "What the graph knows". This is where the audience sees why the graph matters.
4. **Switch to Grace Kim** (Sales). The same app shows her order book and service levels, with no supplier map, no What-if and no Hidden risks: the same graph, governed by role.

## Where the code is

| Part | File |
|---|---|
| Web server and API | [`src/vera_ekg/webapp/app.py`](../src/vera_ekg/webapp/app.py) |
| What each screen shows | [`src/vera_ekg/webapp/service.py`](../src/vera_ekg/webapp/service.py) |
| The 15 insights: headlines and layout | [`src/vera_ekg/webapp/insights.py`](../src/vera_ekg/webapp/insights.py) |
| Control tower, What-if and Hidden risks data | [`src/vera_ekg/webapp/views.py`](../src/vera_ekg/webapp/views.py) |
| The browser app | [`src/vera_ekg/webapp/static/app.js`](../src/vera_ekg/webapp/static/app.js) |
| Charts, map, ripple and reveal | [`src/vera_ekg/webapp/static/viz.js`](../src/vera_ekg/webapp/static/viz.js) |
| Which roles own which questions | [`spec/competency_questions.yaml`](../spec/competency_questions.yaml) |
| Tests | [`tests/test_webapp.py`](../tests/test_webapp.py) |

The charts use d3, d3-sankey, topojson-client and the Natural Earth world map from world-atlas, copied into [`src/vera_ekg/webapp/static/vendor/`](../src/vera_ekg/webapp/static/vendor/) with their licenses so the app works offline.

Next: an "ask anything" box that answers free-form questions through the same access layer, which needs an AI key set as an environment variable.
