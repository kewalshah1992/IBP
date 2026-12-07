SELECT itm(material_number) AS source_id, 'RES-' || work_center AS target_id, rate_per_hour AS units_per_hour, is_primary
FROM silver.erp__routing
