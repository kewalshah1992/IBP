-- GL balances by fiscal month. Amounts keep the ledger's sign (revenue is credit-negative);
-- gold applies the management sign convention from the FP&A mapping.
SELECT CAST(GJAHR AS INTEGER) AS fiscal_year, CAST(POPER AS INTEGER) AS period,
       'FY' || right(CAST(GJAHR AS VARCHAR), 2) || '-M' || lpad(CAST(POPER AS VARCHAR), 2, '0') AS month_id,
       CAST(RACCT AS VARCHAR) AS gl_account, PRCTR AS profit_center, HSL AS amount, RTCUR AS currency_code
FROM bronze.erp__gl_actuals
