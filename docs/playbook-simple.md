# The playbook in plain language

This is the short, non-technical version of [`playbook.md`](playbook.md). It explains how a knowledge graph
for Integrated Business Planning (IBP) gets built for a client: what happens at each stage, who you need from
the client, and how you know a stage is finished. No data engineering background is needed. The full playbook
has the technical detail for the people building it.

## What we are building, in one paragraph

A company's planning knowledge is scattered. Suppliers sit in the ERP, customers in the CRM, forecasts in
spreadsheets, and the reasons behind decisions in emails and people's heads. An **enterprise knowledge graph
(EKG)** joins all of it into one connected map of the business. The map holds products, suppliers, customers,
plants, orders, plans, assumptions and decisions, and how each one connects to the others. Once that map exists,
people and AI agents can ask questions that cross systems, such as "if this port closes, which customers'
orders are at risk, and what does it do to margin?", and get an answer in seconds with its sources.

## The one idea to hold on to

**People decide what the business means. The software does the rest.**

The client's experts and our team agree on three things: the questions that matter, how each KPI is defined,
and how the business fits together. Everything else is produced automatically from those agreements: the data
tables, the graph, the documentation and the checks. So when the business changes, we change the agreement in
one place and regenerate everything else; nothing is rebuilt by hand.

## The journey, stage by stage

Each stage is one step of the build. In the prototype each was one "pull request", meaning one reviewed batch
of changes.

### Before we start: set up the engagement

- **What happens:** agree the scope with the sponsor: which planning steps, which business units, which
  regions. Find out who owns each system, and start asking for data access.
- **Who you need:** the business sponsor, the IBP process owner, IT.
- **Watch out for:** data access and security approvals. They are almost always the slowest part, so start them
  on day one.
- **Done when:** scope is signed, you know who owns each system, and access requests are in.

### Stage 1: Agree the questions, the KPIs and the map of the business

- **What happens:** run workshops with each group of users (demand planners, supply planners, finance, sourcing,
  sales). For each group, capture the decisions they make and the questions they can't answer today. Write each
  one down as a **competency question**: a question the finished system must answer. Agree with finance and
  operations exactly how each KPI is calculated. Then sketch the **ontology**: the agreed list of business things
  (supplier, product, order, plan) and how they connect.
- **Who you need:** one or two experts per user group, and the owner of each KPI (finance owns EBITDA, supply
  chain owns on-time delivery).
- **The tip that matters most:** for each question, pick a **real past event** the experts remember, such as last
  year's port delay or a known margin miss. Later, they can judge whether the system's answer is right.
- **Done when:** every question is written down, every KPI definition is signed off, and the experts recognize
  their business in the map.

### Stage 2: Get the data as it really is

- **What happens:** list every system and spreadsheet that holds the data the questions need. Decide which
  system is the master for each thing (customers come from the ERP, account hierarchies from the CRM). Take a
  sample from each source and look for surprises: duplicates, gaps, odd units, different spellings. Each
  surprise goes on a "known issues" list with a plan for fixing it.
- **Who you need:** the owner of each system, and the security reviewer.
- **Done when:** the data owners have reviewed the known issues, and the real past events from Stage 1 can be
  found in the data.

### Stage 3: Organize the data in layers

- **What happens:** the data is stored in three layers. **Bronze** is exactly what arrived, kept as evidence.
  **Silver** is the same data cleaned up, one source at a time. **Gold** is one tidy table per business thing on
  the map. Each planning cycle gets a frozen copy of the data, so a plan can always be traced to exactly what it
  was based on.
- **Who you need:** mostly our team; the data owners answer questions about odd fields.
- **What you'll notice:** this is where missing data shows up. In the prototype, eight things the map needed
  weren't in any system. Each one goes back to the data owners to find.
- **Done when:** every source is loaded, and every difference from the client's own reports has an
  explanation.

### Stage 4: Make sure each real thing appears once

- **What happens:** the same supplier can appear twice in the ERP, a customer can be spelled three ways across
  spreadsheets, and the CRM may not link to the ERP. **Entity resolution** matches these records so that each
  real supplier, customer or product has one identity. Sure matches are merged automatically. Uncertain ones go
  to a **data steward**, a named person at the client, who approves or rejects each one. Their decisions are
  saved and reused every cycle.
