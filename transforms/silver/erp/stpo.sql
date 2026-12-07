SELECT STLNR AS bom_number, CAST(PARENT_MATNR AS BIGINT) AS parent_material, POSNR AS item_no,
       CAST(IDNRK AS BIGINT) AS component_material, MENGE AS quantity, MEINS AS uom, DATUV AS valid_from
FROM bronze.erp__stpo
