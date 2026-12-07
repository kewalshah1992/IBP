-- Wide budget (one column per period) unpivoted to one row per line, family and month
SELECT "Line" AS line_name, "Family" AS family_name, replace(period, ' P', '-M') AS month_id, CAST(amount AS DOUBLE) AS amount
FROM (UNPIVOT (SELECT * EXCLUDE (_source_file, _batch) FROM bronze.planning_sheet__budget_fy27)
      ON COLUMNS('FY27 P.*') INTO NAME period VALUE amount)
