SELECT 'REG-' || geo_code AS source_id, 'REG-' || parent_geo_code AS target_id
FROM silver.external__geo_reference WHERE parent_geo_code IS NOT NULL
