-- Tier-2 suppliers disclosed by tier-1 suppliers; both names resolved by entity resolution
SELECT t2.master_id AS source_id, t1.master_id AS target_id, itm(m.material_number) AS item_id
FROM silver.planning_sheet__sub_tier_suppliers s
JOIN silver.mdm__supplier_xref t2 ON t2.system = 'planning_sheet' AND t2.source_key = 'tier2:' || s.tier2_supplier_name
JOIN silver.mdm__supplier_xref t1 ON t1.system = 'planning_sheet' AND t1.source_key = s.tier1_supplier_name
JOIN silver.erp__mara m USING (model_code)
