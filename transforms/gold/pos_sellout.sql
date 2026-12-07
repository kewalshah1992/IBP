-- Retailer locations resolved to ship-to accounts; GTIN to item
SELECT itm(m.material_number) AS item_id, x.master_id AS customer_id, p.week_id AS fiscal_week,
       p.units_sold, p.store_on_hand AS store_inventory
FROM silver.external__retail_pos p
JOIN silver.mdm__customer_xref x ON x.system = 'retail_pos' AND x.source_key = p.location_name
JOIN silver.erp__mara m ON m.gtin = p.gtin
