SELECT 'PROMO-' || p.promotion_id AS id, p.name, s.week_id AS start_week, e.week_id AS end_week, p.promo_type,
       p.discount_pct, p.expected_lift_pct
FROM silver.crm__promotion__c p
JOIN silver.erp__fiscal_calendar s ON p.start_date BETWEEN s.week_start AND s.week_end
JOIN silver.erp__fiscal_calendar e ON p.end_date BETWEEN e.week_start AND e.week_end
