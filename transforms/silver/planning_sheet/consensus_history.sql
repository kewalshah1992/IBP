-- Legacy cycles, unpivoted to one row per forecast type
WITH h AS (
  SELECT replace("Cycle", ' P', '-M') AS cycle_month, trim("Account") AS account_name, trim("Model") AS model_code,
         CAST(strptime("Week Starting", '%m/%d/%Y') AS DATE) AS week_start,
         NULLIF("Sales Input Units", '') AS si, NULLIF("Consensus Units", '') AS cons
  FROM bronze.planning_sheet__consensus_history)
SELECT h.cycle_month, h.account_name, h.model_code, c.week_id, f.forecast_type, f.units
FROM h
JOIN silver.erp__fiscal_calendar c ON c.week_start = h.week_start
CROSS JOIN LATERAL (VALUES ('sales_input', CAST(h.si AS DOUBLE)), ('consensus', CAST(h.cons AS DOUBLE))) f(forecast_type, units)
WHERE f.units IS NOT NULL
