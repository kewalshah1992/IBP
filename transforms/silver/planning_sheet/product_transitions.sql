SELECT trim("Old Model") AS old_model, trim("New Model") AS new_model,
       CAST(strptime("Transition Start", '%m/%d/%Y') AS DATE) AS transition_start,
       CAST("Transfer Rate" AS DOUBLE) AS transfer_rate
FROM bronze.planning_sheet__product_transitions
