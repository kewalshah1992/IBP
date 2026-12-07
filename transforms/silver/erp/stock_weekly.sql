SELECT CAST(s.MATNR AS BIGINT) AS material_number, s.WERKS AS site_code, c.week_id,
       s.LABST AS on_hand, s.TRANSIT_QTY AS in_transit, s.ALLOCATED_QTY AS allocated
FROM bronze.erp__stock_weekly s
JOIN silver.erp__fiscal_calendar c ON c.week_end = s.SNAPSHOT_DATE
