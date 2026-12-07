# Data dictionary

> Generated from the ontology, `transforms/` and the graph spec by `make docs`. Do not edit by hand.

Every gold table, one per ontology class (108 in all), grouped by domain. Gold tables are Iceberg tables in the `gold` namespace; column types are the ontology's (string, integer, float, boolean, date, datetime). A column whose type is another class holds that class's ID or code. Descriptions come from the ontology: to change one, edit the ontology and run `make docs`.

## Product

### `bom_component`

The source item is a component of the target item (one BOM line).

- **Kind:** Edge, `COMPONENT_OF`: Item → Item
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__stpo` via `transforms/gold/bom_component.sql`
- **Graph element:** `BomComponent`

| Column | Type | Required | Description |
|---|---|---|---|
| `valid_from` | date |  | First date on which the record applies. |
| `valid_to` | date |  | Last date on which the record applies; empty means open-ended. |
| `qty_per` | float | yes | Quantity of the component per one parent unit. |
| `source_id` | Item | yes | Master ID of the node the edge starts from. |
| `target_id` | Item | yes | Master ID of the node the edge points to. |

### `cannibalizes`

Demand for the source item takes demand from the target item after launch.

- **Kind:** Edge, `CANNIBALIZES`: Item → Item
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__mara`, `planning_sheet__product_transitions` via `transforms/gold/cannibalizes.sql`
- **Graph element:** `Cannibalizes`

| Column | Type | Required | Description |
|---|---|---|---|
| `valid_from` | date |  | First date on which the record applies. |
| `transfer_rate` | float |  | Share of the target's demand expected to move to the source. |
| `source_id` | Item | yes | Master ID of the node the edge starts from. |
| `target_id` | Item | yes | Master ID of the node the edge points to. |

### `commodity`

A traded input such as cold-rolled steel, ABS resin or semiconductors; used for cost and tariff scenarios.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `external__commodities` via `transforms/gold/commodity.sql`
- **Graph element:** `Commodity`

| Column | Type | Required | Description |
|---|---|---|---|
| `commodity_group` | string |  | Broad group of the commodity, e.g. steel, resin, electronics. |
| `hs_code_prefix` | string |  | Harmonized System code prefix used for tariffs. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `family_in_category`

A product family belongs to a category.

- **Kind:** Edge, `IN_CATEGORY`: ProductFamily → ProductCategory
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__t023` via `transforms/gold/family_in_category.sql`
- **Graph element:** `FamilyInCategory`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | ProductFamily | yes | Master ID of the node the edge starts from. |
| `target_id` | ProductCategory | yes | Master ID of the node the edge points to. |

### `item`

Anything that is made, bought, stored or sold. Finished goods carry a GS1-style GTIN; components and raw materials are linked to their parents through BOM edges.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__mara` via `transforms/gold/item.sql`
- **Graph element:** `Item`

| Column | Type | Required | Description |
|---|---|---|---|
| `item_type` | ItemType | yes | One of: finished_good, subassembly, component, raw_material. |
| `gtin` | string |  | GS1-style GTIN-14 for finished goods (fictional). |
| `brand` | string |  | Brand the item is sold under. |
| `uom_code` | UnitOfMeasure |  | Base unit of measure. |
| `lifecycle_stage` | LifecycleStage |  | One of: pre_launch, launch, growth, mature, phase_out, discontinued. |
| `launch_date` | date |  | First date the item can be sold; empty for items already on sale. |
| `phase_out_date` | date |  | Last date the item is sold; empty if no phase-out is planned. |
| `unit_weight_kg` | float |  | Shipping weight of one unit in kilograms. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `item_in_family`

A finished good belongs to a product family.

- **Kind:** Edge, `IN_FAMILY`: Item → ProductFamily
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__mara`, `erp__t023` via `transforms/gold/item_in_family.sql`
- **Graph element:** `ItemInFamily`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Item | yes | Master ID of the node the edge starts from. |
| `target_id` | ProductFamily | yes | Master ID of the node the edge points to. |

### `made_of`

An item contains a commodity; used to pass commodity cost and tariff changes into item cost.

- **Kind:** Edge, `MADE_OF`: Item → Commodity
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__mara`, `planning_sheet__material_commodity_content` via `transforms/gold/made_of.sql`
- **Graph element:** `MadeOf`

| Column | Type | Required | Description |
|---|---|---|---|
| `kg_per_unit` | float |  | Kilograms of the commodity in one unit of the item. |
| `source_id` | Item | yes | Master ID of the node the edge starts from. |
| `target_id` | Commodity | yes | Master ID of the node the edge points to. |

### `product_category`

Top of the product hierarchy, e.g. Major Appliances.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__t023` via `transforms/gold/product_category.sql`
- **Graph element:** `ProductCategory`

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `product_family`

A group of finished goods planned and reported together, e.g. Refrigeration.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__t023` via `transforms/gold/product_family.sql`
- **Graph element:** `ProductFamily`

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `replaces`

The source item is the successor of the target item, which is being phased out.

- **Kind:** Edge, `REPLACES`: Item → Item
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__mara`, `planning_sheet__product_transitions` via `transforms/gold/replaces.sql`
- **Graph element:** `Replaces`

| Column | Type | Required | Description |
|---|---|---|---|
| `valid_from` | date |  | First date on which the record applies. |
| `source_id` | Item | yes | Master ID of the node the edge starts from. |
| `target_id` | Item | yes | Master ID of the node the edge points to. |

## Network

### `lane`

A transport lane between two sites, with mode, transit time and cost.

- **Kind:** Edge, `LANE`: Site → Site
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__tms_lanes` via `transforms/gold/lane.sql`
- **Graph element:** `Lane`

| Column | Type | Required | Description |
|---|---|---|---|
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `mode` | TransportMode | yes | One of: ocean, truck, rail, air. |
| `transit_days` | integer |  | Typical door-to-door transit time in days. |
| `cost_per_unit` | float |  | Standard freight cost per unit moved on the lane. |
| `carrier` | string |  | Carrier contracted for the lane. |
| `source_id` | Site | yes | Master ID of the node the edge starts from. |
| `target_id` | Site | yes | Master ID of the node the edge points to. |

### `produced_on`

An item can be produced on a resource (one routing step), at a given rate.

- **Kind:** Edge, `PRODUCED_ON`: Item → Resource
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__routing` via `transforms/gold/produced_on.sql`
- **Graph element:** `ProducedOn`

| Column | Type | Required | Description |
|---|---|---|---|
| `units_per_hour` | float |  | Units the resource produces per hour. |
| `is_primary` | boolean |  | True for the resource the item is normally planned on. |
| `source_id` | Item | yes | Master ID of the node the edge starts from. |
| `target_id` | Resource | yes | Master ID of the node the edge points to. |

### `region`

A geography (country, state or sub-region). Regions nest to form the geography hierarchy.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `external__geo_reference` via `transforms/gold/region.sql`
- **Graph element:** `Region`

| Column | Type | Required | Description |
|---|---|---|---|
| `country_code` | string |  | ISO 3166-1 alpha-2 country code. |
| `region_type` | string |  | country, state or subregion. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `region_within`

A region sits inside a larger region.

- **Kind:** Edge, `WITHIN`: Region → Region
- **Key:** `source_id`, `target_id`
- **Built from:** `external__geo_reference` via `transforms/gold/region_within.sql`
- **Graph element:** `RegionWithin`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Region | yes | Master ID of the node the edge starts from. |
| `target_id` | Region | yes | Master ID of the node the edge points to. |

### `resource`

A production resource at a plant, such as an assembly line. Follows the ISA-95 work-unit level.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__crhd` via `transforms/gold/resource.sql`
- **Graph element:** `Resource`

