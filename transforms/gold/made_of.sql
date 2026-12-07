SELECT itm(m.material_number) AS source_id, c.commodity_code AS target_id, c.kg_per_unit
FROM silver.planning_sheet__material_commodity_content c JOIN silver.erp__mara m USING (model_code)
