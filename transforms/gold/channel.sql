SELECT 'CH-' || channel_code AS id, any_value(channel_name) AS name
FROM customer_xref() WHERE channel_name IS NOT NULL GROUP BY channel_code