| Column | Type | Required | Description |
|---|---|---|---|
| `resource_type` | string |  | Kind of resource, e.g. assembly_line. |
| `weekly_capacity_hours` | float |  | Standard available hours per week, before calendar adjustments. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `resource_at_site`

A resource belongs to a site.

- **Kind:** Edge, `AT_SITE`: Resource → Site
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__crhd` via `transforms/gold/resource_at_site.sql`
- **Graph element:** `ResourceAtSite`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Resource | yes | Master ID of the node the edge starts from. |
| `target_id` | Site | yes | Master ID of the node the edge points to. |

### `site`

A physical location in the network. Follows the ISA-95 site level.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__t001w`, `external__ports` via `transforms/gold/site.sql`
- **Graph element:** `Site`

| Column | Type | Required | Description |
|---|---|---|---|
| `country_code` | string |  | ISO 3166-1 alpha-2 country code. |
| `site_type` | SiteType | yes | One of: plant, distribution_center, port, contract_manufacturer. |
| `latitude` | float |  | Latitude in decimal degrees. |
| `longitude` | float |  | Longitude in decimal degrees. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `site_in_region`

A site is located in a region.

- **Kind:** Edge, `LOCATED_IN`: Site → Region
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__t001w`, `external__ports` via `transforms/gold/site_in_region.sql`
- **Graph element:** `SiteInRegion`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Site | yes | Master ID of the node the edge starts from. |
| `target_id` | Region | yes | Master ID of the node the edge points to. |

## Customer and channel

### `channel`

A route to market, e.g. big-box retail, dealers, builder, e-commerce.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `crm__account`, `erp__kna1`, `mdm__customer_xref` via `transforms/gold/channel.sql`
- **Graph element:** `Channel`

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `customer`

A customer account. Accounts nest to form the customer hierarchy (parent account to ship-to accounts).

- **Kind:** Node
- **Key:** `id`
- **Built from:** `crm__account`, `erp__kna1`, `mdm__customer_xref` via `transforms/gold/customer.sql`
- **Graph element:** `Customer`

| Column | Type | Required | Description |
|---|---|---|---|
| `customer_type` | string |  | Kind of customer: key_account, key_account_ship_to, dealer, builder or ecommerce. |
| `is_key_account` | boolean |  | True for key accounts and their ship-to locations. |
| `service_level_target` | float |  | Target fill rate, 0 to 1. |
| `payment_terms_days` | integer |  | Agreed days between invoice and payment. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `customer_child_of`

A customer account rolls up to a parent account.

- **Kind:** Edge, `CHILD_OF`: Customer → Customer
- **Key:** `source_id`, `target_id`
- **Built from:** `crm__account`, `erp__kna1`, `mdm__customer_xref` via `transforms/gold/customer_child_of.sql`
- **Graph element:** `CustomerChildOf`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Customer | yes | Master ID of the node the edge starts from. |
| `target_id` | Customer | yes | Master ID of the node the edge points to. |

### `customer_in_channel`

A customer buys through a channel.

- **Kind:** Edge, `IN_CHANNEL`: Customer → Channel
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__kna1` via `transforms/gold/customer_in_channel.sql`
- **Graph element:** `CustomerInChannel`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Customer | yes | Master ID of the node the edge starts from. |
| `target_id` | Channel | yes | Master ID of the node the edge points to. |

### `customer_in_region`

A customer is located in a region.

- **Kind:** Edge, `LOCATED_IN`: Customer → Region
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__kna1` via `transforms/gold/customer_in_region.sql`
- **Graph element:** `CustomerInRegion`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Customer | yes | Master ID of the node the edge starts from. |
| `target_id` | Region | yes | Master ID of the node the edge points to. |

### `served_by`

A customer is normally served from a distribution center.

- **Kind:** Edge, `SERVED_BY`: Customer → Site
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__kna1` via `transforms/gold/served_by.sql`
- **Graph element:** `ServedBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `lead_time_days` | integer |  | Days from order to delivery from this distribution center. |
| `source_id` | Customer | yes | Master ID of the node the edge starts from. |
| `target_id` | Site | yes | Master ID of the node the edge points to. |

## Supplier

### `contract`

A supply agreement with prices and terms.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__contracts`, `erp__lfa1` via `transforms/gold/contract.sql`
- **Graph element:** `Contract`

| Column | Type | Required | Description |
|---|---|---|---|
| `valid_from` | date |  | First date on which the record applies. |
| `valid_to` | date |  | Last date on which the record applies; empty means open-ended. |
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `incoterm` | string |  | Incoterms rule for delivery, e.g. FOB or DAP. |
| `price_basis` | string |  | fixed, index-linked or spot. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `contract_with`

A contract is held with a supplier.

- **Kind:** Edge, `WITH_SUPPLIER`: Contract → Supplier
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__contracts`, `mdm__supplier_xref` via `transforms/gold/contract_with.sql`
- **Graph element:** `ContractWith`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Contract | yes | Master ID of the node the edge starts from. |
| `target_id` | Supplier | yes | Master ID of the node the edge points to. |

### `feeds`

A tier-2 supplier supplies an item to a tier-1 supplier.

- **Kind:** Edge, `FEEDS`: Supplier → Supplier
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__mara`, `mdm__supplier_xref`, `planning_sheet__sub_tier_suppliers` via `transforms/gold/feeds.sql`
- **Graph element:** `Feeds`

| Column | Type | Required | Description |
|---|---|---|---|
| `item_id` | Item |  | Item the tier-1 supplier makes with the tier-2 supplier's input. |
| `source_id` | Supplier | yes | Master ID of the node the edge starts from. |
| `target_id` | Supplier | yes | Master ID of the node the edge points to. |

### `ships_through`

A supplier's goods enter the network through a port.

- **Kind:** Edge, `SHIPS_THROUGH`: Supplier → Site
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__lfa1`, `mdm__supplier_xref` via `transforms/gold/ships_through.sql`
- **Graph element:** `ShipsThrough`

| Column | Type | Required | Description |
|---|---|---|---|
| `share_pct` | float |  | Share of the supplier's inbound volume through this port, 0 to 1. |
| `source_id` | Supplier | yes | Master ID of the node the edge starts from. |
| `target_id` | Site | yes | Master ID of the node the edge points to. |

### `supplier`

A supplier legal entity. Tier 1 supplies the company directly; tier 2 supplies a tier-1 supplier.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__lfa1`, `external__business_registry`, `mdm__supplier_xref` via `transforms/gold/supplier.sql`
- **Graph element:** `Supplier`

