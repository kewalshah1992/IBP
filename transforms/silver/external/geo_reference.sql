SELECT "Geo Code" AS geo_code, "Name" AS name, "Type" AS geo_type, "Country" AS country_code,
       "Parent Geo Code" AS parent_geo_code
FROM bronze.external__geo_reference
