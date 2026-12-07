SELECT 'PROMO-' || p.promotion_id AS source_id, cus(x.customer_number) AS target_id
FROM silver.crm__promotion__c p JOIN customer_xref() x ON x.crm_id = p.account_crm_id
