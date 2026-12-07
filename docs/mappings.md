# Source-to-target mappings

> Generated from `transforms/` by `python -m vera_ekg.gen_docs`. Do not edit by hand.

Each gold table (one per ontology class) is built by `transforms/gold/<table>.sql` from silver tables, which are built by `transforms/silver/<system>/<table>.sql` from bronze. Master ID rules and exact-key cross-references are shared macros in `transforms/gold/_macros.sql`.

## Product

| Gold table | Built from | Method |
|---|---|---|
| `bom_component` | `erp__stpo` | SQL ([bom_component.sql](../transforms/gold/bom_component.sql)) |
| `cannibalizes` | `erp__mara`, `planning_sheet__product_transitions` | SQL ([cannibalizes.sql](../transforms/gold/cannibalizes.sql)) |
| `commodity` | `external__commodities` | SQL ([commodity.sql](../transforms/gold/commodity.sql)) |
| `family_in_category` | `erp__t023` | SQL ([family_in_category.sql](../transforms/gold/family_in_category.sql)) |
| `item` | `erp__mara` | SQL ([item.sql](../transforms/gold/item.sql)) |
| `item_in_family` | `erp__mara`, `erp__t023` | SQL ([item_in_family.sql](../transforms/gold/item_in_family.sql)) |
| `made_of` | `erp__mara`, `planning_sheet__material_commodity_content` | SQL ([made_of.sql](../transforms/gold/made_of.sql)) |
| `product_category` | `erp__t023` | SQL ([product_category.sql](../transforms/gold/product_category.sql)) |
| `product_family` | `erp__t023` | SQL ([product_family.sql](../transforms/gold/product_family.sql)) |
| `replaces` | `erp__mara`, `planning_sheet__product_transitions` | SQL ([replaces.sql](../transforms/gold/replaces.sql)) |

## Network

| Gold table | Built from | Method |
|---|---|---|
| `lane` | `erp__tms_lanes` | SQL ([lane.sql](../transforms/gold/lane.sql)) |
| `produced_on` | `erp__routing` | SQL ([produced_on.sql](../transforms/gold/produced_on.sql)) |
| `region` | `external__geo_reference` | SQL ([region.sql](../transforms/gold/region.sql)) |
| `region_within` | `external__geo_reference` | SQL ([region_within.sql](../transforms/gold/region_within.sql)) |
| `resource` | `erp__crhd` | SQL ([resource.sql](../transforms/gold/resource.sql)) |
| `resource_at_site` | `erp__crhd` | SQL ([resource_at_site.sql](../transforms/gold/resource_at_site.sql)) |
| `site` | `erp__t001w`, `external__ports` | SQL ([site.sql](../transforms/gold/site.sql)) |
| `site_in_region` | `erp__t001w`, `external__ports` | SQL ([site_in_region.sql](../transforms/gold/site_in_region.sql)) |

## Customer and channel

| Gold table | Built from | Method |
|---|---|---|
| `channel` | `crm__account`, `erp__kna1`, `mdm__customer_xref` | SQL ([channel.sql](../transforms/gold/channel.sql)) |
| `customer` | `crm__account`, `erp__kna1`, `mdm__customer_xref` | SQL ([customer.sql](../transforms/gold/customer.sql)) |
| `customer_child_of` | `crm__account`, `erp__kna1`, `mdm__customer_xref` | SQL ([customer_child_of.sql](../transforms/gold/customer_child_of.sql)) |
| `customer_in_channel` | `erp__kna1` | SQL ([customer_in_channel.sql](../transforms/gold/customer_in_channel.sql)) |
| `customer_in_region` | `erp__kna1` | SQL ([customer_in_region.sql](../transforms/gold/customer_in_region.sql)) |
| `served_by` | `erp__kna1` | SQL ([served_by.sql](../transforms/gold/served_by.sql)) |

## Supplier

| Gold table | Built from | Method |
|---|---|---|
| `contract` | `erp__contracts`, `erp__lfa1` | SQL ([contract.sql](../transforms/gold/contract.sql)) |
| `contract_with` | `erp__contracts`, `mdm__supplier_xref` | SQL ([contract_with.sql](../transforms/gold/contract_with.sql)) |
| `feeds` | `erp__mara`, `mdm__supplier_xref`, `planning_sheet__sub_tier_suppliers` | SQL ([feeds.sql](../transforms/gold/feeds.sql)) |
| `ships_through` | `erp__lfa1`, `mdm__supplier_xref` | SQL ([ships_through.sql](../transforms/gold/ships_through.sql)) |
| `supplier` | `erp__lfa1`, `external__business_registry`, `mdm__supplier_xref` | SQL ([supplier.sql](../transforms/gold/supplier.sql)) |
| `supplier_in_region` | `erp__lfa1`, `external__business_registry`, `mdm__supplier_xref` | SQL ([supplier_in_region.sql](../transforms/gold/supplier_in_region.sql)) |
| `supplier_owned_by` | `external__business_registry`, `mdm__supplier_xref` | SQL ([supplier_owned_by.sql](../transforms/gold/supplier_owned_by.sql)) |
| `supplies` | `erp__contracts`, `erp__purchasing_info_record`, `mdm__supplier_xref` | SQL ([supplies.sql](../transforms/gold/supplies.sql)) |

