"""Render the canonical truth into source-system tables, the way the data would really arrive.

Systems (see spec/sources.yaml):
  erp            SAP-like ERP: materials, plants, vendors, customers, BOMs, orders, stock, costs, prices, GL
  crm            Salesforce-like CRM: accounts and hierarchy, products, promotions
  planning_sheet Spreadsheets: sales inputs, legacy consensus history, budget, GL mapping, lead times, sub-tier suppliers
  external       Port events, tariff notices, a business registry, commodity prices, geography, ports
  vera_app       The Vera IBP app (live from the FY26-M11 cycle): plans, scenarios, decisions, agents, value

Each system has its own keys, names, units and date conventions. The planted
quirks (duplicate vendors and accounts, missing cross-references, name
variants, boxes vs eaches, credit-negative revenue, wide-format budget, dates
instead of fiscal weeks) are what the silver layer and entity resolution must
handle in later phases.
"""

from __future__ import annotations

import hashlib
from datetime import timedelta

import numpy as np
import pandas as pd

from . import catalog as cat
from .calendar import WEEK_BY_ID, WEEKS
from .context import Context, sfdc_id

PLAN_TABLES_FROM_APP = [
    "planning_cycle", "scenario", "plan_version", "run", "assumption", "gap", "decision", "decision_option", "person",
    "strategic_target", "agent", "policy", "agent_action", "kpi", "value_ledger_entry", "scenario_in_cycle",
    "scenario_uses", "version_of_scenario", "derived_from", "gap_found_in", "gap_scoped_to", "assumption_about",
    "decision_resolves", "decision_has_option", "decision_changes", "decision_affects", "approved_by", "plan_owned_by",
    "run_produced", "run_in_cycle", "target_measured_by", "action_by", "action_under_policy", "action_proposed",
    "action_used_run", "action_on_behalf_of", "agent_governed_by", "ledger_credits", "ledger_moved",
    "supply_plan_value", "financial_plan_value",
]
APP_LIVE_CYCLES = ("FY26M11", "FY26M12")



def tax_id(key: str) -> str:
    """Deterministic fictional tax ID (Python's hash() changes between runs)."""
    return "TX" + str(int(hashlib.sha1(key.encode()).hexdigest()[:8], 16) % 10**9).zfill(9)


def num(master_id: str) -> int:
    return int(master_id.split("-")[-1])


def week_ending(week_id: str):
    return WEEK_BY_ID[week_id].end  # Saturday


def week_start(week_id: str):
    return WEEK_BY_ID[week_id].start


def month_dates(month_id: str):
    ws = [w for w in WEEKS if w.month_id == month_id]
    return ws[0].start, ws[-1].end


def name_variant(name: str, i: int) -> str:
    """How a person might retype a name in a spreadsheet."""
    variants = [
        lambda s: s,
        lambda s: s.upper(),
        lambda s: s.replace(" Ltd", "").replace(" Inc", "").replace(" Co", "").replace(" Corp", ""),
        lambda s: s.replace("&", "and"),
        lambda s: s.split(" ")[0] + " " + s.split(" ")[1] if len(s.split(" ")) > 2 else s,
    ]
    return variants[i % len(variants)](name)


