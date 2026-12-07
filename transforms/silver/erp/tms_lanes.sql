SELECT FROM_LOC AS from_location, TO_LOC AS to_location, lower(MODE) AS mode, TRANSIT_DAYS AS transit_days,
       RATE_PER_UNIT AS rate_per_unit, CARRIER AS carrier, CURRENCY AS currency_code
FROM bronze.erp__tms_lanes
