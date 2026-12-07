SELECT trim("Part Number") AS model_code, "Commodity Code" AS commodity_code,
       CAST("kg per Unit" AS DOUBLE) AS kg_per_unit
FROM bronze.planning_sheet__material_commodity_content
