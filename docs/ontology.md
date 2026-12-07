# Vera IBP ontology v0.1

> Generated from `ontology/` by `python -m vera_ekg.gen_docs`. Do not edit by hand.

**33 node types, 59 edge types, 13 fact tables, 3 reference tables** across the ten canonical domains of the product plan.

- **Nodes** are business entities. One gold table per type, keyed by a master ID from entity resolution.
- **Edges** are typed, directed relationships with properties. One gold table per type.
- **Facts** are time-series values at a planning grain. They stay in tables; the graph points to them by key.
- **Reference tables** are shared lookups (units of measure, currencies).
- Shared dimensions (fiscal calendar, product, customer and geography hierarchies, P&L lines, KPIs) are marked ◆.

## Domain map

Arrows show edge types that connect node types in different domains (count in brackets).

```mermaid
flowchart LR
  product["Product"]
  network["Network"]
  customer["Customer and channel"]
  supplier["Supplier"]
  time["Time and shared reference data"]
  demand["Demand"]
  supply["Supply"]
  finance["Finance"]
  plan["Plan and decision"]
  agent["Agent and value"]
  agent -->|3| plan
  customer -->|2| network
  demand -->|2| customer
  demand -->|1| network
  demand -->|2| product
  finance -->|1| network
  finance -->|1| product
  plan -->|1| agent
  plan -->|3| customer
  plan -->|1| finance
  plan -->|5| network
  plan -->|5| product
  plan -->|2| supplier
  plan -->|1| supply
  product -->|1| network
  supplier -->|2| network
  supplier -->|1| product
  supply -->|2| network
  supply -->|1| product
  supply -->|1| supplier
```

## Product

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `Commodity` | A traded input such as cold-rolled steel, ABS resin or semiconductors; used for cost and tariff scenarios. | `commodity_group`, `hs_code_prefix` |
| `Item` | Anything that is made, bought, stored or sold. Finished goods carry a GS1-style GTIN; components and raw materials are linked to their parents through BOM edges. Maps to gs1:Product. | `item_type`, `gtin`, `brand`, `uom_code`, `lifecycle_stage`, `launch_date`, `phase_out_date`, `unit_weight_kg` |
| `ProductCategory` ◆ | Top of the product hierarchy, e.g. Major Appliances. | - |
| `ProductFamily` ◆ | A group of finished goods planned and reported together, e.g. Refrigeration. | - |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `BomComponent` | (Item)-[:COMPONENT_OF]->(Item) | The source item is a component of the target item (one BOM line). | `valid_from`, `valid_to`, `qty_per` |
| `Cannibalizes` | (Item)-[:CANNIBALIZES]->(Item) | Demand for the source item takes demand from the target item after launch. | `valid_from`, `transfer_rate` |
| `FamilyInCategory` | (ProductFamily)-[:IN_CATEGORY]->(ProductCategory) | A product family belongs to a category. | - |
| `ItemInFamily` | (Item)-[:IN_FAMILY]->(ProductFamily) | A finished good belongs to a product family. | - |
| `MadeOf` | (Item)-[:MADE_OF]->(Commodity) | An item contains a commodity; used to pass commodity cost and tariff changes into item cost. | `kg_per_unit` |
| `Replaces` | (Item)-[:REPLACES]->(Item) | The source item is the successor of the target item, which is being phased out. | `valid_from` |

## Network

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `Region` ◆ | A geography (country, state or sub-region). Regions nest to form the geography hierarchy. | `country_code`, `region_type` |
| `Resource` | A production resource at a plant, such as an assembly line. Follows the ISA-95 work-unit level. Maps to isa95:WorkUnit. | `resource_type`, `weekly_capacity_hours` |
| `Site` | A physical location in the network. Follows the ISA-95 site level. Maps to isa95:Site. | `country_code`, `site_type`, `latitude`, `longitude` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `Lane` | (Site)-[:LANE]->(Site) | A transport lane between two sites, with mode, transit time and cost. | `currency_code`, `mode`, `transit_days`, `cost_per_unit`, `carrier` |
| `ProducedOn` | (Item)-[:PRODUCED_ON]->(Resource) | An item can be produced on a resource (one routing step), at a given rate. | `units_per_hour`, `is_primary` |
| `RegionWithin` | (Region)-[:WITHIN]->(Region) | A region sits inside a larger region. | - |
| `ResourceAtSite` | (Resource)-[:AT_SITE]->(Site) | A resource belongs to a site. | - |
| `SiteInRegion` | (Site)-[:LOCATED_IN]->(Region) | A site is located in a region. | - |

