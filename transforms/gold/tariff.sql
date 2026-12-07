SELECT m.master_id AS id, c.name || ' duty, ' || g.name || ' origin' AS name, t.rate_pct, t.effective_date,
       t.reference AS legal_reference
FROM silver.external__tariff_notices t
JOIN tariff_master() m USING (notice_id)
JOIN silver.external__commodities c ON c.hs_prefix = t.hs_prefix
JOIN silver.external__geo_reference g ON g.geo_code = t.origin_country
