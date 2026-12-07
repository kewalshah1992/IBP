-- Generated from the ontology by `make graph` (vera_ekg.graph). Do not edit by hand.
-- DuckPGQ allows one label per element, so each edge uses its unique label.
-- Run after graph/duckdb_views.sql, with the graph views on the search path.
SET search_path = 'graph';

CREATE PROPERTY GRAPH vera_ekg
VERTEX TABLES (
  agent LABEL Agent,
  agent_action LABEL AgentAction,
  kpi LABEL Kpi,
  policy LABEL Policy,
  value_ledger_entry LABEL ValueLedgerEntry,
  channel LABEL Channel,
  customer LABEL Customer,
  promotion LABEL Promotion,
  sales_order LABEL SalesOrder,
  pnl_line LABEL PnlLine,
  tariff LABEL Tariff,
  region LABEL Region,
  resource LABEL Resource,
  site LABEL Site,
  assumption LABEL Assumption,
  decision LABEL Decision,
  decision_option LABEL DecisionOption,
  gap LABEL Gap,
  person LABEL Person,
  plan_version LABEL PlanVersion,
  planning_cycle LABEL PlanningCycle,
  run LABEL Run,
  scenario LABEL Scenario,
  strategic_target LABEL StrategicTarget,
  commodity LABEL Commodity,
  item LABEL Item,
  product_category LABEL ProductCategory,
  product_family LABEL ProductFamily,
  contract LABEL Contract,
  supplier LABEL Supplier,
  purchase_order LABEL PurchaseOrder,
  shipment LABEL Shipment,
  fiscal_period LABEL FiscalPeriod
)
EDGE TABLES (
  action_by
    SOURCE KEY (source_id) REFERENCES agent_action (id)
    DESTINATION KEY (target_id) REFERENCES agent (id)
    LABEL PERFORMED_BY,
  action_on_behalf_of
    SOURCE KEY (source_id) REFERENCES agent_action (id)
    DESTINATION KEY (target_id) REFERENCES person (id)
    LABEL ON_BEHALF_OF,
  action_proposed
    SOURCE KEY (source_id) REFERENCES agent_action (id)
    DESTINATION KEY (target_id) REFERENCES decision (id)
    LABEL PROPOSED,
  action_under_policy
    SOURCE KEY (source_id) REFERENCES agent_action (id)
    DESTINATION KEY (target_id) REFERENCES policy (id)
    LABEL UNDER_POLICY,
  action_used_run
    SOURCE KEY (source_id) REFERENCES agent_action (id)
    DESTINATION KEY (target_id) REFERENCES run (id)
    LABEL USED_RUN,
  agent_governed_by
    SOURCE KEY (source_id) REFERENCES agent (id)
    DESTINATION KEY (target_id) REFERENCES policy (id)
    LABEL GOVERNED_BY,
  ledger_credits
    SOURCE KEY (source_id) REFERENCES value_ledger_entry (id)
    DESTINATION KEY (target_id) REFERENCES agent_action (id)
    LABEL CREDITS,
  ledger_moved
    SOURCE KEY (source_id) REFERENCES value_ledger_entry (id)
    DESTINATION KEY (target_id) REFERENCES kpi (id)
    LABEL MOVED,
  customer_child_of
    SOURCE KEY (source_id) REFERENCES customer (id)
    DESTINATION KEY (target_id) REFERENCES customer (id)
    LABEL CHILD_OF,
  customer_in_channel
    SOURCE KEY (source_id) REFERENCES customer (id)
    DESTINATION KEY (target_id) REFERENCES channel (id)
    LABEL IN_CHANNEL,
  customer_in_region
    SOURCE KEY (source_id) REFERENCES customer (id)
    DESTINATION KEY (target_id) REFERENCES region (id)
    LABEL CustomerInRegion,
  served_by
    SOURCE KEY (source_id) REFERENCES customer (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL SERVED_BY,
  order_for_item
    SOURCE KEY (source_id) REFERENCES sales_order (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL OrderForItem,
  order_ships_from
    SOURCE KEY (source_id) REFERENCES sales_order (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL SHIPS_FROM,
  ordered_by
    SOURCE KEY (source_id) REFERENCES sales_order (id)
    DESTINATION KEY (target_id) REFERENCES customer (id)
    LABEL ORDERED_BY,
  promotes_item
    SOURCE KEY (source_id) REFERENCES promotion (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL PROMOTES,
  promotion_with
    SOURCE KEY (source_id) REFERENCES promotion (id)
    DESTINATION KEY (target_id) REFERENCES customer (id)
    LABEL RUNS_WITH,
  pnl_rolls_up
    SOURCE KEY (source_id) REFERENCES pnl_line (id)
    DESTINATION KEY (target_id) REFERENCES pnl_line (id)
    LABEL PnlRollsUp,
  tariff_from_origin
    SOURCE KEY (source_id) REFERENCES tariff (id)
    DESTINATION KEY (target_id) REFERENCES region (id)
    LABEL FROM_ORIGIN,
  tariff_on_commodity
    SOURCE KEY (source_id) REFERENCES tariff (id)
    DESTINATION KEY (target_id) REFERENCES commodity (id)
    LABEL APPLIES_TO,
  lane
    SOURCE KEY (source_id) REFERENCES site (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL LANE,
  produced_on
    SOURCE KEY (source_id) REFERENCES item (id)
    DESTINATION KEY (target_id) REFERENCES resource (id)
    LABEL PRODUCED_ON,
  region_within
    SOURCE KEY (source_id) REFERENCES region (id)
    DESTINATION KEY (target_id) REFERENCES region (id)
    LABEL WITHIN,
  resource_at_site
    SOURCE KEY (source_id) REFERENCES resource (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL AT_SITE,
  site_in_region
    SOURCE KEY (source_id) REFERENCES site (id)
    DESTINATION KEY (target_id) REFERENCES region (id)
    LABEL SiteInRegion,
  approved_by
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES person (id)
    LABEL APPROVED_BY,
  assumption_about__commodity
    SOURCE KEY (source_id) REFERENCES assumption (id)
    DESTINATION KEY (target_id) REFERENCES commodity (id)
    LABEL AssumptionAboutCommodity,
  assumption_about__item
    SOURCE KEY (source_id) REFERENCES assumption (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL AssumptionAboutItem,
  assumption_about__product_family
    SOURCE KEY (source_id) REFERENCES assumption (id)
    DESTINATION KEY (target_id) REFERENCES product_family (id)
    LABEL AssumptionAboutProductFamily,
  assumption_about__customer
    SOURCE KEY (source_id) REFERENCES assumption (id)
    DESTINATION KEY (target_id) REFERENCES customer (id)
    LABEL AssumptionAboutCustomer,
  assumption_about__site
    SOURCE KEY (source_id) REFERENCES assumption (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL AssumptionAboutSite,
  assumption_about__supplier
    SOURCE KEY (source_id) REFERENCES assumption (id)
    DESTINATION KEY (target_id) REFERENCES supplier (id)
    LABEL AssumptionAboutSupplier,
  assumption_about__region
    SOURCE KEY (source_id) REFERENCES assumption (id)
    DESTINATION KEY (target_id) REFERENCES region (id)
    LABEL AssumptionAboutRegion,
  decision_affects__item
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL DecisionAffectsItem,
  decision_affects__supplier
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES supplier (id)
    LABEL DecisionAffectsSupplier,
  decision_affects__site
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL DecisionAffectsSite,
  decision_affects__customer
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES customer (id)
    LABEL DecisionAffectsCustomer,
  decision_affects__purchase_order
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES purchase_order (id)
    LABEL DecisionAffectsPurchaseOrder,
  decision_changes
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES assumption (id)
    LABEL CHANGES,
  decision_has_option
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES decision_option (id)
    LABEL HAS_OPTION,
  decision_resolves
    SOURCE KEY (source_id) REFERENCES decision (id)
    DESTINATION KEY (target_id) REFERENCES gap (id)
    LABEL RESOLVES,
  derived_from
    SOURCE KEY (source_id) REFERENCES plan_version (id)
    DESTINATION KEY (target_id) REFERENCES plan_version (id)
    LABEL DERIVED_FROM,
  gap_found_in
    SOURCE KEY (source_id) REFERENCES gap (id)
    DESTINATION KEY (target_id) REFERENCES plan_version (id)
    LABEL FOUND_IN,
  gap_scoped_to__product_family
    SOURCE KEY (source_id) REFERENCES gap (id)
    DESTINATION KEY (target_id) REFERENCES product_family (id)
    LABEL GapScopedToProductFamily,
  gap_scoped_to__customer
    SOURCE KEY (source_id) REFERENCES gap (id)
    DESTINATION KEY (target_id) REFERENCES customer (id)
    LABEL GapScopedToCustomer,
  gap_scoped_to__site
    SOURCE KEY (source_id) REFERENCES gap (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL GapScopedToSite,
  gap_scoped_to__resource
    SOURCE KEY (source_id) REFERENCES gap (id)
    DESTINATION KEY (target_id) REFERENCES resource (id)
    LABEL GapScopedToResource,
  gap_scoped_to__pnl_line
    SOURCE KEY (source_id) REFERENCES gap (id)
    DESTINATION KEY (target_id) REFERENCES pnl_line (id)
    LABEL GapScopedToPnlLine,
  plan_owned_by
    SOURCE KEY (source_id) REFERENCES plan_version (id)
    DESTINATION KEY (target_id) REFERENCES person (id)
    LABEL PlanOwnedBy,
  run_in_cycle
    SOURCE KEY (source_id) REFERENCES run (id)
    DESTINATION KEY (target_id) REFERENCES planning_cycle (id)
    LABEL READ_SNAPSHOT_OF,
  run_produced
    SOURCE KEY (source_id) REFERENCES run (id)
    DESTINATION KEY (target_id) REFERENCES plan_version (id)
    LABEL PRODUCED,
  scenario_in_cycle
    SOURCE KEY (source_id) REFERENCES scenario (id)
    DESTINATION KEY (target_id) REFERENCES planning_cycle (id)
    LABEL IN_CYCLE,
  scenario_uses
    SOURCE KEY (source_id) REFERENCES scenario (id)
    DESTINATION KEY (target_id) REFERENCES assumption (id)
    LABEL USES,
  target_measured_by
    SOURCE KEY (source_id) REFERENCES strategic_target (id)
    DESTINATION KEY (target_id) REFERENCES kpi (id)
    LABEL MEASURED_BY,
  version_of_scenario
    SOURCE KEY (source_id) REFERENCES plan_version (id)
    DESTINATION KEY (target_id) REFERENCES scenario (id)
    LABEL VERSION_OF,
  bom_component
    SOURCE KEY (source_id) REFERENCES item (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL COMPONENT_OF,
  cannibalizes
    SOURCE KEY (source_id) REFERENCES item (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL CANNIBALIZES,
  family_in_category
    SOURCE KEY (source_id) REFERENCES product_family (id)
    DESTINATION KEY (target_id) REFERENCES product_category (id)
    LABEL IN_CATEGORY,
  item_in_family
    SOURCE KEY (source_id) REFERENCES item (id)
    DESTINATION KEY (target_id) REFERENCES product_family (id)
    LABEL IN_FAMILY,
  made_of
    SOURCE KEY (source_id) REFERENCES item (id)
    DESTINATION KEY (target_id) REFERENCES commodity (id)
    LABEL MADE_OF,
  replaces
    SOURCE KEY (source_id) REFERENCES item (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL REPLACES,
  contract_with
    SOURCE KEY (source_id) REFERENCES contract (id)
    DESTINATION KEY (target_id) REFERENCES supplier (id)
    LABEL WITH_SUPPLIER,
  feeds
    SOURCE KEY (source_id) REFERENCES supplier (id)
    DESTINATION KEY (target_id) REFERENCES supplier (id)
    LABEL FEEDS,
  ships_through
    SOURCE KEY (source_id) REFERENCES supplier (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL SHIPS_THROUGH,
  supplier_in_region
    SOURCE KEY (source_id) REFERENCES supplier (id)
    DESTINATION KEY (target_id) REFERENCES region (id)
    LABEL SupplierInRegion,
  supplier_owned_by
    SOURCE KEY (source_id) REFERENCES supplier (id)
    DESTINATION KEY (target_id) REFERENCES supplier (id)
    LABEL SupplierOwnedBy,
  supplies
    SOURCE KEY (source_id) REFERENCES supplier (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL SUPPLIES,
  po_delivers_to
    SOURCE KEY (source_id) REFERENCES purchase_order (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL DELIVERS_TO,
  po_for_item
    SOURCE KEY (source_id) REFERENCES purchase_order (id)
    DESTINATION KEY (target_id) REFERENCES item (id)
    LABEL PoForItem,
  po_to_supplier
    SOURCE KEY (source_id) REFERENCES purchase_order (id)
    DESTINATION KEY (target_id) REFERENCES supplier (id)
    LABEL ORDERED_FROM,
  shipment_carries
    SOURCE KEY (source_id) REFERENCES shipment (id)
    DESTINATION KEY (target_id) REFERENCES purchase_order (id)
    LABEL CARRIES,
  shipment_via_port
    SOURCE KEY (source_id) REFERENCES shipment (id)
    DESTINATION KEY (target_id) REFERENCES site (id)
    LABEL VIA_PORT,
  period_rolls_up
    SOURCE KEY (source_id) REFERENCES fiscal_period (id)
    DESTINATION KEY (target_id) REFERENCES fiscal_period (id)
    LABEL PeriodRollsUp
);
