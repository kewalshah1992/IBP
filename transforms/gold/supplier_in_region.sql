SELECT sup(vendor_number) AS source_id, reg(country_code, region_code) AS target_id FROM silver.erp__lfa1
UNION ALL
SELECT m.master_id, 'REG-' || r.geo_code
FROM silver.external__business_registry r JOIN registry_master() m USING (registry_id)
WHERE m.master_id LIKE 'SUP-X%'
