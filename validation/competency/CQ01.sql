-- CQ01: Which single-sourced components put the most finished goods and open customer orders at risk,
-- counting every BOM level?
WITH single AS (
  SELECT target_id AS component FROM graph.supplies GROUP BY 1 HAVING count(DISTINCT source_id) = 1),
dep AS (SELECT b.* FROM bom_exploded() b JOIN single USING (component)),
ranked AS (SELECT component, count(DISTINCT finished_good) AS n FROM dep GROUP BY 1),
top AS (SELECT component FROM ranked ORDER BY n DESC, component LIMIT 1),
fgs AS (SELECT DISTINCT finished_good FROM dep WHERE component = (SELECT component FROM top)),
exposed AS (SELECT * FROM orders() WHERE item_id IN (SELECT finished_good FROM fgs))
SELECT (SELECT component FROM top) AS top_component,
       (SELECT source_id FROM graph.supplies WHERE target_id = (SELECT component FROM top)) AS top_supplier,
       (SELECT count(*) FROM fgs) AS finished_goods,
       (SELECT count(*) FROM exposed) AS open_order_lines,
       (SELECT round(sum(value), 2) FROM exposed) AS open_order_value_usd,
       (SELECT list({'component': component, 'finished_goods': n} ORDER BY n DESC, component)[1:5] FROM ranked) AS ranking
