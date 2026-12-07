SELECT 'PO-' || po_number || '-' || po_item AS source_id, sup(vendor_number) AS target_id FROM silver.erp__po_open
