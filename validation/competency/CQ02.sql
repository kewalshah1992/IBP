-- CQ02: If the Port of Long Beach closes for two weeks (FY27-W02 to W03), which inbound shipments, components,
-- finished goods, customer orders and revenue are exposed?
WITH delayed AS (
  SELECT s.id FROM graph.shipment s JOIN graph.shipment_via_port v ON v.source_id = s.id
  WHERE v.target_id = 'SITE-USLGB' AND s.eta BETWEEN period_start('FY27-W02') AND period_end('FY27-W03')),
pos AS (SELECT DISTINCT target_id AS po FROM graph.shipment_carries WHERE source_id IN (SELECT id FROM delayed)),
comps AS (SELECT DISTINCT target_id AS item FROM graph.po_for_item WHERE source_id IN (SELECT po FROM pos)),
fgs AS (SELECT DISTINCT finished_good FROM bom_exploded() WHERE component IN (SELECT item FROM comps)),
exposed AS (SELECT * FROM orders() WHERE item_id IN (SELECT finished_good FROM fgs)
            AND requested_date BETWEEN period_start('FY27-W04') AND period_end('FY27-W10')),
v AS (SELECT current_version('consensus', 'financial') AS cons, scenario_version('disruption', 'financial') AS port)
SELECT (SELECT list(id ORDER BY id) FROM delayed) AS delayed_shipments,
       (SELECT count(*) FROM pos) AS delayed_purchase_orders,
       (SELECT list(item ORDER BY item) FROM comps) AS components,
       (SELECT count(*) FROM fgs) AS finished_goods,
       (SELECT count(*) FROM exposed) AS open_orders_exposed,
       (SELECT round(sum(value), 2) FROM exposed) AS open_order_value_exposed_usd,
       round(pnl_total(v.cons, 'PNL-REV') - pnl_total(v.port, 'PNL-REV'), 2) AS scenario_revenue_at_risk_usd,
       round(pnl_total(v.cons, 'PNL-GM') - pnl_total(v.port, 'PNL-GM'), 2) AS scenario_margin_at_risk_usd
FROM v
