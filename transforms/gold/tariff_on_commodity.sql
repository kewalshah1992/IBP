SELECT m.master_id AS source_id, c.commodity_code AS target_id
FROM silver.external__tariff_notices t JOIN tariff_master() m USING (notice_id)
JOIN silver.external__commodities c ON c.hs_prefix = t.hs_prefix
