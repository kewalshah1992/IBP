SELECT cus(c.customer_number) AS source_id, cus(p.customer_number) AS target_id
FROM customer_xref() c JOIN customer_xref() p ON p.crm_id = c.parent_crm_id
