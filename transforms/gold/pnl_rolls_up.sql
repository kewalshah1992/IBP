SELECT 'PNL-' || line_code AS source_id, 'PNL-' || parent_line_code AS target_id
FROM silver.planning_sheet__pnl_structure WHERE parent_line_code IS NOT NULL
