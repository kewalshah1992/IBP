-- CQ15: Under the port-strike scenario, which key accounts face OTIF risk, ranked by revenue at risk?
-- Presidents' Day orders (FY27-W06 to W09) for products that use the main control board, by parent account.
WITH board AS (SELECT id FROM graph.item WHERE name = 'MAIN CONTROL BOARD'),
fgs AS (SELECT finished_good FROM bom_exploded() WHERE component = (SELECT id FROM board)),
v AS (
  SELECT p.target_id AS account, round(sum(o.value), 2) AS usd
  FROM orders() o JOIN graph.customer_child_of p ON p.source_id = o.customer_id
  WHERE o.item_id IN (SELECT finished_good FROM fgs)
    AND o.requested_date BETWEEN period_start('FY27-W06') AND period_end('FY27-W09')
  GROUP BY 1)
SELECT (SELECT list({'account': account, 'open_order_value_usd': usd} ORDER BY usd DESC) FROM v) AS ranking
