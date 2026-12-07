SELECT vm.master_id AS source_id, site(v.entry_port) AS target_id, 1.0 AS share_pct
FROM vendor_master() vm JOIN silver.erp__lfa1 v USING (vendor_number)
WHERE vm.is_survivor AND v.entry_port IS NOT NULL
