SELECT 'PO-' || po_number || '-' || po_item AS source_id, site(site_code) AS target_id FROM silver.erp__po_open
