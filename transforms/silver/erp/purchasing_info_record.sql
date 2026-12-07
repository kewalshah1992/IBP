-- Vendor prices and lead times, converted to the material's base unit (boxes -> eaches)
SELECT p.INFNR AS info_record,
       CAST(p.MATNR AS BIGINT) AS material_number,
       CAST(p.LIFNR AS BIGINT) AS vendor_number,
       p.APLFZ AS lead_time_days,
       p.BPRME AS order_uom,
       p.NETPR / COALESCE(m.factor, 1) AS unit_price,
       p.WAERS AS currency_code,
       p.QUOTA_PCT / 100.0 AS quota_share
FROM bronze.erp__purchasing_info_record p
LEFT JOIN silver.erp__marm m ON m.material_number = CAST(p.MATNR AS BIGINT) AND m.alt_uom = p.BPRME
