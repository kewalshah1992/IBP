-- Sales inputs: parsed dates and fiscal weeks; account names stay as typed (resolved in PR 4)
SELECT trim("Account") AS account_name, trim("Model") AS model_code,
       CAST(strptime("Week Starting", '%m/%d/%Y') AS DATE) AS week_start, c.week_id,
       CAST("Sales Input Units" AS DOUBLE) AS units
FROM bronze.planning_sheet__sales_forecast_input s
JOIN silver.erp__fiscal_calendar c ON c.week_start = CAST(strptime(s."Week Starting", '%m/%d/%Y') AS DATE)
