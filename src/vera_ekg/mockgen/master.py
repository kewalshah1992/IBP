"""Master data truth: geography, network, products, suppliers, customers."""

from __future__ import annotations

from datetime import date

from . import catalog as cat
from .calendar import WEEK_BY_ID
from .context import (
    Context,
    channel_id,
    customer_id,
    ext_supplier_id,
    item_id,
    resource_id,
    site_id,
    supplier_id,
)

VALID_FROM = date(2024, 12, 29)
# Catalog prices are relative; this scale brings material to about 60% of net revenue (gross margin ~25%).
PRICE_SCALE = 1.65


# ------------------------------------------------------------------ geography and network
def build_geography(ctx: Context) -> None:
    ctx.put("region", [dict(id=r, name=n, region_type=t, country_code=cc) for r, n, t, cc, _ in cat.REGIONS])
    ctx.put("region_within", [dict(source_id=r, target_id=p) for r, _, _, _, p in cat.REGIONS if p])


def build_network(ctx: Context) -> None:
    sites, in_region = [], []
    for code, name, stype, _city, reg, cc, lat, lon in cat.SITES:
        sites.append(dict(id=site_id(code), name=name, site_type=stype, country_code=cc, latitude=lat, longitude=lon))
        in_region.append(dict(source_id=site_id(code), target_id=reg))
    ctx.put("site", sites)
    ctx.put("site_in_region", in_region)
    ctx.put("resource", [dict(id=resource_id(a), name=n, resource_type=t, weekly_capacity_hours=h)
                         for a, n, _w, t, h in cat.RESOURCES])
    ctx.put("resource_at_site", [dict(source_id=resource_id(a), target_id=site_id(w)) for a, _n, w, _t, _h in cat.RESOURCES])

    lanes = []
    plants = ["1010", "1020", "1030"]
    for p in plants:  # plants to every DC by truck
        for dc in cat.DCS:
            days = 2 if p != "1020" else 4
            lanes.append(dict(source_id=site_id(p), target_id=site_id(dc), mode="truck", transit_days=days,
                              cost_per_unit=round(float(ctx.rng.uniform(18, 34)) + (10 if p == "1020" else 0), 2),
                              carrier="Interstate Freight Lines", currency_code="USD"))
    for port in ["USLGB", "USSAV", "USHOU"]:  # ports to plants by rail/truck
        for p in plants:
            lanes.append(dict(source_id=site_id(port), target_id=site_id(p), mode="rail" if port == "USLGB" else "truck",
                              transit_days=5 if port == "USLGB" else 3,
                              cost_per_unit=round(float(ctx.rng.uniform(2, 6)), 2), carrier="Continental Rail",
                              currency_code="USD"))
    for dc in cat.DCS:  # contract manufacturer finished goods via Long Beach to DCs
        lanes.append(dict(source_id=site_id("1040"), target_id=site_id(dc), mode="ocean", transit_days=32,
                          cost_per_unit=round(float(ctx.rng.uniform(38, 52)), 2), carrier="Transpacific Lines",
                          currency_code="USD"))
    for a, b in [("2010", "2020"), ("2020", "2010"), ("2030", "2050"), ("2050", "2030"), ("2060", "2030"), ("2030", "2060")]:
        lanes.append(dict(source_id=site_id(a), target_id=site_id(b), mode="truck", transit_days=2,
                          cost_per_unit=round(float(ctx.rng.uniform(14, 22)), 2), carrier="Interstate Freight Lines",
                          currency_code="USD"))
    ctx.put("lane", lanes)


