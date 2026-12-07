# Presenting the demo

A short web app that shows what the knowledge graph can do, through three stories you click through. It runs on
your laptop, needs no internet and no AI key, and every number on screen is computed live from the graph.
These are the same answers the automated tests check.

## Starting it

Build the data once (or again after pulling changes), then start the demo:

```bash
make build      # Windows: run the build steps in the README
make demo       # Windows: .venv\Scripts\python -m vera_ekg.demo
```

It takes a few seconds to prepare every story for every role, then opens <http://127.0.0.1:8000> in your browser.
Press Ctrl+C in the terminal to stop it. If port 8000 is taken, add `--port 8001`.

## Moving around

- **→ and ←** move through a story's steps; **Esc** goes back to the start page. A presentation clicker that
  sends arrow keys works too.
- **Click any box** in a graph to see what the knowledge graph holds about it, and how it is connected.
- **"Source"** under each number shows where it came from: the plan, the data snapshot, and the test that checks
  it.
- **"Viewing as"** (top right) switches role. Steps a role isn't allowed to see are locked.
- **Links to a step:** each step has its own address, for example `http://127.0.0.1:8000/#margin/3`, so you can
  rehearse or jump straight to a step.

## A 10-minute talk track

**Opening (start page).** "Planning data is spread across the ERP, the CRM, spreadsheets and outside feeds.
We joined them into one connected map of the business, resolved the duplicates, and made every number traceable.
Here are three questions an executive would ask."

### Story 1: A port strike is coming. Who gets hurt? (about 4 minutes)

1. **The event.** "The plan has a scenario: Long Beach closes for two weeks in January."
2. **Shipments caught.** "26 inbound shipments from 13 suppliers are due through that port in those two weeks."
3. **Parts on board.** "They carry 23 different parts. The fastener kit alone goes into 40 products."
4. **Products affected.** "Following the bill of materials up, 40 finished products across all three families
   are affected."
5. **Customers and orders.** "3,276 customer orders worth $33.2M are due in the four weeks after the port reopens.
   Brightline Home Stores is the most exposed."
6. **The money.** "The scenario plan puts $9.5M of revenue and $2.2M of gross margin at risk."

*The point:* the answer crosses logistics, purchasing, engineering, sales and finance data, and it took one
question.

### Story 2: Are we really dual-sourced? (about 3 minutes)

1. **What the ERP says.** "The ERP shows two vendors for the main control board, 60/40. That looks safe."
2. **What the graph knows.** "Both records have the same tax ID: it's one company. The board is single-sourced,
   and 26 products and $59M of open orders depend on it."
3. **The hidden parent.** "Three Chinese suppliers that look unrelated are all owned by Meridian in Hong Kong.
   Their trouble reaches five of our direct suppliers and seven parts."
4. **How common is this?** "It isn't a one-off: four duplicate vendors were merged, a data steward decided ten
   uncertain matches, and 35 parts are single-sourced."

*The point:* the raw data hides risk; the graph finds it.

### Story 3: Why did margin change? (about 3 minutes)

1. **The number.** "Next quarter's gross margin went from 22.2% to 24.2% between last month's plan and this
   month's, worth $5.25M."
2. **Where it came from.** "Mostly refrigeration, and mostly price: revenue up $7.6M, materials up $2.1M."
3. **Why it changed.** "This plan added a 4% price increase and raised the steel cost assumption from 3% to 8%.
   Each change traces back to an approved decision and who approved it."
4. **Can I trust it?** "Each plan was produced by a recorded run, from a frozen data snapshot, and this exact
   question is one of the 15 the system is tested on every build."

*The point:* not just what changed, but why, and who decided.

### The role switch (1 minute, any story)

Switch "Viewing as" to **Sales** and replay Story 1. Sales sees the products and customers at risk, but not the
suppliers or the financials. Margin is locked entirely. "Agents act on behalf of a role and get the same view."

## Questions you may get

- **"Is this real data?"** No: it's a made-up appliance maker with realistic problems planted in its data
  (duplicates, missing links, conflicting spreadsheets). The same build runs on a client's data.
- **"Where does it run in production?"** On Google Cloud: BigQuery reads the data where it lives, BigQuery Graph
  and Spanner Graph hold the graph, and the same functions are served to AI agents. See [`porting.md`](porting.md).
- **"How long does this take for a client?"** See the stages in [`playbook-simple.md`](playbook-simple.md). The
  slowest part is usually data access, not the build.
- **"Can I ask it anything?"** That's the next step: an AI agent that answers free-form questions using these same
  graph functions and cites its sources.

## If something goes wrong

| What you see | What to do |
|---|---|
| "No warehouse yet" when starting | Run `make build` (or the Windows build steps) first |
| The browser doesn't open | Go to <http://127.0.0.1:8000> yourself |
| "Address already in use" | Another copy is running: close it, or add `--port 8001` |
| Numbers look different from this guide | The data was rebuilt with a change; the tests (`make test`) say whether it's still right |
