-- Shared semantic definitions, used by the competency queries (validation) and the access layer (metrics,
-- explanations). They read the graph views (graph.*) for nodes and edges and gold (gold.*) for facts.

-- Every component at any BOM level, with each finished good it ends up in.
CREATE OR REPLACE MACRO bom_exploded() AS TABLE
  WITH RECURSIVE up(component, parent) AS (
    SELECT source_id, target_id FROM graph.bom_component
    UNION
    SELECT u.component, b.target_id FROM up u JOIN graph.bom_component b ON b.source_id = u.parent)
  SELECT DISTINCT u.component, u.parent AS finished_good
  FROM up u JOIN graph.item i ON i.id = u.parent
  WHERE i.item_type = 'finished_good';

-- Every plan version with its scenario and planning cycle.
CREATE OR REPLACE MACRO versions() AS TABLE
  SELECT pc.id AS cycle_id, pc.cycle_month, pc.status AS cycle_status, s.id AS scenario_id, s.scenario_type,
         v.id AS plan_version_id, v.plan_type
  FROM graph.planning_cycle pc
  JOIN graph.scenario_in_cycle sc ON sc.target_id = pc.id
  JOIN graph.scenario s ON s.id = sc.source_id
  JOIN graph.version_of_scenario vs ON vs.target_id = s.id
  JOIN graph.plan_version v ON v.id = vs.source_id;

-- The current cycle, and the most recent closed cycle before it.
CREATE OR REPLACE MACRO current_cycle() AS (SELECT id FROM graph.planning_cycle WHERE status = 'in_progress');
CREATE OR REPLACE MACRO previous_cycle() AS
  (SELECT id FROM graph.planning_cycle WHERE status = 'closed' ORDER BY cycle_month DESC LIMIT 1);

-- The plan version of a given type in the current cycle's scenario of a given type (financial or supply;
-- a scenario has two demand versions, the sales inputs and the demand plan, told apart by forecast_type).
CREATE OR REPLACE MACRO current_version(scn_type, p_type) AS
  (SELECT plan_version_id FROM versions()
   WHERE cycle_id = current_cycle() AND scenario_type = scn_type AND plan_type = p_type);

-- The plan version of a given type in the current-cycle scenario that uses an assumption of a given type.
CREATE OR REPLACE MACRO scenario_version(assumption_kind, p_type) AS
  (SELECT v.plan_version_id FROM versions() v
   JOIN graph.scenario_uses u ON u.source_id = v.scenario_id
   JOIN graph.assumption a ON a.id = u.target_id
   WHERE v.cycle_id = current_cycle() AND a.assumption_type = assumption_kind AND v.plan_type = p_type);

-- How much each leaf P&L line contributes to every line above it (signs applied on the way up).
CREATE OR REPLACE MACRO pnl_factor() AS TABLE
  WITH RECURSIVE up(leaf, line, factor) AS (
    SELECT id, id, 1.0 FROM graph.pnl_line WHERE NOT is_subtotal
    UNION ALL
    SELECT u.leaf, r.target_id, u.factor * l.sign
    FROM up u JOIN graph.pnl_rolls_up r ON r.source_id = u.line JOIN graph.pnl_line l ON l.id = u.line)
  SELECT * FROM up;

-- A plan version's P&L, including subtotals, by product family and month. version_id NULL = budget.
CREATE OR REPLACE MACRO pnl(version_id) AS TABLE
  SELECT f.product_family_id, f.fiscal_month, p.line AS pnl_line_id, sum(f.amount * p.factor) AS amount
  FROM (SELECT plan_version_id, pnl_line_id, product_family_id, fiscal_month, amount FROM gold.financial_plan_value
        UNION ALL
        SELECT NULL, pnl_line_id, product_family_id, fiscal_month, amount FROM gold.budget_value) f
  JOIN pnl_factor() p ON p.leaf = f.pnl_line_id
  WHERE f.plan_version_id IS NOT DISTINCT FROM version_id
  GROUP BY ALL;

-- Total of one P&L line for a plan version.
CREATE OR REPLACE MACRO pnl_total(version_id, line_id) AS
  (SELECT sum(amount) FROM pnl(version_id) WHERE pnl_line_id = line_id);

-- Date range of a span of fiscal periods.
CREATE OR REPLACE MACRO period_start(pid) AS (SELECT start_date FROM graph.fiscal_period WHERE id = pid);
CREATE OR REPLACE MACRO period_end(pid) AS (SELECT end_date FROM graph.fiscal_period WHERE id = pid);

-- Sales orders with item, customer and value.
CREATE OR REPLACE MACRO orders() AS TABLE
  SELECT so.id, so.requested_date, so.quantity, so.quantity * so.unit_price AS value, i.target_id AS item_id,
         c.target_id AS customer_id
  FROM graph.sales_order so
  JOIN graph.order_for_item i ON i.source_id = so.id
  JOIN graph.ordered_by c ON c.source_id = so.id;

-- Every P&L, including subtotals, for all plan versions plus the budget ('BUDGET') and actuals ('ACTUAL').
CREATE OR REPLACE MACRO pnl_all() AS TABLE
  SELECT f.plan_version_id, f.product_family_id, f.fiscal_month, p.line AS pnl_line_id, sum(f.amount * p.factor) AS amount
  FROM (SELECT plan_version_id, pnl_line_id, product_family_id, fiscal_month, amount FROM gold.financial_plan_value
        UNION ALL SELECT 'BUDGET', pnl_line_id, product_family_id, fiscal_month, amount FROM gold.budget_value
        UNION ALL SELECT 'ACTUAL', pnl_line_id, product_family_id, fiscal_month, amount FROM gold.actual_pnl) f
  JOIN pnl_factor() p ON p.leaf = f.pnl_line_id
  GROUP BY ALL;

-- Item to product family, and fiscal week to fiscal month.
CREATE OR REPLACE MACRO item_family() AS TABLE SELECT source_id AS item_id, target_id AS product_family_id FROM graph.item_in_family;
CREATE OR REPLACE MACRO week_month() AS TABLE
  SELECT r.source_id AS fiscal_week, r.target_id AS fiscal_month
  FROM graph.period_rolls_up r JOIN graph.fiscal_period p ON p.id = r.source_id WHERE p.grain = 'week';
