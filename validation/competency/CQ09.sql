-- CQ09: Which existing products does the new washer cannibalize, and how much phase-out inventory is at risk?
WITH c AS (SELECT * FROM graph.cannibalizes),
last AS (SELECT max(fiscal_week) AS wk FROM gold.inventory_snapshot)
SELECT c.source_id AS launch_item, c.target_id AS phase_out_item, c.transfer_rate,
       (SELECT sum(i.on_hand) FROM gold.inventory_snapshot i JOIN graph.site s ON s.id = i.site_id
        WHERE i.item_id = c.target_id AND i.fiscal_week = last.wk AND s.site_type = 'distribution_center') AS dc_on_hand_units,
       last.wk AS as_of_week,
       (SELECT round(sum(f.units), 1) FROM gold.forecast_value f JOIN graph.fiscal_period p ON p.id = f.fiscal_week
        JOIN graph.item it ON it.id = c.target_id
        JOIN versions() v ON v.plan_version_id = f.plan_version_id
        WHERE v.cycle_id = current_cycle() AND f.forecast_type = 'consensus' AND f.item_id = c.target_id
          AND p.start_date <= it.phase_out_date) AS forecast_until_phase_out_units
FROM c, last
