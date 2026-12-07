SELECT cus(customer_number) AS source_id, reg(country_code, state) AS target_id
FROM silver.erp__kna1 WHERE state IS NOT NULL