| Column | Type | Required | Description |
|---|---|---|---|
| `country_code` | string |  | ISO 3166-1 alpha-2 country code. |
| `tier` | integer |  | 1 for direct suppliers, 2 for suppliers of direct suppliers; empty for corporate parents. |
| `risk_score` | float |  | 0 (low) to 100 (high). |
| `payment_terms_days` | integer |  | Agreed days between invoice and payment. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `supplier_in_region`

A supplier is located in a region.

- **Kind:** Edge, `LOCATED_IN`: Supplier → Region
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__lfa1`, `external__business_registry`, `mdm__supplier_xref` via `transforms/gold/supplier_in_region.sql`
- **Graph element:** `SupplierInRegion`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Supplier | yes | Master ID of the node the edge starts from. |
| `target_id` | Region | yes | Master ID of the node the edge points to. |

### `supplier_owned_by`

A supplier is owned by a parent company (which is also a Supplier node).

- **Kind:** Edge, `OWNED_BY`: Supplier → Supplier
- **Key:** `source_id`, `target_id`
- **Built from:** `external__business_registry`, `mdm__supplier_xref` via `transforms/gold/supplier_owned_by.sql`
- **Graph element:** `SupplierOwnedBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Supplier | yes | Master ID of the node the edge starts from. |
| `target_id` | Supplier | yes | Master ID of the node the edge points to. |

### `supplies`

A supplier supplies an item, with lead time, price and share of volume.

- **Kind:** Edge, `SUPPLIES`: Supplier → Item
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__contracts`, `erp__purchasing_info_record`, `mdm__supplier_xref` via `transforms/gold/supplies.sql`
- **Graph element:** `Supplies`

| Column | Type | Required | Description |
|---|---|---|---|
| `valid_from` | date |  | First date on which the record applies. |
| `valid_to` | date |  | Last date on which the record applies; empty means open-ended. |
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `lead_time_days` | integer |  | Days from purchase order to receipt, from the ERP purchasing info record. |
| `unit_price` | float |  | Price per base unit, in the contract currency. |
| `share_pct` | float |  | Share of the item's volume from this supplier, 0 to 1. |
| `capacity_per_week` | float |  | Most units the supplier can deliver per week; empty if not agreed. |
| `contract_id` | Contract |  | Contract the terms come from. |
| `source_id` | Supplier | yes | Master ID of the node the edge starts from. |
| `target_id` | Item | yes | Master ID of the node the edge points to. |

## Time and shared reference data

### `currency`

An ISO 4217 currency.

- **Kind:** Dimension
- **Key:** `code`
- **Built from:** `erp__tcurr` via `transforms/gold/currency.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `code` | string | yes | ISO 4217 currency code. |
| `description` | string |  | Currency name. |

### `fiscal_period`

A fiscal week, month, quarter or year. Weeks roll up to months (4-4-5), months to quarters, quarters to years.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__fiscal_calendar`, `erp__fiscal_month` via `transforms/gold/fiscal_period.sql`
- **Graph element:** `FiscalPeriod`

| Column | Type | Required | Description |
|---|---|---|---|
| `grain` | PeriodGrain | yes | One of: week, month, quarter, year. |
| `start_date` | date | yes | First day of the period. |
| `end_date` | date | yes | Last day of the period. |
| `fiscal_year` | integer |  | Fiscal year the period belongs to. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `period_rolls_up`

A fiscal period rolls up to the next coarser period.

- **Kind:** Edge, `ROLLS_UP_TO`: FiscalPeriod → FiscalPeriod
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__fiscal_calendar` via `transforms/gold/period_rolls_up.sql`
- **Graph element:** `PeriodRollsUp`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | FiscalPeriod | yes | Master ID of the node the edge starts from. |
| `target_id` | FiscalPeriod | yes | Master ID of the node the edge points to. |

### `unit_of_measure`

A unit of measure such as EA, KG or HR.

- **Kind:** Dimension
- **Key:** `code`
- **Built from:** `erp__t006a` via `transforms/gold/unit_of_measure.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `code` | string | yes | Unit code, e.g. EA, BOX, KG. |
| `description` | string |  | What the unit means. |

### `uom_conversion`

Conversion factor between two units, optionally item-specific.

- **Kind:** Dimension
- **Key:** -
- **Built from:** `erp__marm` via `transforms/gold/uom_conversion.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `from_uom` | UnitOfMeasure | yes | Alternative unit, e.g. BOX. |
| `to_uom` | UnitOfMeasure | yes | Base unit, e.g. EA. |
| `item_id` | Item |  | Item the conversion applies to. |
| `factor` | float | yes | Base units in one alternative unit (e.g. 10 EA in one BOX). |

## Demand

### `demand_history`

Weekly shipped units and gross sales by item and customer.

- **Kind:** Fact
- **Key:** `item_id`, `customer_id`, `fiscal_week`
- **Built from:** `erp__sales_history` via `transforms/gold/demand_history.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_week` | FiscalPeriod |  | Fiscal week period ID, e.g. FY27-W05. |
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `item_id` | Item | yes | Item the row is for. |
| `customer_id` | Customer | yes | Customer the row is for. |
| `units_shipped` | float |  | Units shipped in the week. |
| `units_ordered` | float |  | Units ordered for the week (true demand, including what could not be shipped). |
| `gross_sales` | float |  | Gross sales value of the shipped units. |

### `forecast_value`

Forecast units by item, customer and week for one demand plan version (statistical, sales input or consensus).

- **Kind:** Fact
- **Key:** `plan_version_id`, `item_id`, `customer_id`, `fiscal_week`
- **Built from:** `erp__mara`, `mdm__customer_xref`, `planning_sheet__consensus_history`, `planning_sheet__sales_forecast_input`, `vera_app__forecast_value`, `vera_app__plan_version`, `vera_app__planning_cycle`, `vera_app__scenario`, `vera_app__scenario_in_cycle`, `vera_app__version_of_scenario` via `transforms/gold/forecast_value.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_week` | FiscalPeriod |  | Fiscal week period ID, e.g. FY27-W05. |
| `plan_version_id` | PlanVersion | yes | Plan version the values belong to. |
| `item_id` | Item | yes | Item the row is for. |
| `customer_id` | Customer | yes | Customer the row is for. |
| `forecast_type` | string |  | statistical, sales_input or consensus. |
| `units` | float |  | Forecast units. |

### `order_for_item`

An order is for an item.

