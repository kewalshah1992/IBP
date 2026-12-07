-- Generated from the ontology by `make graph` (vera_ekg.graph). Do not edit by hand.

CREATE SCHEMA IF NOT EXISTS graph;

-- Node elements
CREATE OR REPLACE VIEW graph.agent AS SELECT * FROM gold.agent;
CREATE OR REPLACE VIEW graph.agent_action AS SELECT * FROM gold.agent_action;
CREATE OR REPLACE VIEW graph.kpi AS SELECT * FROM gold.kpi;
CREATE OR REPLACE VIEW graph.policy AS SELECT * FROM gold.policy;
CREATE OR REPLACE VIEW graph.value_ledger_entry AS SELECT * FROM gold.value_ledger_entry;
CREATE OR REPLACE VIEW graph.channel AS SELECT * FROM gold.channel;
CREATE OR REPLACE VIEW graph.customer AS SELECT * FROM gold.customer;
CREATE OR REPLACE VIEW graph.promotion AS SELECT * FROM gold.promotion;
CREATE OR REPLACE VIEW graph.sales_order AS SELECT * FROM gold.sales_order;
CREATE OR REPLACE VIEW graph.pnl_line AS SELECT * FROM gold.pnl_line;
CREATE OR REPLACE VIEW graph.tariff AS SELECT * FROM gold.tariff;
CREATE OR REPLACE VIEW graph.region AS SELECT * FROM gold.region;
CREATE OR REPLACE VIEW graph.resource AS SELECT * FROM gold.resource;
CREATE OR REPLACE VIEW graph.site AS SELECT * FROM gold.site;
CREATE OR REPLACE VIEW graph.assumption AS SELECT * FROM gold.assumption;
CREATE OR REPLACE VIEW graph.decision AS SELECT * FROM gold.decision;
CREATE OR REPLACE VIEW graph.decision_option AS SELECT * FROM gold.decision_option;
CREATE OR REPLACE VIEW graph.gap AS SELECT * FROM gold.gap;
CREATE OR REPLACE VIEW graph.person AS SELECT * FROM gold.person;
CREATE OR REPLACE VIEW graph.plan_version AS SELECT * FROM gold.plan_version;
CREATE OR REPLACE VIEW graph.planning_cycle AS SELECT * FROM gold.planning_cycle;
CREATE OR REPLACE VIEW graph.run AS SELECT * FROM gold.run;
CREATE OR REPLACE VIEW graph.scenario AS SELECT * FROM gold.scenario;
CREATE OR REPLACE VIEW graph.strategic_target AS SELECT * FROM gold.strategic_target;
CREATE OR REPLACE VIEW graph.commodity AS SELECT * FROM gold.commodity;
CREATE OR REPLACE VIEW graph.item AS SELECT * FROM gold.item;
CREATE OR REPLACE VIEW graph.product_category AS SELECT * FROM gold.product_category;
CREATE OR REPLACE VIEW graph.product_family AS SELECT * FROM gold.product_family;
CREATE OR REPLACE VIEW graph.contract AS SELECT * FROM gold.contract;
CREATE OR REPLACE VIEW graph.supplier AS SELECT * FROM gold.supplier;
CREATE OR REPLACE VIEW graph.purchase_order AS SELECT * FROM gold.purchase_order;
CREATE OR REPLACE VIEW graph.shipment AS SELECT * FROM gold.shipment;
CREATE OR REPLACE VIEW graph.fiscal_period AS SELECT * FROM gold.fiscal_period;

