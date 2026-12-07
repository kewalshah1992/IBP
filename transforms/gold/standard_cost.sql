SELECT itm(material_number) AS item_id, site(site_code) AS site_id, fiscal_year,
       material_cost, labor_cost, overhead_cost, freight_cost, currency_code
FROM silver.erp__standard_cost