- **Who you need:** a data steward from the client.
- **Why it matters:** this step changes answers. In the prototype, the main control board looked like it had two
  suppliers, but both records were the same company, so it really had one. That single-source risk was hidden
  until the duplicates were merged.
- **Done when:** every record has an identity or is flagged, the steward has no open decisions, and nothing
  points at something that doesn't exist.

### Stage 5: Build the graph

- **What happens:** the connected map is generated from the agreed ontology: things become **nodes**, and the
  connections between them become **edges**. Nobody draws it by hand. The same definition produces the graph for
  each technology it will run on: BigQuery Graph for analysis, and Spanner Graph for fast answers to agents.
- **Who you need:** our team; the experts try a few questions on it.
- **What it shows:** questions that take many steps across systems. For example, "Which of our products depend
  on suppliers owned by the same parent company?" is five steps through the map, but one question to the user.
- **Done when:** the experts' sample questions come back with answers they agree with.

### Stage 6: Prove the answers are right

- **What happens:** every competency question from Stage 1 is turned into an automatic test, and its answer is
  checked against what the experts agreed. Hundreds of automatic data checks also run on every refresh: no
  duplicates, no gaps, and rules such as "supplier shares for a part add up to 100%". If anything fails, the new
  data is not released to planners.
- **Who you need:** the experts, to agree the expected answers and do a final walkthrough of their own
  questions.
- **The tip:** deliberately break something (add a duplicate, undo a merge) and confirm the checks catch it. A
  check that has never failed may not be checking anything.
- **Done when:** every question gives the agreed answer, no serious check fails, and each user group has
  accepted its answers.

### Stage 7: Let people and AI agents use it

- **What happens:** we give users and AI agents a small set of simple actions:
  - **find** something by name, even with typos;
  - **follow** its connections;
  - **get a KPI**, broken down any way they need;
  - **explain** why a number changed between two plans.

  Every answer says which data and which plan run it came from. Each role sees only what it is allowed to see:
  for example, sales doesn't see supplier pricing.
- **Who you need:** the security reviewer, to approve who sees what.
- **What it shows:** in the prototype, asked "why did next quarter's margin change?", the system found the $5.25M
  rise, showed which products it came from, and named the price and steel-cost assumptions behind it, the
  decisions that changed them, and who approved those decisions.
- **Done when:** the KPIs match finance's own numbers, each role sees only what was approved, and an AI agent
  can use the actions.

### Stage 8: Hand it over

- **What happens:** the client gets a data dictionary (what every field means), a runbook (what to do each
  planning cycle and when something fails), and notes for running it on Google Cloud. Their team then runs a
  full cycle themselves while we watch.
- **Who you need:** the client team that will run it day to day.
- **Done when:** the client's team has run a cycle on their own, using the runbook.

## What the prototype proved

The prototype used a made-up home-appliance company, with realistic problems planted in its data. It shows:

- **All 15 business questions** answered correctly from the graph, including port-strike exposure, tariff
  impact, the EBITDA gap to budget, and why margin changed.
- **Hidden problems found:** duplicate suppliers, a single-sourced part that looked dual-sourced, and three
  suppliers secretly owned by one parent company.
- **Over 500 automatic data checks** pass on every refresh.
- **9 of 12 KPIs** can be calculated. The other three need data no system had yet (proof of delivery,
  receivables and payables, freight invoices). Finding that out early is part of the value.

## Words you'll hear

| Word | Plain meaning |
|---|---|
| Knowledge graph (EKG) | A connected map of the business: things and how they relate |
| Ontology | The agreed list of business things and how they connect; the blueprint of the map |
| Competency question | A business question the finished system must answer correctly |
| Node / edge | A thing on the map (a supplier) / a connection between things (supplies this part) |
| Bronze, silver, gold | Raw data as it arrived / cleaned data / tidy, business-ready data |
| Entity resolution | Matching duplicate or differently spelled records so each real thing appears once |
| Data steward | The client person who approves uncertain matches |
| Snapshot | A frozen copy of the data for one planning cycle, so plans can be traced back |
| Zero copy | Reading data where it already lives instead of copying it into another system |
| Persona | A type of user (demand planner, CFO) with its own view of the data |
| Agent | AI software that uses the graph's actions to answer questions or propose decisions |
