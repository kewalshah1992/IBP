SELECT 'SO-' || order_number || '-' || item_number AS id,
       'Order ' || order_number || '/' || CAST(CAST(item_number AS INTEGER) AS VARCHAR) AS name,
       order_date, requested_date, status, quantity, net_price AS unit_price
FROM silver.erp__sales_order_open
