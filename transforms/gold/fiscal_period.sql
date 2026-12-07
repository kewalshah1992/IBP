SELECT year_id AS id, 'Fiscal ' || CAST(fiscal_year AS VARCHAR) AS name, 'year' AS grain,
       min(week_start) AS start_date, max(week_end) AS end_date, fiscal_year
FROM silver.erp__fiscal_calendar GROUP BY year_id, fiscal_year
UNION ALL
SELECT quarter_id, year_id || ' Q' || right(quarter_id, 1), 'quarter', min(week_start), max(week_end), fiscal_year
FROM silver.erp__fiscal_calendar GROUP BY quarter_id, year_id, fiscal_year
UNION ALL
SELECT month_id, year_id || ' P' || lpad(CAST(period AS VARCHAR), 2, '0'), 'month', month_start, month_end, fiscal_year
FROM silver.erp__fiscal_month
UNION ALL
SELECT week_id, year_id || ' week ' || CAST(week AS VARCHAR), 'week', week_start, week_end, fiscal_year
FROM silver.erp__fiscal_calendar
