SELECT 'PO-' || po_number || '-' || po_item AS id,
       'PO ' || po_number || '/' || CAST(CAST(po_item AS INTEGER) AS VARCHAR) AS name,
       order_date, due_date, status, quantity, unit_price, currency_code
FROM silver.erp__po_open
