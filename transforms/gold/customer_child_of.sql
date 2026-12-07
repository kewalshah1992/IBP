SELECT DISTINCT cus(c.customer_number) AS source_id, p.master_id AS target_id
FROM customer_xref() c JOIN crm_master() p ON p.crm_id = c.parent_crm_id
