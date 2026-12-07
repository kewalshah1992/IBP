SELECT itm(material_number) AS item_id, site(site_code) AS site_id,
       (SELECT min(week_start) FROM silver.erp__fiscal_calendar) AS valid_from,
       safety_stock, reorder_point, target_days_of_supply
FROM silver.erp__marc
