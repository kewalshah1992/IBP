-- CQ12: Which master data records conflict across source systems (duplicate suppliers or customers,
-- mismatched lead times or units)? Reads the entity-resolution crosswalks in silver.
WITH crm AS (
  SELECT master_id, source_name, method,
         row_number() OVER (PARTITION BY master_id ORDER BY CASE method WHEN 'xref' THEN 0 ELSE 1 END, confidence DESC, source_key) AS rk,
         count(*) OVER (PARTITION BY master_id) AS n
  FROM silver.mdm__customer_xref WHERE system = 'crm')
SELECT (SELECT map_from_entries(list((master_id, source_name))) FROM silver.mdm__supplier_xref
        WHERE system = 'erp' AND status <> 'survivor') AS duplicate_vendors,
       (SELECT map_from_entries(list((master_id, source_name))) FROM crm WHERE n > 1 AND rk > 1) AS duplicate_crm_accounts,
       (SELECT list({'supplier': supplier_id, 'item': item_id, 'erp_days': erp_lead_time_days, 'sheet_days': sheet_lead_time_days})
        FROM silver.mdm__lead_time_conflicts) AS lead_time_conflicts,
       (SELECT {'item': u.item_id, 'supplier': s.source_id, 'order_unit': u.from_uom, 'factor': u.factor}
        FROM gold.uom_conversion u JOIN graph.supplies s ON s.target_id = u.item_id LIMIT 1) AS uom_conflict