## Customer and channel

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `Channel` ◆ | A route to market, e.g. big-box retail, dealers, builder, e-commerce. | - |
| `Customer` | A customer account. Accounts nest to form the customer hierarchy (parent account to ship-to accounts). | `customer_type`, `is_key_account`, `service_level_target`, `payment_terms_days` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `CustomerChildOf` | (Customer)-[:CHILD_OF]->(Customer) | A customer account rolls up to a parent account. | - |
| `CustomerInChannel` | (Customer)-[:IN_CHANNEL]->(Channel) | A customer buys through a channel. | - |
| `CustomerInRegion` | (Customer)-[:LOCATED_IN]->(Region) | A customer is located in a region. | - |
| `ServedBy` | (Customer)-[:SERVED_BY]->(Site) | A customer is normally served from a distribution center. | `lead_time_days` |

## Supplier

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `Contract` | A supply agreement with prices and terms. | `valid_from`, `valid_to`, `currency_code`, `incoterm`, `price_basis` |
| `Supplier` | A supplier legal entity. Tier 1 supplies the company directly; tier 2 supplies a tier-1 supplier. | `country_code`, `tier`, `risk_score`, `payment_terms_days` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `ContractWith` | (Contract)-[:WITH_SUPPLIER]->(Supplier) | A contract is held with a supplier. | - |
| `Feeds` | (Supplier)-[:FEEDS]->(Supplier) | A tier-2 supplier supplies an item to a tier-1 supplier. | `item_id` |
| `ShipsThrough` | (Supplier)-[:SHIPS_THROUGH]->(Site) | A supplier's goods enter the network through a port. | `share_pct` |
| `SupplierInRegion` | (Supplier)-[:LOCATED_IN]->(Region) | A supplier is located in a region. | - |
| `SupplierOwnedBy` | (Supplier)-[:OWNED_BY]->(Supplier) | A supplier is owned by a parent company (which is also a Supplier node). | - |
| `Supplies` | (Supplier)-[:SUPPLIES]->(Item) | A supplier supplies an item, with lead time, price and share of volume. | `valid_from`, `valid_to`, `currency_code`, `lead_time_days`, `unit_price`, `share_pct`, `capacity_per_week`, `contract_id` |

## Time and shared reference data

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `FiscalPeriod` ◆ | A fiscal week, month, quarter or year. Weeks roll up to months (4-4-5), months to quarters, quarters to years. | `grain`, `start_date`, `end_date`, `fiscal_year` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `PeriodRollsUp` | (FiscalPeriod)-[:ROLLS_UP_TO]->(FiscalPeriod) | A fiscal period rolls up to the next coarser period. | - |

**Reference tables**

- `Currency`: An ISO 4217 currency.
- `UnitOfMeasure`: A unit of measure such as EA, KG or HR.
- `UomConversion`: Conversion factor between two units, optionally item-specific.

## Demand

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `Promotion` | A planned or past trade promotion, e.g. a Black Friday event with a retailer. | `start_week`, `end_week`, `promo_type`, `discount_pct`, `expected_lift_pct` |
| `SalesOrder` | An open customer order line. Closed history is kept in the DemandHistory fact. | `order_date`, `requested_date`, `status`, `quantity`, `unit_price` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `OrderForItem` | (SalesOrder)-[:FOR_ITEM]->(Item) | An order is for an item. | - |
| `OrderShipsFrom` | (SalesOrder)-[:SHIPS_FROM]->(Site) | An order is planned to ship from a site. | - |
| `OrderedBy` | (SalesOrder)-[:ORDERED_BY]->(Customer) | An order was placed by a customer. | - |
| `PromotesItem` | (Promotion)-[:PROMOTES]->(Item) | A promotion covers an item. | - |
| `PromotionWith` | (Promotion)-[:RUNS_WITH]->(Customer) | A promotion runs with a customer. | - |

**Facts** (stay in tables)

