SELECT itm(material_number) AS item_id, site(site_code) AS site_id, week_id AS fiscal_week, on_hand, in_transit, allocated
FROM silver.erp__stock_weekly