# ------------------------------------------------------------------ products
def _fg_bom(model: str, fam: str, res: str) -> list[tuple[str, float]]:
    """Bill of materials for a finished good, from its model code."""
    finish_ss = any(t in model for t in ("-SS", "-BS", "-FR", "-CS"))
    b: list[tuple[str, float]] = [("CORD-PWR", 1), ("FAST-KIT", 1), ("PKG-CARTON", 1), ("MANUAL-KIT", 1), ("HARN-DOOR", 1)]
    if fam == "REF":
        high = res == "REF-A"
        doors = 4 if "-4D" in model else 3 if ("-FD" in model or "-CD" in model) else 2
        b += [("SA-SEAL-FD" if high else "SA-SEAL-STD", 1), ("SA-CTRL-REF", 1), ("GASKET-REF", doors),
              ("GLASS-SHELF", 4), ("DRAWER-CRISP", 2), ("LINER-FD" if high else "LINER-STD", 1), ("LED-LIGHT", 2),
              ("HINGE-SET", 1), ("HANDLE-SS" if finish_ss else "HANDLE-PL", 1),
              ("PANEL-DOOR-SS" if finish_ss else "PANEL-DOOR-WH", doors), ("DISP-LCD" if high else "DISP-LED", 1)]
        if high:
            b += [("WIFI-MOD", 1), ("DAMPER", 1), ("ICE-MAKER", 1), ("VALVE-WATER", 1), ("FILTER-HSG", 1)]
        elif "-BF" in model:
            b += [("ICE-MAKER", 1), ("VALVE-WATER", 1)]
    elif fam == "LAU":
        premium = any(t in model for t in ("FLW52", "FLW48", "TLW52", "DRE78", "DRG78", "DRE80"))
        b += [("DISP-LCD" if premium else "DISP-LED", 1)]
        if premium:
            b += [("WIFI-MOD", 1)]
        if res == "CM-1":  # compact units built by the contract manufacturer with its own controls
            if "CW24" in model:
                b += [("MOTOR-DD", 1), ("INV-BOARD", 1), ("SA-DRUM-FL", 1), ("PUMP-DRAIN", 1), ("BOOT-GASKET", 1),
                      ("DOOR-GLASS-FL", 1), ("CAB-LAU", 1), ("HARN-MAIN", 1)]
            else:
                b += [("MOTOR-BELT", 1), ("SA-DRUM-DRY", 1), ("HEATER-DRY", 1), ("CAB-LAU", 1), ("HARN-MAIN", 1)]
        elif "-LC27" in model:
            b += [("SA-CTRL-LAU", 1), ("MOTOR-BELT", 2), ("SA-DRUM-TL", 1), ("SA-DRUM-DRY", 1), ("HEATER-DRY", 1),
                  ("PUMP-DRAIN", 1), ("VALVE-WATER", 2), ("CAB-LAU", 2), ("LID-LOCK", 1)]
        elif "-FLW" in model:
            b += [("SA-CTRL-LAU", 1), ("MOTOR-DD", 1), ("INV-BOARD", 1), ("SA-DRUM-FL", 1), ("PUMP-DRAIN", 1),
                  ("VALVE-WATER", 2), ("BOOT-GASKET", 1), ("DOOR-GLASS-FL", 1), ("LID-LOCK", 1), ("CAB-LAU", 1),
                  ("HINGE-SET", 1)]
        elif "-TLW" in model:
            dd = "TLW45" not in model
            b += [("SA-CTRL-LAU", 1), ("MOTOR-DD" if dd else "MOTOR-BELT", 1), ("SA-DRUM-TL", 1), ("PUMP-DRAIN", 1),
                  ("VALVE-WATER", 2), ("LID-LOCK", 1), ("CAB-LAU", 1)] + ([("INV-BOARD", 1)] if dd else [])
        else:  # dryers
            gas = "-DRG" in model
            b += [("SA-CTRL-LAU", 1), ("MOTOR-BELT", 1), ("SA-DRUM-DRY", 1), ("SENSOR-THERM", 1), ("CAB-LAU", 1),
                  ("HINGE-SET", 1)] + ([("GASVALVE-DRY", 1), ("IGNITER", 1)] if gas else [("HEATER-DRY", 1)])
    else:  # cooking
        if "-IC36" in model:
            b += [("SA-INDUCT", 2), ("GLASS-CERAMIC", 1), ("DISP-LED", 1), ("HARN-MAIN", 1)]
        elif "-GC30" in model:
            b += [("SA-BURNER", 1), ("GRATE-CI", 1), ("KNOB-SET", 1)]
        elif "-EC30" in model:
            b += [("SA-CTRL-COOK", 1), ("GLASS-CERAMIC", 1), ("COIL-ELEM", 1)]
        elif "-WO30" in model:
            n = 2 if "WO30D" in model else 1
            b += [("SA-CTRL-COOK", 1), ("SA-CAVITY", n), ("FAN-CONV", n), ("DOOR-GLASS-OVEN", n), ("DISP-LCD", 1),
                  ("WIFI-MOD", 1), ("HANDLE-SS", n), ("LED-LIGHT", n)]
        else:  # ranges
            b += [("SA-CTRL-COOK", 1), ("SA-CAVITY", 1), ("PANEL-SIDE-COOK", 1), ("DOOR-GLASS-OVEN", 1),
                  ("RACK-OVEN", 2), ("KNOB-SET", 1), ("HINGE-SET", 1), ("LED-LIGHT", 1),
                  ("DISP-LCD" if "S-" in model or "IR30" in model else "DISP-LED", 1)]
            if finish_ss:
                b += [("HANDLE-SS", 1)]
            if "-GR" in model:
                b += [("SA-BURNER", 1), ("GRATE-CI", 1)]
            elif "-IR" in model:
                b += [("SA-INDUCT", 1), ("GLASS-CERAMIC", 1)]
            elif "-ST" in model or "ER30S" in model:
                b += [("GLASS-CERAMIC", 1)]
            else:
                b += [("COIL-ELEM", 1)]
            if "S-" in model:
                b += [("FAN-CONV", 1)]
    if res != "CM-1":
        b += [(rm, kg) for rm, kg in cat.RAW_PER_FG[fam].items()]
    return b


