-- Material master: numeric material number, model code, lifecycle fields
SELECT CAST(MATNR AS BIGINT) AS material_number,
       trim(MAKTX) AS description,
       MTART AS material_type,
       MATKL AS material_group,
       MEINS AS base_uom,
       BRGEW AS gross_weight_kg,
       NULLIF(EAN11, '') AS gtin,
       trim(BISMT) AS model_code,
       NULLIF(MSTAE, '') AS status,
       NULLIF(ZZ_LIFECYCLE, '') AS lifecycle_stage,
       ZZ_LAUNCH_DATE AS launch_date,
       ZZ_PHASE_OUT_DATE AS phase_out_date
FROM bronze.erp__mara
WHERE LVORM = ''
