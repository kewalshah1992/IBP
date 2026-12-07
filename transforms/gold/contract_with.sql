SELECT 'CON-' || contract_number AS source_id, sup(vendor_number) AS target_id FROM silver.erp__contracts
