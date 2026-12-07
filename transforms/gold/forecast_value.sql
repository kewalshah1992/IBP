-- Forecasts from the Vera app, plus the current cycle's sales inputs and the legacy cycles from the
-- planning sheets, with typed account names resolved to customer masters.
WITH current_si AS (
  SELECT v.id FROM silver.vera_app__plan_version v
  JOIN silver.vera_app__version_of_scenario vs ON vs.source_id = v.id
  JOIN silver.vera_app__scenario s ON s.id = vs.target_id
  JOIN silver.vera_app__scenario_in_cycle sc ON sc.source_id = s.id
  JOIN silver.vera_app__planning_cycle c ON c.id = sc.target_id
  WHERE c.status = 'in_progress' AND s.scenario_type = 'consensus' AND v.id LIKE '%-SI'),
names AS (SELECT source_key AS account_name, master_id FROM silver.mdm__customer_xref WHERE system = 'planning_sheet')
SELECT plan_version_id, item_id, customer_id, fiscal_week, forecast_type, units FROM silver.vera_app__forecast_value
UNION ALL
SELECT (SELECT id FROM current_si), itm(m.material_number), n.master_id, f.week_id, 'sales_input', f.units
FROM silver.planning_sheet__sales_forecast_input f
JOIN names n USING (account_name)
JOIN silver.erp__mara m USING (model_code)
UNION ALL
SELECT 'PV-' || replace(h.cycle_month, '-', '') || '-POR-' || CASE h.forecast_type WHEN 'sales_input' THEN 'SI' ELSE 'DEM' END,
       itm(m.material_number), n.master_id, h.week_id, h.forecast_type, h.units
FROM silver.planning_sheet__consensus_history h
JOIN names n USING (account_name)
JOIN silver.erp__mara m USING (model_code)
