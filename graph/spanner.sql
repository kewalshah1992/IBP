-- Generated from the ontology by `make graph` (vera_ekg.graph). Do not edit by hand.

-- Spanner Graph holds its own copy of the graph for low-latency serving to agents and apps.
-- A load job copies each gold table into the table of the same name; a polymorphic edge is
-- loaded into one table per target type (the same SELECT as the BigQuery views).

CREATE TABLE agent (
  `agent_type` STRING(MAX),
  `ibp_step` STRING(MAX),
  `default_autonomy` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE agent_action (
  `action_type` STRING(MAX),
  `autonomy_used` STRING(MAX),
  `status` STRING(MAX),
  `created_at` TIMESTAMP,
  `reasoning_summary` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE kpi (
  `definition` STRING(MAX),
  `unit` STRING(MAX),
  `direction` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE policy (
  `currency_code` STRING(MAX),
  `rule` STRING(MAX),
  `threshold_value` FLOAT64,
  `threshold_unit` STRING(MAX),
  `max_autonomy` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE value_ledger_entry (
  `amount_usd` FLOAT64,
  `kpi_delta` FLOAT64,
  `period_id` STRING(MAX),
  `verified_by_finance` BOOL,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE channel (
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE customer (
  `customer_type` STRING(MAX),
  `is_key_account` BOOL,
  `service_level_target` FLOAT64,
  `payment_terms_days` INT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE promotion (
  `start_week` STRING(MAX),
  `end_week` STRING(MAX),
  `promo_type` STRING(MAX),
  `discount_pct` FLOAT64,
  `expected_lift_pct` FLOAT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE sales_order (
  `order_date` DATE,
  `requested_date` DATE,
  `status` STRING(MAX),
  `quantity` FLOAT64,
  `unit_price` FLOAT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE pnl_line (
  `line_type` STRING(MAX),
  `sign` INT64,
  `is_subtotal` BOOL,
  `sort_order` INT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE tariff (
  `rate_pct` FLOAT64,
  `effective_date` DATE,
  `legal_reference` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE region (
  `country_code` STRING(MAX),
  `region_type` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE resource (
  `resource_type` STRING(MAX),
  `weekly_capacity_hours` FLOAT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE site (
  `country_code` STRING(MAX),
  `site_type` STRING(MAX),
  `latitude` FLOAT64,
  `longitude` FLOAT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE assumption (
  `valid_from` DATE,
  `valid_to` DATE,
  `assumption_type` STRING(MAX),
  `statement` STRING(MAX),
  `value` FLOAT64,
  `unit` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE decision (
  `statement` STRING(MAX),
  `status` STRING(MAX),
  `decided_at` TIMESTAMP,
  `rationale` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE decision_option (
  `description` STRING(MAX),
  `ebitda_impact_usd` FLOAT64,
  `service_impact_pct` FLOAT64,
  `chosen` BOOL,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE gap (
  `gap_type` STRING(MAX),
  `amount` FLOAT64,
  `unit` STRING(MAX),
  `period_id` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE person (
  `persona` STRING(MAX),
  `function` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE plan_version (
  `plan_type` STRING(MAX),
  `version_no` INT64,
  `status` STRING(MAX),
  `iceberg_tag` STRING(MAX),
  `created_at` TIMESTAMP,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE planning_cycle (
  `cycle_month` STRING(MAX),
  `status` STRING(MAX),
  `data_snapshot_tag` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE run (
  `run_type` STRING(MAX),
  `tool_name` STRING(MAX),
  `started_at` TIMESTAMP,
  `parameters_json` STRING(MAX),
  `input_snapshot_tag` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE scenario (
  `scenario_type` STRING(MAX),
  `status` STRING(MAX),
  `iceberg_branch` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE strategic_target (
  `target_value` FLOAT64,
  `fiscal_year` INT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE commodity (
  `commodity_group` STRING(MAX),
  `hs_code_prefix` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE item (
  `item_type` STRING(MAX),
  `gtin` STRING(MAX),
  `brand` STRING(MAX),
  `uom_code` STRING(MAX),
  `lifecycle_stage` STRING(MAX),
  `launch_date` DATE,
  `phase_out_date` DATE,
  `unit_weight_kg` FLOAT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE product_category (
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE product_family (
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE contract (
  `valid_from` DATE,
  `valid_to` DATE,
  `currency_code` STRING(MAX),
  `incoterm` STRING(MAX),
  `price_basis` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE supplier (
  `country_code` STRING(MAX),
  `tier` INT64,
  `risk_score` FLOAT64,
  `payment_terms_days` INT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE purchase_order (
  `currency_code` STRING(MAX),
  `order_date` DATE,
  `due_date` DATE,
  `status` STRING(MAX),
  `quantity` FLOAT64,
  `unit_price` FLOAT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE shipment (
  `mode` STRING(MAX),
  `departure_date` DATE,
  `eta` DATE,
  `status` STRING(MAX),
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE fiscal_period (
  `grain` STRING(MAX),
  `start_date` DATE,
  `end_date` DATE,
  `fiscal_year` INT64,
  `id` STRING(MAX) NOT NULL,
  `name` STRING(MAX)
) PRIMARY KEY (id);

CREATE TABLE action_by (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE action_on_behalf_of (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE action_proposed (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE action_under_policy (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE action_used_run (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE agent_governed_by (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE ledger_credits (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE ledger_moved (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE customer_child_of (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE customer_in_channel (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE customer_in_region (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE served_by (
  `lead_time_days` INT64,
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE order_for_item (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE order_ships_from (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE ordered_by (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE promotes_item (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE promotion_with (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE pnl_rolls_up (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE tariff_from_origin (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE tariff_on_commodity (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE lane (
  `currency_code` STRING(MAX),
  `mode` STRING(MAX),
  `transit_days` INT64,
  `cost_per_unit` FLOAT64,
  `carrier` STRING(MAX),
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE produced_on (
  `units_per_hour` FLOAT64,
  `is_primary` BOOL,
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE region_within (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE resource_at_site (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE site_in_region (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE approved_by (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE assumption_about__commodity (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE assumption_about__item (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE assumption_about__product_family (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE assumption_about__customer (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE assumption_about__site (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE assumption_about__supplier (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE assumption_about__region (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_affects__item (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_affects__supplier (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_affects__site (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_affects__customer (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_affects__purchase_order (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_changes (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_has_option (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE decision_resolves (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE derived_from (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE gap_found_in (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE gap_scoped_to__product_family (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE gap_scoped_to__customer (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE gap_scoped_to__site (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE gap_scoped_to__resource (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE gap_scoped_to__pnl_line (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE plan_owned_by (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE run_in_cycle (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE run_produced (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE scenario_in_cycle (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE scenario_uses (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE target_measured_by (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE version_of_scenario (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE bom_component (
  `valid_from` DATE,
  `valid_to` DATE,
  `qty_per` FLOAT64,
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE cannibalizes (
  `valid_from` DATE,
  `transfer_rate` FLOAT64,
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE family_in_category (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE item_in_family (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE made_of (
  `kg_per_unit` FLOAT64,
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE replaces (
  `valid_from` DATE,
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE contract_with (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE feeds (
  `item_id` STRING(MAX),
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE ships_through (
  `share_pct` FLOAT64,
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE supplier_in_region (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE supplier_owned_by (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE supplies (
  `valid_from` DATE,
  `valid_to` DATE,
  `currency_code` STRING(MAX),
  `lead_time_days` INT64,
  `unit_price` FLOAT64,
  `share_pct` FLOAT64,
  `capacity_per_week` FLOAT64,
  `contract_id` STRING(MAX),
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE po_delivers_to (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE po_for_item (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE po_to_supplier (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE shipment_carries (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE shipment_via_port (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE TABLE period_rolls_up (
  `source_id` STRING(MAX) NOT NULL,
  `target_id` STRING(MAX) NOT NULL
) PRIMARY KEY (source_id, target_id);

CREATE OR REPLACE PROPERTY GRAPH ekg
  NODE TABLES (
    agent AS Agent
      KEY (id)
      LABEL Agent PROPERTIES ALL COLUMNS,
    agent_action AS AgentAction
      KEY (id)
      LABEL AgentAction PROPERTIES ALL COLUMNS,
    kpi AS Kpi
      KEY (id)
      LABEL Kpi PROPERTIES ALL COLUMNS,
    policy AS Policy
      KEY (id)
      LABEL Policy PROPERTIES ALL COLUMNS,
    value_ledger_entry AS ValueLedgerEntry
      KEY (id)
      LABEL ValueLedgerEntry PROPERTIES ALL COLUMNS,
    channel AS Channel
      KEY (id)
      LABEL Channel PROPERTIES ALL COLUMNS,
    customer AS Customer
      KEY (id)
      LABEL Customer PROPERTIES ALL COLUMNS,
    promotion AS Promotion
      KEY (id)
      LABEL Promotion PROPERTIES ALL COLUMNS,
    sales_order AS SalesOrder
      KEY (id)
      LABEL SalesOrder PROPERTIES ALL COLUMNS,
    pnl_line AS PnlLine
      KEY (id)
      LABEL PnlLine PROPERTIES ALL COLUMNS,
    tariff AS Tariff
      KEY (id)
      LABEL Tariff PROPERTIES ALL COLUMNS,
    region AS Region
      KEY (id)
      LABEL Region PROPERTIES ALL COLUMNS,
    resource AS Resource
      KEY (id)
      LABEL Resource PROPERTIES ALL COLUMNS,
    site AS Site
      KEY (id)
      LABEL Site PROPERTIES ALL COLUMNS,
    assumption AS Assumption
      KEY (id)
      LABEL Assumption PROPERTIES ALL COLUMNS,
    decision AS Decision
      KEY (id)
      LABEL Decision PROPERTIES ALL COLUMNS,
    decision_option AS DecisionOption
      KEY (id)
      LABEL DecisionOption PROPERTIES ALL COLUMNS,
    gap AS Gap
      KEY (id)
      LABEL Gap PROPERTIES ALL COLUMNS,
    person AS Person
      KEY (id)
      LABEL Person PROPERTIES ALL COLUMNS,
    plan_version AS PlanVersion
      KEY (id)
      LABEL PlanVersion PROPERTIES ALL COLUMNS,
    planning_cycle AS PlanningCycle
      KEY (id)
      LABEL PlanningCycle PROPERTIES ALL COLUMNS,
    run AS Run
      KEY (id)
      LABEL Run PROPERTIES ALL COLUMNS,
    scenario AS Scenario
      KEY (id)
      LABEL Scenario PROPERTIES ALL COLUMNS,
    strategic_target AS StrategicTarget
      KEY (id)
      LABEL StrategicTarget PROPERTIES ALL COLUMNS,
    commodity AS Commodity
      KEY (id)
      LABEL Commodity PROPERTIES ALL COLUMNS,
    item AS Item
      KEY (id)
      LABEL Item PROPERTIES ALL COLUMNS,
    product_category AS ProductCategory
      KEY (id)
      LABEL ProductCategory PROPERTIES ALL COLUMNS,
    product_family AS ProductFamily
      KEY (id)
      LABEL ProductFamily PROPERTIES ALL COLUMNS,
    contract AS Contract
      KEY (id)
      LABEL Contract PROPERTIES ALL COLUMNS,
    supplier AS Supplier
      KEY (id)
      LABEL Supplier PROPERTIES ALL COLUMNS,
    purchase_order AS PurchaseOrder
      KEY (id)
      LABEL PurchaseOrder PROPERTIES ALL COLUMNS,
    shipment AS Shipment
      KEY (id)
      LABEL Shipment PROPERTIES ALL COLUMNS,
    fiscal_period AS FiscalPeriod
      KEY (id)
      LABEL FiscalPeriod PROPERTIES ALL COLUMNS
  )
  EDGE TABLES (
    action_by AS ActionBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Agent (id)
      LABEL PERFORMED_BY PROPERTIES ALL COLUMNS,
    action_on_behalf_of AS ActionOnBehalfOf
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Person (id)
      LABEL ON_BEHALF_OF PROPERTIES ALL COLUMNS,
    action_proposed AS ActionProposed
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Decision (id)
      LABEL PROPOSED PROPERTIES ALL COLUMNS,
    action_under_policy AS ActionUnderPolicy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Policy (id)
      LABEL UNDER_POLICY PROPERTIES ALL COLUMNS,
    action_used_run AS ActionUsedRun
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES AgentAction (id)
      DESTINATION KEY (target_id) REFERENCES Run (id)
      LABEL USED_RUN PROPERTIES ALL COLUMNS,
    agent_governed_by AS AgentGovernedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Agent (id)
      DESTINATION KEY (target_id) REFERENCES Policy (id)
      LABEL GOVERNED_BY PROPERTIES ALL COLUMNS,
    ledger_credits AS LedgerCredits
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES ValueLedgerEntry (id)
      DESTINATION KEY (target_id) REFERENCES AgentAction (id)
      LABEL CREDITS PROPERTIES ALL COLUMNS,
    ledger_moved AS LedgerMoved
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES ValueLedgerEntry (id)
      DESTINATION KEY (target_id) REFERENCES Kpi (id)
      LABEL MOVED PROPERTIES ALL COLUMNS,
    customer_child_of AS CustomerChildOf
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL CHILD_OF PROPERTIES ALL COLUMNS,
    customer_in_channel AS CustomerInChannel
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Channel (id)
      LABEL IN_CHANNEL PROPERTIES ALL COLUMNS,
    customer_in_region AS CustomerInRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL CustomerInRegion PROPERTIES ALL COLUMNS
      LABEL LOCATED_IN PROPERTIES (`source_id`, `target_id`),
    served_by AS ServedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Customer (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL SERVED_BY PROPERTIES ALL COLUMNS,
    order_for_item AS OrderForItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES SalesOrder (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL OrderForItem PROPERTIES ALL COLUMNS
      LABEL FOR_ITEM PROPERTIES (`source_id`, `target_id`),
    order_ships_from AS OrderShipsFrom
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES SalesOrder (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL SHIPS_FROM PROPERTIES ALL COLUMNS,
    ordered_by AS OrderedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES SalesOrder (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL ORDERED_BY PROPERTIES ALL COLUMNS,
    promotes_item AS PromotesItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Promotion (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL PROMOTES PROPERTIES ALL COLUMNS,
    promotion_with AS PromotionWith
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Promotion (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL RUNS_WITH PROPERTIES ALL COLUMNS,
    pnl_rolls_up AS PnlRollsUp
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PnlLine (id)
      DESTINATION KEY (target_id) REFERENCES PnlLine (id)
      LABEL PnlRollsUp PROPERTIES ALL COLUMNS
      LABEL ROLLS_UP_TO PROPERTIES (`source_id`, `target_id`),
    tariff_from_origin AS TariffFromOrigin
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Tariff (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL FROM_ORIGIN PROPERTIES ALL COLUMNS,
    tariff_on_commodity AS TariffOnCommodity
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Tariff (id)
      DESTINATION KEY (target_id) REFERENCES Commodity (id)
      LABEL APPLIES_TO PROPERTIES ALL COLUMNS,
    lane AS Lane
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Site (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL LANE PROPERTIES ALL COLUMNS,
    produced_on AS ProducedOn
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Resource (id)
      LABEL PRODUCED_ON PROPERTIES ALL COLUMNS,
    region_within AS RegionWithin
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Region (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL WITHIN PROPERTIES ALL COLUMNS,
    resource_at_site AS ResourceAtSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Resource (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL AT_SITE PROPERTIES ALL COLUMNS,
    site_in_region AS SiteInRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Site (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL SiteInRegion PROPERTIES ALL COLUMNS
      LABEL LOCATED_IN PROPERTIES (`source_id`, `target_id`),
    approved_by AS ApprovedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Person (id)
      LABEL APPROVED_BY PROPERTIES ALL COLUMNS,
    assumption_about__commodity AS AssumptionAboutCommodity
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Commodity (id)
      LABEL AssumptionAboutCommodity PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    assumption_about__item AS AssumptionAboutItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL AssumptionAboutItem PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    assumption_about__product_family AS AssumptionAboutProductFamily
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES ProductFamily (id)
      LABEL AssumptionAboutProductFamily PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    assumption_about__customer AS AssumptionAboutCustomer
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL AssumptionAboutCustomer PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    assumption_about__site AS AssumptionAboutSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL AssumptionAboutSite PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    assumption_about__supplier AS AssumptionAboutSupplier
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL AssumptionAboutSupplier PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    assumption_about__region AS AssumptionAboutRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Assumption (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL AssumptionAboutRegion PROPERTIES ALL COLUMNS
      LABEL ABOUT PROPERTIES (`source_id`, `target_id`),
    decision_affects__item AS DecisionAffectsItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL DecisionAffectsItem PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    decision_affects__supplier AS DecisionAffectsSupplier
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL DecisionAffectsSupplier PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    decision_affects__site AS DecisionAffectsSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL DecisionAffectsSite PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    decision_affects__customer AS DecisionAffectsCustomer
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL DecisionAffectsCustomer PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    decision_affects__purchase_order AS DecisionAffectsPurchaseOrder
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES PurchaseOrder (id)
      LABEL DecisionAffectsPurchaseOrder PROPERTIES ALL COLUMNS
      LABEL AFFECTS PROPERTIES (`source_id`, `target_id`),
    decision_changes AS DecisionChanges
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Assumption (id)
      LABEL CHANGES PROPERTIES ALL COLUMNS,
    decision_has_option AS DecisionHasOption
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES DecisionOption (id)
      LABEL HAS_OPTION PROPERTIES ALL COLUMNS,
    decision_resolves AS DecisionResolves
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Decision (id)
      DESTINATION KEY (target_id) REFERENCES Gap (id)
      LABEL RESOLVES PROPERTIES ALL COLUMNS,
    derived_from AS DerivedFrom
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PlanVersion (id)
      DESTINATION KEY (target_id) REFERENCES PlanVersion (id)
      LABEL DERIVED_FROM PROPERTIES ALL COLUMNS,
    gap_found_in AS GapFoundIn
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES PlanVersion (id)
      LABEL FOUND_IN PROPERTIES ALL COLUMNS,
    gap_scoped_to__product_family AS GapScopedToProductFamily
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES ProductFamily (id)
      LABEL GapScopedToProductFamily PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    gap_scoped_to__customer AS GapScopedToCustomer
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES Customer (id)
      LABEL GapScopedToCustomer PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    gap_scoped_to__site AS GapScopedToSite
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL GapScopedToSite PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    gap_scoped_to__resource AS GapScopedToResource
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES Resource (id)
      LABEL GapScopedToResource PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    gap_scoped_to__pnl_line AS GapScopedToPnlLine
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Gap (id)
      DESTINATION KEY (target_id) REFERENCES PnlLine (id)
      LABEL GapScopedToPnlLine PROPERTIES ALL COLUMNS
      LABEL SCOPED_TO PROPERTIES (`source_id`, `target_id`),
    plan_owned_by AS PlanOwnedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PlanVersion (id)
      DESTINATION KEY (target_id) REFERENCES Person (id)
      LABEL PlanOwnedBy PROPERTIES ALL COLUMNS
      LABEL OWNED_BY PROPERTIES (`source_id`, `target_id`),
    run_in_cycle AS RunInCycle
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Run (id)
      DESTINATION KEY (target_id) REFERENCES PlanningCycle (id)
      LABEL READ_SNAPSHOT_OF PROPERTIES ALL COLUMNS,
    run_produced AS RunProduced
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Run (id)
      DESTINATION KEY (target_id) REFERENCES PlanVersion (id)
      LABEL PRODUCED PROPERTIES ALL COLUMNS,
    scenario_in_cycle AS ScenarioInCycle
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Scenario (id)
      DESTINATION KEY (target_id) REFERENCES PlanningCycle (id)
      LABEL IN_CYCLE PROPERTIES ALL COLUMNS,
    scenario_uses AS ScenarioUses
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Scenario (id)
      DESTINATION KEY (target_id) REFERENCES Assumption (id)
      LABEL USES PROPERTIES ALL COLUMNS,
    target_measured_by AS TargetMeasuredBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES StrategicTarget (id)
      DESTINATION KEY (target_id) REFERENCES Kpi (id)
      LABEL MEASURED_BY PROPERTIES ALL COLUMNS,
    version_of_scenario AS VersionOfScenario
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PlanVersion (id)
      DESTINATION KEY (target_id) REFERENCES Scenario (id)
      LABEL VERSION_OF PROPERTIES ALL COLUMNS,
    bom_component AS BomComponent
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL COMPONENT_OF PROPERTIES ALL COLUMNS,
    cannibalizes AS Cannibalizes
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL CANNIBALIZES PROPERTIES ALL COLUMNS,
    family_in_category AS FamilyInCategory
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES ProductFamily (id)
      DESTINATION KEY (target_id) REFERENCES ProductCategory (id)
      LABEL IN_CATEGORY PROPERTIES ALL COLUMNS,
    item_in_family AS ItemInFamily
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES ProductFamily (id)
      LABEL IN_FAMILY PROPERTIES ALL COLUMNS,
    made_of AS MadeOf
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Commodity (id)
      LABEL MADE_OF PROPERTIES ALL COLUMNS,
    replaces AS Replaces
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Item (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL REPLACES PROPERTIES ALL COLUMNS,
    contract_with AS ContractWith
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Contract (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL WITH_SUPPLIER PROPERTIES ALL COLUMNS,
    feeds AS Feeds
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL FEEDS PROPERTIES ALL COLUMNS,
    ships_through AS ShipsThrough
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL SHIPS_THROUGH PROPERTIES ALL COLUMNS,
    supplier_in_region AS SupplierInRegion
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Region (id)
      LABEL SupplierInRegion PROPERTIES ALL COLUMNS
      LABEL LOCATED_IN PROPERTIES (`source_id`, `target_id`),
    supplier_owned_by AS SupplierOwnedBy
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL SupplierOwnedBy PROPERTIES ALL COLUMNS
      LABEL OWNED_BY PROPERTIES (`source_id`, `target_id`),
    supplies AS Supplies
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Supplier (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL SUPPLIES PROPERTIES ALL COLUMNS,
    po_delivers_to AS PoDeliversTo
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PurchaseOrder (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL DELIVERS_TO PROPERTIES ALL COLUMNS,
    po_for_item AS PoForItem
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PurchaseOrder (id)
      DESTINATION KEY (target_id) REFERENCES Item (id)
      LABEL PoForItem PROPERTIES ALL COLUMNS
      LABEL FOR_ITEM PROPERTIES (`source_id`, `target_id`),
    po_to_supplier AS PoToSupplier
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES PurchaseOrder (id)
      DESTINATION KEY (target_id) REFERENCES Supplier (id)
      LABEL ORDERED_FROM PROPERTIES ALL COLUMNS,
    shipment_carries AS ShipmentCarries
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Shipment (id)
      DESTINATION KEY (target_id) REFERENCES PurchaseOrder (id)
      LABEL CARRIES PROPERTIES ALL COLUMNS,
    shipment_via_port AS ShipmentViaPort
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES Shipment (id)
      DESTINATION KEY (target_id) REFERENCES Site (id)
      LABEL VIA_PORT PROPERTIES ALL COLUMNS,
    period_rolls_up AS PeriodRollsUp
      KEY (source_id, target_id)
      SOURCE KEY (source_id) REFERENCES FiscalPeriod (id)
      DESTINATION KEY (target_id) REFERENCES FiscalPeriod (id)
      LABEL PeriodRollsUp PROPERTIES ALL COLUMNS
      LABEL ROLLS_UP_TO PROPERTIES (`source_id`, `target_id`)
  );
