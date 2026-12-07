SELECT itm(material_number) AS item_id, 'CH-' || channel_code AS channel_id, month_id AS fiscal_month,
       list_price, net_price, currency_code
FROM silver.erp__price_list
