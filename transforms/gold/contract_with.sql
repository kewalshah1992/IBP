SELECT 'CON-' || c.contract_number AS source_id, vm.master_id AS target_id
FROM silver.erp__contracts c JOIN vendor_master() vm USING (vendor_number)