def build_products(ctx: Context) -> None:
    items, in_family, made_of = [], [], []
    ctx.put("product_category", [dict(id=cat.CATEGORY[0], name=cat.CATEGORY[1])])
    ctx.put("product_family", [dict(id=f, name=n) for f, n, _ in cat.FAMILIES])
    ctx.put("family_in_category", [dict(source_id=f, target_id=cat.CATEGORY[0]) for f, _n, _ in cat.FAMILIES])
    ctx.put("commodity", [dict(id=c, name=n, commodity_group=g, hs_code_prefix=h) for c, n, g, h, _ in cat.COMMODITIES])
    fam_id = {k: f for f, _n, k in cat.FAMILIES}

    def add(code, name, itype, matnr, **kw):
        row = dict(id=item_id(matnr), name=name, item_type=itype, gtin=kw.get("gtin"), brand="Halvern" if itype == "finished_good" else None,
                   uom_code=kw.get("uom", "EA"), lifecycle_stage=kw.get("lifecycle"), launch_date=kw.get("launch"),
                   phase_out_date=kw.get("phase_out"), unit_weight_kg=kw.get("weight"))
        items.append(row)
        extra = {k: v for k, v in kw.items() if k in ("family", "resource", "price", "rate", "commodity", "kg", "category", "families")}
        ctx.item_by_code[code] = dict(row, code=code, matnr=matnr, **extra)

    for i, (model, name, fam, res, price, wt, rate, life) in enumerate(cat.FINISHED_GOODS, start=1):
        matnr = 10_000_000 + i
        gtin = f"0{'0861234'}{i:05d}{(i * 7) % 10}"  # fictional GS1-style GTIN-14
        launch = WEEK_BY_ID[cat.LAUNCH_WEEK_ID].start if model == cat.LAUNCH_MODEL else None
        phase_out = WEEK_BY_ID[cat.PHASE_OUT_END_WEEK_ID].start if model == cat.PHASE_OUT_MODEL else None
        add(model, name, "finished_good", matnr, gtin=gtin, lifecycle=life, launch=launch, phase_out=phase_out,
            weight=float(wt), family=fam, resource=res, price=float(price), rate=rate)
        in_family.append(dict(source_id=item_id(matnr), target_id=fam_id[fam]))
    for i, (code, name, fam, comps) in enumerate(cat.SUBASSEMBLIES, start=1):
        add(code, name, "subassembly", 20_000_000 + i, family=fam)
        ctx.bom[code] = [(c, float(q)) for c, q in comps]
    for i, (code, name, itype, com, kg, price, cat_key, fams) in enumerate(cat.COMPONENTS, start=1):
        add(code, name, itype, 30_000_000 + i, commodity=com, kg=kg, price=price * PRICE_SCALE, category=cat_key, families=fams,
            weight=round(max(kg, 0.1) * 1.1, 2))
        if com:
            made_of.append(dict(source_id=item_id(30_000_000 + i), target_id=com, kg_per_unit=kg))
    for i, (code, name, com, uom, price, cat_key) in enumerate(cat.RAW_MATERIALS, start=1):
        add(code, name, "raw_material", 40_000_000 + i, uom=uom, commodity=com, kg=1.0, price=price * PRICE_SCALE, category=cat_key)
        made_of.append(dict(source_id=item_id(40_000_000 + i), target_id=com, kg_per_unit=1.0))

    for model, _n, fam, res, *_ in cat.FINISHED_GOODS:
        ctx.bom[model] = [(c, float(q)) for c, q in _fg_bom(model, fam, res)]
    bom_rows = []
    for parent, comps in ctx.bom.items():
        for c, q in comps:
            bom_rows.append(dict(source_id=ctx.item_by_code[c]["id"], target_id=ctx.item_by_code[parent]["id"],
                                 qty_per=q, valid_from=VALID_FROM, valid_to=None))
    # explode each finished good to purchased items (components and raw materials)
    for model, *_ in cat.FINISHED_GOODS:
        out: dict[str, float] = {}

        def walk(code, mult):
            for c, q in ctx.bom.get(code, []):
                if c in ctx.bom:
                    walk(c, mult * q)
                else:
                    out[c] = out.get(c, 0.0) + mult * q
        walk(model, 1.0)
        ctx.exploded[model] = out

    launch, old = ctx.item_by_code[cat.LAUNCH_MODEL]["id"], ctx.item_by_code[cat.PHASE_OUT_MODEL]["id"]
    ctx.put("item", items)
    ctx.put("item_in_family", in_family)
    ctx.put("bom_component", bom_rows)
    ctx.put("made_of", made_of)
    lw = WEEK_BY_ID[cat.LAUNCH_WEEK_ID].start
    ctx.put("cannibalizes", [dict(source_id=launch, target_id=old, valid_from=lw, transfer_rate=cat.CANNIBALIZATION_RATE)])
    ctx.put("replaces", [dict(source_id=launch, target_id=old, valid_from=lw)])
    ctx.put("produced_on", [dict(source_id=ctx.item_by_code[m]["id"], target_id=resource_id(res), units_per_hour=None,
                                 is_primary=True) for m, _n, _f, res, *_ in cat.FINISHED_GOODS])


