-- Generated from the ontology by `make graph` (vera_ekg.graph). Do not edit by hand.

-- BigQuery Graph over the gold Iceberg tables, read in place from dataset vera_gold (BigLake Iceberg
-- tables over the same files the prototype writes). Views are only needed to split polymorphic
-- edges by target type; they live in dataset vera_graph with the graph.

CREATE OR REPLACE VIEW `vera_graph.assumption_about__commodity` AS
SELECT e.* FROM vera_gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.commodity);

CREATE OR REPLACE VIEW `vera_graph.assumption_about__item` AS
SELECT e.* FROM vera_gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.item);

CREATE OR REPLACE VIEW `vera_graph.assumption_about__product_family` AS
SELECT e.* FROM vera_gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.product_family);

CREATE OR REPLACE VIEW `vera_graph.assumption_about__customer` AS
SELECT e.* FROM vera_gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.customer);

CREATE OR REPLACE VIEW `vera_graph.assumption_about__site` AS
SELECT e.* FROM vera_gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.site);

CREATE OR REPLACE VIEW `vera_graph.assumption_about__supplier` AS
SELECT e.* FROM vera_gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.supplier);

CREATE OR REPLACE VIEW `vera_graph.assumption_about__region` AS
SELECT e.* FROM vera_gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.region);

CREATE OR REPLACE VIEW `vera_graph.decision_affects__item` AS
SELECT e.* FROM vera_gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.item);

CREATE OR REPLACE VIEW `vera_graph.decision_affects__supplier` AS
SELECT e.* FROM vera_gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.supplier);

CREATE OR REPLACE VIEW `vera_graph.decision_affects__site` AS
SELECT e.* FROM vera_gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.site);

CREATE OR REPLACE VIEW `vera_graph.decision_affects__customer` AS
SELECT e.* FROM vera_gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.customer);

CREATE OR REPLACE VIEW `vera_graph.decision_affects__purchase_order` AS
SELECT e.* FROM vera_gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.purchase_order);

CREATE OR REPLACE VIEW `vera_graph.gap_scoped_to__product_family` AS
SELECT e.* FROM vera_gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.product_family);

CREATE OR REPLACE VIEW `vera_graph.gap_scoped_to__customer` AS
SELECT e.* FROM vera_gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.customer);

CREATE OR REPLACE VIEW `vera_graph.gap_scoped_to__site` AS
SELECT e.* FROM vera_gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.site);

CREATE OR REPLACE VIEW `vera_graph.gap_scoped_to__resource` AS
SELECT e.* FROM vera_gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.resource);

CREATE OR REPLACE VIEW `vera_graph.gap_scoped_to__pnl_line` AS
SELECT e.* FROM vera_gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM vera_gold.pnl_line);

