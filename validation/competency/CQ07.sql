-- CQ07: For each scenario, what are revenue, COGS, gross margin and EBITDA? (Totals over the plan horizon;
-- the same macro gives them by month and family.)
WITH v AS (
  SELECT 'por_fin' AS k, (SELECT plan_version_id FROM versions() WHERE cycle_id = previous_cycle()
                          AND scenario_type = 'plan_of_record' AND plan_type = 'financial') AS pv
  UNION ALL SELECT 'cons_fin', current_version('consensus', 'financial')
  UNION ALL SELECT 'port_fin', scenario_version('disruption', 'financial')
  UNION ALL SELECT 'tariff_fin', scenario_version('tariff', 'financial')),
t AS (
  SELECT v.k, map_from_entries(list((p.pnl_line_id, round(p.amount, 2)))) AS m FROM v,
  LATERAL (SELECT pnl_line_id, sum(amount) AS amount FROM pnl(v.pv)
           WHERE pnl_line_id IN ('PNL-REV', 'PNL-COGS', 'PNL-GM', 'PNL-EBITDA') GROUP BY 1) p
  GROUP BY v.k)
SELECT (SELECT m FROM t WHERE k = 'por_fin') AS por_fin, (SELECT m FROM t WHERE k = 'cons_fin') AS cons_fin,
       (SELECT m FROM t WHERE k = 'port_fin') AS port_fin, (SELECT m FROM t WHERE k = 'tariff_fin') AS tariff_fin,
       (SELECT map_from_entries(list((k, pv))) FROM v) AS plan_versions
