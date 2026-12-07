SELECT MATKL AS material_group, WGBEZ AS description,
       NULLIF(ZZ_FAMILY, '') AS family_name, NULLIF(ZZ_CATEGORY, '') AS category_name
FROM bronze.erp__t023
