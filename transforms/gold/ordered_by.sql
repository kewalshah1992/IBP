SELECT 'SO-' || order_number || '-' || item_number AS source_id, cus(customer_number) AS target_id FROM silver.erp__sales_order_open
