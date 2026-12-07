-- Prices by fiscal month instead of validity dates
SELECT CAST(p.MATNR AS BIGINT) AS material_number, p.VTWEG AS channel_code, m.month_id,
       p.LIST_PRICE AS list_price, p.NET_PRICE AS net_price, p.WAERS AS currency_code
FROM bronze.erp__price_list p
JOIN silver.erp__fiscal_month m ON m.month_start = p.DATAB