- **Kind:** Edge, `FOR_ITEM`: SalesOrder → Item
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__sales_order_open` via `transforms/gold/order_for_item.sql`
- **Graph element:** `OrderForItem`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | SalesOrder | yes | Master ID of the node the edge starts from. |
| `target_id` | Item | yes | Master ID of the node the edge points to. |

### `order_ships_from`

An order is planned to ship from a site.

- **Kind:** Edge, `SHIPS_FROM`: SalesOrder → Site
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__sales_order_open` via `transforms/gold/order_ships_from.sql`
- **Graph element:** `OrderShipsFrom`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | SalesOrder | yes | Master ID of the node the edge starts from. |
| `target_id` | Site | yes | Master ID of the node the edge points to. |

### `ordered_by`

An order was placed by a customer.

- **Kind:** Edge, `ORDERED_BY`: SalesOrder → Customer
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__sales_order_open` via `transforms/gold/ordered_by.sql`
- **Graph element:** `OrderedBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | SalesOrder | yes | Master ID of the node the edge starts from. |
| `target_id` | Customer | yes | Master ID of the node the edge points to. |

### `pos_sellout`

Weekly retailer sell-out (point of sale) and store inventory, for demand sensing.

- **Kind:** Fact
- **Key:** `item_id`, `customer_id`, `fiscal_week`
- **Built from:** `erp__mara`, `external__retail_pos`, `mdm__customer_xref` via `transforms/gold/pos_sellout.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_week` | FiscalPeriod |  | Fiscal week period ID, e.g. FY27-W05. |
| `item_id` | Item | yes | Item the row is for. |
| `customer_id` | Customer | yes | Customer the row is for. |
| `units_sold` | float |  | Units the retailer sold to consumers in the week. |
| `store_inventory` | float |  | Units on hand in the retailer's stores at the end of the week. |

### `price_list_entry`

List and net price by item, channel and fiscal month.

- **Kind:** Fact
- **Key:** `item_id`, `channel_id`, `fiscal_month`
- **Built from:** `erp__price_list` via `transforms/gold/price_list_entry.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_month` | FiscalPeriod |  | Fiscal month period ID, e.g. FY27-M02. |
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `item_id` | Item | yes | Item the row is for. |
| `channel_id` | Channel | yes | Sales channel the price applies to. |
| `list_price` | float |  | List price per unit. |
| `net_price` | float |  | Price per unit after standard channel discounts. |

### `promotes_item`

A promotion covers an item.

- **Kind:** Edge, `PROMOTES`: Promotion → Item
- **Key:** `source_id`, `target_id`
- **Built from:** `crm__product2`, `crm__promotion_product__c`, `erp__mara` via `transforms/gold/promotes_item.sql`
- **Graph element:** `PromotesItem`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Promotion | yes | Master ID of the node the edge starts from. |
| `target_id` | Item | yes | Master ID of the node the edge points to. |

### `promotion`

A planned or past trade promotion, e.g. a Black Friday event with a retailer.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `crm__promotion__c`, `erp__fiscal_calendar` via `transforms/gold/promotion.sql`
- **Graph element:** `Promotion`

| Column | Type | Required | Description |
|---|---|---|---|
| `start_week` | FiscalPeriod |  | First week of the promotion. |
| `end_week` | FiscalPeriod |  | Last week of the promotion. |
| `promo_type` | string |  | Kind of promotion, e.g. holiday_event. |
| `discount_pct` | float |  | Price discount during the promotion, in percent. |
| `expected_lift_pct` | float |  | Expected sales lift over baseline, in percent. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `promotion_with`

A promotion runs with a customer.

- **Kind:** Edge, `RUNS_WITH`: Promotion → Customer
- **Key:** `source_id`, `target_id`
- **Built from:** `crm__promotion__c`, `mdm__customer_xref` via `transforms/gold/promotion_with.sql`
- **Graph element:** `PromotionWith`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Promotion | yes | Master ID of the node the edge starts from. |
| `target_id` | Customer | yes | Master ID of the node the edge points to. |

### `sales_order`

An open customer order line. Closed history is kept in the DemandHistory fact.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__sales_order_open` via `transforms/gold/sales_order.sql`
- **Graph element:** `SalesOrder`

| Column | Type | Required | Description |
|---|---|---|---|
| `order_date` | date |  | Date the order was placed. |
| `requested_date` | date |  | Date the customer asked to receive the goods. |
| `status` | string |  | Order status; the extract holds open orders only. |
| `quantity` | float |  | Units ordered. |
| `unit_price` | float |  | Net price per unit on the order, in USD. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

## Supply

### `capacity_weekly`

Available hours by resource and week.

- **Kind:** Fact
- **Key:** `resource_id`, `fiscal_week`
- **Built from:** `erp__kapa_weekly` via `transforms/gold/capacity_weekly.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_week` | FiscalPeriod |  | Fiscal week period ID, e.g. FY27-W05. |
| `resource_id` | Resource | yes | Resource the row is for. |
| `available_hours` | float |  | Hours the resource is available in the week, after holidays and maintenance. |

### `inventory_policy`

Safety stock, reorder point and target days of supply by item and site.

- **Kind:** Fact
- **Key:** `item_id`, `site_id`
- **Built from:** `erp__fiscal_calendar`, `erp__marc` via `transforms/gold/inventory_policy.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `valid_from` | date |  | First date on which the record applies. |
| `item_id` | Item | yes | Item the row is for. |
| `site_id` | Site | yes | Site the row is for. |
| `safety_stock` | float |  | Units held to cover demand and supply variability. |
| `reorder_point` | float |  | On-hand level that triggers replenishment. |
| `target_days_of_supply` | float |  | Target inventory in days of forward demand. |

### `inventory_snapshot`

Weekly inventory position by item and site.

- **Kind:** Fact
- **Key:** `item_id`, `site_id`, `fiscal_week`
- **Built from:** `erp__stock_weekly` via `transforms/gold/inventory_snapshot.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_week` | FiscalPeriod |  | Fiscal week period ID, e.g. FY27-W05. |
| `item_id` | Item | yes | Item the row is for. |
| `site_id` | Site | yes | Site the row is for. |
| `on_hand` | float |  | Units physically on hand at the end of the week. |
| `in_transit` | float |  | Units in transit to the site. |
| `allocated` | float |  | Units on hand already allocated to orders. |

### `po_delivers_to`

A purchase order delivers to a site.

- **Kind:** Edge, `DELIVERS_TO`: PurchaseOrder → Site
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__po_open` via `transforms/gold/po_delivers_to.sql`
- **Graph element:** `PoDeliversTo`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | PurchaseOrder | yes | Master ID of the node the edge starts from. |
| `target_id` | Site | yes | Master ID of the node the edge points to. |

### `po_for_item`

A purchase order is for an item.

- **Kind:** Edge, `FOR_ITEM`: PurchaseOrder → Item
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__po_open` via `transforms/gold/po_for_item.sql`
- **Graph element:** `PoForItem`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | PurchaseOrder | yes | Master ID of the node the edge starts from. |
| `target_id` | Item | yes | Master ID of the node the edge points to. |

### `po_to_supplier`

A purchase order is placed with a supplier.

