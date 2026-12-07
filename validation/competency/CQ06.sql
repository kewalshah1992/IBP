-- CQ06: Which product families and P&L lines drive the EBITDA gap against budget in the current cycle's
-- consensus plan?
WITH g AS (
  SELECT g.id, g.amount, f.target_id AS plan_version FROM graph.gap g JOIN graph.gap_found_in f ON f.source_id = g.id
  WHERE g.gap_type = 'ebitda' AND f.target_id = current_version('consensus', 'financial')),
diff AS (
  SELECT product_family_id AS family, pnl_line_id AS line, sum(CASE WHEN src = 'budget' THEN amount ELSE -amount END) AS usd
  FROM (SELECT 'budget' AS src, * FROM pnl(NULL) UNION ALL SELECT 'plan', * FROM pnl((SELECT plan_version FROM g)))
  GROUP BY 1, 2),
fam AS (SELECT family, round(usd, 2) AS usd FROM diff WHERE line = 'PNL-EBITDA'),
lines AS (SELECT line, round(sum(usd), 2) AS usd FROM diff
          WHERE line IN ('PNL-REV', 'PNL-COGS-MAT', 'PNL-COGS-LAB', 'PNL-COGS-OH', 'PNL-FREIGHT') GROUP BY 1)
SELECT (SELECT id FROM g) AS gap, (SELECT plan_version FROM g) AS plan_version,
       (SELECT round(amount, 2) FROM g) AS ebitda_gap_usd,
       (SELECT map_from_entries(list((family, usd))) FROM fam) AS by_family_usd,
       (SELECT family FROM fam ORDER BY usd DESC LIMIT 1) AS largest_family,
       (SELECT map_from_entries(list((line, usd))) FROM lines) AS budget_minus_plan_by_line_usd
