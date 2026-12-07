SELECT 'PROMO-' || pp.promotion_id AS source_id, itm(m.material_number) AS target_id
FROM silver.crm__promotion_product__c pp
JOIN silver.crm__product2 p USING (product_id)
JOIN silver.erp__mara m ON m.model_code = p.model_code
