-- Weekly billing, keyed by fiscal week instead of the week-ending date
SELECT CAST(h.KUNNR AS BIGINT) AS customer_number, CAST(h.MATNR AS BIGINT) AS material_number, c.week_id,
       h.ORDER_QTY AS ordered_qty, h.BILLED_QTY AS billed_qty, h.NET_VALUE AS net_value, h.WAERS AS currency_code
FROM bronze.erp__sales_history h
JOIN silver.erp__fiscal_calendar c ON c.week_end = h.WEEK_ENDING