| Fact | Grain | Description | Measures |
|---|---|---|---|
| `DemandHistory` | item_id, customer_id, fiscal_week | Weekly shipped units and gross sales by item and customer. | `units_shipped`, `units_ordered`, `gross_sales` |
| `ForecastValue` | plan_version_id, item_id, customer_id, fiscal_week | Forecast units by item, customer and week for one demand plan version (statistical, sales input or consensus). | `forecast_type`, `units` |
| `PosSellout` | item_id, customer_id, fiscal_week | Weekly retailer sell-out (point of sale) and store inventory, for demand sensing. | `units_sold`, `store_inventory` |
| `PriceListEntry` | item_id, channel_id, fiscal_month | List and net price by item, channel and fiscal month. | `list_price`, `net_price` |

## Supply

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `PurchaseOrder` | An open purchase order line with a supplier. | `currency_code`, `order_date`, `due_date`, `status`, `quantity`, `unit_price` |
| `Shipment` | An inbound shipment in transit, carrying one or more purchase orders through a port. | `mode`, `departure_date`, `eta`, `status` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `PoDeliversTo` | (PurchaseOrder)-[:DELIVERS_TO]->(Site) | A purchase order delivers to a site. | - |
| `PoForItem` | (PurchaseOrder)-[:FOR_ITEM]->(Item) | A purchase order is for an item. | - |
| `PoToSupplier` | (PurchaseOrder)-[:ORDERED_FROM]->(Supplier) | A purchase order is placed with a supplier. | - |
| `ShipmentCarries` | (Shipment)-[:CARRIES]->(PurchaseOrder) | A shipment carries a purchase order. | - |
| `ShipmentViaPort` | (Shipment)-[:VIA_PORT]->(Site) | A shipment enters the network through a port. | - |

**Facts** (stay in tables)

| Fact | Grain | Description | Measures |
|---|---|---|---|
| `CapacityWeekly` | resource_id, fiscal_week | Available hours by resource and week. | `available_hours` |
| `InventoryPolicy` | item_id, site_id | Safety stock, reorder point and target days of supply by item and site. | `valid_from`, `safety_stock`, `reorder_point`, `target_days_of_supply` |
| `InventorySnapshot` | item_id, site_id, fiscal_week | Weekly inventory position by item and site. | `on_hand`, `in_transit`, `allocated` |
| `SupplyPlanValue` | plan_version_id, item_id, site_id, fiscal_week | Planned production, receipts and projected inventory by item, site and week, for one supply plan version. | `planned_production`, `planned_receipts`, `projected_inventory`, `resource_hours_used` |

## Finance

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `PnlLine` ◆ | A line of the management P&L (revenue, COGS lines, freight, tariffs, gross margin, SG&A, EBITDA). Lines roll up to subtotals. | `line_type`, `sign`, `is_subtotal`, `sort_order` |
| `Tariff` | An import duty on a commodity from an origin, with a rate and an effective date. | `rate_pct`, `effective_date`, `legal_reference` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `PnlRollsUp` | (PnlLine)-[:ROLLS_UP_TO]->(PnlLine) | A P&L line rolls up to a subtotal line. | - |
| `TariffFromOrigin` | (Tariff)-[:FROM_ORIGIN]->(Region) | A tariff applies to goods from an origin region. | - |
| `TariffOnCommodity` | (Tariff)-[:APPLIES_TO]->(Commodity) | A tariff applies to a commodity. | - |

**Facts** (stay in tables)

| Fact | Grain | Description | Measures |
|---|---|---|---|
| `ActualPnl` | pnl_line_id, product_family_id, fiscal_month | Closed actuals by P&L line, product family and fiscal month. | `amount` |
| `BudgetValue` | pnl_line_id, product_family_id, fiscal_month | Annual budget by P&L line, product family and fiscal month. | `amount` |
| `FinancialPlanValue` | plan_version_id, pnl_line_id, product_family_id, fiscal_month | The financial view of one plan version, by P&L line, product family and fiscal month. | `amount` |
| `FxRate` | currency_code, fiscal_month | Monthly average exchange rate to USD. | `rate_to_usd` |
| `StandardCost` | item_id, site_id, fiscal_year | Standard unit cost by item, site and fiscal year, split into material, labor, overhead and inbound freight. | `material_cost`, `labor_cost`, `overhead_cost`, `freight_cost` |

