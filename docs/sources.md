# Source systems for Halvern Home Appliances (fictional)

> Generated from `spec/sources.yaml` by `python -m vera_ekg.gen_docs`. Do not edit by hand.

Run `make data` to generate the data into `data/raw/<system>/` (source tables) and `data/truth/` (the resolved truth and `answer_key.json`).

## SAP-like ERP (`erp`, parquet)

Materials, plants, vendors, customers, BOMs, routings, orders, stock, costs, prices and the general ledger. Uses SAP-style field names, zero-padded keys and calendar dates.

| Table | Description | Key | Feeds |
|---|---|---|---|
| `mara` | Material master, with custom planning fields for lifecycle stage, launch and phase-out dates | MATNR | `Item` |
| `t006a` | Units of measure | MSEHI | `UnitOfMeasure` |
| `marm` | Alternative units of measure by material | MATNR, MEINH | `UomConversion` |
| `t023` | Material groups with family and category | MATKL | `ProductFamily`, `ProductCategory` |
| `t001w` | Plants, distribution centers and the contract manufacturer | WERKS | `Site` |
| `marc` | Material data by site, including safety stock and reorder point | MATNR, WERKS | `InventoryPolicy` |
| `lfa1` | Vendor master, with payment terms (ZTERM) and a custom port-of-entry field | LIFNR | `Supplier`, `SupplierInRegion`, `ShipsThrough` |
| `purchasing_info_record` | Vendor prices, lead times, order units and quota shares by material | INFNR | `Supplies` |
| `stpo` | Bill of materials lines | STLNR, POSNR | `BomComponent` |
| `crhd` | Work centers (production lines) | ARBPL | `Resource`, `ResourceAtSite` |
| `routing` | Which work center makes each material, at what rate | MATNR, ARBPL | `ProducedOn` |
| `kapa_weekly` | Available hours by work center and week start date | ARBPL, WEEK_START | `CapacityWeekly` |
| `kna1` | Customer master with a CRM cross-reference, delivering DC and delivery lead time | KUNNR | `Customer`, `CustomerInRegion`, `CustomerInChannel`, `ServedBy` |
| `sales_order_open` | Open sales order lines | VBELN, POSNR | `SalesOrder`, `OrderedBy`, `OrderForItem`, `OrderShipsFrom` |
| `sales_history` | Weekly ordered and billed quantities by customer and material | KUNNR, MATNR, WEEK_ENDING | `DemandHistory` |
| `po_open` | Open purchase order lines | EBELN, EBELP | `PurchaseOrder`, `PoToSupplier`, `PoForItem`, `PoDeliversTo` |
| `stock_weekly` | Weekly stock snapshots by material and site | MATNR, WERKS, SNAPSHOT_DATE | `InventorySnapshot` |
| `standard_cost` | Standard cost by material, site and fiscal year | MATNR, WERKS, GJAHR | `StandardCost` |
| `price_list` | List and net prices by material, distribution channel and validity dates | MATNR, VTWEG, DATAB | `PriceListEntry` |
| `gl_actuals` | General ledger balances by year, period, account and profit center | GJAHR, POPER, RACCT, PRCTR | `ActualPnl` |
| `tms_lanes` | Transport lanes and rates from the transport management system | FROM_LOC, TO_LOC, MODE | `Lane` |
| `inbound_shipments` | Advance shipping notices for inbound ocean freight | SHIPMENT_NO | `Shipment`, `ShipmentViaPort` |
| `shipment_items` | Purchase order lines on each inbound shipment | SHIPMENT_NO, EBELN, EBELP | `ShipmentCarries` |
| `tcurr` | Monthly exchange rates | FCURR, TCURR, GDATU | `FxRate`, `Currency` |
| `fiscal_calendar` | The 4-4-5 fiscal calendar | FISCAL_YEAR, WEEK | `FiscalPeriod`, `PeriodRollsUp` |
| `contracts` | Supply agreements (outline agreements) | EBELN | `Contract`, `ContractWith` |

## Salesforce-like CRM (`crm`, parquet)

Customer accounts and their hierarchy, sales channels, the product catalog and trade promotions. 18-character record IDs.

| Table | Description | Key | Feeds |
|---|---|---|---|
| `account` | Accounts with parent account, channel and an ERP customer number | Id | `Customer`, `CustomerChildOf`, `CustomerInChannel`, `CustomerInRegion`, `Channel` |
| `product2` | Product catalog keyed by model code | Id | `Item` |
| `promotion__c` | Trade promotions by account | Id | `Promotion`, `PromotionWith` |
| `promotion_product__c` | Products in each promotion | Id | `PromotesItem` |

## Planning spreadsheets (`planning_sheet`, csv)

