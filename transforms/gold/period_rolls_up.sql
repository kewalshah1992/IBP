SELECT DISTINCT quarter_id AS source_id, year_id AS target_id FROM silver.erp__fiscal_calendar
UNION ALL SELECT DISTINCT month_id, quarter_id FROM silver.erp__fiscal_calendar
UNION ALL SELECT week_id, month_id FROM silver.erp__fiscal_calendar
