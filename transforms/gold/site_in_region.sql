SELECT site(site_code) AS source_id, reg(country_code, region_code) AS target_id FROM silver.erp__t001w
UNION ALL
SELECT site(locode), reg(country_code, state) FROM silver.external__ports
