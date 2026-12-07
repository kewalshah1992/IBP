SELECT cus(customer_number) AS source_id, site(delivering_site) AS target_id, delivery_lead_days AS lead_time_days
FROM silver.erp__kna1 WHERE delivering_site IS NOT NULL