## Plan and decision

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `Assumption` | A stated input to a scenario, such as "4% price increase from FY27-M04" or "Long Beach closed 2 weeks". | `valid_from`, `valid_to`, `assumption_type`, `statement`, `value`, `unit` |
| `Decision` | A choice made in the IBP cycle, with its rationale. | `statement`, `status`, `decided_at`, `rationale` |
| `DecisionOption` | One option considered for a decision, chosen or rejected, with its impact. | `description`, `ebitda_impact_usd`, `service_impact_pct`, `chosen` |
| `Gap` | A difference that needs a decision, e.g. demand above capacity or EBITDA below budget. | `gap_type`, `amount`, `unit`, `period_id` |
| `Person` | A person who owns plans or approves decisions, with their IBP role. | `persona`, `function` |
| `PlanVersion` | One demand, supply or financial plan for a scenario. An approved version is a tagged Iceberg snapshot. | `plan_type`, `version_no`, `status`, `iceberg_tag`, `created_at` |
| `PlanningCycle` | One monthly IBP cycle. Records the data snapshot tag every plan in the cycle reads, so all plans see the same data. | `cycle_month`, `status`, `data_snapshot_tag` |
| `Run` | A query, forecast model, solver or agent tool execution. Every number shown to a person traces to a run. | `run_type`, `tool_name`, `started_at`, `parameters_json`, `input_snapshot_tag` |
| `Scenario` | A coherent set of assumptions to plan against. Each scenario is an Iceberg branch of the plan tables. | `scenario_type`, `status`, `iceberg_branch` |
| `StrategicTarget` | A strategic or annual target, e.g. EBITDA margin 12% in FY27. Minimal in v1. | `target_value`, `fiscal_year` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `ApprovedBy` | (Decision)-[:APPROVED_BY]->(Person) | A decision was approved by a person. | - |
| `AssumptionAbout` | (Assumption)-[:ABOUT]->(Commodity / Item / ProductFamily / Customer / Site / Supplier / Region) | An assumption concerns a commodity, item, family, customer, site, supplier or region. | - |
| `DecisionAffects` | (Decision)-[:AFFECTS]->(Item / Supplier / Site / Customer / PurchaseOrder) | A decision affects an item, supplier, site, customer or purchase order. | - |
| `DecisionChanges` | (Decision)-[:CHANGES]->(Assumption) | A decision changed an assumption for the next plan. | - |
| `DecisionHasOption` | (Decision)-[:HAS_OPTION]->(DecisionOption) | A decision considered an option. | - |
| `DecisionResolves` | (Decision)-[:RESOLVES]->(Gap) | A decision resolves a gap. | - |
| `DerivedFrom` | (PlanVersion)-[:DERIVED_FROM]->(PlanVersion) | A plan version was built from another (e.g. the supply plan from the consensus demand plan). | - |
| `GapFoundIn` | (Gap)-[:FOUND_IN]->(PlanVersion) | A gap was found in a plan version. | - |
| `GapScopedTo` | (Gap)-[:SCOPED_TO]->(ProductFamily / Customer / Site / Resource / PnlLine) | A gap concerns a product family, customer, site, resource or P&L line. | - |
| `PlanOwnedBy` | (PlanVersion)-[:OWNED_BY]->(Person) | A plan version is owned by a person. | - |
| `RunInCycle` | (Run)-[:READ_SNAPSHOT_OF]->(PlanningCycle) | A run read the data snapshot of a planning cycle. | - |
| `RunProduced` | (Run)-[:PRODUCED]->(PlanVersion) | A run produced a plan version. | - |
| `ScenarioInCycle` | (Scenario)-[:IN_CYCLE]->(PlanningCycle) | A scenario belongs to a planning cycle. | - |
| `ScenarioUses` | (Scenario)-[:USES]->(Assumption) | A scenario uses an assumption. | - |
| `TargetMeasuredBy` | (StrategicTarget)-[:MEASURED_BY]->(Kpi) | A strategic target is measured by a KPI. | - |
| `VersionOfScenario` | (PlanVersion)-[:VERSION_OF]->(Scenario) | A plan version belongs to a scenario. | - |

## Agent and value

**Nodes**

