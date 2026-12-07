SELECT 'PROMO-' || p.promotion_id AS source_id, m.master_id AS target_id
FROM silver.crm__promotion__c p JOIN crm_master() m ON m.crm_id = p.account_crm_id
