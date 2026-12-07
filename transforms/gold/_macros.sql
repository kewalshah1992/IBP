-- Shared master ID rules (spec/sources.yaml: system_of_record) and exact-key cross-references.
-- Run before every gold transform. Fuzzy and name-based matching is added in PR 4.
CREATE OR REPLACE MACRO itm(material_number) AS 'ITM-' || CAST(material_number AS VARCHAR);
CREATE OR REPLACE MACRO sup(vendor_number) AS 'SUP-' || CAST(vendor_number AS VARCHAR);
CREATE OR REPLACE MACRO cus(customer_number) AS 'CUS-' || CAST(customer_number AS VARCHAR);
CREATE OR REPLACE MACRO site(code) AS 'SITE-' || code;
CREATE OR REPLACE MACRO reg(country, region) AS
  'REG-' || country || CASE WHEN region IS NULL OR region = country THEN '' ELSE '-' || region END;
CREATE OR REPLACE MACRO fam(family_name) AS
  CASE family_name WHEN 'Refrigeration' THEN 'PF-REF' WHEN 'Laundry' THEN 'PF-LAU' WHEN 'Cooking' THEN 'PF-COOK' END;

-- ERP customer <-> CRM account, by the cross-reference fields only (ERP's CRM ID, else the CRM's ERP number)
CREATE OR REPLACE MACRO customer_xref() AS TABLE
  SELECT k.customer_number, k.name AS erp_name, k.channel_code, k.account_group,
         a.crm_id, a.name AS crm_name, a.parent_crm_id, a.account_type, a.channel_name,
         a.service_level_target, a.payment_terms_days
  FROM silver.erp__kna1 k
  LEFT JOIN silver.crm__account a
    ON a.crm_id = k.crm_id OR (k.crm_id IS NULL AND a.erp_customer_number = k.customer_number);

-- Registry company -> supplier master ID: ERP vendor by tax ID, else a registry-based ID
CREATE OR REPLACE MACRO registry_master() AS TABLE
  SELECT r.registry_id, COALESCE(sup(v.vendor_number), 'SUP-X' || r.registry_id) AS master_id
  FROM silver.external__business_registry r
  LEFT JOIN silver.erp__lfa1 v ON v.tax_id = r.tax_id;

-- Inbound shipment -> master ID: SHP-{lowest vendor number on the shipment}-{fiscal week of ETA}
CREATE OR REPLACE MACRO shipment_master() AS TABLE
  SELECT i.shipment_number, 'SHP-' || CAST(min(p.vendor_number) AS VARCHAR) || '-' || i.eta_week_id AS master_id,
         min(p.vendor_number) AS vendor_number
  FROM silver.erp__inbound_shipments i
  JOIN silver.erp__shipment_items si USING (shipment_number)
  JOIN silver.erp__po_open p USING (po_number, po_item)
  GROUP BY i.shipment_number, i.eta_week_id;

-- Tariff notice -> master ID: TAR-{effective year}-{sequence within the year}
CREATE OR REPLACE MACRO tariff_master() AS TABLE
  SELECT notice_id, 'TAR-' || CAST(year(effective_date) AS VARCHAR) || '-'
         || lpad(CAST(row_number() OVER (PARTITION BY year(effective_date) ORDER BY notice_id) AS VARCHAR), 3, '0') AS master_id
  FROM silver.external__tariff_notices;
