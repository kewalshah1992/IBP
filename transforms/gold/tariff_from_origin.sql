SELECT m.master_id AS source_id, 'REG-' || t.origin_country AS target_id
FROM silver.external__tariff_notices t JOIN tariff_master() m USING (notice_id)
