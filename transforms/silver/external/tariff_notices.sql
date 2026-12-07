SELECT "Notice ID" AS notice_id, "HS Prefix" AS hs_prefix, "Origin Country" AS origin_country,
       "Rate Pct" AS rate_pct, "Effective Date" AS effective_date, "Reference" AS reference
FROM bronze.external__tariff_notices
