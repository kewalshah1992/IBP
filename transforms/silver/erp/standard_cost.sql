SELECT CAST(MATNR AS BIGINT) AS material_number, WERKS AS site_code, CAST(GJAHR AS INTEGER) AS fiscal_year,
       MATERIAL AS material_cost, LABOR AS labor_cost, OVERHEAD AS overhead_cost, FREIGHT AS freight_cost,
       WAERS AS currency_code
FROM bronze.erp__standard_cost
