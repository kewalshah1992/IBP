SELECT t.FCURR AS from_currency, t.TCURR AS to_currency, m.month_id, t.UKURS AS rate
FROM bronze.erp__tcurr t
JOIN silver.erp__fiscal_month m ON m.month_start = t.GDATU