## Time and shared reference data

| Gold table | Built from | Method |
|---|---|---|
| `currency` | `erp__tcurr` | SQL ([currency.sql](../transforms/gold/currency.sql)) |
| `fiscal_period` | `erp__fiscal_calendar`, `erp__fiscal_month` | SQL ([fiscal_period.sql](../transforms/gold/fiscal_period.sql)) |
| `period_rolls_up` | `erp__fiscal_calendar` | SQL ([period_rolls_up.sql](../transforms/gold/period_rolls_up.sql)) |
| `unit_of_measure` | `erp__t006a` | SQL ([unit_of_measure.sql](../transforms/gold/unit_of_measure.sql)) |
| `uom_conversion` | `erp__marm` | SQL ([uom_conversion.sql](../transforms/gold/uom_conversion.sql)) |

## Demand

| Gold table | Built from | Method |
|---|---|---|
| `demand_history` | `erp__sales_history` | SQL ([demand_history.sql](../transforms/gold/demand_history.sql)) |
| `forecast_value` | `erp__mara`, `mdm__customer_xref`, `planning_sheet__consensus_history`, `planning_sheet__sales_forecast_input`, `vera_app__forecast_value`, `vera_app__plan_version`, `vera_app__planning_cycle`, `vera_app__scenario`, `vera_app__scenario_in_cycle`, `vera_app__version_of_scenario` | SQL ([forecast_value.sql](../transforms/gold/forecast_value.sql)) |
| `order_for_item` | `erp__sales_order_open` | SQL ([order_for_item.sql](../transforms/gold/order_for_item.sql)) |
| `order_ships_from` | `erp__sales_order_open` | SQL ([order_ships_from.sql](../transforms/gold/order_ships_from.sql)) |
| `ordered_by` | `erp__sales_order_open` | SQL ([ordered_by.sql](../transforms/gold/ordered_by.sql)) |
| `pos_sellout` | `erp__mara`, `external__retail_pos`, `mdm__customer_xref` | SQL ([pos_sellout.sql](../transforms/gold/pos_sellout.sql)) |
| `price_list_entry` | `erp__price_list` | SQL ([price_list_entry.sql](../transforms/gold/price_list_entry.sql)) |
| `promotes_item` | `crm__product2`, `crm__promotion_product__c`, `erp__mara` | SQL ([promotes_item.sql](../transforms/gold/promotes_item.sql)) |
| `promotion` | `crm__promotion__c`, `erp__fiscal_calendar` | SQL ([promotion.sql](../transforms/gold/promotion.sql)) |
| `promotion_with` | `crm__promotion__c`, `mdm__customer_xref` | SQL ([promotion_with.sql](../transforms/gold/promotion_with.sql)) |
| `sales_order` | `erp__sales_order_open` | SQL ([sales_order.sql](../transforms/gold/sales_order.sql)) |

## Supply

| Gold table | Built from | Method |
|---|---|---|
| `capacity_weekly` | `erp__kapa_weekly` | SQL ([capacity_weekly.sql](../transforms/gold/capacity_weekly.sql)) |
| `inventory_policy` | `erp__fiscal_calendar`, `erp__marc` | SQL ([inventory_policy.sql](../transforms/gold/inventory_policy.sql)) |
| `inventory_snapshot` | `erp__stock_weekly` | SQL ([inventory_snapshot.sql](../transforms/gold/inventory_snapshot.sql)) |
| `po_delivers_to` | `erp__po_open` | SQL ([po_delivers_to.sql](../transforms/gold/po_delivers_to.sql)) |
| `po_for_item` | `erp__po_open` | SQL ([po_for_item.sql](../transforms/gold/po_for_item.sql)) |
| `po_to_supplier` | `erp__po_open`, `mdm__supplier_xref` | SQL ([po_to_supplier.sql](../transforms/gold/po_to_supplier.sql)) |
| `purchase_order` | `erp__po_open` | SQL ([purchase_order.sql](../transforms/gold/purchase_order.sql)) |
| `shipment` | `erp__inbound_shipments`, `erp__lfa1`, `erp__po_open`, `erp__shipment_items`, `mdm__supplier_xref` | SQL ([shipment.sql](../transforms/gold/shipment.sql)) |
| `shipment_carries` | `erp__inbound_shipments`, `erp__po_open`, `erp__shipment_items`, `mdm__supplier_xref` | SQL ([shipment_carries.sql](../transforms/gold/shipment_carries.sql)) |
| `shipment_via_port` | `erp__inbound_shipments`, `erp__po_open`, `erp__shipment_items`, `mdm__supplier_xref` | SQL ([shipment_via_port.sql](../transforms/gold/shipment_via_port.sql)) |
| `supply_plan_value` | `vera_app__supply_plan_value` | Vera app, passed through |

