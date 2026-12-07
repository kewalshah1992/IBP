SELECT CAST(MATNR AS BIGINT) AS material_number, WERKS AS site_code, BESKZ AS procurement_type,
       EISBE AS safety_stock, MINBE AS reorder_point, ZZ_TARGET_DOS AS target_days_of_supply
FROM bronze.erp__marc