- **Kind:** Edge, `ORDERED_FROM`: PurchaseOrder → Supplier
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__po_open`, `mdm__supplier_xref` via `transforms/gold/po_to_supplier.sql`
- **Graph element:** `PoToSupplier`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | PurchaseOrder | yes | Master ID of the node the edge starts from. |
| `target_id` | Supplier | yes | Master ID of the node the edge points to. |

### `purchase_order`

An open purchase order line with a supplier.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__po_open` via `transforms/gold/purchase_order.sql`
- **Graph element:** `PurchaseOrder`

| Column | Type | Required | Description |
|---|---|---|---|
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `order_date` | date |  | Date the purchase order was placed. |
| `due_date` | date |  | Date the goods are due at the receiving site. |
| `status` | string |  | Order status; the extract holds open orders only. |
| `quantity` | float |  | Quantity ordered, in base units. |
| `unit_price` | float |  | Price per base unit, in the order currency. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `shipment`

An inbound shipment in transit, carrying one or more purchase orders through a port.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `erp__inbound_shipments`, `erp__lfa1`, `erp__po_open`, `erp__shipment_items`, `mdm__supplier_xref` via `transforms/gold/shipment.sql`
- **Graph element:** `Shipment`

| Column | Type | Required | Description |
|---|---|---|---|
| `mode` | TransportMode |  | One of: ocean, truck, rail, air. |
| `departure_date` | date |  | Date the shipment left origin. |
| `eta` | date |  | Expected arrival date at the port of entry. |
| `status` | string |  | Shipment status, e.g. in_transit. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `shipment_carries`

A shipment carries a purchase order.

- **Kind:** Edge, `CARRIES`: Shipment → PurchaseOrder
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__inbound_shipments`, `erp__po_open`, `erp__shipment_items`, `mdm__supplier_xref` via `transforms/gold/shipment_carries.sql`
- **Graph element:** `ShipmentCarries`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Shipment | yes | Master ID of the node the edge starts from. |
| `target_id` | PurchaseOrder | yes | Master ID of the node the edge points to. |

### `shipment_via_port`

A shipment enters the network through a port.

- **Kind:** Edge, `VIA_PORT`: Shipment → Site
- **Key:** `source_id`, `target_id`
- **Built from:** `erp__inbound_shipments`, `erp__po_open`, `erp__shipment_items`, `mdm__supplier_xref` via `transforms/gold/shipment_via_port.sql`
- **Graph element:** `ShipmentViaPort`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Shipment | yes | Master ID of the node the edge starts from. |
| `target_id` | Site | yes | Master ID of the node the edge points to. |

### `supply_plan_value`

Planned production, receipts and projected inventory by item, site and week, for one supply plan version.

- **Kind:** Fact
- **Key:** `plan_version_id`, `item_id`, `site_id`, `fiscal_week`
- **Built from:** `vera_app__supply_plan_value` (the Vera app, passed through)

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_week` | FiscalPeriod |  | Fiscal week period ID, e.g. FY27-W05. |
| `plan_version_id` | PlanVersion | yes | Plan version the values belong to. |
| `item_id` | Item | yes | Item the row is for. |
| `site_id` | Site | yes | Site the row is for. |
| `planned_production` | float |  | Units planned to be produced in the week. |
| `planned_receipts` | float |  | Units planned to be received in the week. |
| `projected_inventory` | float |  | Units projected on hand at the end of the week. |
| `resource_hours_used` | float |  | Hours of the item's primary resource used by the planned production. |

## Finance

### `actual_pnl`

Closed actuals by P&L line, product family and fiscal month.

- **Kind:** Fact
- **Key:** `pnl_line_id`, `product_family_id`, `fiscal_month`
- **Built from:** `erp__gl_actuals`, `planning_sheet__fpa_gl_mapping`, `planning_sheet__pnl_structure` via `transforms/gold/actual_pnl.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_month` | FiscalPeriod |  | Fiscal month period ID, e.g. FY27-M02. |
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `pnl_line_id` | PnlLine | yes | P&L line the amount is booked to. |
| `product_family_id` | ProductFamily | yes | Product family the amount is for. |
| `amount` | float |  | Actual amount, positive for revenue and costs alike (signs are applied when lines roll up). |

### `budget_value`

Annual budget by P&L line, product family and fiscal month.

- **Kind:** Fact
- **Key:** `pnl_line_id`, `product_family_id`, `fiscal_month`
- **Built from:** `planning_sheet__budget_fy27`, `planning_sheet__pnl_structure` via `transforms/gold/budget_value.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_month` | FiscalPeriod |  | Fiscal month period ID, e.g. FY27-M02. |
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `pnl_line_id` | PnlLine | yes | P&L line the amount is booked to. |
| `product_family_id` | ProductFamily | yes | Product family the amount is for. |
| `amount` | float |  | Budgeted amount, positive for revenue and costs alike (signs are applied when lines roll up). |

### `financial_plan_value`

The financial view of one plan version, by P&L line, product family and fiscal month.

- **Kind:** Fact
- **Key:** `plan_version_id`, `pnl_line_id`, `product_family_id`, `fiscal_month`
- **Built from:** `vera_app__financial_plan_value` (the Vera app, passed through)

| Column | Type | Required | Description |
|---|---|---|---|
| `fiscal_month` | FiscalPeriod |  | Fiscal month period ID, e.g. FY27-M02. |
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `plan_version_id` | PlanVersion | yes | Plan version the values belong to. |
| `pnl_line_id` | PnlLine | yes | P&L line the amount is booked to. |
| `product_family_id` | ProductFamily | yes | Product family the amount is for. |
| `amount` | float |  | Planned amount, positive for revenue and costs alike (signs are applied when lines roll up). |

### `fx_rate`

Monthly average exchange rate to USD.