| Node | Description | Properties |
|---|---|---|
| `Agent` | An AI agent in the hierarchy (orchestrator, process or task agent). | `agent_type`, `ibp_step`, `default_autonomy` |
| `AgentAction` | Something an agent proposed or did, with the autonomy level it used and a reasoning summary. | `action_type`, `autonomy_used`, `status`, `created_at`, `reasoning_summary` |
| `Kpi` ◆ | A metric from the semantic layer's registry, defined once and used by dashboards, agents and finance. | `definition`, `unit`, `direction` |
| `Policy` | A rule that bounds what an agent may do alone, e.g. "expedites above $25k need approval". | `currency_code`, `rule`, `threshold_value`, `threshold_unit`, `max_autonomy` |
| `ValueLedgerEntry` | Value credited to an agent action, in KPI movement and dollars, with finance verification. | `amount_usd`, `kpi_delta`, `period_id`, `verified_by_finance` |

**Edges**

| Edge | Pattern | Description | Properties |
|---|---|---|---|
| `ActionBy` | (AgentAction)-[:PERFORMED_BY]->(Agent) | An action was performed by an agent. | - |
| `ActionOnBehalfOf` | (AgentAction)-[:ON_BEHALF_OF]->(Person) | An action was taken on behalf of a person, under that person's access. | - |
| `ActionProposed` | (AgentAction)-[:PROPOSED]->(Decision) | An action proposed a decision. | - |
| `ActionUnderPolicy` | (AgentAction)-[:UNDER_POLICY]->(Policy) | An action was checked against a policy. | - |
| `ActionUsedRun` | (AgentAction)-[:USED_RUN]->(Run) | An action relied on a run (query, model or solver). | - |
| `AgentGovernedBy` | (Agent)-[:GOVERNED_BY]->(Policy) | An agent is bound by a policy. | - |
| `LedgerCredits` | (ValueLedgerEntry)-[:CREDITS]->(AgentAction) | A value ledger entry credits an agent action. | - |
| `LedgerMoved` | (ValueLedgerEntry)-[:MOVED]->(Kpi) | A value ledger entry records movement in a KPI. | - |

## Metrics registry

Defined once in `ontology/metrics.yaml`; each metric becomes a `Kpi` node, and its SQL is what `get_metrics` computes. A metric no source can compute yet says what data is missing.

| ID | Metric | Definition | Unit | Grain | Computed |
|---|---|---|---|---|---|
| `KPI-FCST-ACC` | Forecast accuracy | 1 minus weighted MAPE of the consensus forecast at item x customer x month, lagged one month, weighted by actual units. | ratio | item, customer, fiscal_month | yes |
| `KPI-FCST-BIAS` | Forecast bias | Sum of forecast minus actual over sum of actual for the same grain and lag as forecast accuracy. Positive means over-forecasting. | ratio | item, customer, fiscal_month | yes |
| `KPI-FILL-RATE` | Fill rate | Units shipped on the first shipment over units ordered. | ratio | item, customer, fiscal_week | yes |
| `KPI-OTIF` | On time in full | Share of order lines delivered complete on or before the requested date. | ratio | customer, fiscal_week | no: Delivery records per order line (delivered quantity and date). The ERP extract has orders and weekly shipments but no proof of delivery. |
| `KPI-INV-DAYS` | Inventory days of supply | On-hand inventory divided by average daily forward demand over the next 13 weeks. | days | item, site, fiscal_week | yes |
| `KPI-REVENUE` | Net revenue | Net sales after promotions and price adjustments. | USD | product_family, fiscal_month | yes |
| `KPI-GM-PCT` | Gross margin percent | Net revenue minus cost of goods sold (material, labor, overhead, freight, tariffs), over net revenue. | ratio | product_family, fiscal_month | yes |
| `KPI-EBITDA` | EBITDA | Gross margin minus SG&A, before depreciation and amortization. | USD | product_family, fiscal_month | yes |
| `KPI-EBITDA-PCT` | EBITDA margin | EBITDA over net revenue. | ratio | product_family, fiscal_month | yes |
| `KPI-CCC` | Cash conversion cycle | Days inventory outstanding plus days sales outstanding minus days payables outstanding. | days | fiscal_month | no: Receivables and payables balances (or invoices with due and paid dates) by month. Payment terms are known, but not what was actually paid when. |
| `KPI-CAP-UTIL` | Capacity utilization | Planned resource hours over available resource hours. | ratio | resource, fiscal_week | yes |
| `KPI-PREMIUM-FREIGHT` | Premium freight spend | Spend on expedited and air freight above the standard lane cost. | USD | fiscal_month | no: Freight invoices by shipment with mode, so actual cost can be compared with the standard lane cost. Lanes and standard costs are known; invoices are not. |

