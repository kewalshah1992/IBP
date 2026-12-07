SELECT sup(vendor_number) AS source_id, site(entry_port) AS target_id, 1.0 AS share_pct
FROM silver.erp__lfa1 WHERE entry_port IS NOT NULL
