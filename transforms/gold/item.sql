SELECT itm(m.material_number) AS id,
       m.description AS name,
       CASE WHEN m.material_type = 'FERT' THEN 'finished_good'
            WHEN m.material_type = 'HALB' THEN 'subassembly'
            WHEN m.material_group = 'RAW' THEN 'raw_material'
            ELSE 'component' END AS item_type,
       m.gtin,
       CASE WHEN m.material_type = 'FERT' THEN 'Halvern' END AS brand,
       m.base_uom AS uom_code,
       m.lifecycle_stage, m.launch_date, m.phase_out_date,
       m.gross_weight_kg AS unit_weight_kg
FROM silver.erp__mara m