- **Kind:** Fact
- **Key:** `currency_code`, `fiscal_month`
- **Built from:** `erp__tcurr` via `transforms/gold/fx_rate.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `fiscal_month` | FiscalPeriod |  | Fiscal month period ID, e.g. FY27-M02. |
| `rate_to_usd` | float |  | USD value of one unit of the currency in the month. |

### `pnl_line`

A line of the management P&L (revenue, COGS lines, freight, tariffs, gross margin, SG&A, EBITDA). Lines roll up to subtotals.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `planning_sheet__pnl_structure` via `transforms/gold/pnl_line.sql`
- **Graph element:** `PnlLine`

| Column | Type | Required | Description |
|---|---|---|---|
| `line_type` | string |  | Kind of line, e.g. revenue, cogs_material, sga, subtotal. |
| `sign` | integer |  | +1 adds to the parent subtotal, -1 subtracts. |
| `is_subtotal` | boolean |  | True for lines computed from other lines (COGS, gross margin, EBITDA). |
| `sort_order` | integer |  | Order in which the line appears in the P&L. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `pnl_rolls_up`

A P&L line rolls up to a subtotal line.

- **Kind:** Edge, `ROLLS_UP_TO`: PnlLine → PnlLine
- **Key:** `source_id`, `target_id`
- **Built from:** `planning_sheet__pnl_structure` via `transforms/gold/pnl_rolls_up.sql`
- **Graph element:** `PnlRollsUp`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | PnlLine | yes | Master ID of the node the edge starts from. |
| `target_id` | PnlLine | yes | Master ID of the node the edge points to. |

### `standard_cost`

Standard unit cost by item, site and fiscal year, split into material, labor, overhead and inbound freight.

- **Kind:** Fact
- **Key:** `item_id`, `site_id`, `fiscal_year`
- **Built from:** `erp__standard_cost` via `transforms/gold/standard_cost.sql`

| Column | Type | Required | Description |
|---|---|---|---|
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `item_id` | Item | yes | Item the row is for. |
| `site_id` | Site | yes | Site the row is for. |
| `fiscal_year` | integer | yes | Fiscal year the standard cost applies to. |
| `material_cost` | float |  | Standard material cost per unit. |
| `labor_cost` | float |  | Standard labor cost per unit. |
| `overhead_cost` | float |  | Standard overhead cost per unit. |
| `freight_cost` | float |  | Standard inbound and outbound freight cost per unit. |

### `tariff`

An import duty on a commodity from an origin, with a rate and an effective date.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `external__commodities`, `external__geo_reference`, `external__tariff_notices` via `transforms/gold/tariff.sql`
- **Graph element:** `Tariff`

| Column | Type | Required | Description |
|---|---|---|---|
| `rate_pct` | float |  | Duty rate in percent of customs value. |
| `effective_date` | date |  | Date the tariff takes effect. |
| `legal_reference` | string |  | Reference to the legal notice that imposes the tariff. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `tariff_from_origin`

A tariff applies to goods from an origin region.

- **Kind:** Edge, `FROM_ORIGIN`: Tariff → Region
- **Key:** `source_id`, `target_id`
- **Built from:** `external__tariff_notices` via `transforms/gold/tariff_from_origin.sql`
- **Graph element:** `TariffFromOrigin`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Tariff | yes | Master ID of the node the edge starts from. |
| `target_id` | Region | yes | Master ID of the node the edge points to. |

### `tariff_on_commodity`

A tariff applies to a commodity.

- **Kind:** Edge, `APPLIES_TO`: Tariff → Commodity
- **Key:** `source_id`, `target_id`
- **Built from:** `external__commodities`, `external__tariff_notices` via `transforms/gold/tariff_on_commodity.sql`
- **Graph element:** `TariffOnCommodity`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Tariff | yes | Master ID of the node the edge starts from. |
| `target_id` | Commodity | yes | Master ID of the node the edge points to. |

## Plan and decision

### `approved_by`

A decision was approved by a person.

- **Kind:** Edge, `APPROVED_BY`: Decision → Person
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__approved_by` (the Vera app, passed through)
- **Graph element:** `ApprovedBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Decision | yes | Master ID of the node the edge starts from. |
| `target_id` | Person | yes | Master ID of the node the edge points to. |

### `assumption`

A stated input to a scenario, such as "4% price increase from FY27-M04" or "Long Beach closed 2 weeks".

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__assumption` (the Vera app, passed through)
- **Graph element:** `Assumption`

| Column | Type | Required | Description |
|---|---|---|---|
| `valid_from` | date |  | First date on which the record applies. |
| `valid_to` | date |  | Last date on which the record applies; empty means open-ended. |
| `assumption_type` | string |  | price, cost, capacity, demand, fx, tariff, disruption. |
| `statement` | string | yes | The assumption in plain words. |
| `value` | float |  | The assumption's number, in its unit (e.g. 8 for an 8% cost increase). |
| `unit` | string |  | Unit of the value, e.g. pct or weeks. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `assumption_about`

An assumption concerns a commodity, item, family, customer, site, supplier or region.

- **Kind:** Edge, `ABOUT`: Assumption → Commodity or Item or ProductFamily or Customer or Site or Supplier or Region
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__assumption_about` (the Vera app, passed through)
- **Graph element:** `AssumptionAboutCommodity`, `AssumptionAboutItem`, `AssumptionAboutProductFamily`, `AssumptionAboutCustomer`, `AssumptionAboutSite`, `AssumptionAboutSupplier`, `AssumptionAboutRegion`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Assumption | yes | Master ID of the node the edge starts from. |
| `target_id` | Commodity or Item or ProductFamily or Customer or Site or Supplier or Region | yes | Master ID of the node the edge points to. |

### `decision`

A choice made in the IBP cycle, with its rationale.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__decision` (the Vera app, passed through)
- **Graph element:** `Decision`

| Column | Type | Required | Description |
|---|---|---|---|
| `statement` | string | yes | What was decided, in plain words. |
| `status` | DecisionStatus |  | One of: proposed, approved, rejected, executed. |
| `decided_at` | datetime |  | When the decision was made. |
| `rationale` | string |  | Why the decision was made. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `decision_affects`

A decision affects an item, supplier, site, customer or purchase order.

- **Kind:** Edge, `AFFECTS`: Decision → Item or Supplier or Site or Customer or PurchaseOrder
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__decision_affects` (the Vera app, passed through)
- **Graph element:** `DecisionAffectsItem`, `DecisionAffectsSupplier`, `DecisionAffectsSite`, `DecisionAffectsCustomer`, `DecisionAffectsPurchaseOrder`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Decision | yes | Master ID of the node the edge starts from. |
| `target_id` | Item or Supplier or Site or Customer or PurchaseOrder | yes | Master ID of the node the edge points to. |

### `decision_changes`

A decision changed an assumption for the next plan.

- **Kind:** Edge, `CHANGES`: Decision → Assumption
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__decision_changes` (the Vera app, passed through)
- **Graph element:** `DecisionChanges`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Decision | yes | Master ID of the node the edge starts from. |
| `target_id` | Assumption | yes | Master ID of the node the edge points to. |

### `decision_has_option`

A decision considered an option.

- **Kind:** Edge, `HAS_OPTION`: Decision → DecisionOption
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__decision_has_option` (the Vera app, passed through)
- **Graph element:** `DecisionHasOption`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Decision | yes | Master ID of the node the edge starts from. |
| `target_id` | DecisionOption | yes | Master ID of the node the edge points to. |

### `decision_option`

One option considered for a decision, chosen or rejected, with its impact.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__decision_option` (the Vera app, passed through)
- **Graph element:** `DecisionOption`

| Column | Type | Required | Description |
|---|---|---|---|
| `description` | string |  | What the option would do. |
| `ebitda_impact_usd` | float |  | Estimated EBITDA impact of the option in USD; negative is a cost. |
| `service_impact_pct` | float |  | Estimated change in service level, in percentage points. |
| `chosen` | boolean |  | True for the option that was chosen. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `decision_resolves`

A decision resolves a gap.

