-- CQ14: For a number in the executive pack (next-quarter EBITDA in the consensus scenario), which run produced
-- it, from which data snapshot, and under whose ownership?
WITH pv AS (SELECT current_version('consensus', 'financial') AS id),
run AS (SELECT r.* FROM graph.run_produced p JOIN graph.run r ON r.id = p.source_id WHERE p.target_id = (SELECT id FROM pv))
SELECT (SELECT id FROM pv) AS plan_version,
       (SELECT id FROM run) AS run,
       (SELECT target_id FROM graph.run_in_cycle WHERE source_id = (SELECT id FROM run)) AS cycle,
       (SELECT input_snapshot_tag FROM run) AS snapshot_tag,
       (SELECT target_id FROM graph.plan_owned_by WHERE source_id = (SELECT id FROM pv)) AS owner,
       (SELECT list(target_id ORDER BY target_id) FROM graph.derived_from WHERE source_id = (SELECT id FROM pv)) AS derived_from
