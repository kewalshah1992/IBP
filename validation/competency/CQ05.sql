-- CQ05: Which components contain steel from the origin hit by the new tariff, and what is the cost impact
-- by product family?
WITH t AS (
  SELECT t.id, c.target_id AS commodity, o.target_id AS origin, r.country_code
  FROM graph.tariff t JOIN graph.tariff_on_commodity c ON c.source_id = t.id
  JOIN graph.tariff_from_origin o ON o.source_id = t.id JOIN graph.region r ON r.id = o.target_id),
items AS (
  SELECT DISTINCT s.target_id AS item FROM graph.supplies s
  JOIN graph.supplier sp ON sp.id = s.source_id JOIN graph.made_of m ON m.source_id = s.target_id, t
  WHERE sp.country_code = t.country_code AND m.target_id = t.commodity),
v AS (SELECT current_version('consensus', 'financial') AS cons, scenario_version('tariff', 'financial') AS tar),
impact AS (
  SELECT x.product_family_id AS family, round(sum(CASE WHEN x.v = 'tar' THEN amount ELSE -amount END), 2) AS usd
  FROM (SELECT 'tar' AS v, * FROM pnl((SELECT tar FROM v)) UNION ALL SELECT 'cons', * FROM pnl((SELECT cons FROM v))) x
  WHERE x.pnl_line_id = 'PNL-TARIFF' GROUP BY 1)
SELECT (SELECT id FROM t) AS tariff, (SELECT commodity FROM t) AS commodity, (SELECT origin FROM t) AS origin,
       (SELECT list(item ORDER BY item) FROM items) AS vietnam_steel_items,
       (SELECT map_from_entries(list((family, usd))) FROM impact) AS impact_by_family_usd,
       (SELECT round(sum(usd), 2) FROM impact) AS total_impact_usd
