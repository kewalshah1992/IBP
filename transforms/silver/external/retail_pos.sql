-- Retailer sell-out by fiscal week; retailer locations are matched to accounts in PR 4
SELECT p."Retailer" AS retailer_name, trim(p."Location") AS location_name, p."GTIN" AS gtin, c.week_id,
       p."Units Sold" AS units_sold, p."Store On Hand" AS store_on_hand
FROM bronze.external__retail_pos p
JOIN silver.erp__fiscal_calendar c ON c.week_end = p."Week Ending"