# ------------------------------------------------------------------ suppliers
def _lead_time(country: str, rng) -> int:
    base = {"US": 14, "MX": 12, "TW": 56, "CN": 52, "KR": 50, "JP": 48, "VN": 54, "TH": 50, "DE": 42, "BR": 40, "IN": 50}
    return int(base.get(country, 30) + rng.integers(-3, 4))


def build_suppliers(ctx: Context) -> None:
    rng = ctx.rng
    sup_rows, in_region, ships, contracts, contract_with = [], [], [], [], []
    for n, (key, name, cc, reg, port, cats, terms, risk) in enumerate(cat.TIER1_SUPPLIERS, start=1):
        lifnr = 100_000 + n
        sid = supplier_id(lifnr)
        ctx.supplier_by_key[key] = dict(key=key, id=sid, lifnr=lifnr, name=name, country=cc, region=reg, port=port,
                                        categories=cats, tier=1, terms=terms)
        sup_rows.append(dict(id=sid, name=name, country_code=cc, tier=1, risk_score=float(risk), payment_terms_days=terms))
        in_region.append(dict(source_id=sid, target_id=reg))
        if port:
            ships.append(dict(source_id=sid, target_id=site_id(port), share_pct=1.0))
        con = f"CON-{4600000000 + n}"
        contracts.append(dict(id=con, name=f"Supply agreement {name}", valid_from=VALID_FROM, valid_to=date(2027, 12, 31),
                              currency_code=cat.SUPPLIER_CURRENCY.get(cc, "USD"), incoterm="FOB" if port else "DAP",
                              price_basis="index-linked" if any(c.startswith("coil") for c in cats) else "fixed"))
        contract_with.append(dict(source_id=con, target_id=sid))
        ctx.supplier_by_key[key]["contract"] = con
    duns = 650_000_100
    for key, name, cc, reg, feeds in cat.TIER2_SUPPLIERS:
        duns += 7
        sid = ext_supplier_id(str(duns))
        ctx.supplier_by_key[key] = dict(key=key, id=sid, duns=str(duns), name=name, country=cc, region=reg, tier=2, feeds=feeds)
        sup_rows.append(dict(id=sid, name=name, country_code=cc, tier=2, risk_score=float(rng.integers(25, 70)),
                             payment_terms_days=None))
        in_region.append(dict(source_id=sid, target_id=reg))
    for key, name, cc, reg, children in cat.PARENTS:
        duns += 7
        sid = ext_supplier_id(str(duns))
        ctx.supplier_by_key[key] = dict(key=key, id=sid, duns=str(duns), name=name, country=cc, region=reg, tier=None,
                                        children=children)
        sup_rows.append(dict(id=sid, name=name, country_code=cc, tier=None, risk_score=None, payment_terms_days=None))
        in_region.append(dict(source_id=sid, target_id=reg))
    for key, *_ in cat.TIER1_SUPPLIERS:  # tier-1 suppliers get a business-information ID too
        duns += 7
        ctx.supplier_by_key[key]["duns"] = str(duns)

    # who supplies what
    by_cat: dict[str, list[str]] = {}
    for key, _n, _cc, _r, _p, cats, *_ in cat.TIER1_SUPPLIERS:
        for c in cats:
            by_cat.setdefault(c, []).append(key)
    supplies = []
    for code, it in ctx.item_by_code.items():
        if it["item_type"] not in ("component", "raw_material"):
            continue
        keys = by_cat[it["category"]]
        shares = cat.CATEGORY_SHARES.get(it["category"], {k: 1.0 / len(keys) for k in keys})
        for k in keys:
            s = ctx.supplier_by_key[k]
            price = round(it["price"] * float(rng.uniform(0.95, 1.05)), 2)
            row = dict(supplier_key=k, code=code, source_id=s["id"], target_id=it["id"], lead_time_days=_lead_time(s["country"], rng),
                       unit_price=price, share_pct=float(shares[k]), capacity_per_week=None,
                       contract_id=s["contract"], valid_from=VALID_FROM, valid_to=None, currency_code="USD")
            supplies.append(row)
    for r in supplies:
        if r["code"] == "CB-MAIN":
            r["lead_time_days"] = 56
    ctx.supplies = supplies
    feeds = []
    for key, _n, _cc, _r, f in cat.TIER2_SUPPLIERS:
        for t1, code in f:
            feeds.append(dict(source_id=ctx.supplier_by_key[key]["id"], target_id=ctx.supplier_by_key[t1]["id"],
                              item_id=ctx.item_by_code[code]["id"]))
    owned = [dict(source_id=ctx.supplier_by_key[c]["id"], target_id=ctx.supplier_by_key[p]["id"])
             for p, _n, _cc, _r, children in cat.PARENTS for c in children]

    ctx.put("supplier", sup_rows)
    ctx.put("supplier_in_region", in_region)
    ctx.put("ships_through", ships)
    ctx.put("contract", contracts)
    ctx.put("contract_with", contract_with)
    ctx.put("supplies", [{k: v for k, v in r.items() if k not in ("supplier_key", "code")} for r in supplies])
    ctx.put("feeds", feeds)
    ctx.put("supplier_owned_by", owned)


