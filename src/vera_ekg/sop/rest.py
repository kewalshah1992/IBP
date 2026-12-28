"""Finance, planning and governance tables."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .common import AS_OF, EMAIL_DOMAIN, ERPS, FAMILY, FIRM_END, REGION_IDS, REGIONS, Gen

PNL = [
    ("PNL-GROSS", "Gross sales", None),
    ("PNL-DISC", "Discounts, rebates and allowances", None),
    ("PNL-NET", "Net revenue", None),
    ("PNL-MAT", "Material and product cost", "PNL-COGS"),
    ("PNL-LAB", "Direct labor", "PNL-COGS"),
    ("PNL-OH", "Manufacturing overhead", "PNL-COGS"),
    ("PNL-FRT", "Inbound freight and duty", "PNL-COGS"),
    ("PNL-COGS", "Cost of goods sold", None),
    ("PNL-GM", "Gross margin", None),
    ("PNL-OUT", "Outbound freight and warehousing", "PNL-OPEX"),
    ("PNL-MKT", "Marketing and trade spend", "PNL-OPEX"),
    ("PNL-SGA", "Selling, general and administrative", "PNL-OPEX"),
    ("PNL-OPEX", "Operating expenses", None),
    ("PNL-EBITDA", "EBITDA", None),
]


def finance(g: Gen) -> None:
    rng = g.rng
    g.put(
        "pnl_line",
        pd.DataFrame(
            [
                dict(
                    pnl_line_id=i,
                    name=n,
                    rolls_up_to=p,
                    sign=-1 if i in ("PNL-DISC", "PNL-COGS", "PNL-OPEX") or p in ("PNL-COGS", "PNL-OPEX") else 1,
                    sort_order=k,
                )
                for k, (i, n, p) in enumerate(PNL)
            ]
        ),
    )
    rows = []
    for r in REGION_IDS:
        rows.append(
            dict(
                region_id=r,
                cost_of_capital_pct=9.5,
                inventory_carrying_cost_pct=round(float(rng.uniform(18, 26)), 1),
                customer_payment_terms_days=int(rng.choice([45, 60, 75])),
                dso_days=int(rng.integers(48, 78)),
                supplier_payment_terms_days=60,
                dpo_days=int(rng.integers(55, 85)),
                currency=REGIONS[r]["cur"],
            )
        )
    g.put("working_capital_param", pd.DataFrame(rows))

    fx = []
    for cur, usd in g.work["fx"].items():
        for m in pd.period_range("2026-01", "2027-12", freq="M"):
            plan = usd
            fx.append(
                dict(
                    currency=cur,
                    month=str(m),
                    usd_per_unit_plan=plan,
                    usd_per_unit_actual=round(plan * (1 + rng.normal(0, 0.02)), 4) if m < pd.Period("2027-01", "M") else None,
                )
            )
    g.put("fx_rate", pd.DataFrame(fx))

    sh = g.tables["shipment_actual"].copy()
    sku = g.tables["sku"].set_index("sku_id")
    cost = g.tables["standard_cost"].set_index("sku_id")
    sh["family_id"] = sh.sku_id.map(sku.family_id)
    sh["region_id"] = sh.sku_id.map(sku.region_id)
    sh["month"] = pd.to_datetime(sh.ship_date).dt.to_period("M").astype(str)
    sh["usd"] = sh.net_value * sh.currency.map(g.work["fx"])
    sh["cogs"] = sh.shipped_qty * sh.sku_id.map(cost.standard_cost)
    act = (
        sh.groupby(["family_id", "region_id", "month"])
        .agg(units=("shipped_qty", "sum"), net_revenue_usd=("usd", "sum"), cogs_usd=("cogs", "sum"))
        .reset_index()
    )
    act["gross_margin_usd"] = act.net_revenue_usd - act.cogs_usd
    act["outbound_logistics_usd"] = act.net_revenue_usd * rng.uniform(0.045, 0.07, len(act))
    act["ebitda_usd"] = act.gross_margin_usd - act.outbound_logistics_usd - act.net_revenue_usd * 0.14
    g.put("actual_pnl", act.round(2))

    bud = act.copy()
    bud["month"] = bud.month.str.replace("2026", "2027")
    for c in ["units", "net_revenue_usd", "cogs_usd", "gross_margin_usd", "outbound_logistics_usd", "ebitda_usd"]:
        bud[c] = (bud[c] * 1.04 * rng.uniform(0.97, 1.05, len(bud))).round(2 if c != "units" else 0)
    bud["budget_version"] = "BUD-2027"
    g.put(
        "budget",
        bud[
            [
                "budget_version",
                "family_id",
                "region_id",
                "month",
                "units",
                "net_revenue_usd",
                "cogs_usd",
                "gross_margin_usd",
                "outbound_logistics_usd",
                "ebitda_usd",
            ]
        ],
    )

    cust = g.tables["customer"]
    dc = [
        dict(
            cost_type="air_freight_expedite",
            applies_to="lane",
            scope_id="Asia to North America",
            rate=6.8,
            uom="usd_per_kg",
            note="Spot air rate on top of the ocean cost already paid",
        ),
        dict(cost_type="overtime_premium", applies_to="plant", scope_id="LOC-PLT-QRO", rate=6.8, uom="usd_per_labor_hour", note="Over regular rate"),
        dict(
            cost_type="weekend_shift",
            applies_to="plant",
            scope_id="LOC-PLT-QRO",
            rate=4200,
            uom="usd_per_line_shift",
            note="Saturday shift incl. support staff",
        ),
        dict(cost_type="expedited_truck", applies_to="lane", scope_id="LOC-PLT-QRO to NA DCs", rate=1.6, uom="multiplier_on_linehaul", note=None),
        dict(
            cost_type="lost_sale", applies_to="all", scope_id=None, rate=1.0, uom="x_gross_margin", note="A permanently lost sale costs its full gross margin"
        ),
        dict(
            cost_type="late_order_penalty",
            applies_to="all",
            scope_id=None,
            rate=0.5,
            uom="pct_of_order_value_per_day",
            note="Typical retailer late fee, capped at 5%",
        ),
        dict(cost_type="inventory_transfer", applies_to="lane", scope_id="between NA DCs", rate=0.9, uom="usd_per_unit", note=None),
    ]
    for c in cust[(cust.level == "sold_to") & cust.key_account].itertuples():
        dc.append(
            dict(
                cost_type="otif_chargeback",
                applies_to="customer",
                scope_id=c.customer_id,
                rate=round(float(rng.uniform(1, 3)), 1),
                uom="pct_of_invoice_on_failed_lines",
                note=None,
            )
        )
    g.put("disruption_cost", pd.DataFrame(dc))


def planning(g: Gen) -> None:
    rng = g.rng
    cal = []
    for d in pd.date_range("2027-01-01", "2027-12-31"):
        d = d.date()
        wd = d.weekday() < 5
        step = None
        if wd:
            day = d.day
            step = (
                "Data refresh and demand bridging"
                if day <= 5
                else "Supply review"
                if day <= 12
                else "Financial reconciliation"
                if day <= 17
                else "Executive S&OP"
                if day <= 20
                else "Execution and daily roll-in"
            )
        cal.append(
            dict(
                date=d,
                week_id=f"{d.isocalendar()[0]}-W{d.isocalendar()[1]:02d}",
                working_day=wd,
                cycle_month=f"{d.year}-{d.month:02d}",
                sop_step=step,
                daily_roll_in_time="05:00 America/Mexico_City" if wd else None,
                regional_intake_cutoff=d.day == 5 or (d.day in (6, 7) and d.weekday() == 0),
                firm_window_end=(d + timedelta(days=13)) if wd else None,
            )
        )
    g.put("planning_calendar", pd.DataFrame(cal))

    sku = g.work["sku"]
    req = []
    for r in ["LA", "UK", "AP", "ME"]:
        for s in sku[(sku.region_id == r) & (sku.lifecycle_status == "active")].itertuples():
            for m in pd.period_range("2027-02", "2027-07", freq="M"):
                req.append(
                    dict(
                        request_id=f"RPR-{r}-2027-01",
                        region_id=r,
                        sku_id=s.sku_id,
                        month=str(m),
                        requested_units=int(s.plan_units / 12 * rng.uniform(0.8, 1.25)),
                        version_date=date(2027, 1, 5),
                        submitted_by=f"USR-{r}-P1",
                        status="submitted",
                    )
                )
    g.put("regional_production_request", pd.DataFrame(req))

    rules = [
        ("ARB-01", 1, "all", "Committed export production inside the firm window is never displaced without an approved, margin-ranked trade-off."),
        ("ARB-02", 2, "all", "Domestic priority SKUs come next, then key accounts by allocation priority in customer_sla."),
        ("ARB-03", 3, "all", "Among the rest, allocate scarce supply to the highest gross margin per constrained unit."),
        (
            "ARB-04",
            4,
            "shortage",
            "When supply is short across regions, give each region its fair share of the shortfall in proportion to net requirements, after rules 1 to 3.",
        ),
        ("ARB-05", 5, "intake", "External manufacturers and the internal plant are compared on total landed cost to the receiving DC."),
        (
            "ARB-06",
            6,
            "intake",
            "Requests from non-pilot regions arriving after the monthly intake cut-off wait for the next cycle unless an executive approves.",
        ),
        (
            "ARB-07",
            7,
            "launch",
            "New-product ramp-up takes the volume set in product_transition; the outgoing SKU gets no new supply after its last-build or last-buy date.",
        ),
    ]
    g.put(
        "arbitration_rule",
        pd.DataFrame(rules, columns=["rule_id", "priority", "scope", "rule_text"]).assign(owner="VP Supply Chain", effective_from=date(2027, 1, 1)),
    )

    gr = [
        ("GR-01", "firm_window_change", "added_cost_usd", "<=", 5000, "auto_accept", None),
        ("GR-02", "firm_window_change", "added_cost_usd", ">", 5000, "escalate", "Supply planning manager"),
        ("GR-03", "firm_window_change", "added_cost_usd", ">", 50000, "escalate", "VP Supply Chain"),
        ("GR-04", "firm_window_change", "displaces_export_commitment", "=", 1, "escalate", "VP Supply Chain"),
        ("GR-05", "firm_window_change", "feasible", "=", 0, "reject", None),
        ("GR-06", "purchase_order", "order_value_usd", "<=", 250000, "auto_release", None),
        ("GR-07", "purchase_order", "order_value_usd", ">", 250000, "escalate", "Sourcing manager"),
        ("GR-08", "allocation", "gross_margin_change_pct", "<", -1.0, "escalate", "Finance business partner"),
        ("GR-09", "inventory", "days_of_supply", ">", 120, "flag", "Regional planner"),
        ("GR-10", "service", "projected_fill_rate_pct", "<", 95, "escalate", "Regional sales lead"),
        ("GR-11", "disruption", "revenue_at_risk_usd", ">", 1000000, "human_in_loop", "VP Supply Chain"),
        ("GR-12", "schedule", "overtime_hours_per_week", ">", 600, "escalate", "Plant manager"),
    ]
    g.put("autopilot_guardrail", pd.DataFrame(gr, columns=["guardrail_id", "decision_type", "metric", "operator", "threshold", "action", "approver_role"]))

    sc = [
        ("SCN-001", "Plan of record January 2027", "baseline", "Locked forecast LOCK-2027-01; current capacity and lead times", "approved"),
        ("SCN-002", "Lunar New Year early pull-in", "what_if", "Pull 3 weeks of February volume from CN suppliers into January", "draft"),
        ("SCN-003", "Long Beach congestion +7 days", "disruption", "All Long Beach arrivals in January delayed 7 days", "draft"),
        ("SCN-004", "Air fryer Gen 2 launch accelerated", "what_if", "Launch 2 weeks earlier with 20% faster ramp", "draft"),
        ("SCN-005", "Saturday shifts on air fryer lines", "what_if", "One Saturday shift per week on L01-L05 through February", "draft"),
    ]
    g.put(
        "scenario",
        pd.DataFrame(sc, columns=["scenario_id", "name", "scenario_type", "assumptions", "status"]).assign(
            created_by="USR-SC-01", created_at=pd.Timestamp(AS_OF - timedelta(days=3))
        ),
    )

    users = g.work["users"]
    dec, act = [], []
    kinds = ["po_release", "allocation", "firm_window_change", "transfer", "expedite"]
    for n in range(40):
        k = rng.choice(kinds)
        when = pd.Timestamp(AS_OF - timedelta(days=int(rng.integers(1, 60)))) + pd.Timedelta(hours=int(rng.integers(7, 19)))
        approver = rng.choice(users[users.role.isin(["supply_planner", "sourcing_manager", "vp_supply_chain"])].user_id)
        dec.append(
            dict(
                decision_id=f"DEC-{n + 1:04d}",
                decision_type=k,
                decided_at=when,
                options_considered=int(rng.integers(1, 4)),
                chosen_option=rng.choice(["option A", "option B", "as proposed"]),
                value_usd=round(float(rng.uniform(2e3, 4e5)), 0),
                decided_by=approver,
                made_by="agent" if rng.random() < 0.45 else "human",
                rationale="Seed example of the decision log",
            )
        )
    agents = ["AGT-ORCH", "AGT-DATA", "AGT-CONSTRAINT", "AGT-SCHED", "AGT-FIN"]
    for n in range(150):
        when = pd.Timestamp(AS_OF - timedelta(days=int(rng.integers(0, 30)))) + pd.Timedelta(minutes=int(rng.integers(0, 1440)))
        a = rng.choice(agents)
        act.append(
            dict(
                action_id=f"ACT-{n + 1:05d}",
                agent_id=a,
                action_type={
                    "AGT-ORCH": "route_task",
                    "AGT-DATA": "refresh_table",
                    "AGT-CONSTRAINT": "check_capacity",
                    "AGT-SCHED": "propose_schedule",
                    "AGT-FIN": "score_tradeoff",
                }[a],
                started_at=when,
                duration_seconds=int(rng.integers(2, 600)),
                on_behalf_of=rng.choice(users.user_id),
                guardrail_id=rng.choice(["GR-01", "GR-06", "GR-09", None]),
                outcome=rng.choice(["completed", "completed", "completed", "escalated", "failed"]),
                note="Seed example of the agent log",
            )
        )
    g.put("decision_log", pd.DataFrame(dec))
    g.put("agent_action", pd.DataFrame(act))

    ev = [
        (
            "EXT-001",
            "port_congestion",
            "PORT-CNYTN",
            "Yard congestion at Yantian; rollovers on transpacific sailings",
            AS_OF - timedelta(days=5),
            AS_OF + timedelta(days=10),
            "high",
        ),
        ("EXT-002", "holiday", None, "Lunar New Year factory shutdowns in China and Vietnam", date(2027, 2, 4), date(2027, 2, 21), "high"),
        ("EXT-003", "weather", "PORT-USSAV", "Winter storm warning, possible terminal closure", AS_OF + timedelta(days=6), AS_OF + timedelta(days=8), "medium"),
        ("EXT-004", "carrier", None, "Meridian Ocean blank sailing, Ningbo to Rotterdam", AS_OF + timedelta(days=12), AS_OF + timedelta(days=12), "medium"),
        ("EXT-005", "labor", "PORT-GBFXT", "Planned strike vote at Felixstowe", AS_OF + timedelta(days=20), None, "low"),
        ("EXT-006", "tariff", None, "Consultation on duty changes for small kitchen appliances (illustrative)", AS_OF - timedelta(days=30), None, "low"),
        (
            "EXT-007",
            "port_congestion",
            "PORT-USLGB",
            "Long Beach terminal productivity down after systems outage",
            AS_OF - timedelta(days=2),
            AS_OF + timedelta(days=4),
            "medium",
        ),
    ]
    g.put(
        "disruption_event",
        pd.DataFrame(ev, columns=["event_id", "event_type", "location_id", "description", "start_date", "expected_end_date", "severity"]).assign(
            source="risk feed (illustrative)"
        ),
    )

    kpi = [
        ("KPI-FILL", "Fill rate", "Shipped units / ordered units, by customer and week", 97.0, "%"),
        ("KPI-OTIF", "On time in full", "Order lines delivered complete by the confirmed date / all lines", 95.0, "%"),
        ("KPI-DOS", "Days of supply", "On-hand units / average daily shipments, next 4 weeks", 35.0, "days"),
        ("KPI-SLOW", "Slow-moving and discontinued stock", "Value of stock flagged slow-moving, excess or discontinued / total stock value", 5.0, "%"),
        ("KPI-SCHED", "Schedule adherence", "Produced units within +/-5% of firm plan per line and day / planned", 92.0, "%"),
        ("KPI-BIAS", "Forecast-to-order bias", "(Locked forecast - orders) / orders, by region and month", 0.0, "%"),
        ("KPI-GM", "Gross margin", "Gross margin / net revenue", 34.0, "%"),
        ("KPI-LOST", "Lost sales", "Units classified as permanently lost / ordered units", 1.0, "%"),
        ("KPI-CHANGE", "Firm-window changes auto-accepted", "Changes accepted without escalation / all change requests", 70.0, "%"),
    ]
    g.put("kpi_definition", pd.DataFrame(kpi, columns=["kpi_id", "name", "definition", "target", "unit"]).assign(owner="S&OP lead"))
    _ = (FAMILY, FIRM_END, np)


def governance(g: Gen) -> None:
    rng = g.rng
    users = g.work["users"]
    g.put("app_user", users)
    am = [
        ("firm_window_change", 0, 5000, "auto (agent)", None, 0),
        ("firm_window_change", 5000, 50000, "supply_planning_manager", "supply_planner", 4),
        ("firm_window_change", 50000, None, "vp_supply_chain", "supply_planning_manager", 8),
        ("purchase_order", 0, 250000, "auto (agent)", None, 0),
        ("purchase_order", 250000, 1000000, "sourcing_manager", "sourcing_analyst", 24),
        ("purchase_order", 1000000, None, "cfo", "vp_supply_chain", 48),
        ("allocation_tradeoff", 0, 100000, "regional_sales_lead", "regional_planner", 8),
        ("allocation_tradeoff", 100000, None, "vp_supply_chain", None, 12),
        ("schedule_overtime", 0, 600, "plant_manager", "plant_scheduler", 4),
        ("new_product_ramp", 0, None, "product_manager", None, 48),
    ]
    g.put(
        "approval_matrix",
        pd.DataFrame(am, columns=["decision_type", "threshold_min", "threshold_max", "approver_role", "delegate_role", "escalation_hours"]).assign(
            threshold_unit=lambda d: np.where(d.decision_type == "schedule_overtime", "hours", "usd")
        ),
    )

    reg = []
    src = {
        "SAP ECC 6.0": [
            ("MARA", "sku"),
            ("MARC", "sku_location"),
            ("STPO", "bom"),
            ("VBAP", "open_order"),
            ("LIKP/LIPS", "shipment_actual"),
            ("EKPO", "purchase_order"),
            ("MARD", "inventory_on_hand"),
            ("KNA1", "customer"),
            ("LFA1", "supplier"),
            ("PLAF", "production_schedule"),
        ],
        "Oracle E-Business Suite 12.2": [
            ("MTL_SYSTEM_ITEMS_B", "sku"),
            ("OE_ORDER_LINES_ALL", "open_order"),
            ("WSH_DELIVERY_DETAILS", "shipment_actual"),
            ("MTL_ONHAND_QUANTITIES", "inventory_on_hand"),
            ("HZ_CUST_ACCOUNTS", "customer"),
            ("PO_LINES_ALL", "purchase_order"),
        ],
        "Microsoft Dynamics 365 F&O": [
            ("EcoResProduct", "sku"),
            ("SalesLine", "open_order"),
            ("CustPackingSlipTrans", "shipment_actual"),
            ("InventSum", "inventory_on_hand"),
            ("CustTable", "customer"),
            ("PurchLine", "purchase_order"),
        ],
    }
    for erp, x in ERPS.items():
        for t, target in src[x["platform"]]:
            reg.append(
                dict(
                    erp_id=erp,
                    platform=x["platform"],
                    instance=x["instance"],
                    regions=",".join(x["regions"]),
                    source_table=t,
                    maps_to_table=target,
                    extraction_method={
                        "SAP ECC 6.0": "SAP SLT replication to BigQuery",
                        "Oracle E-Business Suite 12.2": "Nightly flat-file export to Cloud Storage",
                        "Microsoft Dynamics 365 F&O": "Export to Data Lake (CSV)",
                    }[x["platform"]],
                    schedule="every 15 minutes" if x["platform"] == "SAP ECC 6.0" else "daily 02:00 local",
                    retire_on=date(2028, 4, 1),
                )
            )
    g.put("erp_source_registry", pd.DataFrame(reg))

    fm = []
    fields = {
        "sku": [
            ("sku_id", "MATNR", "SEGMENT1", "ItemId"),
            ("description", "MAKTX", "DESCRIPTION", "ProductName"),
            ("case_pack", "UMREZ", "UNIT_OF_ISSUE", "UnitConversion"),
        ],
        "open_order": [
            ("order_id", "VBELN", "HEADER_ID", "SalesId"),
            ("order_qty", "KWMENG", "ORDERED_QUANTITY", "SalesQty"),
            ("requested_date", "EDATU", "REQUEST_DATE", "ShippingDateRequested"),
        ],
        "inventory_on_hand": [
            ("quantity", "LABST", "TRANSACTION_QUANTITY", "PhysicalInvent"),
            ("location_id", "WERKS/LGORT", "ORGANIZATION_ID", "InventLocationId"),
        ],
        "customer": [("customer_id", "KUNNR", "CUST_ACCOUNT_ID", "AccountNum"), ("name", "NAME1", "ACCOUNT_NAME", "Name")],
        "purchase_order": [
            ("po_id", "EBELN", "PO_HEADER_ID", "PurchId"),
            ("order_qty", "MENGE", "QUANTITY", "PurchQty"),
            ("confirmed_ship_date", "EINDT", "PROMISED_DATE", "ConfirmedDlv"),
        ],
    }
    for target, cols in fields.items():
        for col, sap, ora, d365 in cols:
            for erp, f in [("ERP-NA", sap), ("ERP-EU", sap), ("ERP-LA", ora), ("ERP-AP", d365)]:
                fm.append(
                    dict(
                        target_table=target,
                        target_column=col,
                        erp_id=erp,
                        source_field=f,
                        transform="map to global ID via crosswalk"
                        if col.endswith("_id")
                        else "cast and convert units"
                        if "qty" in col or col == "quantity"
                        else "direct",
                        global_erp_field=f"S4:{sap}" if sap else None,
                    )
                )
    g.put("field_mapping", pd.DataFrame(fm))

    cw = []
    cust = g.tables["customer"]
    for c in cust[cust.level == "sold_to"].itertuples():
        cw.append(
            dict(
                entity_type="customer",
                source_erp=c.source_erp,
                source_key=c.source_key,
                source_name=c.name,
                master_id=c.customer_id,
                match_method="system_of_record",
                confidence=1.0,
            )
        )
    # The same online marketplace runs accounts in three ERPs under different names.
    bm = cust[cust.name.str.startswith("Brightway Marketplace") & (cust.level == "sold_to")]
    master = bm[bm.region_id == "NA"].customer_id.iloc[0]
    for c in bm[bm.region_id != "NA"].itertuples():
        cw.append(
            dict(
                entity_type="customer_group",
                source_erp=c.source_erp,
                source_key=c.source_key,
                source_name=c.name.upper(),
                master_id=master,
                match_method="name_and_tax_id",
                confidence=0.97,
            )
        )
    sup = g.tables["supplier"]
    for s in sup[sup.source_erp.notna()].itertuples():
        cw.append(
            dict(
                entity_type="supplier",
                source_erp="ERP-NA",
                source_key=s.source_key,
                source_name=s.name,
                master_id=s.supplier_id,
                match_method="system_of_record",
                confidence=1.0,
            )
        )
        if s.supplier_type == "contract_manufacturer":
            for e, n in [("ERP-EU", 50 + int(s.supplier_id[-2:])), ("ERP-AP", 70 + int(s.supplier_id[-2:]))]:
                from .common import erp_key

                cw.append(
                    dict(
                        entity_type="supplier",
                        source_erp=e,
                        source_key=erp_key(e, "vendor", n),
                        source_name=s.name.upper().replace(" CO.", " COMPANY"),
                        master_id=s.supplier_id,
                        match_method="tax_id" if rng.random() < 0.8 else "name_fuzzy",
                        confidence=round(float(rng.uniform(0.9, 1.0)), 2),
                    )
                )
    for loc in g.tables["location"].dropna(subset=["source_erp"]).itertuples():
        cw.append(
            dict(
                entity_type="location",
                source_erp=loc.source_erp,
                source_key=loc.source_key,
                source_name=loc.name,
                master_id=loc.location_id,
                match_method="system_of_record",
                confidence=1.0,
            )
        )
    g.put("mdm_crosswalk", pd.DataFrame(cw))

    snaps = []
    for k in range(3):
        when = pd.Timestamp(AS_OF - timedelta(days=k)) + pd.Timedelta(hours=2)
        for r in reg:
            snaps.append(
                dict(
                    snapshot_id=f"SNAP-{when:%Y%m%d}-{r['erp_id'][-2:]}-{r['source_table'].replace('/', '_')}",
                    taken_at=when,
                    erp_id=r["erp_id"],
                    source_table=r["source_table"],
                    target_table=r["maps_to_table"],
                    row_count=int(rng.integers(5_000, 400_000)),
                    status="loaded" if rng.random() > 0.03 else "late",
                )
            )
    g.put("data_snapshot", pd.DataFrame(snaps))

    # The forecast vendor's ML forecast for one region (Europe), made 4 weeks ahead, with P10 and P90.
    sku = g.work["sku"]
    eu = sku[(sku.region_id == "EU") & (sku.lifecycle_status == "active")]
    rows = []
    from .common import season_n

    for k in range(-26, 13):
        wk = AS_OF + timedelta(weeks=k)
        run = wk - timedelta(weeks=4)
        for s in eu.itertuples():
            f = s.plan_units / 52 * season_n(wk) * rng.lognormal(0.02, 0.18)
            rows.append(
                dict(
                    forecast_run_date=run,
                    model_version="vendor-ml-3.4",
                    sku_id=s.sku_id,
                    region_id="EU",
                    week_start=wk,
                    forecast_units=int(f),
                    p10_units=int(f * 0.72),
                    p90_units=int(f * 1.31),
                )
            )
    g.put("vendor_ml_forecast", pd.DataFrame(rows))


def users(g: Gen) -> None:
    rows = [
        ("USR-EX-01", "Dana Ellison", "executive", "all", "all"),
        ("USR-SC-01", "Marco Ruiz", "vp_supply_chain", "all", "all"),
        ("USR-FIN-01", "Priya Natarajan", "finance_business_partner", "all", "all"),
        ("USR-CFO", "Helen Brandt", "cfo", "all", "all"),
        ("USR-SRC-01", "Tom Okafor", "sourcing_manager", "all", "buy"),
        ("USR-SRC-02", "Lina Chen", "sourcing_analyst", "all", "buy"),
        ("USR-PLT-M1", "Javier Morales", "plant_manager", "LA", "make"),
        ("USR-PLT-S1", "Ana Castillo", "plant_scheduler", "LA", "make"),
        ("USR-SPM-01", "Grace Miller", "supply_planning_manager", "all", "all"),
        ("USR-PM-01", "Noah Becker", "product_manager", "all", "all"),
    ]
    out = [
        dict(user_id=u, name=n, email=f"{n.split()[0].lower()}.{n.split()[1].lower()}@{EMAIL_DOMAIN}", role=r, regions=reg, product_scope=p)
        for u, n, r, reg, p in rows
    ]
    first = ["Sam", "Alex", "Jordan", "Riley", "Casey", "Morgan", "Jamie", "Taylor", "Robin", "Kai", "Elena", "Omar"]
    last = ["Park", "Novak", "Silva", "Byrne", "Haddad", "Larsen", "Moreau", "Tanaka", "Khan", "Rossi", "Walsh", "Ortiz"]
    k = 0
    for r in REGION_IDS:
        for role, sfx in [("regional_planner", "P1"), ("supply_planner", "P2"), ("regional_sales_lead", "S1")]:
            n = f"{first[k % 12]} {last[(k * 5) % 12]}"
            k += 1
            out.append(
                dict(
                    user_id=f"USR-{r}-{sfx}",
                    name=n,
                    email=f"{n.split()[0].lower()}.{n.split()[1].lower()}{k}@{EMAIL_DOMAIN}",
                    role=role,
                    regions=r,
                    product_scope="all",
                )
            )
    g.work["users"] = pd.DataFrame(out)


def all_rest(g: Gen) -> None:
    users(g)
    finance(g)
    planning(g)
    governance(g)
