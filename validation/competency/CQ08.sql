-- CQ08: Why did the plan-of-record gross margin for the next quarter change between last cycle and this cycle?
WITH v AS (
  SELECT (SELECT plan_version_id FROM versions() WHERE cycle_id = previous_cycle() AND scenario_type = 'plan_of_record'
          AND plan_type = 'financial') AS prev,
         current_version('consensus', 'financial') AS cur,
         (SELECT scenario_id FROM versions() WHERE cycle_id = previous_cycle() AND scenario_type = 'plan_of_record' LIMIT 1) AS prev_scn,
         (SELECT scenario_id FROM versions() WHERE cycle_id = current_cycle() AND scenario_type = 'consensus' LIMIT 1) AS cur_scn),
q1 AS (SELECT source_id AS month FROM graph.period_rolls_up WHERE target_id = 'FY27-Q1'),
gm AS (SELECT (SELECT sum(amount) FROM pnl((SELECT prev FROM v)) WHERE pnl_line_id = 'PNL-GM' AND fiscal_month IN (SELECT month FROM q1)) AS prev,
              (SELECT sum(amount) FROM pnl((SELECT cur FROM v)) WHERE pnl_line_id = 'PNL-GM' AND fiscal_month IN (SELECT month FROM q1)) AS cur),
used AS (SELECT u.source_id AS scn, a.*, list(ab.target_id ORDER BY ab.target_id) AS about
         FROM graph.scenario_uses u JOIN graph.assumption a ON a.id = u.target_id
         LEFT JOIN (SELECT source_id, target_id FROM graph.edge WHERE label = 'ABOUT') ab ON ab.source_id = a.id
         WHERE u.source_id IN ((SELECT prev_scn FROM v), (SELECT cur_scn FROM v)) GROUP BY ALL),
new AS (SELECT * FROM used WHERE scn = (SELECT cur_scn FROM v) AND id NOT IN (SELECT id FROM used WHERE scn = (SELECT prev_scn FROM v))),
dropped AS (SELECT * FROM used WHERE scn = (SELECT prev_scn FROM v) AND id NOT IN (SELECT id FROM used WHERE scn = (SELECT cur_scn FROM v))),
changed AS (SELECT d.id AS previous, n.id AS current, d.value AS from_pct, n.value AS to_pct
            FROM dropped d JOIN new n ON n.assumption_type = d.assumption_type AND n.about = d.about)
SELECT (SELECT prev FROM v) AS previous, (SELECT cur FROM v) AS current,
       round(gm.prev, 2) AS q1_gm_previous_usd, round(gm.cur, 2) AS q1_gm_current_usd, round(gm.cur - gm.prev, 2) AS q1_gm_change_usd,
       (SELECT list(id ORDER BY id) FROM new WHERE id NOT IN (SELECT current FROM changed)) AS assumptions_added,
       (SELECT {'previous': previous, 'current': current, 'from_pct': from_pct, 'to_pct': to_pct} FROM changed) AS assumption_changed,
       (SELECT list(DISTINCT source_id ORDER BY source_id) FROM graph.decision_changes WHERE target_id IN (SELECT id FROM new)) AS decisions
FROM gm