def render(ctx: Context) -> dict[str, dict[str, pd.DataFrame]]:
    t = ctx.tables
    out: dict[str, dict[str, pd.DataFrame]] = {"erp": {}, "crm": {}, "planning_sheet": {}, "external": {}, "vera_app": {}}
    erp, crm, sheet, ext, app = (out[k] for k in ("erp", "crm", "planning_sheet", "external", "vera_app"))
    items = {r["code"]: r for r in ctx.item_by_code.values()}
    code_of = {r["id"]: code for code, r in items.items()}
    matnr = {r["id"]: str(r["matnr"]).zfill(18) for r in items.values()}
    sup = ctx.supplier_by_key
    lifnr_of = {s["id"]: str(s["lifnr"]).zfill(10) for s in sup.values() if "lifnr" in s}
    cust_by_id = {c["id"]: c for c in ctx.customer_by_key.values()}
    kunnr_of = {cid: str(c["kunnr"]).zfill(10) for cid, c in cust_by_id.items()}
    site_code = lambda sid: sid.replace("SITE-", "")  # noqa: E731
    rng = np.random.default_rng(7)

    # ------------------------------------------------------------ ERP
    fam_matkl = {"REF": "REF01", "LAU": "LAU01", "COOK": "COOK01"}
    mara = []
    for code, r in items.items():
        mtart = {"finished_good": "FERT", "subassembly": "HALB", "component": "ROH", "raw_material": "ROH"}[r["item_type"]]
        matkl = fam_matkl[r["family"]] if r["item_type"] == "finished_good" else (
            "SEMI" if r["item_type"] == "subassembly" else "RAW" if r["item_type"] == "raw_material" else "COMP")
        status = {"pre_launch": "Z1", "phase_out": "Z3"}.get(r.get("lifecycle_stage") or "", "")
        mara.append(dict(MATNR=matnr[r["id"]], MAKTX=r["name"] if mtart == "FERT" else r["name"].upper(), MTART=mtart,
                         MATKL=matkl, MEINS=r["uom_code"], BRGEW=r.get("unit_weight_kg"), GEWEI="KG",
                         EAN11=r.get("gtin") or "", BISMT=code, MSTAE=status, ZZ_LIFECYCLE=r.get("lifecycle_stage") or "",
                         ZZ_LAUNCH_DATE=r.get("launch_date"), ZZ_PHASE_OUT_DATE=r.get("phase_out_date"),
                         ERSDA=WEEKS[0].start - timedelta(days=int(rng.integers(30, 2000))), LVORM=""))
    erp["mara"] = pd.DataFrame(mara)
    erp["t023"] = pd.DataFrame([
        dict(MATKL="REF01", WGBEZ="Refrigeration finished goods", ZZ_FAMILY="Refrigeration", ZZ_CATEGORY="Major Appliances"),
        dict(MATKL="LAU01", WGBEZ="Laundry finished goods", ZZ_FAMILY="Laundry", ZZ_CATEGORY="Major Appliances"),
        dict(MATKL="COOK01", WGBEZ="Cooking finished goods", ZZ_FAMILY="Cooking", ZZ_CATEGORY="Major Appliances"),
        dict(MATKL="SEMI", WGBEZ="Subassemblies", ZZ_FAMILY="", ZZ_CATEGORY=""),
        dict(MATKL="COMP", WGBEZ="Purchased components", ZZ_FAMILY="", ZZ_CATEGORY=""),
        dict(MATKL="RAW", WGBEZ="Raw materials", ZZ_FAMILY="", ZZ_CATEGORY="")])
    sites = {code: (name, stype, city, reg, cc, la, lo) for code, name, stype, city, reg, cc, la, lo in cat.SITES}
    erp["t001w"] = pd.DataFrame([dict(WERKS=c, NAME1=n, ORT01=city, REGIO=reg.split("-")[-1], LAND1=cc,
                                      ZZ_SITE_TYPE={"plant": "PLANT", "distribution_center": "DC",
                                                    "contract_manufacturer": "SUBCON"}[st], ZZ_LATITUDE=la, ZZ_LONGITUDE=lo)
                                 for c, (n, st, city, reg, cc, la, lo) in sites.items() if st != "port"])
    pol = t["inventory_policy"]
    erp["marc"] = pd.DataFrame([dict(MATNR=matnr[r.item_id], WERKS=site_code(r.site_id),
                                     BESKZ="E" if items[code_of[r.item_id]]["item_type"] in ("finished_good", "subassembly") else "F",
                                     EISBE=r.safety_stock, MINBE=r.reorder_point, ZZ_TARGET_DOS=r.target_days_of_supply)
                                for r in pol.itertuples()])

    # vendors, with planted duplicates
    lfa1, dup_lifnr = [], {}
    for key, s in sup.items():
        if s.get("tier") != 1:
            continue
        reg = s["region"]
        tax = tax_id(key)
        port = s.get("port") or ""
        zterm = f"N{s['terms']:03d}"
        lfa1.append(dict(LIFNR=lifnr_of[s["id"]], NAME1=s["name"], LAND1=s["country"], ORT01="", REGIO=reg.split("-")[-1],
                         STCD1=tax, KONZS="", ZTERM=zterm, ZZ_ENTRY_PORT=port, ERDAT=WEEKS[0].start - timedelta(days=900), LOEVM=""))
        if key in cat.ERP_DUPLICATE_VENDORS:
            dup = str(s["lifnr"] + 200).zfill(10)
            dup_lifnr[key] = dup
            lfa1.append(dict(LIFNR=dup, NAME1=cat.ERP_DUPLICATE_VENDORS[key][0], LAND1=s["country"], ORT01="",
                             REGIO=reg.split("-")[-1], STCD1=tax if key != "aquapump" else "", KONZS="", ZTERM=zterm,
                             ZZ_ENTRY_PORT=port, ERDAT=WEEKS[30].start, LOEVM=""))
    erp["lfa1"] = pd.DataFrame(lfa1)

    pir = []
    for n, s in enumerate(ctx.supplies, start=1):
        key = s["supplier_key"]
        box = s["code"] == "FAST-KIT" and key == "allied"
        base = dict(MATNR=matnr[s["target_id"]], WERKS="", APLFZ=s["lead_time_days"],
                    NETPR=round(s["unit_price"] * (10 if box else 1), 2), PEINH=1, BPRME="BOX" if box else items[s["code"]]["uom_code"],
                    WAERS="USD")
        dup_share = cat.ERP_DUPLICATE_VENDORS.get(key, (None, 0.0))[1] if s["code"] == "CB-MAIN" else 0.0
        pir.append(dict(INFNR=str(5300000000 + n), LIFNR=lifnr_of[s["source_id"]], QUOTA_PCT=round(s["share_pct"] * (1 - dup_share) * 100, 1), **base))
        if key in dup_lifnr and (dup_share > 0 or n % 2 == 0):
            pir.append(dict(INFNR=str(5300100000 + n), LIFNR=dup_lifnr[key], QUOTA_PCT=round(s["share_pct"] * dup_share * 100, 1), **base))
    erp["purchasing_info_record"] = pd.DataFrame(pir)

    bom = t["bom_component"]
    stlnr = {pid: str(10_000_000 + i) for i, pid in enumerate(sorted(bom.target_id.unique()), start=1)}
    stpo = []
    for pid, grp in bom.groupby("target_id"):
        for k, r in enumerate(grp.itertuples(), start=1):
            stpo.append(dict(STLNR=stlnr[pid], PARENT_MATNR=matnr[pid], POSNR=str(k * 10).zfill(4), IDNRK=matnr[r.source_id],
                             MENGE=r.qty_per, MEINS=items[code_of[r.source_id]]["uom_code"], DATUV=r.valid_from))
    erp["stpo"] = pd.DataFrame(stpo)
    erp["crhd"] = pd.DataFrame([dict(ARBPL=a, WERKS=w, KTEXT=n, VERWE="0001", ZZ_WEEKLY_HOURS=h)
                                for a, n, w, _t, h in cat.RESOURCES])
    po = t["produced_on"]
    erp["routing"] = pd.DataFrame([dict(MATNR=matnr[r.source_id], WERKS=dict((a, w) for a, _n, w, _t, _h in cat.RESOURCES)[r.target_id.replace("RES-", "")],
                                        ARBPL=r.target_id.replace("RES-", ""), BMSCH=1, RATE_PER_HOUR=r.units_per_hour,
                                        ZZ_PRIMARY="X" if r.is_primary else "") for r in po.itertuples()])
    cap = t["capacity_weekly"]
    erp["kapa_weekly"] = pd.DataFrame(dict(ARBPL=cap.resource_id.str.replace("RES-", ""),
                                           WEEK_START=[week_start(w) for w in cap.fiscal_week],
                                           AVAILABLE_HOURS=cap.available_hours))

    # customers: ERP knows every account; the CRM cross-reference is missing for some
    sf_id = {}
    kna1 = []
    served = {r.source_id: (site_code(r.target_id), int(r.lead_time_days)) for r in t["served_by"].itertuples()}
    for i, (cid, c) in enumerate(cust_by_id.items()):
        sf_id[cid] = sfdc_id("001", c["kunnr"])
        parent = c.get("parent_key")
        ktokd = "0002" if parent else "0001"
        missing_xref = c["customer_type"] in ("dealer", "builder") and i % 4 == 0
        sb = served.get(cid)
        kna1.append(dict(KUNNR=kunnr_of[cid], NAME1=c["name"].upper() if c["customer_type"] == "dealer" else c["name"],
                         ZZ_DELIVERING_PLANT=sb[0] if sb else "", ZZ_LEAD_DAYS=sb[1] if sb else None,
                         ORT01=c.get("city") or "", REGIO=c.get("state") or "", LAND1="US", KTOKD=ktokd, VTWEG=c["vtweg"],
                         ZZ_SFDC_ID="" if missing_xref else sf_id[cid]))
    erp["kna1"] = pd.DataFrame(kna1)

    so = t["sales_order"].merge(t["ordered_by"], left_on="id", right_on="source_id").rename(columns={"target_id": "customer_id"})
    so = so.merge(t["order_for_item"], left_on="id", right_on="source_id", suffixes=("", "_i")).rename(columns={"target_id": "item_id"})
    so = so.merge(t["order_ships_from"], left_on="id", right_on="source_id", suffixes=("", "_s")).rename(columns={"target_id": "site"})
    erp["sales_order_open"] = pd.DataFrame(dict(
        VBELN=so.id.str.split("-").str[1], POSNR=so.id.str.split("-").str[2], KUNNR=so.customer_id.map(kunnr_of),
        MATNR=so.item_id.map(matnr), KWMENG=so.quantity, VRKME="EA", NETPR=so.unit_price, WAERS="USD",
        AUDAT=so.order_date, EDATU=so.requested_date, WERKS=so.site.map(site_code), GBSTA="A"))
    dh = t["demand_history"]
    erp["sales_history"] = pd.DataFrame(dict(
        KUNNR=dh.customer_id.map(kunnr_of), MATNR=dh.item_id.map(matnr), WEEK_ENDING=[week_ending(w) for w in dh.fiscal_week],
        ORDER_QTY=dh.units_ordered, BILLED_QTY=dh.units_shipped, NET_VALUE=dh.gross_sales, WAERS="USD"))

    pos = t["purchase_order"].merge(t["po_to_supplier"], left_on="id", right_on="source_id").rename(columns={"target_id": "supplier_id"})
    pos = pos.merge(t["po_for_item"], left_on="id", right_on="source_id", suffixes=("", "_i")).rename(columns={"target_id": "item_id"})
    pos = pos.merge(t["po_delivers_to"], left_on="id", right_on="source_id", suffixes=("", "_s")).rename(columns={"target_id": "site"})
    ebeln = pos.id.str.split("-").str[1]
    lif = pos.supplier_id.map(lifnr_of)
    lumen = sup["lumen"]
    use_dup = (pos.supplier_id == lumen["id"]) & (ebeln.astype(int) % 5 < 2)  # about 40% of Lumen orders hit the duplicate
    lif = lif.where(~use_dup, dup_lifnr["lumen"])
    box = (pos.item_id == items["FAST-KIT"]["id"]) & (pos.supplier_id == sup["allied"]["id"])
    erp["po_open"] = pd.DataFrame(dict(
        EBELN=ebeln, EBELP=pos.id.str.split("-").str[2], LIFNR=lif, MATNR=pos.item_id.map(matnr), WERKS=pos.site.map(site_code),
        MENGE=np.where(box, np.ceil(pos.quantity / 10), pos.quantity), MEINS=np.where(box, "BOX", "EA"),
        NETPR=np.where(box, pos.unit_price * 10, pos.unit_price).round(2), PEINH=1, WAERS="USD", BEDAT=pos.order_date,
        EINDT=pos.due_date, ELIKZ=""))
    inv = t["inventory_snapshot"]
    erp["stock_weekly"] = pd.DataFrame(dict(MATNR=inv.item_id.map(matnr), WERKS=inv.site_id.map(site_code),
                                            SNAPSHOT_DATE=[week_ending(w) for w in inv.fiscal_week], LABST=inv.on_hand,
                                            TRANSIT_QTY=inv.in_transit, ALLOCATED_QTY=inv.allocated))
    sc = t["standard_cost"]
    erp["standard_cost"] = pd.DataFrame(dict(MATNR=sc.item_id.map(matnr), WERKS=sc.site_id.map(site_code), GJAHR=sc.fiscal_year,
                                             MATERIAL=sc.material_cost, LABOR=sc.labor_cost, OVERHEAD=sc.overhead_cost,
                                             FREIGHT=sc.freight_cost, WAERS=sc.currency_code))
    pl = t["price_list_entry"]
    md = {m: month_dates(m) for m in pl.fiscal_month.unique()}
    erp["price_list"] = pd.DataFrame(dict(MATNR=pl.item_id.map(matnr), VTWEG=pl.channel_id.str.replace("CH-", ""),
                                          DATAB=[md[m][0] for m in pl.fiscal_month], DATBI=[md[m][1] for m in pl.fiscal_month],
                                          LIST_PRICE=pl.list_price, NET_PRICE=pl.net_price, WAERS=pl.currency_code))
    # GL actuals: each management line split across its GL accounts; revenue is credit-negative
    gl_of = {i: gl for i, _n, _t, _s, _sub, _o, _p, gl in cat.PNL_LINES}
    split = {1: [1.0], 2: [0.85, 0.15], 3: [0.7, 0.2, 0.1]}
    gl_rows = []
    for r in t["actual_pnl"].itertuples():
        accts = gl_of[r.pnl_line_id]
        fy, per = 2000 + int(r.fiscal_month[2:4]), int(r.fiscal_month[-2:])
        for acct, share in zip(accts, split[len(accts)]):
            amt = r.amount * share * (-1 if r.pnl_line_id == "PNL-REV" else 1)
            gl_rows.append(dict(GJAHR=fy, POPER=per, RACCT=acct, PRCTR=r.product_family_id.replace("PF-", "PC-"),
                                HSL=round(amt, 2), RTCUR="USD"))
    erp["gl_actuals"] = pd.DataFrame(gl_rows)
    lanes = t["lane"]
    erp["tms_lanes"] = pd.DataFrame(dict(FROM_LOC=lanes.source_id.map(site_code), TO_LOC=lanes.target_id.map(site_code),
                                         MODE=lanes["mode"].str.upper(), TRANSIT_DAYS=lanes.transit_days,
                                         RATE_PER_UNIT=lanes.cost_per_unit, CARRIER=lanes.carrier, CURRENCY=lanes.currency_code))
    shp = t["shipment"].merge(t["shipment_via_port"], left_on="id", right_on="source_id").rename(columns={"target_id": "port"})
    asn = {sid: f"ASN{8100000 + i}" for i, sid in enumerate(shp.id, start=1)}
    erp["inbound_shipments"] = pd.DataFrame(dict(SHIPMENT_NO=shp.id.map(asn), MODE=shp["mode"].str.upper(),
                                                 DEPARTURE_DATE=shp.departure_date, ETA_PORT=shp.eta,
                                                 DEST_LOCODE=shp.port.map(site_code), STATUS="IN_TRANSIT"))
    car = t["shipment_carries"]
    erp["shipment_items"] = pd.DataFrame(dict(SHIPMENT_NO=car.source_id.map(asn), EBELN=car.target_id.str.split("-").str[1],
                                              EBELP=car.target_id.str.split("-").str[2]))
    fx = t["fx_rate"]
    erp["tcurr"] = pd.DataFrame(dict(FCURR=fx.currency_code, TCURR="USD", GDATU=[month_dates(m)[0] for m in fx.fiscal_month],
                                     UKURS=fx.rate_to_usd))
    erp["fiscal_calendar"] = pd.DataFrame([dict(FISCAL_YEAR=w.fiscal_year, PERIOD=w.month, WEEK=w.week, WEEK_START=w.start,
                                                WEEK_END=w.end) for w in WEEKS])
    con = t["contract"].merge(t["contract_with"], left_on="id", right_on="source_id")
    erp["t006a"] = pd.DataFrame(dict(MSEHI=t["unit_of_measure"].code, MSEHL=t["unit_of_measure"].description))
    uc = t["uom_conversion"]
    erp["marm"] = pd.DataFrame(dict(MATNR=uc.item_id.map(matnr), MEINH=uc.from_uom, UMREZ=uc.factor, UMREN=1.0, MEINS=uc.to_uom))
    erp["contracts"] = pd.DataFrame(dict(EBELN=con.id.str.replace("CON-", ""), LIFNR=con.target_id.map(lifnr_of),
                                         KDATB=con.valid_from, KDATE=con.valid_to, WAERS=con.currency_code, INCO1=con.incoterm,
                                         ZZ_PRICE_BASIS=con.price_basis))

    # ------------------------------------------------------------ CRM
    country_style = ["United States", "USA", "US"]
    accts = []
    for i, (cid, c) in enumerate(cust_by_id.items()):
        parent = c.get("parent_key")
        missing_erp = c["customer_type"] in ("dealer", "ecommerce") and i % 5 == 1
        accts.append(dict(Id=sf_id[cid], Name=c["name"], ParentId=sf_id[ctx.customer_by_key[parent]["id"]] if parent else None,
                          Type={"key_account": "Key Account", "key_account_ship_to": "Key Account - Ship To", "dealer": "Dealer",
                                "builder": "Builder", "ecommerce": "E-Commerce"}[c["customer_type"]],
                          Channel__c=dict(cat.CHANNELS)[c["vtweg"]], BillingCity=c.get("city"), BillingState=c.get("state"),
                          BillingCountry=country_style[i % 3], Service_Level_Target__c=c["service_level_target"],
                          Payment_Terms__c=f"Net {c['payment_terms_days']}",
                          ERP_Customer_Number__c=None if missing_erp else str(c["kunnr"]), IsDeleted=False))
    by_name = {c["name"]: c for c in cust_by_id.values()}
    for k, (orig, variant) in enumerate(cat.CRM_DUPLICATE_ACCOUNTS):
        c = by_name[orig]
        accts.append(dict(Id=sfdc_id("001", 990000 + k), Name=variant, ParentId=None,
                          Type={"dealer": "Dealer", "builder": "Builder", "ecommerce": "E-Commerce"}[c["customer_type"]],
                          Channel__c=dict(cat.CHANNELS)[c["vtweg"]], BillingCity=c.get("city"), BillingState=c.get("state"),
                          BillingCountry="USA", Service_Level_Target__c=None, Payment_Terms__c=None,
                          ERP_Customer_Number__c=None, IsDeleted=False))
    crm["account"] = pd.DataFrame(accts)
    fam_name = {"REF": "Refrigeration", "LAU": "Laundry", "COOK": "Cooking"}
    prod2 = {r["id"]: sfdc_id("01t", r["matnr"]) for r in items.values() if r["item_type"] == "finished_good"}
    crm["product2"] = pd.DataFrame([dict(Id=prod2[r["id"]], ProductCode=code, Name=r["name"], Family=fam_name[r["family"]],
                                         IsActive=r.get("lifecycle_stage") != "pre_launch")
                                    for code, r in items.items() if r["item_type"] == "finished_good"])
    promo = t["promotion"].merge(t["promotion_with"], left_on="id", right_on="source_id")
    pid = {p: p.replace("PROMO-", "") for p in promo.id}
    crm["promotion__c"] = pd.DataFrame(dict(Id=promo.id.map(pid), Name=promo.name, Account__c=promo.target_id.map(sf_id),
                                            Start_Date__c=[week_start(w) for w in promo.start_week],
                                            End_Date__c=[week_ending(w) for w in promo.end_week], Promo_Type__c="Holiday Event",
                                            Discount_Pct__c=promo.discount_pct * 100, Expected_Lift_Pct__c=promo.expected_lift_pct * 100))
    pi = t["promotes_item"]
    crm["promotion_product__c"] = pd.DataFrame(dict(Id=[sfdc_id("a0Q", i) for i in range(len(pi))],
                                                    Promotion__c=pi.source_id.map(pid), Product__c=pi.target_id.map(prod2)))

    # ------------------------------------------------------------ planning spreadsheets
    sheet_name = {}
    for c in cust_by_id.values():
        n = c["name"]
        if c["customer_type"] == "key_account_ship_to":
            parent, region = n.split(" - ")
            n = f"{parent} ({region})" if c["kunnr"] % 2 else f"{parent.upper()} {region[:2].upper()}"
        elif c["customer_type"] == "ecommerce":
            n = n.replace(" Online", "").replace(" Marketplace", "")
        sheet_name[c["id"]] = n
    fv = t["forecast_value"]
    pv_cycle = fv.plan_version_id.str.split("-").str[1]
    in_sheet = ~pv_cycle.isin(APP_LIVE_CYCLES) | (fv.plan_version_id.str.endswith("-SI") & (pv_cycle == "FY26M12"))
    sh = fv[in_sheet].copy()
    sh["Model"] = sh.item_id.map(code_of)
    sh["Account"] = sh.customer_id.map(sheet_name)
    sh["Week Starting"] = [week_start(w).strftime("%m/%d/%Y") for w in sh.fiscal_week]
    cur_si = sh[sh.plan_version_id.str.startswith("PV-FY26M12")]
    sheet["sales_forecast_input"] = cur_si[["Account", "Model", "Week Starting"]].assign(**{"Sales Input Units": cur_si.units.values})
    hist = sh[~sh.plan_version_id.str.startswith("PV-FY26M12")].copy()
    hist["Cycle"] = hist.plan_version_id.str.split("-").str[1].str.replace("FY", "FY").str.replace("M", " P")
    hist["kind"] = np.where(hist.forecast_type == "sales_input", "Sales Input Units", "Consensus Units")
    wide = hist.pivot_table(index=["Cycle", "Account", "Model", "Week Starting"], columns="kind", values="units",
                            aggfunc="sum").reset_index()
    sheet["consensus_history"] = wide
    sheet["fpa_gl_mapping"] = pd.DataFrame([dict(**{"GL Account": gl, "GL Description": f"{n} {k + 1}" if len(gls) > 1 else n,
                                                    "Management Line": n, "Sign": "credit negative" if i == "PNL-REV" else "debit positive"})
                                            for i, n, _t, _s, _sub, _o, _p, gls in cat.PNL_LINES for k, gl in enumerate(gls)])
    bud = t["budget_value"].copy()
    line_name = {i: n for i, n, *_ in cat.PNL_LINES}
    fam_names = {f: n for f, n, _k in cat.FAMILIES}
    bud["Line"] = bud.pnl_line_id.map(line_name)
    bud["Family"] = bud.product_family_id.map(fam_names)
    bud["Period"] = bud.fiscal_month.str.replace("FY27-M", "FY27 P")
    sheet["budget_fy27"] = bud.pivot_table(index=["Line", "Family"], columns="Period", values="amount", aggfunc="sum").reset_index()
    conflicts = {(k, c): lt for k, c, lt in cat.LEAD_TIME_CONFLICTS}
    lt_rows = []
    for i, s in enumerate(ctx.supplies):
        key = s["supplier_key"]
        lt_rows.append({"Supplier": name_variant(sup[key]["name"], i), "Part Number": s["code"],
                        "Quoted Lead Time (days)": conflicts.get((key, s["code"]), s["lead_time_days"]),
                        "Last Updated": (WEEKS[95].start + timedelta(days=i % 20)).strftime("%m/%d/%Y")})
    sheet["supplier_lead_times"] = pd.DataFrame(lt_rows)
    sheet["sub_tier_suppliers"] = pd.DataFrame([{
        "Tier 1 Supplier": name_variant(sup[t1]["name"], j), "Tier 2 Supplier": name, "Tier 2 Country": cc, "Part Number": code,
        "Source": "supplier disclosure"} for j, (key, name, cc, _r, feeds) in enumerate(cat.TIER2_SUPPLIERS) for t1, code in feeds])
    mo = t["made_of"]
    tr = t["cannibalizes"]
    sheet["product_transitions"] = pd.DataFrame({"Old Model": tr.target_id.map(code_of), "New Model": tr.source_id.map(code_of),
                                                 "Transition Start": [d.strftime("%m/%d/%Y") for d in tr.valid_from],
                                                 "Transfer Rate": tr.transfer_rate})
    sheet["pnl_structure"] = pd.DataFrame([{"Line Code": i.replace("PNL-", ""), "Line": n, "Type": tp, "Sign": sg,
                                            "Subtotal": "Y" if sub else "N", "Sort": o,
                                            "Parent Line Code": p.replace("PNL-", "") if p else None}
                                           for i, n, tp, sg, sub, o, p, _gl in cat.PNL_LINES])
    sheet["material_commodity_content"] = pd.DataFrame({"Part Number": mo.source_id.map(code_of), "Commodity Code": mo.target_id,
                                                        "kg per Unit": mo.kg_per_unit})

    # ------------------------------------------------------------ external feeds
    ext["ports"] = pd.DataFrame([dict(LOCODE=c, PortName=n, Country=cc, State=reg.split("-")[-1], Lat=la, Lon=lo)
                                 for c, n, st, _city, reg, cc, la, lo in cat.SITES if st == "port"])
    ext["port_events"] = pd.DataFrame([dict(event_id="PE-2026-0412", locode="USLGB", status="closure", cause="labor strike",
                                            start_date=WEEK_BY_ID["FY27-W02"].start, end_date=WEEK_BY_ID["FY27-W03"].end,
                                            published_at=WEEKS[100].start + timedelta(days=4), source="port status feed")])
    ext["tariff_notices"] = pd.DataFrame([{"Notice ID": "2026-118", "HS Prefix": "7209", "Origin Country": "VN",
                                           "Rate Pct": 25.0, "Effective Date": WEEK_BY_ID["FY27-W27"].start,
                                           "Reference": "Trade notice 2026-118 (fictional)"}])
    reg_rows = []
    risk = t["supplier"].set_index("id")["risk_score"].dropna().to_dict()
    parent_of = {c: p for p, _n, _cc, _r, children in cat.PARENTS for c in children}
    for key, s in sup.items():
        if "duns" not in s:
            continue
        p = parent_of.get(key)
        reg_rows.append({"Registry ID": s["duns"], "Legal Name": s["name"].upper() if s.get("tier") == 2 else s["name"],
                         "Risk Score": risk.get(s["id"]), "Geo Code": s["region"].replace("REG-", ""),
                         "Country": s["country"], "Parent Registry ID": sup[p]["duns"] if p else None,
                         "Ultimate Parent Registry ID": sup[p]["duns"] if p else s["duns"],
                         "Tax ID": tax_id(key) if s.get("tier") == 1 else None})
    ext["business_registry"] = pd.DataFrame(reg_rows)
    cp = []
    for c, _n, _g, _h, usd in cat.COMMODITIES:
        p = usd
        for m in sorted({w.month_id for w in WEEKS}):
            p = p * float(rng.normal(1.002, 0.01))
            cp.append({"Commodity Code": c, "Month Start": month_dates(m)[0], "USD per kg": round(p, 4)})
    ext["commodity_prices"] = pd.DataFrame(cp)
    ext["commodities"] = pd.DataFrame([{"Commodity Code": c, "Commodity": n, "Group": g, "HS Prefix": h}
                                       for c, n, g, h, _u in cat.COMMODITIES])
    pos_t = t["pos_sellout"]
    gtin = {r["id"]: r.get("gtin") for r in items.values()}
    retailer = {cid: ctx.customer_by_key[c["parent_key"]]["name"] for cid, c in cust_by_id.items() if c.get("parent_key")}
    ext["retail_pos"] = pd.DataFrame({"Retailer": pos_t.customer_id.map(retailer), "Location": pos_t.customer_id.map(sheet_name),
                                      "GTIN": pos_t.item_id.map(gtin), "Week Ending": [week_ending(w) for w in pos_t.fiscal_week],
                                      "Units Sold": pos_t.units_sold, "Store On Hand": pos_t.store_inventory})
    ext["geo_reference"] = pd.DataFrame([{"Geo Code": r.replace("REG-", ""), "Name": n, "Type": tp, "Country": cc,
                                          "Parent Geo Code": p.replace("REG-", "") if p else None}
                                         for r, n, tp, cc, p in cat.REGIONS])

    # ------------------------------------------------------------ Vera app (already uses master IDs)
    for name in PLAN_TABLES_FROM_APP:
        app[name] = t[name].copy()
    fv_app = fv[~in_sheet]
    app["forecast_value"] = fv_app.reset_index(drop=True)
    return out
