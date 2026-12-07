SELECT 'SO-' || order_number || '-' || item_number AS source_id, site(shipping_site) AS target_id FROM silver.erp__sales_order_open
