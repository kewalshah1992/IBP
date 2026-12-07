SELECT m.master_id AS id, 'Ocean shipment ' || v.name || ' ETA ' || strftime(i.eta, '%Y-%m-%d') AS name,
       i.mode, i.departure_date, i.eta, i.status
FROM silver.erp__inbound_shipments i
JOIN shipment_master() m USING (shipment_number)
JOIN silver.erp__lfa1 v ON v.vendor_number = m.vendor_number
