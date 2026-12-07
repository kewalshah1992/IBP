SELECT k.ARBPL AS work_center, c.week_id, k.AVAILABLE_HOURS AS available_hours
FROM bronze.erp__kapa_weekly k
JOIN silver.erp__fiscal_calendar c ON c.week_start = k.WEEK_START
