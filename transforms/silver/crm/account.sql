-- CRM accounts: one country code, payment terms in days, numeric ERP customer number
SELECT Id AS crm_id, trim(Name) AS name, ParentId AS parent_crm_id, Type AS account_type, Channel__c AS channel_name,
       BillingCity AS city, BillingState AS state,
       CASE WHEN BillingCountry IN ('United States', 'USA', 'US') THEN 'US' ELSE BillingCountry END AS country_code,
       Service_Level_Target__c AS service_level_target,
       CAST(regexp_extract(Payment_Terms__c, '\d+') AS INTEGER) AS payment_terms_days,
       CAST(ERP_Customer_Number__c AS BIGINT) AS erp_customer_number
FROM bronze.crm__account
WHERE NOT IsDeleted
