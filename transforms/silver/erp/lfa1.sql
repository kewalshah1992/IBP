-- Vendor master: numeric vendor number, payment terms in days, port of entry
SELECT CAST(LIFNR AS BIGINT) AS vendor_number,
       trim(NAME1) AS name,
       LAND1 AS country_code,
       NULLIF(REGIO, '') AS region_code,
       NULLIF(STCD1, '') AS tax_id,
       CAST(substr(ZTERM, 2) AS INTEGER) AS payment_terms_days,
       NULLIF(ZZ_ENTRY_PORT, '') AS entry_port,
       ERDAT AS created_on
FROM bronze.erp__lfa1
WHERE LOEVM = ''
