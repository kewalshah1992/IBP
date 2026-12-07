SELECT 'PNL-' || line_code AS id, line_name AS name, line_type, sign, is_subtotal, sort_order
FROM silver.planning_sheet__pnl_structure