## Competency questions

What the EKG must answer, from the R1 features of the product plan. Each has a planted story in the mock data.

| ID | Question | R1 feature | Planted story |
|---|---|---|---|
| CQ01 | Which single-sourced components put the most finished goods and open customer orders at risk, counting every BOM level? | Control tower and disruption response | The main control board has one tier-1 supplier and is used in most refrigerators and laundry products, so it ranks first. In the raw ERP data it looks dual-sourced, because that supplier was entered twice; only entity resolution reveals the single source. |
| CQ02 | If the Port of Long Beach closes for two weeks, which inbound shipments, components, finished goods, customer orders and revenue are exposed? | Control tower and disruption response | Several in-transit ocean shipments of Asian components are routed through Long Beach during the strike window. |
| CQ03 | Which suppliers share a parent company, and how much of our component spend depends on that parent? | Supplier risk sensing | Three tier-2 resin and steel suppliers that look independent roll up to one parent group in the same region. |
| CQ04 | What was the EBITDA impact of the air-freight expedite decision, who approved it, which agent proposed it, and which options were rejected? | Decision P&L impact (air freight) | An approved decision to air-freight control boards, with three options considered and the cost-versus-lost-margin trade-off recorded. |
| CQ05 | Which components contain steel from the origin hit by the new tariff, and what is the cost impact by product family? | Tariff and landed-cost scenarios (R2 feature, data seeded in v1) | A 25% tariff on cold-rolled steel from one origin takes effect mid-year. |
| CQ06 | Which product families and P&L lines drive the EBITDA gap against budget in the current cycle's consensus plan? | Plan-to-budget reconciliation | Cooking is behind budget on revenue, and refrigeration margin is squeezed by steel cost. |
| CQ07 | For a given scenario, what are revenue, COGS, gross margin and EBITDA by month and product family? | Volume-to-value translation | The consensus and port-strike scenarios each have a financial plan version produced by a financial engine run. |
| CQ08 | Why did the plan-of-record gross margin for the next quarter change between last cycle and this cycle? | Decision log and plan-vs-actual tracker | Between cycles, a price-increase assumption was added and a steel-cost assumption changed after a decision. |
| CQ09 | Which existing products does the new washer cannibalize, and how much phase-out inventory is at risk? | Launch and phase-out planner (R2 feature, data seeded in v1) | A new front-load washer launches and replaces an older model while that model still holds stock. |
| CQ10 | Which key accounts' sales inputs persistently bias the consensus forecast? | Consensus forecasting with bias detection | One big-box retailer's sales inputs run about 15% above actuals every month. |
| CQ11 | Which resources are over capacity in the consensus supply plan, and which products and customers are affected? | Constrained supply planning | The refrigeration assembly line in Tennessee runs above 100% in the Black Friday build weeks. |
| CQ12 | Which master data records conflict across source systems (duplicate suppliers or customers, mismatched lead times or units)? | Self-healing master data | The same suppliers and customers appear under different names and IDs in the ERP, CRM and planning sheet; some lead times differ. |
| CQ13 | Which agent actions delivered value this cycle, which KPI did each move, how many dollars, and at what autonomy level? | Value ledger | A handful of approved agent actions (expedite, rebalance, master data fix) have verified value ledger entries. |
| CQ14 | For a number in the executive pack (e.g. next-quarter EBITDA in the consensus scenario), which run produced it, from which data snapshot, and under whose ownership? | Agent policy and audit console; grounded numbers | Every plan version links to the run that produced it and the cycle's data snapshot tag. |
| CQ15 | Under the port-strike scenario, which key accounts face OTIF risk, ranked by revenue at risk? | Control tower and disruption response | Key accounts have Presidents' Day orders (FY27-W06 to W09) for products that use the delayed main control boards. |