Exports from the spreadsheets that sales, FP&A, procurement and cost engineering keep. Human-typed names, US date strings, wide layouts.

| Table | Description | Key | Feeds |
|---|---|---|---|
| `sales_forecast_input` | Current cycle sales inputs by account, model and week | Account, Model, Week Starting | `ForecastValue` |
| `consensus_history` | Legacy monthly cycles before the Vera app went live, with sales inputs and consensus by account, model and week | Cycle, Account, Model, Week Starting | `ForecastValue`, `PlanVersion` |
| `fpa_gl_mapping` | GL accounts mapped to management P&L lines | GL Account | `ActualPnl` |
| `budget_fy27` | FY27 budget by P&L line and family, one column per fiscal period | Line, Family | `BudgetValue` |
| `supplier_lead_times` | Quoted lead times from the supplier portal | Supplier, Part Number | `Supplies` |
| `sub_tier_suppliers` | Tier-2 suppliers disclosed by tier-1 suppliers | Tier 1 Supplier, Tier 2 Supplier, Part Number | `Feeds`, `Supplier` |
| `product_transitions` | Product launches and the models they replace, with demand transfer rates | Old Model, New Model | `Cannibalizes`, `Replaces` |
| `pnl_structure` | Management P&L lines, their type, sign, subtotals and parent line | Line Code | `PnlLine`, `PnlRollsUp` |
| `material_commodity_content` | Commodity content of parts from cost engineering | Part Number, Commodity Code | `MadeOf` |

## External feeds (`external`, parquet)

Third-party and reference data.

| Table | Description | Key | Feeds |
|---|---|---|---|
| `ports` | Port reference data | LOCODE | `Site` |
| `port_events` | Port status events such as closures | event_id | `Assumption` |
| `tariff_notices` | Published tariff notices | Notice ID | `Tariff`, `TariffOnCommodity`, `TariffFromOrigin` |
| `business_registry` | Company registry with legal names, tax IDs, risk scores and corporate parents | Registry ID | `Supplier`, `SupplierOwnedBy` |
| `retail_pos` | Weekly sell-out and store stock from retailers, by retailer location and GTIN | Retailer, Location, GTIN, Week Ending | `PosSellout` |
| `commodity_prices` | Monthly commodity prices | Commodity Code, Month Start | `Commodity` |
| `commodities` | Commodity reference list | Commodity Code | `Commodity` |
| `geo_reference` | Countries, states and regions with their parents | Geo Code | `Region`, `RegionWithin` |

## Vera IBP app (`vera_app`, parquet)

The Vera IBP app itself, live from the FY26-M11 cycle. It runs on the knowledge graph, so its tables already use master IDs and ontology column names: planning cycles, scenarios, plan versions and their values, runs, assumptions, gaps, decisions, people, agents, policies, actions, KPIs and the value ledger. Earlier cycles were migrated from the planning spreadsheets.

Tables (already ontology-shaped): `planning_cycle`, `scenario`, `plan_version`, `run`, `assumption`, `gap`, `decision`, `decision_option`, `person`, `strategic_target`, `agent`, `policy`, `agent_action`, `kpi`, `value_ledger_entry`, `scenario_in_cycle`, `scenario_uses`, `version_of_scenario`, `derived_from`, `gap_found_in`, `gap_scoped_to`, `assumption_about`, `decision_resolves`, `decision_has_option`, `decision_changes`, `decision_affects`, `approved_by`, `plan_owned_by`, `run_produced`, `run_in_cycle`, `target_measured_by`, `action_by`, `action_under_policy`, `action_proposed`, `action_used_run`, `action_on_behalf_of`, `agent_governed_by`, `ledger_credits`, `ledger_moved`, `supply_plan_value`, `financial_plan_value`, `forecast_value`

## System of record and master IDs

