SELECT itm(m.material_number) AS source_id, fam(g.family_name) AS target_id
FROM silver.erp__mara m JOIN silver.erp__t023 g USING (material_group)
WHERE g.family_name IS NOT NULL
