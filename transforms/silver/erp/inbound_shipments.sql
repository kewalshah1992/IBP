SELECT s.SHIPMENT_NO AS shipment_number, lower(s.MODE) AS mode, s.DEPARTURE_DATE AS departure_date,
       s.ETA_PORT AS eta, c.week_id AS eta_week_id, s.DEST_LOCODE AS destination_port, lower(s.STATUS) AS status
FROM bronze.erp__inbound_shipments s
JOIN silver.erp__fiscal_calendar c ON s.ETA_PORT BETWEEN c.week_start AND c.week_end
