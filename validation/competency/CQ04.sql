-- CQ04: What was the EBITDA impact of the air-freight expedite decision, who approved it, which agent proposed
-- it, and which options were rejected?
WITH d AS (SELECT 'DEC-FY26M12-001' AS id),
opts AS (SELECT o.* FROM graph.decision_has_option h JOIN graph.decision_option o ON o.id = h.target_id
         WHERE h.source_id = (SELECT id FROM d)),
act AS (SELECT source_id AS id FROM graph.action_proposed WHERE target_id = (SELECT id FROM d))
SELECT (SELECT target_id FROM graph.approved_by WHERE source_id = (SELECT id FROM d)) AS approved_by,
       (SELECT target_id FROM graph.action_by WHERE source_id = (SELECT id FROM act)) AS proposed_by_agent,
       (SELECT id FROM act) AS action,
       (SELECT id FROM opts WHERE chosen) AS chosen_option,
       (SELECT round(ebitda_impact_usd, 2) FROM opts WHERE chosen) AS chosen_ebitda_impact_usd,
       (SELECT list(id ORDER BY id) FROM opts WHERE NOT chosen) AS rejected_options,
       (SELECT CAST(sum(p.quantity) AS BIGINT) FROM graph.decision_affects__purchase_order a
        JOIN graph.purchase_order p ON p.id = a.target_id WHERE a.source_id = (SELECT id FROM d)) AS boards,
       (SELECT round(sum(l.amount_usd), 2) FROM graph.ledger_credits c JOIN graph.value_ledger_entry l ON l.id = c.source_id
        WHERE c.target_id = (SELECT id FROM act)) AS net_value_usd
