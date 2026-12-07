SELECT 'PO-' || p.po_number || '-' || p.po_item AS source_id, vm.master_id AS target_id
FROM silver.erp__po_open p JOIN vendor_master() vm USING (vendor_number)
