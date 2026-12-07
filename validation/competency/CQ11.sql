-- CQ11: Which resources are over capacity in the consensus supply plan, and which products are affected?
WITH used AS (
  SELECT po.target_id AS resource, s.fiscal_week, sum(s.resource_hours_used) AS hours
  FROM gold.supply_plan_value s JOIN graph.produced_on po ON po.source_id = s.item_id AND po.is_primary
  WHERE s.plan_version_id = current_version('consensus', 'supply') GROUP BY 1, 2),
util AS (SELECT u.resource, u.fiscal_week, u.hours, c.available_hours, u.hours / c.available_hours AS util
         FROM used u JOIN gold.capacity_weekly c ON c.resource_id = u.resource AND c.fiscal_week = u.fiscal_week),
r AS (SELECT resource FROM util WHERE util > 1 GROUP BY 1 ORDER BY max(util) DESC LIMIT 1)
SELECT (SELECT resource FROM r) AS resource,
       (SELECT target_id FROM graph.resource_at_site WHERE source_id = (SELECT resource FROM r)) AS site,
       (SELECT list(fiscal_week ORDER BY fiscal_week) FROM util WHERE resource = (SELECT resource FROM r) AND util > 1) AS weeks_over,
       (SELECT round(max(util), 3) FROM util WHERE resource = (SELECT resource FROM r)) AS peak_utilization,
       (SELECT round(sum(hours - available_hours), 1) FROM util WHERE resource = (SELECT resource FROM r) AND util > 1) AS hours_over,
       (SELECT list(source_id ORDER BY source_id) FROM graph.produced_on WHERE target_id = (SELECT resource FROM r)) AS products,
       (SELECT min(source_id) FROM graph.gap_scoped_to__resource WHERE target_id = (SELECT resource FROM r)) AS gap
