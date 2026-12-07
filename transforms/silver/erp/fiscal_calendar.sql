-- 4-4-5 fiscal calendar with the period IDs used everywhere else
SELECT CAST(FISCAL_YEAR AS INTEGER) AS fiscal_year,
       CAST(PERIOD AS INTEGER) AS period,
       CAST(WEEK AS INTEGER) AS week,
       CAST(WEEK_START AS DATE) AS week_start,
       CAST(WEEK_END AS DATE) AS week_end,
       'FY' || right(CAST(FISCAL_YEAR AS VARCHAR), 2) || '-W' || lpad(CAST(WEEK AS VARCHAR), 2, '0') AS week_id,
       'FY' || right(CAST(FISCAL_YEAR AS VARCHAR), 2) || '-M' || lpad(CAST(PERIOD AS VARCHAR), 2, '0') AS month_id,
       'FY' || right(CAST(FISCAL_YEAR AS VARCHAR), 2) || '-Q' || CAST((PERIOD - 1) // 3 + 1 AS VARCHAR) AS quarter_id,
       'FY' || right(CAST(FISCAL_YEAR AS VARCHAR), 2) AS year_id
FROM bronze.erp__fiscal_calendar