# ------------------------------------------------------------------ customers
def build_customers(ctx: Context) -> None:
    rng = ctx.rng
    customers, in_channel, child_of, in_region, served = [], [], [], [], []
    ctx.put("channel", [dict(id=channel_id(c), name=n) for c, n in cat.CHANNELS])

    def add(key, name, ctype, kunnr, vtweg, city, state, key_acct, parent_key=None, leaf=True):
        cid = customer_id(kunnr)
        sl = {"10": 0.97, "20": 0.93, "30": 0.92, "40": 0.95}[vtweg]
        row = dict(id=cid, name=name, customer_type=ctype, is_key_account=key_acct, service_level_target=sl,
                   payment_terms_days={"10": 60, "20": 30, "30": 45, "40": 30}[vtweg])
        customers.append(row)
        info = dict(row, key=key, kunnr=kunnr, vtweg=vtweg, city=city, state=state, parent_key=parent_key,
                    dc=cat.DC_FOR_STATE[state] if state else None)
        ctx.customer_by_key[key] = info
        in_channel.append(dict(source_id=cid, target_id=channel_id(vtweg)))
        if state:
            in_region.append(dict(source_id=cid, target_id=f"REG-US-{state}"))
            served.append(dict(source_id=cid, target_id=site_id(info["dc"]), lead_time_days=int(rng.integers(2, 6))))
        if parent_key:
            child_of.append(dict(source_id=cid, target_id=ctx.customer_by_key[parent_key]["id"]))
        if leaf:
            ctx.leaf_customers.append(info)

    n = 0
    for key, name, regions in cat.KEY_ACCOUNTS:
        n += 1
        vt = "20" if key == "galaxy" else "10"
        add(key, name, "key_account", 200_000 + n, vt, None, None, True, leaf=False)
        for j, (suffix, city, state) in enumerate(regions, start=1):
            add(f"{key}-{j}", f"{name} - {suffix}", "key_account_ship_to", 210_000 + n * 10 + j, vt, city, state, True,
                parent_key=key)
    used = set()
    k = 0
    while k < 60:
        p = cat.DEALER_PREFIXES[int(rng.integers(len(cat.DEALER_PREFIXES)))]
        s = cat.DEALER_SUFFIXES[int(rng.integers(len(cat.DEALER_SUFFIXES)))]
        city, state = cat.DEALER_CITIES[k % len(cat.DEALER_CITIES)]
        name = f"{p} {s}" if (p, s) not in used else f"{p} {s} of {city}"
        if k == 0:
            name, p, s = "Riverside Appliance & TV", "Riverside", "Appliance & TV"
        used.add((p, s))
        k += 1
        add(f"dealer-{k}", name, "dealer", 220_000 + k, "20", city, state, False)
    for k, name in enumerate(cat.BUILDER_NAMES, start=1):
        city, state = cat.DEALER_CITIES[(k * 5) % len(cat.DEALER_CITIES)]
        add(f"builder-{k}", name, "builder", 230_000 + k, "30", city, state, False)
    for k, (name, city, state) in enumerate(cat.ECOM_ACCOUNTS, start=1):
        add(f"ecom-{k}", name, "ecommerce", 240_000 + k, "40", city, state, False)

    ctx.put("customer", customers)
    ctx.put("customer_in_channel", in_channel)
    ctx.put("customer_child_of", child_of)
    ctx.put("customer_in_region", in_region)
    ctx.put("served_by", served)


def build_master(ctx: Context) -> None:
    build_geography(ctx)
    build_network(ctx)
    build_products(ctx)
    build_suppliers(ctx)
    build_customers(ctx)
