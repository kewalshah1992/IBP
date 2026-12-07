-- CQ10: Which key accounts' sales inputs persistently bias the consensus forecast?
-- Sales inputs from every closed cycle except the latest (its first month has no complete actuals yet),
-- compared with units actually ordered, rolled up to the parent account.
WITH si_versions AS (
  SELECT DISTINCT f.plan_version_id FROM gold.forecast_value f JOIN versions() v USING (plan_version_id)
  WHERE f.forecast_type = 'sales_input' AND v.cycle_status = 'closed' AND v.cycle_id <> previous_cycle()),
m AS (
  SELECT coalesce(p.target_id, f.customer_id) AS account, f.units, coalesce(h.units_ordered, 0) AS actual
  FROM gold.forecast_value f
  LEFT JOIN gold.demand_history h USING (item_id, customer_id, fiscal_week)
  LEFT JOIN graph.customer_child_of p ON p.source_id = f.customer_id
  WHERE f.plan_version_id IN (SELECT plan_version_id FROM si_versions)),
bias AS (SELECT account, round((sum(units) - sum(actual)) / sum(actual), 4) AS bias FROM m GROUP BY 1)
SELECT (SELECT account FROM bias ORDER BY bias DESC LIMIT 1) AS most_biased_account,
       (SELECT map_from_entries(list((account, bias))) FROM bias) AS bias_by_account
