-- The budget sheet has no currency column; FP&A confirmed it is in USD.
SELECT 'PNL-' || s.line_code AS pnl_line_id, fam(b.family_name) AS product_family_id, b.month_id AS fiscal_month,
       b.amount, 'USD' AS currency_code
FROM silver.planning_sheet__budget_fy27 b
JOIN silver.planning_sheet__pnl_structure s ON s.line_name = b.line_name
WHERE b.amount IS NOT NULL
