SELECT DISTINCT fam(family_name) AS source_id, 'PC-MAJOR' AS target_id FROM silver.erp__t023 WHERE family_name IS NOT NULL