| Node type | System | Table | Key | Master ID |
|---|---|---|---|---|
| `Item` | erp | `mara` | MATNR | ITM-{MATNR as integer} |
| `ProductFamily` | erp | `t023` | ZZ_FAMILY | PF-REF \| PF-LAU \| PF-COOK |
| `ProductCategory` | erp | `t023` | ZZ_CATEGORY | PC-MAJOR |
| `Commodity` | external | `commodities` | Commodity Code | {Commodity Code} |
| `Region` | external | `geo_reference` | Geo Code | REG-{Geo Code} |
| `Site` | erp | `t001w` | WERKS | SITE-{WERKS}; ports SITE-{LOCODE} from external.ports |
| `Resource` | erp | `crhd` | ARBPL | RES-{ARBPL} |
| `Channel` | erp | `kna1` | VTWEG | CH-{VTWEG} |
| `Customer` | erp | `kna1` | KUNNR | CUS-{KUNNR as integer}; hierarchy and channel names from crm.account |
| `Supplier` | erp | `lfa1` | LIFNR | SUP-{LIFNR as integer} of the oldest record when duplicates merge; tier-2 and parents SUP-X{Registry ID} |
| `Contract` | erp | `contracts` | EBELN | CON-{EBELN} |
| `SalesOrder` | erp | `sales_order_open` | VBELN, POSNR | SO-{VBELN}-{POSNR} |
| `Promotion` | crm | `promotion__c` | Id | PROMO-{Id} |
| `PurchaseOrder` | erp | `po_open` | EBELN, EBELP | PO-{EBELN}-{EBELP} |
| `Shipment` | erp | `inbound_shipments` | SHIPMENT_NO | SHP-{supplier LIFNR}-{fiscal week of ETA} |
| `FiscalPeriod` | erp | `fiscal_calendar` | FISCAL_YEAR, WEEK | FY27-W05 \| FY27-M02 \| FY27-Q1 \| FY27 |
| `PnlLine` | planning_sheet | `pnl_structure` | Line Code | PNL-{Line Code} |
| `Tariff` | external | `tariff_notices` | Notice ID | TAR-{effective year}-{sequence} |
| `Kpi` | vera_app | `kpi` | id | KPI-* from ontology/metrics.yaml |
| `PlanningCycle` | vera_app | `planning_cycle` | id | native |
| `Scenario` | vera_app | `scenario` | id | native |
| `PlanVersion` | vera_app | `plan_version` | id | native; legacy cycles PV-{cycle}-POR-{SI\|DEM} |
| `Assumption` | vera_app | `assumption` | id | native |
| `Gap` | vera_app | `gap` | id | native |
| `Decision` | vera_app | `decision` | id | native |
| `DecisionOption` | vera_app | `decision_option` | id | native |
| `Person` | vera_app | `person` | id | native |
| `StrategicTarget` | vera_app | `strategic_target` | id | native |
| `Run` | vera_app | `run` | id | native |
| `Agent` | vera_app | `agent` | id | native |
| `Policy` | vera_app | `policy` | id | native |
| `AgentAction` | vera_app | `agent_action` | id | native |
| `ValueLedgerEntry` | vera_app | `value_ledger_entry` | id | native |

## Known quirks

| ID | Where | Quirk | Handled in |
|---|---|---|---|
| Q01 | erp.lfa1 | Four suppliers have a second vendor record under a name variant (e.g. LUMEN CONTROLS LIMITED). Three share a tax ID with the original; one does not. | PR 4 |
| Q02 | erp.po_open | About 40% of Lumen purchase orders and part of the main control board quota sit on the duplicate vendor, so the board looks dual-sourced until vendors are merged. | PR 4 |
| Q03 | erp.kna1 | A quarter of dealers and builders have no CRM ID in ZZ_SFDC_ID; dealer names are upper case. | PR 4 |
| Q04 | crm.account | Three accounts were entered twice under name variants, with no ERP number; some accounts lack an ERP number; BillingCountry mixes 'United States', 'USA' and 'US'. | PR 4 |
| Q05 | planning_sheet.sales_forecast_input | Accounts are typed by hand ('Homestead Depot (Southeast)', 'BRIGHTLINE HOME STORES EA'); weeks are US date strings. | PR 4 |
| Q06 | planning_sheet.supplier_lead_times | Supplier names vary from the ERP; five quoted lead times disagree with the ERP info records. | PR 4 |
| Q07 | erp.purchasing_info_record | Fastener kits from Allied are ordered in boxes of 10 (BOX), priced per box; everything else is in each (EA). | PR 3 |
| Q08 | erp.gl_actuals | Revenue is credit-negative; amounts are by GL account and profit center (PC-REF, PC-LAU, PC-COOK), not by management P&L line. | PR 3 |
| Q09 | planning_sheet.budget_fy27 | Wide layout: one column per fiscal period (FY27 P01..P12); line and family are names, not IDs. | PR 3 |
| Q10 | erp.sales_history, stock_weekly, kapa_weekly, price_list | Calendar dates (week ending, snapshot date, week start, validity ranges) instead of fiscal periods. | PR 3 |
| Q11 | erp.mara | MATNR is zero-padded to 18 characters; component descriptions are upper case; model codes live in BISMT. | PR 3 |
| Q12 | planning_sheet.sub_tier_suppliers | Tier-1 supplier names are retyped; tier-2 suppliers are not in the ERP and are matched to the business registry by name and country. | PR 4 |
| Q13 | external.business_registry | The only source of corporate parents: the three tier-2 suppliers owned by one group are visible only here. | PR 4 |
| Q14 | external.retail_pos | Retailers report by their own location names and GTIN, not by Halvern account number or model code. | PR 4 |
