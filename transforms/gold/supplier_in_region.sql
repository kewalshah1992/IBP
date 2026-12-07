SELECT vm.master_id AS source_id, reg(v.country_code, v.region_code) AS target_id
FROM vendor_master() vm JOIN silver.erp__lfa1 v USING (vendor_number) WHERE vm.is_survivor
UNION ALL
SELECT rm.master_id, 'REG-' || r.geo_code
FROM registry_master() rm JOIN silver.external__business_registry r USING (registry_id) WHERE rm.is_survivor
