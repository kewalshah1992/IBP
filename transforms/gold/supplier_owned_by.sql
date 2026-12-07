SELECT DISTINCT c.master_id AS source_id, p.master_id AS target_id
FROM silver.external__business_registry r
JOIN registry_master() c ON c.registry_id = r.registry_id
JOIN registry_master() p ON p.registry_id = r.parent_registry_id