## Finance

| Gold table | Built from | Method |
|---|---|---|
| `actual_pnl` | `erp__gl_actuals`, `planning_sheet__fpa_gl_mapping`, `planning_sheet__pnl_structure` | SQL ([actual_pnl.sql](../transforms/gold/actual_pnl.sql)) |
| `budget_value` | `planning_sheet__budget_fy27`, `planning_sheet__pnl_structure` | SQL ([budget_value.sql](../transforms/gold/budget_value.sql)) |
| `financial_plan_value` | `vera_app__financial_plan_value` | Vera app, passed through |
| `fx_rate` | `erp__tcurr` | SQL ([fx_rate.sql](../transforms/gold/fx_rate.sql)) |
| `pnl_line` | `planning_sheet__pnl_structure` | SQL ([pnl_line.sql](../transforms/gold/pnl_line.sql)) |
| `pnl_rolls_up` | `planning_sheet__pnl_structure` | SQL ([pnl_rolls_up.sql](../transforms/gold/pnl_rolls_up.sql)) |
| `standard_cost` | `erp__standard_cost` | SQL ([standard_cost.sql](../transforms/gold/standard_cost.sql)) |
| `tariff` | `external__commodities`, `external__geo_reference`, `external__tariff_notices` | SQL ([tariff.sql](../transforms/gold/tariff.sql)) |
| `tariff_from_origin` | `external__tariff_notices` | SQL ([tariff_from_origin.sql](../transforms/gold/tariff_from_origin.sql)) |
| `tariff_on_commodity` | `external__commodities`, `external__tariff_notices` | SQL ([tariff_on_commodity.sql](../transforms/gold/tariff_on_commodity.sql)) |

## Plan and decision

| Gold table | Built from | Method |
|---|---|---|
| `approved_by` | `vera_app__approved_by` | Vera app, passed through |
| `assumption` | `vera_app__assumption` | Vera app, passed through |
| `assumption_about` | `vera_app__assumption_about` | Vera app, passed through |
| `decision` | `vera_app__decision` | Vera app, passed through |
| `decision_affects` | `vera_app__decision_affects` | Vera app, passed through |
| `decision_changes` | `vera_app__decision_changes` | Vera app, passed through |
| `decision_has_option` | `vera_app__decision_has_option` | Vera app, passed through |
| `decision_option` | `vera_app__decision_option` | Vera app, passed through |
| `decision_resolves` | `vera_app__decision_resolves` | Vera app, passed through |
| `derived_from` | `vera_app__derived_from` | Vera app, passed through |
| `gap` | `vera_app__gap` | Vera app, passed through |
| `gap_found_in` | `vera_app__gap_found_in` | Vera app, passed through |
| `gap_scoped_to` | `vera_app__gap_scoped_to` | Vera app, passed through |
| `person` | `vera_app__person` | Vera app, passed through |
| `plan_owned_by` | `vera_app__plan_owned_by` | Vera app, passed through |
| `plan_version` | `vera_app__plan_version` | Vera app, passed through |
| `planning_cycle` | `vera_app__planning_cycle` | Vera app, passed through |
| `run` | `vera_app__run` | Vera app, passed through |
| `run_in_cycle` | `vera_app__run_in_cycle` | Vera app, passed through |
| `run_produced` | `vera_app__run_produced` | Vera app, passed through |
| `scenario` | `vera_app__scenario` | Vera app, passed through |
| `scenario_in_cycle` | `vera_app__scenario_in_cycle` | Vera app, passed through |
| `scenario_uses` | `vera_app__scenario_uses` | Vera app, passed through |
| `strategic_target` | `vera_app__strategic_target` | Vera app, passed through |
| `target_measured_by` | `vera_app__target_measured_by` | Vera app, passed through |
| `version_of_scenario` | `vera_app__version_of_scenario` | Vera app, passed through |

## Agent and value

| Gold table | Built from | Method |
|---|---|---|
| `action_by` | `vera_app__action_by` | Vera app, passed through |
| `action_on_behalf_of` | `vera_app__action_on_behalf_of` | Vera app, passed through |
| `action_proposed` | `vera_app__action_proposed` | Vera app, passed through |
| `action_under_policy` | `vera_app__action_under_policy` | Vera app, passed through |
| `action_used_run` | `vera_app__action_used_run` | Vera app, passed through |
| `agent` | `vera_app__agent` | Vera app, passed through |
| `agent_action` | `vera_app__agent_action` | Vera app, passed through |
| `agent_governed_by` | `vera_app__agent_governed_by` | Vera app, passed through |
| `kpi` | `vera_app__kpi` | Vera app, passed through |
| `ledger_credits` | `vera_app__ledger_credits` | Vera app, passed through |
| `ledger_moved` | `vera_app__ledger_moved` | Vera app, passed through |
| `policy` | `vera_app__policy` | Vera app, passed through |
| `value_ledger_entry` | `vera_app__value_ledger_entry` | Vera app, passed through |
