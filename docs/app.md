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

**Home.** The KPIs for the current planning cycle (revenue and EBITDA against budget, margin, fill rate, forecast accuracy, inventory days, peak capacity), the insights that need the person's attention, the scenarios and plans in this cycle with their approval status, and any metrics that can't be calculated yet because source data is missing. Roles that can't see finance don't get finance KPIs.

**Insights.** Ready-made analyses, one per competency question, grouped by area. A person only sees the insights their role can answer: if a question needs data from a domain the role can't see, it doesn't appear in the list, and opening it directly is refused. Each insight shows a one-line answer, the key figures, the detail (parts, shipments, customers, tables), and a footer with the planning cycle, data snapshot and the query that produced it. Every name links to its page in Explore.

**Explore.** Search for any supplier, part, customer, plan, decision or person from the search box at the top. Each page shows the record's details, a map of what it connects to (click a box to move to it), every connection grouped by type, and the insights it appears in. Search and pages only include what the role can see.

**Metrics.** Every KPI, defined once. Pick a plan, a breakdown (product family, month, plant and so on) and a period. KPIs that can't be calculated yet say which source data is missing. The footer shows which planning run produced the plan.

**Compare plans** (executive and FP&A only). Pick a KPI and two plans. The app shows the change, where it came from by product family and by P&L line, and why: the assumptions added or changed and the decisions behind them, with who approved them.

## A short walkthrough

1. Sign in as Dana Whitfield. Home shows EBITDA $5.65M under budget and capacity at 113% before Black Friday.
2. Open "Port of Long Beach closure" under Needs your attention. Click Lumen Controls Ltd in the parts or shipments list to see the supplier's connections.
3. Open Compare plans as Priya Raman: gross margin rose 1.9 points between last month's plan and this month's consensus, driven by a 4% list price increase and a steel cost assumption that went from 3% to 8%.
4. Switch to Grace Kim (Sales). She sees three insights, no Compare plans, and no supplier pages: the same graph, governed by role.

## Where the code is

| Part | File |
|---|---|
| Web server and API | [`src/vera_ekg/webapp/app.py`](../src/vera_ekg/webapp/app.py) |
| What each screen shows | [`src/vera_ekg/webapp/service.py`](../src/vera_ekg/webapp/service.py) |
| The 15 insights: headlines and layout | [`src/vera_ekg/webapp/insights.py`](../src/vera_ekg/webapp/insights.py) |
| The browser app | [`src/vera_ekg/webapp/static/app.js`](../src/vera_ekg/webapp/static/app.js) |
| Which roles own which questions | [`spec/competency_questions.yaml`](../spec/competency_questions.yaml) |
| Tests | [`tests/test_webapp.py`](../tests/test_webapp.py) |

Next: an "ask anything" box that answers free-form questions through the same access layer, which needs an AI key set as an environment variable.
