SELECT 'CON-' || c.contract_number AS id, 'Supply agreement ' || v.name AS name, c.valid_from, c.valid_to,
       c.currency_code, c.incoterm, c.price_basis
FROM silver.erp__contracts c JOIN silver.erp__lfa1 v USING (vendor_number)
