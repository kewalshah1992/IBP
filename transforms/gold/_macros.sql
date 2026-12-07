-- Shared master ID rules (spec/sources.yaml: system_of_record) and the crosswalks built by entity
-- resolution (silver.mdm__*). Run before every gold transform.
CREATE OR REPLACE MACRO itm(material_number) AS 'ITM-' || CAST(material_number AS VARCHAR);
CREATE OR REPLACE MACRO cus(customer_number) AS 'CUS-' || CAST(customer_number AS VARCHAR);
CREATE OR REPLACE MACRO site(code) AS 'SITE-' || code;
CREATE OR REPLACE MACRO reg(country, region) AS
  'REG-' || country || CASE WHEN region IS NULL OR region = country THEN '' ELSE '-' || region END;
CREATE OR REPLACE MACRO fam(family_name) AS
  CASE family_name WHEN 'Refrigeration' THEN 'PF-REF' WHEN 'Laundry' THEN 'PF-LAU' WHEN 'Cooking' THEN 'PF-COOK' END;

-- ERP vendor record -> supplier master (duplicate records point at the surviving record's master ID)
CREATE OR REPLACE MACRO vendor_master() AS TABLE
  SELECT CAST(source_key AS BIGINT) AS vendor_number, master_id, status = 'survivor' AS is_survivor
  FROM silver.mdm__supplier_xref WHERE system = 'erp';

-- Business registry company -> supplier master
CREATE OR REPLACE MACRO registry_master() AS TABLE
  SELECT source_key AS registry_id, master_id, status = 'survivor' AS is_survivor
  FROM silver.mdm__supplier_xref WHERE system = 'registry';

-- CRM account -> customer master (duplicate accounts point at the same master)
CREATE OR REPLACE MACRO crm_master() AS TABLE
  SELECT source_key AS crm_id, master_id FROM silver.mdm__customer_xref WHERE system = 'crm' AND master_id IS NOT NULL;

-- Each ERP customer with its primary CRM account (linked by cross-reference first, then by best name match)
CREATE OR REPLACE MACRO customer_xref() AS TABLE
  WITH crm AS (
    SELECT x.master_id, a.crm_id, a.name, a.parent_crm_id, a.account_type, a.channel_name, a.service_level_target,
           a.payment_terms_days,
           row_number() OVER (PARTITION BY x.master_id
                              ORDER BY CASE x.method WHEN 'xref' THEN 0 ELSE 1 END, x.confidence DESC, a.crm_id) AS rk
    FROM silver.mdm__customer_xref x JOIN silver.crm__account a ON a.crm_id = x.source_key
    WHERE x.system = 'crm' AND x.master_id IS NOT NULL)
  SELECT k.customer_number, k.name AS erp_name, k.channel_code, k.account_group,
         c.crm_id, c.name AS crm_name, c.parent_crm_id, c.account_type, c.channel_name,
         c.service_level_target, c.payment_terms_days
  FROM silver.erp__kna1 k
  LEFT JOIN crm c ON c.master_id = cus(k.customer_number) AND c.rk = 1;

-- Inbound shipment -> master ID: SHP-{supplier master number}-{fiscal week of ETA}
CREATE OR REPLACE MACRO shipment_master() AS TABLE
  SELECT i.shipment_number, 'SHP-' || replace(min(vm.master_id), 'SUP-', '') || '-' || i.eta_week_id AS master_id,
         CAST(replace(min(vm.master_id), 'SUP-', '') AS BIGINT) AS vendor_number
  FROM silver.erp__inbound_shipments i
  JOIN silver.erp__shipment_items si USING (shipment_number)
  JOIN silver.erp__po_open p USING (po_number, po_item)
  JOIN vendor_master() vm USING (vendor_number)
  GROUP BY i.shipment_number, i.eta_week_id;

-- Tariff notice -> master ID: TAR-{effective year}-{sequence within the year}
CREATE OR REPLACE MACRO tariff_master() AS TABLE
  SELECT notice_id, 'TAR-' || CAST(year(effective_date) AS VARCHAR) || '-'
         || lpad(CAST(row_number() OVER (PARTITION BY year(effective_date) ORDER BY notice_id) AS VARCHAR), 3, '0') AS master_id
  FROM silver.external__tariff_notices;
