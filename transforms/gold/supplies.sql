SELECT sup(p.vendor_number) AS source_id, itm(p.material_number) AS target_id, p.lead_time_days, p.unit_price,
       p.quota_share AS share_pct, NULL AS capacity_per_week, 'CON-' || c.contract_number AS contract_id,
       c.valid_from, NULL AS valid_to, p.currency_code
FROM silver.erp__purchasing_info_record p
LEFT JOIN silver.erp__contracts c USING (vendor_number)
WHERE p.quota_share > 0
