-- One row per fiscal month, for joining monthly sources by date
SELECT month_id, quarter_id, year_id, fiscal_year, period,
       min(week_start) AS month_start, max(week_end) AS month_end
FROM silver.erp__fiscal_calendar
GROUP BY ALL
