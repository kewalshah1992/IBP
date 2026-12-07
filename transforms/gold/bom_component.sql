SELECT itm(component_material) AS source_id, itm(parent_material) AS target_id, quantity AS qty_per,
       valid_from, NULL AS valid_to
FROM silver.erp__stpo
