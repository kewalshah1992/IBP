SELECT ARBPL AS work_center, WERKS AS site_code, KTEXT AS name,
       CASE VERWE WHEN '0001' THEN 'assembly_line' ELSE 'other' END AS resource_type,
       ZZ_WEEKLY_HOURS AS weekly_hours
FROM bronze.erp__crhd
