SELECT trim("Supplier") AS supplier_name, trim("Part Number") AS model_code,
       CAST("Quoted Lead Time (days)" AS INTEGER) AS quoted_lead_time_days,
       CAST(strptime("Last Updated", '%m/%d/%Y') AS DATE) AS last_updated
FROM bronze.planning_sheet__supplier_lead_times
