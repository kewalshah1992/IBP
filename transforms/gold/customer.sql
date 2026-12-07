SELECT cus(customer_number) AS id,
       COALESCE(crm_name, erp_name) AS name,
       COALESCE(CASE account_type WHEN 'Key Account' THEN 'key_account' WHEN 'Key Account - Ship To' THEN 'key_account_ship_to'
                                  WHEN 'Dealer' THEN 'dealer' WHEN 'Builder' THEN 'builder' WHEN 'E-Commerce' THEN 'ecommerce' END,
                CASE channel_code WHEN '20' THEN 'dealer' WHEN '30' THEN 'builder' WHEN '40' THEN 'ecommerce' END) AS customer_type,
       COALESCE(account_type LIKE 'Key Account%', channel_code = '10') AS is_key_account,
       service_level_target,
       payment_terms_days
FROM customer_xref()
