SELECT itm(material_number) AS item_id, cus(customer_number) AS customer_id, week_id AS fiscal_week,
       billed_qty AS units_shipped, ordered_qty AS units_ordered, net_value AS gross_sales, currency_code
FROM silver.erp__sales_history
