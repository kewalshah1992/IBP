SELECT m.master_id AS source_id, site(i.destination_port) AS target_id
FROM silver.erp__inbound_shipments i JOIN shipment_master() m USING (shipment_number)
