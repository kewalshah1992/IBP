SELECT m.master_id AS source_id, 'PO-' || si.po_number || '-' || si.po_item AS target_id
FROM silver.erp__shipment_items si JOIN shipment_master() m USING (shipment_number)
