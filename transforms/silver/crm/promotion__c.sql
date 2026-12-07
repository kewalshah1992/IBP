SELECT Id AS promotion_id, Name AS name, Account__c AS account_crm_id,
       Start_Date__c AS start_date, End_Date__c AS end_date,
       lower(replace(Promo_Type__c, ' ', '_')) AS promo_type,
       Discount_Pct__c / 100.0 AS discount_pct, Expected_Lift_Pct__c / 100.0 AS expected_lift_pct
FROM bronze.crm__promotion__c