- **Kind:** Edge, `RESOLVES`: Decision → Gap
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__decision_resolves` (the Vera app, passed through)
- **Graph element:** `DecisionResolves`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Decision | yes | Master ID of the node the edge starts from. |
| `target_id` | Gap | yes | Master ID of the node the edge points to. |

### `derived_from`

A plan version was built from another (e.g. the supply plan from the consensus demand plan).

- **Kind:** Edge, `DERIVED_FROM`: PlanVersion → PlanVersion
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__derived_from` (the Vera app, passed through)
- **Graph element:** `DerivedFrom`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | PlanVersion | yes | Master ID of the node the edge starts from. |
| `target_id` | PlanVersion | yes | Master ID of the node the edge points to. |

### `gap`

A difference that needs a decision, e.g. demand above capacity or EBITDA below budget.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__gap` (the Vera app, passed through)
- **Graph element:** `Gap`

| Column | Type | Required | Description |
|---|---|---|---|
| `gap_type` | string |  | revenue, ebitda, capacity, service, inventory. |
| `amount` | float |  | Size of the gap, in its unit. |
| `unit` | string |  | Unit of the amount, e.g. USD or hours. |
| `period_id` | FiscalPeriod |  | Period the gap falls in. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `gap_found_in`

A gap was found in a plan version.

- **Kind:** Edge, `FOUND_IN`: Gap → PlanVersion
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__gap_found_in` (the Vera app, passed through)
- **Graph element:** `GapFoundIn`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Gap | yes | Master ID of the node the edge starts from. |
| `target_id` | PlanVersion | yes | Master ID of the node the edge points to. |

### `gap_scoped_to`

A gap concerns a product family, customer, site, resource or P&L line.

- **Kind:** Edge, `SCOPED_TO`: Gap → ProductFamily or Customer or Site or Resource or PnlLine
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__gap_scoped_to` (the Vera app, passed through)
- **Graph element:** `GapScopedToProductFamily`, `GapScopedToCustomer`, `GapScopedToSite`, `GapScopedToResource`, `GapScopedToPnlLine`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Gap | yes | Master ID of the node the edge starts from. |
| `target_id` | ProductFamily or Customer or Site or Resource or PnlLine | yes | Master ID of the node the edge points to. |

### `person`

A person who owns plans or approves decisions, with their IBP role.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__person` (the Vera app, passed through)
- **Graph element:** `Person`

| Column | Type | Required | Description |
|---|---|---|---|
| `persona` | string |  | Sub-persona from the product plan, e.g. Demand planner, FP&A manager. |
| `function` | string |  | Business function, e.g. Supply chain or Finance. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `plan_owned_by`

A plan version is owned by a person.

- **Kind:** Edge, `OWNED_BY`: PlanVersion → Person
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__plan_owned_by` (the Vera app, passed through)
- **Graph element:** `PlanOwnedBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | PlanVersion | yes | Master ID of the node the edge starts from. |
| `target_id` | Person | yes | Master ID of the node the edge points to. |

### `plan_version`

One demand, supply or financial plan for a scenario. An approved version is a tagged Iceberg snapshot.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__plan_version` (the Vera app, passed through)
- **Graph element:** `PlanVersion`

| Column | Type | Required | Description |
|---|---|---|---|
| `plan_type` | PlanType | yes | One of: demand, supply, financial. |
| `version_no` | integer |  | Version number within the scenario, starting at 1. |
| `status` | PlanStatus |  | One of: draft, in_review, approved, superseded. |
| `iceberg_tag` | string |  | Iceberg tag of the approved snapshot; empty until the version is approved. |
| `created_at` | datetime |  | When the version was created. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `planning_cycle`

One monthly IBP cycle. Records the data snapshot tag every plan in the cycle reads, so all plans see the same data.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__planning_cycle` (the Vera app, passed through)
- **Graph element:** `PlanningCycle`

| Column | Type | Required | Description |
|---|---|---|---|
| `cycle_month` | FiscalPeriod |  | Fiscal month the cycle plans in. |
| `status` | string |  | Cycle status: in_progress for the current cycle, closed for past ones. |
| `data_snapshot_tag` | string |  | Iceberg tag on the silver tables that this cycle reads. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `run`

A query, forecast model, solver or agent tool execution. Every number shown to a person traces to a run.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__run` (the Vera app, passed through)
- **Graph element:** `Run`

| Column | Type | Required | Description |
|---|---|---|---|
| `run_type` | string |  | query, forecast_model, solver, financial_engine, agent_tool. |
| `tool_name` | string |  | Engine or tool that ran, e.g. vera-volume-to-value or vera-supply-solver. |
| `started_at` | datetime |  | When the run started. |
| `parameters_json` | string |  | Run parameters as JSON. |
| `input_snapshot_tag` | string |  | Iceberg tag of the data snapshot the run read. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `run_in_cycle`

A run read the data snapshot of a planning cycle.

- **Kind:** Edge, `READ_SNAPSHOT_OF`: Run → PlanningCycle
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__run_in_cycle` (the Vera app, passed through)
- **Graph element:** `RunInCycle`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Run | yes | Master ID of the node the edge starts from. |
| `target_id` | PlanningCycle | yes | Master ID of the node the edge points to. |

### `run_produced`

A run produced a plan version.

- **Kind:** Edge, `PRODUCED`: Run → PlanVersion
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__run_produced` (the Vera app, passed through)
- **Graph element:** `RunProduced`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Run | yes | Master ID of the node the edge starts from. |
| `target_id` | PlanVersion | yes | Master ID of the node the edge points to. |

### `scenario`

A coherent set of assumptions to plan against. Each scenario is an Iceberg branch of the plan tables.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__scenario` (the Vera app, passed through)
- **Graph element:** `Scenario`

| Column | Type | Required | Description |
|---|---|---|---|
| `scenario_type` | ScenarioType |  | One of: baseline, consensus, what_if, plan_of_record. |
| `status` | PlanStatus |  | One of: draft, in_review, approved, superseded. |
| `iceberg_branch` | string |  | Iceberg branch holding the scenario's plan rows. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `scenario_in_cycle`

A scenario belongs to a planning cycle.

- **Kind:** Edge, `IN_CYCLE`: Scenario → PlanningCycle
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__scenario_in_cycle` (the Vera app, passed through)
- **Graph element:** `ScenarioInCycle`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Scenario | yes | Master ID of the node the edge starts from. |
| `target_id` | PlanningCycle | yes | Master ID of the node the edge points to. |

### `scenario_uses`

A scenario uses an assumption.

- **Kind:** Edge, `USES`: Scenario → Assumption
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__scenario_uses` (the Vera app, passed through)
- **Graph element:** `ScenarioUses`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Scenario | yes | Master ID of the node the edge starts from. |
| `target_id` | Assumption | yes | Master ID of the node the edge points to. |

### `strategic_target`

