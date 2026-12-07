-- GL accounts roll up to management lines; revenue flips from credit-negative to positive.
-- Profit centers PC-REF, PC-LAU, PC-COOK correspond to the product families.
SELECT 'PNL-' || s.line_code AS pnl_line_id, 'PF-' || replace(g.profit_center, 'PC-', '') AS product_family_id,
       g.month_id AS fiscal_month,
       round(sum(g.amount * CASE m.sign_convention WHEN 'credit negative' THEN -1 ELSE 1 END), 2) AS amount,
       g.currency_code
FROM silver.erp__gl_actuals g
JOIN silver.planning_sheet__fpa_gl_mapping m USING (gl_account)
JOIN silver.planning_sheet__pnl_structure s ON s.line_name = m.line_name
GROUP BY ALL
