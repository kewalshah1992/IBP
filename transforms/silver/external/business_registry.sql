SELECT "Registry ID" AS registry_id, trim("Legal Name") AS legal_name, "Country" AS country_code,
       "Geo Code" AS geo_code, "Parent Registry ID" AS parent_registry_id,
       "Ultimate Parent Registry ID" AS ultimate_parent_registry_id, "Tax ID" AS tax_id, "Risk Score" AS risk_score
FROM bronze.external__business_registry
