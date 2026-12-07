SELECT 'PO-' || po_number || '-' || po_item AS source_id, itm(material_number) AS target_id FROM silver.erp__po_open
