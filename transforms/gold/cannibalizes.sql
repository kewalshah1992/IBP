SELECT itm(n.material_number) AS source_id, itm(o.material_number) AS target_id,
       t.transition_start AS valid_from, t.transfer_rate
FROM silver.planning_sheet__product_transitions t
JOIN silver.erp__mara n ON n.model_code = t.new_model
JOIN silver.erp__mara o ON o.model_code = t.old_model
