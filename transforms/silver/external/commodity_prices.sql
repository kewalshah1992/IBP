SELECT p."Commodity Code" AS commodity_code, m.month_id, p."USD per kg" AS usd_per_kg
FROM bronze.external__commodity_prices p
JOIN silver.erp__fiscal_month m ON m.month_start = p."Month Start"