A strategic or annual target, e.g. EBITDA margin 12% in FY27. Minimal in v1.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__strategic_target` (the Vera app, passed through)
- **Graph element:** `StrategicTarget`

| Column | Type | Required | Description |
|---|---|---|---|
| `target_value` | float |  | Target value of the measured KPI, in the KPI's unit. |
| `fiscal_year` | integer |  | Fiscal year the target applies to. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `target_measured_by`

A strategic target is measured by a KPI.

- **Kind:** Edge, `MEASURED_BY`: StrategicTarget → Kpi
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__target_measured_by` (the Vera app, passed through)
- **Graph element:** `TargetMeasuredBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | StrategicTarget | yes | Master ID of the node the edge starts from. |
| `target_id` | Kpi | yes | Master ID of the node the edge points to. |

### `version_of_scenario`

A plan version belongs to a scenario.

- **Kind:** Edge, `VERSION_OF`: PlanVersion → Scenario
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__version_of_scenario` (the Vera app, passed through)
- **Graph element:** `VersionOfScenario`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | PlanVersion | yes | Master ID of the node the edge starts from. |
| `target_id` | Scenario | yes | Master ID of the node the edge points to. |

## Agent and value

### `action_by`

An action was performed by an agent.

- **Kind:** Edge, `PERFORMED_BY`: AgentAction → Agent
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__action_by` (the Vera app, passed through)
- **Graph element:** `ActionBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | AgentAction | yes | Master ID of the node the edge starts from. |
| `target_id` | Agent | yes | Master ID of the node the edge points to. |

### `action_on_behalf_of`

An action was taken on behalf of a person, under that person's access.

- **Kind:** Edge, `ON_BEHALF_OF`: AgentAction → Person
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__action_on_behalf_of` (the Vera app, passed through)
- **Graph element:** `ActionOnBehalfOf`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | AgentAction | yes | Master ID of the node the edge starts from. |
| `target_id` | Person | yes | Master ID of the node the edge points to. |

### `action_proposed`

An action proposed a decision.

- **Kind:** Edge, `PROPOSED`: AgentAction → Decision
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__action_proposed` (the Vera app, passed through)
- **Graph element:** `ActionProposed`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | AgentAction | yes | Master ID of the node the edge starts from. |
| `target_id` | Decision | yes | Master ID of the node the edge points to. |

### `action_under_policy`

An action was checked against a policy.

- **Kind:** Edge, `UNDER_POLICY`: AgentAction → Policy
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__action_under_policy` (the Vera app, passed through)
- **Graph element:** `ActionUnderPolicy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | AgentAction | yes | Master ID of the node the edge starts from. |
| `target_id` | Policy | yes | Master ID of the node the edge points to. |

### `action_used_run`

An action relied on a run (query, model or solver).

- **Kind:** Edge, `USED_RUN`: AgentAction → Run
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__action_used_run` (the Vera app, passed through)
- **Graph element:** `ActionUsedRun`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | AgentAction | yes | Master ID of the node the edge starts from. |
| `target_id` | Run | yes | Master ID of the node the edge points to. |

### `agent`

An AI agent in the hierarchy (orchestrator, process or task agent).

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__agent` (the Vera app, passed through)
- **Graph element:** `Agent`

| Column | Type | Required | Description |
|---|---|---|---|
| `agent_type` | string |  | orchestrator, process or task. |
| `ibp_step` | string |  | The IBP cycle step the agent serves. |
| `default_autonomy` | AutonomyLevel |  | One of: L0, L1, L2, L3. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `agent_action`

Something an agent proposed or did, with the autonomy level it used and a reasoning summary.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__agent_action` (the Vera app, passed through)
- **Graph element:** `AgentAction`

| Column | Type | Required | Description |
|---|---|---|---|
| `action_type` | string |  | Kind of action, e.g. propose_expedite, rebalance_inventory, merge_master_data. |
| `autonomy_used` | AutonomyLevel |  | One of: L0, L1, L2, L3. |
| `status` | ActionStatus |  | One of: proposed, approved, rejected, executed, auto_executed. |
| `created_at` | datetime |  | When the agent proposed or took the action. |
| `reasoning_summary` | string |  | The agent's summary of why it acted. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `agent_governed_by`

An agent is bound by a policy.

- **Kind:** Edge, `GOVERNED_BY`: Agent → Policy
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__agent_governed_by` (the Vera app, passed through)
- **Graph element:** `AgentGovernedBy`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | Agent | yes | Master ID of the node the edge starts from. |
| `target_id` | Policy | yes | Master ID of the node the edge points to. |

### `kpi`

A metric from the semantic layer's registry, defined once and used by dashboards, agents and finance.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__kpi` (the Vera app, passed through)
- **Graph element:** `Kpi`

| Column | Type | Required | Description |
|---|---|---|---|
| `definition` | string |  | What the KPI measures (see ontology/metrics.yaml). |
| `unit` | string |  | Unit of the KPI, e.g. ratio, days, USD. |
| `direction` | string |  | higher_is_better or lower_is_better. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `ledger_credits`

A value ledger entry credits an agent action.

- **Kind:** Edge, `CREDITS`: ValueLedgerEntry → AgentAction
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__ledger_credits` (the Vera app, passed through)
- **Graph element:** `LedgerCredits`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | ValueLedgerEntry | yes | Master ID of the node the edge starts from. |
| `target_id` | AgentAction | yes | Master ID of the node the edge points to. |

### `ledger_moved`

A value ledger entry records movement in a KPI.

- **Kind:** Edge, `MOVED`: ValueLedgerEntry → Kpi
- **Key:** `source_id`, `target_id`
- **Built from:** `vera_app__ledger_moved` (the Vera app, passed through)
- **Graph element:** `LedgerMoved`

| Column | Type | Required | Description |
|---|---|---|---|
| `source_id` | ValueLedgerEntry | yes | Master ID of the node the edge starts from. |
| `target_id` | Kpi | yes | Master ID of the node the edge points to. |

### `policy`

A rule that bounds what an agent may do alone, e.g. "expedites above $25k need approval".

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__policy` (the Vera app, passed through)
- **Graph element:** `Policy`

| Column | Type | Required | Description |
|---|---|---|---|
| `currency_code` | Currency |  | ISO 4217 currency code. |
| `rule` | string | yes | What the policy allows or requires, in plain words. |
| `threshold_value` | float |  | Limit above which the policy requires approval. |
| `threshold_unit` | string |  | Unit of the threshold, e.g. USD. |
| `max_autonomy` | AutonomyLevel |  | One of: L0, L1, L2, L3. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |

### `value_ledger_entry`

Value credited to an agent action, in KPI movement and dollars, with finance verification.

- **Kind:** Node
- **Key:** `id`
- **Built from:** `vera_app__value_ledger_entry` (the Vera app, passed through)
- **Graph element:** `ValueLedgerEntry`

| Column | Type | Required | Description |
|---|---|---|---|
| `amount_usd` | float |  | Value credited to the action, in USD. |
| `kpi_delta` | float |  | Change in the KPI attributed to the action. |
| `period_id` | FiscalPeriod |  | Period in which the value was delivered. |
| `verified_by_finance` | boolean |  | True once finance has verified the value. |
| `id` | string | yes | Master ID, minted from the system of record's key (see spec/sources.yaml), e.g. ITM-30000001, SUP-100001, FY27-W05. |
| `name` | string |  | Human-readable name. |
