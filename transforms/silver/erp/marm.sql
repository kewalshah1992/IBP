-- Alternative units: 1 alt_uom = factor x base_uom
SELECT CAST(MATNR AS BIGINT) AS material_number, MEINH AS alt_uom, MEINS AS base_uom, UMREZ / UMREN AS factor
FROM bronze.erp__marm
