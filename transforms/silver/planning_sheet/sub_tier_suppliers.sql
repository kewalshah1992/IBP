SELECT trim("Tier 1 Supplier") AS tier1_supplier_name, trim("Tier 2 Supplier") AS tier2_supplier_name,
       "Tier 2 Country" AS tier2_country, trim("Part Number") AS model_code, "Source" AS source
FROM bronze.planning_sheet__sub_tier_suppliers
