-- CQ13: Which agent actions delivered value this cycle, which KPI did each move, how many dollars, and at what
-- autonomy level?
WITH e AS (
  SELECT l.id AS entry, c.target_id AS action, b.target_id AS agent, k.target_id AS kpi, round(l.amount_usd, 2) AS amount_usd,
         a.autonomy_used AS autonomy, l.verified_by_finance AS verified
  FROM graph.value_ledger_entry l
  JOIN graph.ledger_credits c ON c.source_id = l.id JOIN graph.ledger_moved k ON k.source_id = l.id
  JOIN graph.agent_action a ON a.id = c.target_id JOIN graph.action_by b ON b.source_id = a.id)
SELECT (SELECT list({'entry': entry, 'action': action, 'agent': agent, 'kpi': kpi, 'amount_usd': amount_usd,
                     'autonomy': autonomy, 'verified': verified} ORDER BY entry) FROM e) AS entries,
       (SELECT round(sum(amount_usd), 2) FROM e) AS total_usd,
       (SELECT round(sum(amount_usd) FILTER (WHERE verified), 2) FROM e) AS verified_usd
