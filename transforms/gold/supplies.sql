-- Quotas on duplicate vendor records add up under the supplier master
SELECT vm.master_id AS source_id, itm(p.material_number) AS target_id,
       max(p.lead_time_days) AS lead_time_days, max(p.unit_price) AS unit_price, sum(p.quota_share) AS share_pct,
       NULL AS capacity_per_week, 'CON-' || c.contract_number AS contract_id, c.valid_from, NULL AS valid_to,
       any_value(p.currency_code) AS currency_code
FROM silver.erp__purchasing_info_record p
JOIN vendor_master() vm USING (vendor_number)
LEFT JOIN silver.erp__contracts c ON 'SUP-' || CAST(c.vendor_number AS VARCHAR) = vm.master_id
WHERE p.quota_share > 0
GROUP BY vm.master_id, p.material_number, c.contract_number, c.valid_from
