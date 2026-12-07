SELECT CAST(MATNR AS BIGINT) AS material_number, WERKS AS site_code, ARBPL AS work_center,
       RATE_PER_HOUR AS rate_per_hour, ZZ_PRIMARY = 'X' AS is_primary
FROM bronze.erp__routing
