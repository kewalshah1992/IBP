-- One row per supplier master: surviving ERP vendor records (tier 1) and registry-only companies.
-- Registry companies named as tier-2 suppliers in the sub-tier sheet are tier 2; corporate parents have no tier.
WITH tier2 AS (
  SELECT DISTINCT master_id FROM silver.mdm__supplier_xref WHERE system = 'planning_sheet' AND source_key LIKE 'tier2:%')
SELECT vm.master_id AS id, v.name, v.country_code, 1 AS tier, r.risk_score, v.payment_terms_days
FROM vendor_master() vm
JOIN silver.erp__lfa1 v USING (vendor_number)
LEFT JOIN silver.external__business_registry r ON r.tax_id = v.tax_id
WHERE vm.is_survivor
UNION ALL
SELECT rm.master_id, r.legal_name, r.country_code, CASE WHEN t.master_id IS NOT NULL THEN 2 END, r.risk_score, NULL
FROM registry_master() rm
JOIN silver.external__business_registry r USING (registry_id)
LEFT JOIN tier2 t ON t.master_id = rm.master_id
WHERE rm.is_survivor
