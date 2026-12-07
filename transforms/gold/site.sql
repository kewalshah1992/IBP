SELECT site(site_code) AS id, name, site_type, country_code, latitude, longitude FROM silver.erp__t001w
UNION ALL
SELECT site(locode), name, 'port', country_code, latitude, longitude FROM silver.external__ports
