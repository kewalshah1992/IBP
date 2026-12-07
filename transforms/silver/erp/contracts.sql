SELECT EBELN AS contract_number, CAST(LIFNR AS BIGINT) AS vendor_number, KDATB AS valid_from, KDATE AS valid_to,
       WAERS AS currency_code, INCO1 AS incoterm, ZZ_PRICE_BASIS AS price_basis
FROM bronze.erp__contracts