-- Edge elements (a polymorphic edge has one view per target type)
CREATE OR REPLACE VIEW graph.action_by AS SELECT e.* FROM gold.action_by AS e;
CREATE OR REPLACE VIEW graph.action_on_behalf_of AS SELECT e.* FROM gold.action_on_behalf_of AS e;
CREATE OR REPLACE VIEW graph.action_proposed AS SELECT e.* FROM gold.action_proposed AS e;
CREATE OR REPLACE VIEW graph.action_under_policy AS SELECT e.* FROM gold.action_under_policy AS e;
CREATE OR REPLACE VIEW graph.action_used_run AS SELECT e.* FROM gold.action_used_run AS e;
CREATE OR REPLACE VIEW graph.agent_governed_by AS SELECT e.* FROM gold.agent_governed_by AS e;
CREATE OR REPLACE VIEW graph.ledger_credits AS SELECT e.* FROM gold.ledger_credits AS e;
CREATE OR REPLACE VIEW graph.ledger_moved AS SELECT e.* FROM gold.ledger_moved AS e;
CREATE OR REPLACE VIEW graph.customer_child_of AS SELECT e.* FROM gold.customer_child_of AS e;
CREATE OR REPLACE VIEW graph.customer_in_channel AS SELECT e.* FROM gold.customer_in_channel AS e;
CREATE OR REPLACE VIEW graph.customer_in_region AS SELECT e.* FROM gold.customer_in_region AS e;
CREATE OR REPLACE VIEW graph.served_by AS SELECT e.* FROM gold.served_by AS e;
CREATE OR REPLACE VIEW graph.order_for_item AS SELECT e.* FROM gold.order_for_item AS e;
CREATE OR REPLACE VIEW graph.order_ships_from AS SELECT e.* FROM gold.order_ships_from AS e;
CREATE OR REPLACE VIEW graph.ordered_by AS SELECT e.* FROM gold.ordered_by AS e;
CREATE OR REPLACE VIEW graph.promotes_item AS SELECT e.* FROM gold.promotes_item AS e;
CREATE OR REPLACE VIEW graph.promotion_with AS SELECT e.* FROM gold.promotion_with AS e;
CREATE OR REPLACE VIEW graph.pnl_rolls_up AS SELECT e.* FROM gold.pnl_rolls_up AS e;
CREATE OR REPLACE VIEW graph.tariff_from_origin AS SELECT e.* FROM gold.tariff_from_origin AS e;
CREATE OR REPLACE VIEW graph.tariff_on_commodity AS SELECT e.* FROM gold.tariff_on_commodity AS e;
CREATE OR REPLACE VIEW graph.lane AS SELECT e.* FROM gold.lane AS e;
CREATE OR REPLACE VIEW graph.produced_on AS SELECT e.* FROM gold.produced_on AS e;
CREATE OR REPLACE VIEW graph.region_within AS SELECT e.* FROM gold.region_within AS e;
CREATE OR REPLACE VIEW graph.resource_at_site AS SELECT e.* FROM gold.resource_at_site AS e;
CREATE OR REPLACE VIEW graph.site_in_region AS SELECT e.* FROM gold.site_in_region AS e;
CREATE OR REPLACE VIEW graph.approved_by AS SELECT e.* FROM gold.approved_by AS e;
CREATE OR REPLACE VIEW graph.assumption_about__commodity AS SELECT e.* FROM gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM gold.commodity);
CREATE OR REPLACE VIEW graph.assumption_about__item AS SELECT e.* FROM gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM gold.item);
CREATE OR REPLACE VIEW graph.assumption_about__product_family AS SELECT e.* FROM gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM gold.product_family);
CREATE OR REPLACE VIEW graph.assumption_about__customer AS SELECT e.* FROM gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM gold.customer);
CREATE OR REPLACE VIEW graph.assumption_about__site AS SELECT e.* FROM gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM gold.site);
CREATE OR REPLACE VIEW graph.assumption_about__supplier AS SELECT e.* FROM gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM gold.supplier);
CREATE OR REPLACE VIEW graph.assumption_about__region AS SELECT e.* FROM gold.assumption_about AS e
WHERE e.target_id IN (SELECT id FROM gold.region);
CREATE OR REPLACE VIEW graph.decision_affects__item AS SELECT e.* FROM gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM gold.item);
CREATE OR REPLACE VIEW graph.decision_affects__supplier AS SELECT e.* FROM gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM gold.supplier);
CREATE OR REPLACE VIEW graph.decision_affects__site AS SELECT e.* FROM gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM gold.site);
CREATE OR REPLACE VIEW graph.decision_affects__customer AS SELECT e.* FROM gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM gold.customer);
CREATE OR REPLACE VIEW graph.decision_affects__purchase_order AS SELECT e.* FROM gold.decision_affects AS e
WHERE e.target_id IN (SELECT id FROM gold.purchase_order);
CREATE OR REPLACE VIEW graph.decision_changes AS SELECT e.* FROM gold.decision_changes AS e;
CREATE OR REPLACE VIEW graph.decision_has_option AS SELECT e.* FROM gold.decision_has_option AS e;
CREATE OR REPLACE VIEW graph.decision_resolves AS SELECT e.* FROM gold.decision_resolves AS e;
CREATE OR REPLACE VIEW graph.derived_from AS SELECT e.* FROM gold.derived_from AS e;
CREATE OR REPLACE VIEW graph.gap_found_in AS SELECT e.* FROM gold.gap_found_in AS e;
CREATE OR REPLACE VIEW graph.gap_scoped_to__product_family AS SELECT e.* FROM gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM gold.product_family);
CREATE OR REPLACE VIEW graph.gap_scoped_to__customer AS SELECT e.* FROM gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM gold.customer);
CREATE OR REPLACE VIEW graph.gap_scoped_to__site AS SELECT e.* FROM gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM gold.site);
CREATE OR REPLACE VIEW graph.gap_scoped_to__resource AS SELECT e.* FROM gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM gold.resource);
CREATE OR REPLACE VIEW graph.gap_scoped_to__pnl_line AS SELECT e.* FROM gold.gap_scoped_to AS e
WHERE e.target_id IN (SELECT id FROM gold.pnl_line);
CREATE OR REPLACE VIEW graph.plan_owned_by AS SELECT e.* FROM gold.plan_owned_by AS e;
CREATE OR REPLACE VIEW graph.run_in_cycle AS SELECT e.* FROM gold.run_in_cycle AS e;
CREATE OR REPLACE VIEW graph.run_produced AS SELECT e.* FROM gold.run_produced AS e;
CREATE OR REPLACE VIEW graph.scenario_in_cycle AS SELECT e.* FROM gold.scenario_in_cycle AS e;
CREATE OR REPLACE VIEW graph.scenario_uses AS SELECT e.* FROM gold.scenario_uses AS e;
CREATE OR REPLACE VIEW graph.target_measured_by AS SELECT e.* FROM gold.target_measured_by AS e;
CREATE OR REPLACE VIEW graph.version_of_scenario AS SELECT e.* FROM gold.version_of_scenario AS e;
CREATE OR REPLACE VIEW graph.bom_component AS SELECT e.* FROM gold.bom_component AS e;
CREATE OR REPLACE VIEW graph.cannibalizes AS SELECT e.* FROM gold.cannibalizes AS e;
CREATE OR REPLACE VIEW graph.family_in_category AS SELECT e.* FROM gold.family_in_category AS e;
CREATE OR REPLACE VIEW graph.item_in_family AS SELECT e.* FROM gold.item_in_family AS e;
CREATE OR REPLACE VIEW graph.made_of AS SELECT e.* FROM gold.made_of AS e;
CREATE OR REPLACE VIEW graph.replaces AS SELECT e.* FROM gold.replaces AS e;
CREATE OR REPLACE VIEW graph.contract_with AS SELECT e.* FROM gold.contract_with AS e;
CREATE OR REPLACE VIEW graph.feeds AS SELECT e.* FROM gold.feeds AS e;
CREATE OR REPLACE VIEW graph.ships_through AS SELECT e.* FROM gold.ships_through AS e;
CREATE OR REPLACE VIEW graph.supplier_in_region AS SELECT e.* FROM gold.supplier_in_region AS e;
CREATE OR REPLACE VIEW graph.supplier_owned_by AS SELECT e.* FROM gold.supplier_owned_by AS e;
CREATE OR REPLACE VIEW graph.supplies AS SELECT e.* FROM gold.supplies AS e;
CREATE OR REPLACE VIEW graph.po_delivers_to AS SELECT e.* FROM gold.po_delivers_to AS e;
CREATE OR REPLACE VIEW graph.po_for_item AS SELECT e.* FROM gold.po_for_item AS e;
CREATE OR REPLACE VIEW graph.po_to_supplier AS SELECT e.* FROM gold.po_to_supplier AS e;
CREATE OR REPLACE VIEW graph.shipment_carries AS SELECT e.* FROM gold.shipment_carries AS e;
CREATE OR REPLACE VIEW graph.shipment_via_port AS SELECT e.* FROM gold.shipment_via_port AS e;
CREATE OR REPLACE VIEW graph.period_rolls_up AS SELECT e.* FROM gold.period_rolls_up AS e;

