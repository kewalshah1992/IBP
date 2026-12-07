-- CQ03: Which suppliers share a parent company, and how much of our component spend depends on that parent?
WITH parent AS (
  SELECT target_id AS id FROM graph.supplier_owned_by GROUP BY 1 HAVING count(*) > 1 ORDER BY count(*) DESC, 1 LIMIT 1),
children AS (SELECT source_id AS id FROM graph.supplier_owned_by WHERE target_id = (SELECT id FROM parent)),
fed AS (SELECT DISTINCT target_id AS supplier, item_id FROM graph.feeds WHERE source_id IN (SELECT id FROM children)),
po AS (
  SELECT p.quantity * p.unit_price AS value FROM graph.purchase_order p
  JOIN graph.po_to_supplier s ON s.source_id = p.id JOIN graph.po_for_item i ON i.source_id = p.id
  WHERE s.target_id IN (SELECT supplier FROM fed) AND i.target_id IN (SELECT item_id FROM fed))
SELECT (SELECT id FROM parent) AS parent,
       (SELECT list(id ORDER BY id) FROM children) AS children,
       (SELECT min(target_id) FROM graph.supplier_in_region WHERE source_id IN (SELECT id FROM children)) AS region,
       (SELECT list(DISTINCT supplier ORDER BY supplier) FROM fed) AS tier1_fed,
       (SELECT list(DISTINCT item_id ORDER BY item_id) FROM fed) AS items,
       (SELECT round(sum(value), 2) FROM po) AS open_po_value_usd
