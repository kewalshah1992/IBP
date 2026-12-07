SELECT site(from_location) AS source_id, site(to_location) AS target_id, mode, transit_days,
       rate_per_unit AS cost_per_unit, carrier, currency_code
FROM silver.erp__tms_lanes
