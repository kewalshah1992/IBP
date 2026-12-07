-- Open purchase order lines in base units (boxes -> eaches) with the price per base unit
SELECT p.EBELN AS po_number, p.EBELP AS po_item,
       CAST(p.LIFNR AS BIGINT) AS vendor_number, CAST(p.MATNR AS BIGINT) AS material_number, p.WERKS AS site_code,
       p.MENGE * COALESCE(m.factor, 1) AS quantity,
       COALESCE(m.base_uom, p.MEINS) AS uom,
       p.NETPR / COALESCE(m.factor, 1) AS unit_price,
       p.WAERS AS currency_code, p.BEDAT AS order_date, p.EINDT AS due_date,
       CASE WHEN p.ELIKZ = '' THEN 'open' ELSE 'closed' END AS status
FROM bronze.erp__po_open p
LEFT JOIN silver.erp__marm m ON m.material_number = CAST(p.MATNR AS BIGINT) AND m.alt_uom = p.MEINS
