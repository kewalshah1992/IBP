SELECT WERKS AS site_code, NAME1 AS name, ORT01 AS city, REGIO AS region_code, LAND1 AS country_code,
       CASE ZZ_SITE_TYPE WHEN 'PLANT' THEN 'plant' WHEN 'DC' THEN 'distribution_center'
                         WHEN 'SUBCON' THEN 'contract_manufacturer' END AS site_type,
       ZZ_LATITUDE AS latitude, ZZ_LONGITUDE AS longitude
FROM bronze.erp__t001w
