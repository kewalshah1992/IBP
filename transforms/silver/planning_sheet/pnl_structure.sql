SELECT "Line Code" AS line_code, "Line" AS line_name, "Type" AS line_type, CAST("Sign" AS INTEGER) AS sign,
       "Subtotal" = 'Y' AS is_subtotal, CAST("Sort" AS INTEGER) AS sort_order,
       NULLIF("Parent Line Code", '') AS parent_line_code
FROM bronze.planning_sheet__pnl_structure