CREATE OR REPLACE PROPERTY GRAPH `vera_graph.ekg`
  NODE TABLES (
    vera_gold.agent AS Agent
      KEY (id)
      LABEL Agent PROPERTIES ALL COLUMNS,
    vera_gold.agent_action AS AgentAction
      KEY (id)
      LABEL AgentAction PROPERTIES ALL COLUMNS,
    vera_gold.kpi AS Kpi
      KEY (id)
      LABEL Kpi PROPERTIES ALL COLUMNS,
    vera_gold.policy AS Policy
      KEY (id)
      LABEL Policy PROPERTIES ALL COLUMNS,
    vera_gold.value_ledger_entry AS ValueLedgerEntry
      KEY (id)
      LABEL ValueLedgerEntry PROPERTIES ALL COLUMNS,
    vera_gold.channel AS Channel
      KEY (id)
      LABEL Channel PROPERTIES ALL COLUMNS,
    vera_gold.customer AS Customer
      KEY (id)
      LABEL Customer PROPERTIES ALL COLUMNS,
    vera_gold.promotion AS Promotion
      KEY (id)
      LABEL Promotion PROPERTIES ALL COLUMNS,
    vera_gold.sales_order AS SalesOrder
      KEY (id)
      LABEL SalesOrder PROPERTIES ALL COLUMNS,
    vera_gold.pnl_line AS PnlLine
      KEY (id)
      LABEL PnlLine PROPERTIES ALL COLUMNS,
    vera_gold.tariff AS Tariff
      KEY (id)
      LABEL Tariff PROPERTIES ALL COLUMNS,
    vera_gold.region AS Region
      KEY (id)
      LABEL Region PROPERTIES ALL COLUMNS,
    vera_gold.resource AS Resource
      KEY (id)
      LABEL Resource PROPERTIES ALL COLUMNS,
    vera_gold.site AS Site
      KEY (id)
      LABEL Site PROPERTIES ALL COLUMNS,
    vera_gold.assumption AS Assumption
      KEY (id)
      LABEL Assumption PROPERTIES ALL COLUMNS,
    vera_gold.decision AS Decision
      KEY (id)
      LABEL Decision PROPERTIES ALL COLUMNS,
    vera_gold.decision_option AS DecisionOption
      KEY (id)
      LABEL DecisionOption PROPERTIES ALL COLUMNS,
    vera_gold.gap AS Gap
      KEY (id)
      LABEL Gap PROPERTIES ALL COLUMNS,
    vera_gold.person AS Person
      KEY (id)
      LABEL Person PROPERTIES ALL COLUMNS,
    vera_gold.plan_version AS PlanVersion
      KEY (id)
      LABEL PlanVersion PROPERTIES ALL COLUMNS,
    vera_gold.planning_cycle AS PlanningCycle
      KEY (id)
      LABEL PlanningCycle PROPERTIES ALL COLUMNS,
    vera_gold.run AS Run
      KEY (id)
      LABEL Run PROPERTIES ALL COLUMNS,
    vera_gold.scenario AS Scenario
      KEY (id)
      LABEL Scenario PROPERTIES ALL COLUMNS,
    vera_gold.strategic_target AS StrategicTarget
      KEY (id)
      LABEL StrategicTarget PROPERTIES ALL COLUMNS,
    vera_gold.commodity AS Commodity
      KEY (id)
      LABEL Commodity PROPERTIES ALL COLUMNS,
    vera_gold.item AS Item
      KEY (id)
      LABEL Item PROPERTIES ALL COLUMNS,
    vera_gold.product_category AS ProductCategory
      KEY (id)
      LABEL ProductCategory PROPERTIES ALL COLUMNS,
    vera_gold.product_family AS ProductFamily
      KEY (id)
      LABEL ProductFamily PROPERTIES ALL COLUMNS,
    vera_gold.contract AS Contract
      KEY (id)
      LABEL Contract PROPERTIES ALL COLUMNS,
    vera_gold.supplier AS Supplier
      KEY (id)
      LABEL Supplier PROPERTIES ALL COLUMNS,
    vera_gold.purchase_order AS PurchaseOrder
      KEY (id)
      LABEL PurchaseOrder PROPERTIES ALL COLUMNS,
    vera_gold.shipment AS Shipment
      KEY (id)
      LABEL Shipment PROPERTIES ALL COLUMNS,
    vera_gold.fiscal_period AS FiscalPeriod
      KEY (id)
      LABEL FiscalPeriod PROPERTIES ALL COLUMNS
  )
  EDGE TABLES (
    vera_gold.action_by AS ActionBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Agent (id)
      LABEL PERFORMED_BY PROPERTIES ALL COLUMNS,
    vera_gold.action_on_behalf_of AS ActionOnBehalfOf
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Person (id)
      LABEL ON_BEHALF_OF PROPERTIES ALL COLUMNS,
    vera_gold.action_proposed AS ActionProposed
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Decision (id)
      LABEL PROPOSED PROPERTIES ALL COLUMNS,
    vera_gold.action_under_policy AS ActionUnderPolicy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Policy (id)
      LABEL UNDER_POLICY PROPERTIES ALL COLUMNS,
    vera_gold.action_used_run AS ActionUsedRun
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Run (id)
      LABEL USED_RUN PROPERTIES ALL COLUMNS,
    vera_gold.agent_governed_by AS AgentGovernedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Agent (id)
      DESTINATION KEY (target_id) REFERENCES Policy (id)
      LABEL GOVERNED_BY PROPERTIES ALL COLUMNS,
    vera_gold.ledger_credits AS LedgerCredits
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES ValueLedgerEntry (id)
      DESTINATION KEY (target_id) REFERENCES AgentAction (id)
      LABEL CREDITS PROPERTIES ALL COLUMNS,
    vera_gold.ledger_moved AS LedgerMoved
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES ValueLedgerEntry (id)
      DESTINATION KEY (target_id) REFERENCES Kpi (id)
      LABEL MOVED PROPERTIES ALL COLUMNS,
    vera_gold.customer_child_of AS CustomerChildOf
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL CHILD_OF PROPERTIES ALL COLUMNS,
    vera_gold.customer_in_channel AS CustomerInChannel
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Channel (id)
      LABEL IN_CHANNEL PROPERTIES ALL COLUMNS,
    vera_gold.customer_in_region AS CustomerInRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL CustomerInRegion PROPERTIES ALL COLUMNS
      LABEL LOCATED_IN PROPERTIES (`source_id`, `target_id`),
    vera_gold.served_by AS ServedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL SERVED_BY PROPERTIES ALL COLUMNS,
    vera_gold.order_for_item AS OrderForItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES SalesOrder (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL OrderForItem PROPERTIES ALL COLUMNS
      LABEL FOR_ITEM PROPERTIES (`source_id`, `target_id`),
    vera_gold.order_ships_from AS OrderShipsFrom
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES SalesOrder (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL SHIPS_FROM PROPERTIES ALL COLUMNS,
    vera_gold.ordered_by AS OrderedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES SalesOrder (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL ORDERED_BY PROPERTIES ALL COLUMNS,
    vera_gold.promotes_item AS PromotesItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Promotion (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL PROMOTES PROPERTIES ALL COLUMNS,
    vera_gold.promotion_with AS PromotionWith
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Promotion (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL RUNS_WITH PROPERTIES ALL COLUMNS,
    vera_gold.pnl_rolls_up AS PnlRollsUp
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PnlLine (id)
      DESTINATION KEY (target_id) REFERENCES PnlLine (id)
      LABEL PnlRollsUp PROPERTIES ALL COLUMNS
      LABEL ROLLS_UP_TO PROPERTIES (`source_id`, `target_id`),
    vera_gold.tariff_from_origin AS TariffFromOrigin
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Tariff (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL FROM_ORIGIN PROPERTIES ALL COLUMNS,
    vera_gold.tariff_on_commodity AS TariffOnCommodity
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Tariff (id)
      DESTINATION KEY (target_id) REFERENCES Commodity (id)
      LABEL APPLIES_TO PROPERTIES ALL COLUMNS,
    vera_gold.lane AS Lane
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Site (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL LANE PROPERTIES ALL COLUMNS,
    vera_gold.produced_on AS ProducedOn
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Resource (id)
      LABEL PRODUCED_ON PROPERTIES ALL COLUMNS,
    vera_gold.region_within AS RegionWithin
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Region (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL WITHIN PROPERTIES ALL COLUMNS,
    vera_gold.resource_at_site AS ResourceAtSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Resource (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL AT_SITE PROPERTIES ALL COLUMNS,
    vera_gold.site_in_region AS SiteInRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Site (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL SiteInRegion PROPERTIES ALL COLUMNS
      LABEL LOCATED_IN PROPERTIES (`source_id`, `target_id`),
    vera_gold.approved_by AS ApprovedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Person (id)
      LABEL APPROVED_BY PROPERTIES ALL COLUMNS,
    vera_graph.assumption_about__commodity AS AssumptionAboutCommodity
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Commodity (id)
      LABEL AssumptionAboutCommodity PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    vera_graph.assumption_about__item AS AssumptionAboutItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL AssumptionAboutItem PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    vera_graph.assumption_about__product_family AS AssumptionAboutProductFamily
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES ProductFamily (id)
      LABEL AssumptionAboutProductFamily PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    vera_graph.assumption_about__customer AS AssumptionAboutCustomer
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL AssumptionAboutCustomer PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    vera_graph.assumption_about__site AS AssumptionAboutSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL AssumptionAboutSite PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    vera_graph.assumption_about__supplier AS AssumptionAboutSupplier
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL AssumptionAboutSupplier PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    vera_graph.assumption_about__region AS AssumptionAboutRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL AssumptionAboutRegion PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    vera_graph.decision_affects__item AS DecisionAffectsItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL DecisionAffectsItem PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    vera_graph.decision_affects__supplier AS DecisionAffectsSupplier
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL DecisionAffectsSupplier PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    vera_graph.decision_affects__site AS DecisionAffectsSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL DecisionAffectsSite PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    vera_graph.decision_affects__customer AS DecisionAffectsCustomer
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL DecisionAffectsCustomer PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    vera_graph.decision_affects__purchase_order AS DecisionAffectsPurchaseOrder
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES PurchaseOrder (id)
      LABEL DecisionAffectsPurchaseOrder PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    vera_gold.decision_changes AS DecisionChanges
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Assumption (id)
      LABEL CHANGES PROPERTIES ALL COLUMNS,
    vera_gold.decision_has_option AS DecisionHasOption
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES DecisionOption (id)
      LABEL HAS_OPTION PROPERTIES ALL COLUMNS,
    vera_gold.decision_resolves AS DecisionResolves
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Gap (id)
      LABEL RESOLVES PROPERTIES ALL COLUMNS,
    vera_gold.derived_from AS DerivedFrom
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PlanVersion (id)
      DESTINATION KEY (target_id) REFERENCES PlanVersion (id)
      LABEL DERIVED_FROM PROPERTIES ALL COLUMNS,
    vera_gold.gap_found_in AS GapFoundIn
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES PlanVersion (id)
      LABEL FOUND_IN PROPERTIES ALL COLUMNS,
    vera_graph.gap_scoped_to__product_family AS GapScopedToProductFamily
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES ProductFamily (id)
      LABEL GapScopedToProductFamily PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    vera_graph.gap_scoped_to__customer AS GapScopedToCustomer
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL GapScopedToCustomer PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    vera_graph.gap_scoped_to__site AS GapScopedToSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL GapScopedToSite PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    vera_graph.gap_scoped_to__resource AS GapScopedToResource
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES Resource (id)
      LABEL GapScopedToResource PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    vera_graph.gap_scoped_to__pnl_line AS GapScopedToPnlLine
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES PnlLine (id)
      LABEL GapScopedToPnlLine PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    vera_gold.plan_owned_by AS PlanOwnedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PlanVersion (id)
      DESTINATION KEY (target_id) REFERENCES Person (id)
      LABEL PlanOwnedBy PROPERTIES ALL COLUMNS
      LABEL OWNED_BY PROPERTIES (`source_id`, `target_id`),
    vera_gold.run_in_cycle AS RunInCycle
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Run (id)
      DESTINATION KEY (target_id) REFERENCES PlanningCycle (id)
      LABEL READ_SNAPSHOT_OF PROPERTIES ALL COLUMNS,
    vera_gold.run_produced AS RunProduced
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Run (id)
      DESTINATION KEY (target_id) REFERENCES PlanVersion (id)
      LABEL PRODUCED PROPERTIES ALL COLUMNS,
    vera_gold.scenario_in_cycle AS ScenarioInCycle
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Scenario (id)
      DESTINATION KEY (target_id) REFERENCES PlanningCycle (id)
      LABEL IN_CYCLE PROPERTIES ALL COLUMNS,
    vera_gold.scenario_uses AS ScenarioUses
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Scenario (id)
      DESTINATION KEY (target_id) REFERENCES Assumption (id)
      LABEL USES PROPERTIES ALL COLUMNS,
    vera_gold.target_measured_by AS TargetMeasuredBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES StrategicTarget (id)
      DESTINATION KEY (target_id) REFERENCES Kpi (id)
      LABEL MEASURED_BY PROPERTIES ALL COLUMNS,
    vera_gold.version_of_scenario AS VersionOfScenario
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PlanVersion (id)
      DESTINATION KEY (target_id) REFERENCES Scenario (id)
      LABEL VERSION_OF PROPERTIES ALL COLUMNS,
    vera_gold.bom_component AS BomComponent
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL COMPONENT_OF PROPERTIES ALL COLUMNS,
    vera_gold.cannibalizes AS Cannibalizes
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL CANNIBALIZES PROPERTIES ALL COLUMNS,
    vera_gold.family_in_category AS FamilyInCategory
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES ProductFamily (id)
      DESTINATION KEY (target_id) REFERENCES ProductCategory (id)
      LABEL IN_CATEGORY PROPERTIES ALL COLUMNS,
    vera_gold.item_in_family AS ItemInFamily
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES ProductFamily (id)
      LABEL IN_FAMILY PROPERTIES ALL COLUMNS,
    vera_gold.made_of AS MadeOf
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Commodity (id)
      LABEL MADE_OF PROPERTIES ALL COLUMNS,
    vera_gold.replaces AS Replaces
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL REPLACES PROPERTIES ALL COLUMNS,
    vera_gold.contract_with AS ContractWith
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Contract (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL WITH_SUPPLIER PROPERTIES ALL COLUMNS,
    vera_gold.feeds AS Feeds
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL FEEDS PROPERTIES ALL COLUMNS,
    vera_gold.ships_through AS ShipsThrough
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL SHIPS_THROUGH PROPERTIES ALL COLUMNS,
    vera_gold.supplier_in_region AS SupplierInRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL SupplierInRegion PROPERTIES ALL COLUMNS
      LABEL LOCATED_IN PROPERTIES (`source_id`, `target_id`),
    vera_gold.supplier_owned_by AS SupplierOwnedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL SupplierOwnedBy PROPERTIES ALL COLUMNS
      LABEL OWNED_BY PROPERTIES (`source_id`, `target_id`),
    vera_gold.supplies AS Supplies
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL SUPPLIES PROPERTIES ALL COLUMNS,
    vera_gold.po_delivers_to AS PoDeliversTo
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PurchaseOrder (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL DELIVERS_TO PROPERTIES ALL COLUMNS,
    vera_gold.po_for_item AS PoForItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PurchaseOrder (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL PoForItem PROPERTIES ALL COLUMNS
      LABEL FOR_ITEM PROPERTIES (`source_id`, `target_id`),
    vera_gold.po_to_supplier AS PoToSupplier
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PurchaseOrder (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL ORDERED_FROM PROPERTIES ALL COLUMNS,
    vera_gold.shipment_carries AS ShipmentCarries
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Shipment (id)
      DESTINATION KEY (target_id) REFERENCES PurchaseOrder (id)
      LABEL CARRIES PROPERTIES ALL COLUMNS,
    vera_gold.shipment_via_port AS ShipmentViaPort
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Shipment (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL VIA_PORT PROPERTIES ALL COLUMNS,
    vera_gold.period_rolls_up AS PeriodRollsUp
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES FiscalPeriod (id)
      DESTINATION KEY (target_id) REFERENCES FiscalPeriod (id)
      LABEL PeriodRollsUp PROPERTIES ALL COLUMNS
      LABEL ROLLS_UP_TO PROPERTIES (`source_id`, `target_id`)
  );