-- Every node and every edge in one place, for plain-SQL traversal
CREATE OR REPLACE VIEW graph.node AS
SELECT 'Agent' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.agent
UNION ALL SELECT 'AgentAction' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.agent_action
UNION ALL SELECT 'Kpi' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.kpi
UNION ALL SELECT 'Policy' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.policy
UNION ALL SELECT 'ValueLedgerEntry' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.value_ledger_entry
UNION ALL SELECT 'Channel' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.channel
UNION ALL SELECT 'Customer' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.customer
UNION ALL SELECT 'Promotion' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.promotion
UNION ALL SELECT 'SalesOrder' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.sales_order
UNION ALL SELECT 'PnlLine' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.pnl_line
UNION ALL SELECT 'Tariff' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.tariff
UNION ALL SELECT 'Region' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.region
UNION ALL SELECT 'Resource' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.resource
UNION ALL SELECT 'Site' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.site
UNION ALL SELECT 'Assumption' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.assumption
UNION ALL SELECT 'Decision' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.decision
UNION ALL SELECT 'DecisionOption' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.decision_option
UNION ALL SELECT 'Gap' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.gap
UNION ALL SELECT 'Person' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.person
UNION ALL SELECT 'PlanVersion' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.plan_version
UNION ALL SELECT 'PlanningCycle' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.planning_cycle
UNION ALL SELECT 'Run' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.run
UNION ALL SELECT 'Scenario' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.scenario
UNION ALL SELECT 'StrategicTarget' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.strategic_target
UNION ALL SELECT 'Commodity' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.commodity
UNION ALL SELECT 'Item' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.item
UNION ALL SELECT 'ProductCategory' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.product_category
UNION ALL SELECT 'ProductFamily' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.product_family
UNION ALL SELECT 'Contract' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.contract
UNION ALL SELECT 'Supplier' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.supplier
UNION ALL SELECT 'PurchaseOrder' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.purchase_order
UNION ALL SELECT 'Shipment' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.shipment
UNION ALL SELECT 'FiscalPeriod' AS label, id, CAST(name AS VARCHAR) AS name FROM graph.fiscal_period;

