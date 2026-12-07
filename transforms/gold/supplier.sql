-- ERP vendors (tier 1), plus companies known only from the business registry (tier 2 and parents).
-- Duplicate vendor records stay separate until PR 4; tier-2 status comes from the sub-tier sheet in PR 4.
SELECT sup(v.vendor_number) AS id, v.name, v.country_code, 1 AS tier, r.risk_score, v.payment_terms_days
FROM silver.erp__lfa1 v
LEFT JOIN silver.external__business_registry r ON r.tax_id = v.tax_id
UNION ALL
SELECT m.master_id, r.legal_name, r.country_code, NULL, r.risk_score, NULL
FROM silver.external__business_registry r JOIN registry_master() m USING (registry_id)
WHERE m.master_id LIKE 'SUP-X%'
