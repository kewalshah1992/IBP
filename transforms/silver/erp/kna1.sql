-- Customer master: numeric customer number, CRM cross-reference, delivering DC
SELECT CAST(KUNNR AS BIGINT) AS customer_number,
       trim(NAME1) AS name,
       NULLIF(ORT01, '') AS city,
       NULLIF(REGIO, '') AS state,
       LAND1 AS country_code,
       KTOKD AS account_group,
       VTWEG AS channel_code,
       NULLIF(ZZ_SFDC_ID, '') AS crm_id,
       NULLIF(ZZ_DELIVERING_PLANT, '') AS delivering_site,
       ZZ_LEAD_DAYS AS delivery_lead_days
FROM bronze.erp__kna1