CREATE OR REPLACE VIEW graph.edge AS
SELECT 'ActionBy' AS element, 'PERFORMED_BY' AS label, 'AgentAction' AS source_label, source_id, 'Agent' AS target_label, target_id FROM graph.action_by
UNION ALL SELECT 'ActionOnBehalfOf' AS element, 'ON_BEHALF_OF' AS label, 'AgentAction' AS source_label, source_id, 'Person' AS target_label, target_id FROM graph.action_on_behalf_of
UNION ALL SELECT 'ActionProposed' AS element, 'PROPOSED' AS label, 'AgentAction' AS source_label, source_id, 'Decision' AS target_label, target_id FROM graph.action_proposed
UNION ALL SELECT 'ActionUnderPolicy' AS element, 'UNDER_POLICY' AS label, 'AgentAction' AS source_label, source_id, 'Policy' AS target_label, target_id FROM graph.action_under_policy
UNION ALL SELECT 'ActionUsedRun' AS element, 'USED_RUN' AS label, 'AgentAction' AS source_label, source_id, 'Run' AS target_label, target_id FROM graph.action_used_run
UNION ALL SELECT 'AgentGovernedBy' AS element, 'GOVERNED_BY' AS label, 'Agent' AS source_label, source_id, 'Policy' AS target_label, target_id FROM graph.agent_governed_by
UNION ALL SELECT 'LedgerCredits' AS element, 'CREDITS' AS label, 'ValueLedgerEntry' AS source_label, source_id, 'AgentAction' AS target_label, target_id FROM graph.ledger_credits
UNION ALL SELECT 'LedgerMoved' AS element, 'MOVED' AS label, 'ValueLedgerEntry' AS source_label, source_id, 'Kpi' AS target_label, target_id FROM graph.ledger_moved
UNION ALL SELECT 'CustomerChildOf' AS element, 'CHILD_OF' AS label, 'Customer' AS source_label, source_id, 'Customer' AS target_label, target_id FROM graph.customer_child_of
UNION ALL SELECT 'CustomerInChannel' AS element, 'IN_CHANNEL' AS label, 'Customer' AS source_label, source_id, 'Channel' AS target_label, target_id FROM graph.customer_in_channel
UNION ALL SELECT 'CustomerInRegion' AS element, 'LOCATED_IN' AS label, 'Customer' AS source_label, source_id, 'Region' AS target_label, target_id FROM graph.customer_in_region
UNION ALL SELECT 'ServedBy' AS element, 'SERVED_BY' AS label, 'Customer' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.served_by
UNION ALL SELECT 'OrderForItem' AS element, 'FOR_ITEM' AS label, 'SalesOrder' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.order_for_item
UNION ALL SELECT 'OrderShipsFrom' AS element, 'SHIPS_FROM' AS label, 'SalesOrder' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.order_ships_from
UNION ALL SELECT 'OrderedBy' AS element, 'ORDERED_BY' AS label, 'SalesOrder' AS source_label, source_id, 'Customer' AS target_label, target_id FROM graph.ordered_by
UNION ALL SELECT 'PromotesItem' AS element, 'PROMOTES' AS label, 'Promotion' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.promotes_item
UNION ALL SELECT 'PromotionWith' AS element, 'RUNS_WITH' AS label, 'Promotion' AS source_label, source_id, 'Customer' AS target_label, target_id FROM graph.promotion_with
UNION ALL SELECT 'PnlRollsUp' AS element, 'ROLLS_UP_TO' AS label, 'PnlLine' AS source_label, source_id, 'PnlLine' AS target_label, target_id FROM graph.pnl_rolls_up
UNION ALL SELECT 'TariffFromOrigin' AS element, 'FROM_ORIGIN' AS label, 'Tariff' AS source_label, source_id, 'Region' AS target_label, target_id FROM graph.tariff_from_origin
UNION ALL SELECT 'TariffOnCommodity' AS element, 'APPLIES_TO' AS label, 'Tariff' AS source_label, source_id, 'Commodity' AS target_label, target_id FROM graph.tariff_on_commodity
UNION ALL SELECT 'Lane' AS element, 'LANE' AS label, 'Site' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.lane
UNION ALL SELECT 'ProducedOn' AS element, 'PRODUCED_ON' AS label, 'Item' AS source_label, source_id, 'Resource' AS target_label, target_id FROM graph.produced_on
UNION ALL SELECT 'RegionWithin' AS element, 'WITHIN' AS label, 'Region' AS source_label, source_id, 'Region' AS target_label, target_id FROM graph.region_within
UNION ALL SELECT 'ResourceAtSite' AS element, 'AT_SITE' AS label, 'Resource' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.resource_at_site
UNION ALL SELECT 'SiteInRegion' AS element, 'LOCATED_IN' AS label, 'Site' AS source_label, source_id, 'Region' AS target_label, target_id FROM graph.site_in_region
UNION ALL SELECT 'ApprovedBy' AS element, 'APPROVED_BY' AS label, 'Decision' AS source_label, source_id, 'Person' AS target_label, target_id FROM graph.approved_by
UNION ALL SELECT 'AssumptionAboutCommodity' AS element, 'ABOUT' AS label, 'Assumption' AS source_label, source_id, 'Commodity' AS target_label, target_id FROM graph.assumption_about__commodity
UNION ALL SELECT 'AssumptionAboutItem' AS element, 'ABOUT' AS label, 'Assumption' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.assumption_about__item
UNION ALL SELECT 'AssumptionAboutProductFamily' AS element, 'ABOUT' AS label, 'Assumption' AS source_label, source_id, 'ProductFamily' AS target_label, target_id FROM graph.assumption_about__product_family
UNION ALL SELECT 'AssumptionAboutCustomer' AS element, 'ABOUT' AS label, 'Assumption' AS source_label, source_id, 'Customer' AS target_label, target_id FROM graph.assumption_about__customer
UNION ALL SELECT 'AssumptionAboutSite' AS element, 'ABOUT' AS label, 'Assumption' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.assumption_about__site
UNION ALL SELECT 'AssumptionAboutSupplier' AS element, 'ABOUT' AS label, 'Assumption' AS source_label, source_id, 'Supplier' AS target_label, target_id FROM graph.assumption_about__supplier
UNION ALL SELECT 'AssumptionAboutRegion' AS element, 'ABOUT' AS label, 'Assumption' AS source_label, source_id, 'Region' AS target_label, target_id FROM graph.assumption_about__region
UNION ALL SELECT 'DecisionAffectsItem' AS element, 'AFFECTS' AS label, 'Decision' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.decision_affects__item
UNION ALL SELECT 'DecisionAffectsSupplier' AS element, 'AFFECTS' AS label, 'Decision' AS source_label, source_id, 'Supplier' AS target_label, target_id FROM graph.decision_affects__supplier
UNION ALL SELECT 'DecisionAffectsSite' AS element, 'AFFECTS' AS label, 'Decision' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.decision_affects__site
UNION ALL SELECT 'DecisionAffectsCustomer' AS element, 'AFFECTS' AS label, 'Decision' AS source_label, source_id, 'Customer' AS target_label, target_id FROM graph.decision_affects__customer
UNION ALL SELECT 'DecisionAffectsPurchaseOrder' AS element, 'AFFECTS' AS label, 'Decision' AS source_label, source_id, 'PurchaseOrder' AS target_label, target_id FROM graph.decision_affects__purchase_order
UNION ALL SELECT 'DecisionChanges' AS element, 'CHANGES' AS label, 'Decision' AS source_label, source_id, 'Assumption' AS target_label, target_id FROM graph.decision_changes
UNION ALL SELECT 'DecisionHasOption' AS element, 'HAS_OPTION' AS label, 'Decision' AS source_label, source_id, 'DecisionOption' AS target_label, target_id FROM graph.decision_has_option
UNION ALL SELECT 'DecisionResolves' AS element, 'RESOLVES' AS label, 'Decision' AS source_label, source_id, 'Gap' AS target_label, target_id FROM graph.decision_resolves
UNION ALL SELECT 'DerivedFrom' AS element, 'DERIVED_FROM' AS label, 'PlanVersion' AS source_label, source_id, 'PlanVersion' AS target_label, target_id FROM graph.derived_from
UNION ALL SELECT 'GapFoundIn' AS element, 'FOUND_IN' AS label, 'Gap' AS source_label, source_id, 'PlanVersion' AS target_label, target_id FROM graph.gap_found_in
UNION ALL SELECT 'GapScopedToProductFamily' AS element, 'SCOPED_TO' AS label, 'Gap' AS source_label, source_id, 'ProductFamily' AS target_label, target_id FROM graph.gap_scoped_to__product_family
UNION ALL SELECT 'GapScopedToCustomer' AS element, 'SCOPED_TO' AS label, 'Gap' AS source_label, source_id, 'Customer' AS target_label, target_id FROM graph.gap_scoped_to__customer
UNION ALL SELECT 'GapScopedToSite' AS element, 'SCOPED_TO' AS label, 'Gap' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.gap_scoped_to__site
UNION ALL SELECT 'GapScopedToResource' AS element, 'SCOPED_TO' AS label, 'Gap' AS source_label, source_id, 'Resource' AS target_label, target_id FROM graph.gap_scoped_to__resource
UNION ALL SELECT 'GapScopedToPnlLine' AS element, 'SCOPED_TO' AS label, 'Gap' AS source_label, source_id, 'PnlLine' AS target_label, target_id FROM graph.gap_scoped_to__pnl_line
UNION ALL SELECT 'PlanOwnedBy' AS element, 'OWNED_BY' AS label, 'PlanVersion' AS source_label, source_id, 'Person' AS target_label, target_id FROM graph.plan_owned_by
UNION ALL SELECT 'RunInCycle' AS element, 'READ_SNAPSHOT_OF' AS label, 'Run' AS source_label, source_id, 'PlanningCycle' AS target_label, target_id FROM graph.run_in_cycle
UNION ALL SELECT 'RunProduced' AS element, 'PRODUCED' AS label, 'Run' AS source_label, source_id, 'PlanVersion' AS target_label, target_id FROM graph.run_produced
UNION ALL SELECT 'ScenarioInCycle' AS element, 'IN_CYCLE' AS label, 'Scenario' AS source_label, source_id, 'PlanningCycle' AS target_label, target_id FROM graph.scenario_in_cycle
UNION ALL SELECT 'ScenarioUses' AS element, 'USES' AS label, 'Scenario' AS source_label, source_id, 'Assumption' AS target_label, target_id FROM graph.scenario_uses
UNION ALL SELECT 'TargetMeasuredBy' AS element, 'MEASURED_BY' AS label, 'StrategicTarget' AS source_label, source_id, 'Kpi' AS target_label, target_id FROM graph.target_measured_by
UNION ALL SELECT 'VersionOfScenario' AS element, 'VERSION_OF' AS label, 'PlanVersion' AS source_label, source_id, 'Scenario' AS target_label, target_id FROM graph.version_of_scenario
UNION ALL SELECT 'BomComponent' AS element, 'COMPONENT_OF' AS label, 'Item' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.bom_component
UNION ALL SELECT 'Cannibalizes' AS element, 'CANNIBALIZES' AS label, 'Item' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.cannibalizes
UNION ALL SELECT 'FamilyInCategory' AS element, 'IN_CATEGORY' AS label, 'ProductFamily' AS source_label, source_id, 'ProductCategory' AS target_label, target_id FROM graph.family_in_category
UNION ALL SELECT 'ItemInFamily' AS element, 'IN_FAMILY' AS label, 'Item' AS source_label, source_id, 'ProductFamily' AS target_label, target_id FROM graph.item_in_family
UNION ALL SELECT 'MadeOf' AS element, 'MADE_OF' AS label, 'Item' AS source_label, source_id, 'Commodity' AS target_label, target_id FROM graph.made_of
UNION ALL SELECT 'Replaces' AS element, 'REPLACES' AS label, 'Item' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.replaces
UNION ALL SELECT 'ContractWith' AS element, 'WITH_SUPPLIER' AS label, 'Contract' AS source_label, source_id, 'Supplier' AS target_label, target_id FROM graph.contract_with
UNION ALL SELECT 'Feeds' AS element, 'FEEDS' AS label, 'Supplier' AS source_label, source_id, 'Supplier' AS target_label, target_id FROM graph.feeds
UNION ALL SELECT 'ShipsThrough' AS element, 'SHIPS_THROUGH' AS label, 'Supplier' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.ships_through
UNION ALL SELECT 'SupplierInRegion' AS element, 'LOCATED_IN' AS label, 'Supplier' AS source_label, source_id, 'Region' AS target_label, target_id FROM graph.supplier_in_region
UNION ALL SELECT 'SupplierOwnedBy' AS element, 'OWNED_BY' AS label, 'Supplier' AS source_label, source_id, 'Supplier' AS target_label, target_id FROM graph.supplier_owned_by
UNION ALL SELECT 'Supplies' AS element, 'SUPPLIES' AS label, 'Supplier' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.supplies
UNION ALL SELECT 'PoDeliversTo' AS element, 'DELIVERS_TO' AS label, 'PurchaseOrder' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.po_delivers_to
UNION ALL SELECT 'PoForItem' AS element, 'FOR_ITEM' AS label, 'PurchaseOrder' AS source_label, source_id, 'Item' AS target_label, target_id FROM graph.po_for_item
UNION ALL SELECT 'PoToSupplier' AS element, 'ORDERED_FROM' AS label, 'PurchaseOrder' AS source_label, source_id, 'Supplier' AS target_label, target_id FROM graph.po_to_supplier
UNION ALL SELECT 'ShipmentCarries' AS element, 'CARRIES' AS label, 'Shipment' AS source_label, source_id, 'PurchaseOrder' AS target_label, target_id FROM graph.shipment_carries
UNION ALL SELECT 'ShipmentViaPort' AS element, 'VIA_PORT' AS label, 'Shipment' AS source_label, source_id, 'Site' AS target_label, target_id FROM graph.shipment_via_port
UNION ALL SELECT 'PeriodRollsUp' AS element, 'ROLLS_UP_TO' AS label, 'FiscalPeriod' AS source_label, source_id, 'FiscalPeriod' AS target_label, target_id FROM graph.period_rolls_up;
