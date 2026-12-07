SELECT VBELN AS order_number, POSNR AS item_number,
       CAST(KUNNR AS BIGINT) AS customer_number, CAST(MATNR AS BIGINT) AS material_number,
       KWMENG AS quantity, VRKME AS uom, NETPR AS net_price, WAERS AS currency_code,
       AUDAT AS order_date, EDATU AS requested_date, WERKS AS shipping_site,
       CASE GBSTA WHEN 'A' THEN 'open' WHEN 'B' THEN 'partial' ELSE 'closed' END AS status
FROM bronze.erp__sales_order_open
