"""Master data: markets, locations, customers, suppliers, products, BOMs, lines, routes, rates and tariffs."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .common import AS_OF, COLORS, COMPANY, ERPS, FAMILY, FX_TO_USD, LINES_PER_FAMILY, REGION_IDS, REGIONS, TARGET_ANNUAL_UNITS, Gen, erp_key

NOUN = {
    "AF": "Air Fryer",
    "CM": "Coffee Maker",
    "ES": "Espresso Machine",
    "BL": "Blender",
    "KT": "Electric Kettle",
    "TS": "Toaster",
    "FP": "Food Processor",
    "SM": "Stand Mixer",
    "HM": "Hand Mixer",
    "SC": "Slow Cooker",
    "IR": "Steam Iron",
    "HD": "Hair Dryer",
}
SPEC = {
    "AF": ["4-Qt", "5-Qt", "6-Qt", "8-Qt Dual Basket", "Compact 3-Qt"],
    "CM": ["12-Cup", "10-Cup", "Single-Serve", "Thermal 10-Cup", "14-Cup Programmable"],
    "ES": ["Manual", "Semi-Automatic", "Bean-to-Cup", "Capsule"],
    "BL": ["Personal", "48-oz", "64-oz Pro", "Immersion", "Vacuum"],
    "KT": ["1.7L", "1.0L Travel", "Variable Temperature", "Glass 1.7L", "Gooseneck"],
    "TS": ["2-Slice", "4-Slice", "Long-Slot", "Toaster Oven"],
    "FP": ["8-Cup", "12-Cup", "14-Cup", "Mini Chopper"],
    "SM": ["4.5-Qt Tilt-Head", "5-Qt Bowl-Lift", "6-Qt Pro"],
    "HM": ["5-Speed", "7-Speed", "9-Speed Digital", "Cordless"],
    "SC": ["4-Qt", "6-Qt", "7-Qt Programmable", "Multi-Cooker"],
    "IR": ["Classic", "Cordless", "Steam Generator", "Travel"],
    "HD": ["1875W", "Ionic", "Compact Travel", "Diffuser Pro"],
}
SERIES = ["Aria", "Nova", "Halo", "Vista", "Terra", "Luxe", "Edge", "Pulse", "Orbit", "Crest", "Solace", "Ember"]
UNIT = {  # weight kg, volume m3, case pack
    "AF": (5.5, 0.045, 2),
    "CM": (2.8, 0.030, 2),
    "ES": (7.0, 0.052, 1),
    "BL": (3.5, 0.030, 2),
    "KT": (1.3, 0.012, 6),
    "TS": (1.8, 0.016, 4),
    "FP": (4.0, 0.035, 2),
    "SM": (10.0, 0.070, 1),
    "HM": (1.3, 0.008, 6),
    "SC": (5.0, 0.040, 2),
    "IR": (1.3, 0.007, 6),
    "HD": (0.9, 0.006, 6),
}
REGION_SALE_P = {"NA": 0.85, "LA": 0.40, "EU": 0.60, "UK": 0.45, "AP": 0.45, "ME": 0.30}


# ---------------------------------------------------------------------------------------------- markets and locations
def markets(g: Gen) -> None:
    rows = []
    for r, x in REGIONS.items():
        for code, cname in x["countries"]:
            rows.append(
                dict(
                    country_code=code,
                    country_name=cname,
                    region_id=r,
                    region_name=x["name"],
                    is_home_region=x["home"],
                    is_pilot_region=r in ("NA", "EU"),
                    voltage=x["volt"],
                    plug_type=x["plug"],
                    certification_scheme=x["cert"],
                    currency=x["cur"],
                    erp_id=x["erp"],
                )
            )
    g.put("market", pd.DataFrame(rows))


LOCATIONS = [
    # id, name, type, region, country, city, lat, lon, tz, operator, pallets, erp
    ("LOC-PLT-QRO", f"{COMPANY} assembly plant", "plant", "LA", "MX", "Querétaro", 20.59, -100.39, "America/Mexico_City", "own", 9000, "ERP-NA"),
    ("LOC-VMI-SLP", "Componex component hub (VMI)", "vmi_hub", "LA", "MX", "San Luis Potosí", 22.15, -100.98, "America/Mexico_City", "3PL", 4000, "ERP-NA"),
    ("LOC-DC-NAE", "East regional DC", "distribution_center", "NA", "US", "Columbus, OH", 39.96, -82.99, "America/New_York", "own", 42000, "ERP-NA"),
    ("LOC-DC-NAW", "West regional DC", "distribution_center", "NA", "US", "Ontario, CA", 34.06, -117.65, "America/Los_Angeles", "own", 38000, "ERP-NA"),
    ("LOC-DC-NAS", "South regional DC", "distribution_center", "NA", "US", "Dallas, TX", 32.78, -96.80, "America/Chicago", "own", 30000, "ERP-NA"),
    ("LOC-DC-LAM", "Mexico City DC", "distribution_center", "LA", "MX", "Cuautitlán", 19.67, -99.18, "America/Mexico_City", "3PL", 12000, "ERP-LA"),
    ("LOC-DC-EUV", "Europe DC", "distribution_center", "EU", "NL", "Venlo", 51.37, 6.17, "Europe/Amsterdam", "3PL", 28000, "ERP-EU"),
    ("LOC-DC-UKD", "UK DC", "distribution_center", "UK", "GB", "Daventry", 52.26, -1.16, "Europe/London", "3PL", 14000, "ERP-EU"),
    ("LOC-DC-APS", "Asia Pacific DC", "distribution_center", "AP", "AU", "Sydney", -33.87, 151.21, "Australia/Sydney", "3PL", 12000, "ERP-AP"),
    ("LOC-DC-MED", "Middle East DC", "distribution_center", "ME", "AE", "Dubai (Jebel Ali)", 25.01, 55.06, "Asia/Dubai", "3PL", 9000, "ERP-AP"),
    ("LOC-CFS-YTN", "Yantian consolidation center", "consolidation_center", None, "CN", "Shenzhen", 22.58, 114.27, "Asia/Shanghai", "3PL", 6000, None),
    ("LOC-CFS-NGB", "Ningbo consolidation center", "consolidation_center", None, "CN", "Ningbo", 29.87, 121.55, "Asia/Shanghai", "3PL", 5000, None),
    ("PORT-CNYTN", "Port of Yantian", "port", None, "CN", "Shenzhen", 22.57, 114.28, "Asia/Shanghai", None, None, None),
    ("PORT-CNNGB", "Port of Ningbo-Zhoushan", "port", None, "CN", "Ningbo", 29.93, 121.89, "Asia/Shanghai", None, None, None),
    ("PORT-VNCLI", "Port of Cat Lai", "port", None, "VN", "Ho Chi Minh City", 10.76, 106.79, "Asia/Ho_Chi_Minh", None, None, None),
    ("PORT-THLCH", "Port of Laem Chabang", "port", None, "TH", "Chonburi", 13.08, 100.88, "Asia/Bangkok", None, None, None),
    ("PORT-INMAA", "Port of Chennai", "port", None, "IN", "Chennai", 13.10, 80.30, "Asia/Kolkata", None, None, None),
    ("PORT-MXZLO", "Port of Manzanillo", "port", None, "MX", "Manzanillo", 19.05, -104.32, "America/Mexico_City", None, None, None),
    ("PORT-MXVER", "Port of Veracruz", "port", None, "MX", "Veracruz", 19.20, -96.13, "America/Mexico_City", None, None, None),
    ("PORT-USLGB", "Port of Long Beach", "port", "NA", "US", "Long Beach, CA", 33.75, -118.22, "America/Los_Angeles", None, None, None),
    ("PORT-USSAV", "Port of Savannah", "port", "NA", "US", "Savannah, GA", 32.08, -81.09, "America/New_York", None, None, None),
    ("PORT-NLRTM", "Port of Rotterdam", "port", "EU", "NL", "Rotterdam", 51.95, 4.14, "Europe/Amsterdam", None, None, None),
    ("PORT-GBFXT", "Port of Felixstowe", "port", "UK", "GB", "Felixstowe", 51.96, 1.35, "Europe/London", None, None, None),
    ("PORT-AUBTB", "Port Botany", "port", "AP", "AU", "Sydney", -33.97, 151.22, "Australia/Sydney", None, None, None),
    ("PORT-AEJEA", "Port of Jebel Ali", "port", "ME", "AE", "Dubai", 25.01, 55.06, "Asia/Dubai", None, None, None),
]
REGION_DCS = {
    "NA": ["LOC-DC-NAE", "LOC-DC-NAW", "LOC-DC-NAS"],
    "LA": ["LOC-DC-LAM"],
    "EU": ["LOC-DC-EUV"],
    "UK": ["LOC-DC-UKD"],
    "AP": ["LOC-DC-APS"],
    "ME": ["LOC-DC-MED"],
}
DEST_PORT = {
    "LOC-DC-NAW": "PORT-USLGB",
    "LOC-DC-NAE": "PORT-USSAV",
    "LOC-DC-NAS": "PORT-USLGB",
    "LOC-DC-EUV": "PORT-NLRTM",
    "LOC-DC-UKD": "PORT-GBFXT",
    "LOC-DC-APS": "PORT-AUBTB",
    "LOC-DC-MED": "PORT-AEJEA",
    "LOC-DC-LAM": "PORT-MXZLO",
}


def locations(g: Gen) -> None:
    cols = [
        "location_id",
        "name",
        "location_type",
        "region_id",
        "country_code",
        "city",
        "latitude",
        "longitude",
        "time_zone",
        "operated_by",
        "capacity_pallets",
        "source_erp",
    ]
    df = pd.DataFrame(LOCATIONS, columns=cols)
    df["source_key"] = [erp_key(e, "plant", i) if e else None for i, e in enumerate(df["source_erp"])]
    g.put("location", df)


# ---------------------------------------------------------------------------------------------- customers
NA_CUSTOMERS = [  # name, channel
    ("Northgate Stores", "mass"),
    ("ValueRidge", "mass"),
    ("Crestline Mart", "mass"),
    ("Crestmark Club", "club"),
    ("Warehouse Direct Club", "club"),
    ("Summit Hardware", "home_improvement"),
    ("BuildRight Home Centers", "home_improvement"),
    ("Brightway Marketplace", "online"),
    ("CartNation", "online"),
    ("QuickNest Online", "online"),
    ("Harbor & Pine", "department"),
    ("Maple Row Department Stores", "department"),
    ("Lindell's", "department"),
    ("Kitchen Corner", "specialty"),
    ("Copper Pot Kitchenware", "specialty"),
    ("The Whisk Shop", "specialty"),
    ("Bargain Barn", "off_price"),
    ("Treasure Aisle", "off_price"),
    ("FreshCo Markets", "grocery"),
    ("Heartland Grocers", "grocery"),
    ("Northern Hearth", "mass"),
    ("Maplewood Retail", "department"),
    ("Canuck Hardware", "home_improvement"),
    ("Wellway Pharmacy", "drug"),
    ("VoltCity Electronics", "electronics"),
    ("Gadget Hub", "electronics"),
    ("Hearthside Home", "specialty"),
    ("Prairie Home Goods", "mass"),
]
OTHER_CUSTOMERS = {
    "LA": [
        ("Grupo Hogar Total", "mass"),
        ("Casa Brillante", "department"),
        ("ElectroMundo", "electronics"),
        ("Tiendas Sol", "mass"),
        ("Distribuidora Andina", "distributor"),
        ("Mercado Austral", "mass"),
        ("CompraFácil Online", "online"),
        ("Hogar y Más", "specialty"),
        ("Club Precio", "club"),
        ("Ferretería Norte", "home_improvement"),
    ],
    "EU": [
        ("EuroHome Group", "mass"),
        ("Haushalt Plus", "electronics"),
        ("Maison & Cuisine", "specialty"),
        ("Casa Viva", "mass"),
        ("ElektroMarkt Nord", "electronics"),
        ("Kuchnia Polska", "specialty"),
        ("Brightway Marketplace EU", "online"),
        ("Hogar Ibérico", "department"),
        ("Groothandel Van Dijk", "distributor"),
        ("Galleria Casa", "department"),
        ("Clic Achat", "online"),
        ("KitchenWerk", "specialty"),
        ("PrixMalin", "off_price"),
    ],
    "UK": [
        ("Albion Home Stores", "mass"),
        ("Brightway Marketplace UK", "online"),
        ("Kettle & Crumb", "specialty"),
        ("Highgate Department Stores", "department"),
        ("Emerald Isle Retail", "mass"),
        ("Sparks Electricals", "electronics"),
        ("Value Lane", "off_price"),
        ("Northern Kitchen Co", "specialty"),
    ],
    "AP": [
        ("Southern Cross Retail", "mass"),
        ("Harbour Home", "department"),
        ("Kiwi Kitchen", "specialty"),
        ("Brightway Marketplace AU", "online"),
        ("OzElectric", "electronics"),
        ("Coastline Living", "specialty"),
        ("Tasman Distributors", "distributor"),
        ("Big Shed Hardware", "home_improvement"),
    ],
    "ME": [
        ("Gulf Home Centre", "mass"),
        ("Al Noor Electronics", "electronics"),
        ("Desert Rose Retail", "department"),
        ("Cape Kitchen Supply", "specialty"),
        ("Arabia Online Mart", "online"),
        ("Sahara Distribution", "distributor"),
        ("Jeddah Home Stores", "mass"),
    ],
}
CITIES = {
    "NA": ["Atlanta", "Chicago", "Denver", "Harrisburg", "Reno", "Houston", "Toronto", "Calgary", "Memphis", "Phoenix"],
    "LA": ["Monterrey", "Guadalajara", "Bogotá", "Santiago", "Puebla"],
    "EU": ["Duisburg", "Lyon", "Milan", "Madrid", "Poznań", "Tilburg"],
    "UK": ["Milton Keynes", "Leeds", "Dublin", "Bristol"],
    "AP": ["Melbourne", "Brisbane", "Auckland", "Perth"],
    "ME": ["Dubai", "Riyadh", "Johannesburg", "Jeddah"],
}


def customers(g: Gen) -> None:
    rng = g.rng
    rows, n = [], 0
    for r in REGION_IDS:
        lst = NA_CUSTOMERS if r == "NA" else OTHER_CUSTOMERS[r]
        sizes = rng.lognormal(0, 0.9, len(lst))
        countries = [c for c, _ in REGIONS[r]["countries"]]
        for i, (name, ch) in enumerate(lst):
            n += 1
            cid = f"CUS-{r}-{i + 1:03d}"
            country = ("CA" if name in ("Northern Hearth", "Maplewood Retail", "Canuck Hardware") else "US") if r == "NA" else countries[i % len(countries)]
            erp = REGIONS[r]["erp"]
            rows.append(
                dict(
                    customer_id=cid,
                    name=name,
                    parent_customer_id=None,
                    level="sold_to",
                    region_id=r,
                    country_code=country,
                    channel=ch,
                    key_account=bool(sizes[i] > 1.3),
                    edi_capable=bool(ch not in ("specialty", "distributor") or sizes[i] > 1.5),
                    shares_pos=False,
                    size_weight=float(sizes[i]),
                    served_from_location=REGION_DCS[r][0],
                    source_erp=erp,
                    source_key=erp_key(erp, "customer", n),
                )
            )
            for k in range(int(rng.integers(1, 4 if r == "NA" else 3))):
                n += 1
                dcs = REGION_DCS[r]
                rows.append(
                    dict(
                        customer_id=f"{cid}-S{k + 1}",
                        name=f"{name} DC {rng.choice(CITIES[r])}",
                        parent_customer_id=cid,
                        level="ship_to",
                        region_id=r,
                        country_code=country,
                        channel=ch,
                        key_account=bool(sizes[i] > 1.3),
                        edi_capable=rows[-1 - k]["edi_capable"] if k == 0 else True,
                        shares_pos=False,
                        size_weight=None,
                        served_from_location=dcs[k % len(dcs)],
                        source_erp=erp,
                        source_key=erp_key(erp, "customer", n),
                    )
                )
    df = pd.DataFrame(rows)
    df["size_weight"] = df["size_weight"].astype(float)
    # Direct-to-consumer: one NA account, fulfilled from the three NA DCs.
    df = pd.concat(
        [
            df,
            pd.DataFrame(
                [
                    dict(
                        customer_id="CUS-NA-DTC",
                        name=f"{COMPANY} online store (DTC)",
                        parent_customer_id=None,
                        level="sold_to",
                        region_id="NA",
                        country_code="US",
                        channel="dtc",
                        key_account=True,
                        edi_capable=False,
                        shares_pos=False,
                        size_weight=None,
                        served_from_location="LOC-DC-NAE",
                        source_erp="ERP-NA",
                        source_key=erp_key("ERP-NA", "customer", 999),
                    )
                ]
            ),
        ],
        ignore_index=True,
    )
    # The ten largest NA trade accounts share point-of-sale data.
    df["size_weight"] = df["size_weight"].astype(float)
    na = df[(df.region_id == "NA") & (df.level == "sold_to") & (df.channel != "dtc")].nlargest(10, "size_weight")
    df.loc[df.customer_id.isin(na.customer_id), "shares_pos"] = True
    df.loc[df.parent_customer_id.isin(na.customer_id), "shares_pos"] = True
    g.work["customer_size"] = df[df.level == "sold_to"].set_index("customer_id")["size_weight"].dropna().to_dict()
    g.put("customer", df.drop(columns=["size_weight"]))


# ---------------------------------------------------------------------------------------------- suppliers
CMS = [  # id, name, country, city, families, origin port, parent
    ("SUP-CM01", "Shenzhen Brightway Electric Co.", "CN", "Shenzhen", ["KT", "TS"], "PORT-CNYTN", None),
    ("SUP-CM02", "Ningbo Ever-Rise Appliance Co.", "CN", "Ningbo", ["SC", "KT"], "PORT-CNNGB", "SUP-PAR1"),
    ("SUP-CM03", "Foshan Golden Crest Electrical", "CN", "Foshan", ["ES", "IR"], "PORT-CNYTN", None),
    ("SUP-CM04", "Zhongshan Lianhe Home Products", "CN", "Zhongshan", ["HD", "IR"], "PORT-CNYTN", "SUP-PAR2"),
    ("SUP-CM05", "Dongguan Tianyi Electric", "CN", "Dongguan", ["TS", "SC"], "PORT-CNYTN", "SUP-PAR2"),
    ("SUP-CM06", "Xiamen Harbor Appliance", "CN", "Xiamen", ["ES", "HD"], "PORT-CNYTN", None),
    ("SUP-CM07", "Cixi Ocean Electric", "CN", "Cixi", ["KT", "IR"], "PORT-CNNGB", "SUP-PAR1"),
    ("SUP-CM08", "Saigon Precision Appliances", "VN", "Ho Chi Minh City", ["SC", "TS"], "PORT-VNCLI", None),
    ("SUP-CM09", "Binh Duong Homeware", "VN", "Thu Dau Mot", ["HD", "KT"], "PORT-VNCLI", None),
    ("SUP-CM10", "Siam Electric Products", "TH", "Chonburi", ["IR", "ES"], "PORT-THLCH", None),
    ("SUP-CM11", "Chennai Kitchenware Industries", "IN", "Chennai", ["KT", "SC"], "PORT-INMAA", None),
    ("SUP-CM12", "Monterrey Electrodomésticos", "MX", "Monterrey", ["TS", "SC"], None, None),
]
COMPONENT_SUPPLIERS = [  # id, name, country, city, supplies
    ("SUP-C01", "Dynamo Motor Works", "CN", "Changzhou", "motor"),
    ("SUP-C02", "Torque Micro Motors", "MX", "San Luis Potosí", "motor"),
    ("SUP-C03", "Pinnacle Motion Ltd", "TW", "Taichung", "motor"),
    ("SUP-C04", "Circuitron Assembly", "MX", "Guadalajara", "pcb"),
    ("SUP-C05", "Asia Board Technologies", "CN", "Suzhou", "pcb"),
    ("SUP-C06", "Delta Control Systems", "TW", "Taoyuan", "pcb"),
    ("SUP-C07", "Plasticos del Bajío", "MX", "Querétaro", "housing"),
    ("SUP-C08", "Precision Molders", "MX", "León", "housing"),
    ("SUP-C09", "Clearview Glassworks", "MX", "Monterrey", "glass"),
    ("SUP-C10", "Sonora Steel Fabrication", "MX", "Saltillo", "metal"),
    ("SUP-C11", "Voltline Cord Sets", "CN", "Ningbo", "cord"),
    ("SUP-C12", "Cablex Mexicana", "MX", "Celaya", "cord"),
    ("SUP-C13", "Cartonajes Centrales", "MX", "Querétaro", "packaging"),
    ("SUP-C14", "PrintPack Solutions", "MX", "San Juan del Río", "packaging"),
    ("SUP-C15", "Thermocore Elements", "CN", "Foshan", "heating"),
    ("SUP-C16", "Edgeline Blades", "MX", "Monterrey", "blade"),
]


def suppliers(g: Gen) -> None:
    rng = g.rng
    rows = []
    for i, (sid, name, country, city, fams, port, parent) in enumerate(CMS):
        rows.append(
            dict(
                supplier_id=sid,
                name=name,
                supplier_type="contract_manufacturer",
                parent_supplier_id=parent,
                country_code=country,
                city=city,
                families_supplied=",".join(fams),
                origin_port_id=port,
                currency="USD",
                incoterms="FOB" if port else "FCA",
                payment_terms_days=int(rng.choice([45, 60, 75, 90])),
                risk_score=int(rng.integers(25, 75)),
                source_erp="ERP-NA",
                source_key=erp_key("ERP-NA", "vendor", i + 1),
            )
        )
    for i, (sid, name, country, city, what) in enumerate(COMPONENT_SUPPLIERS):
        rows.append(
            dict(
                supplier_id=sid,
                name=name,
                supplier_type=f"component_{what}",
                parent_supplier_id=None,
                country_code=country,
                city=city,
                families_supplied=None,
                origin_port_id=None,
                currency="USD" if country != "MX" else "MXN",
                incoterms="DAP",
                payment_terms_days=int(rng.choice([30, 45, 60])),
                risk_score=int(rng.integers(15, 60)),
                source_erp="ERP-NA",
                source_key=erp_key("ERP-NA", "vendor", 100 + i),
            )
        )
    rows.append(
        dict(
            supplier_id="SUP-PAR1",
            name="Ever-Rise Group Holdings Ltd",
            supplier_type="parent_company",
            parent_supplier_id=None,
            country_code="HK",
            city="Hong Kong",
            families_supplied=None,
            origin_port_id=None,
            currency="USD",
            incoterms=None,
            payment_terms_days=None,
            risk_score=58,
            source_erp=None,
            source_key=None,
        )
    )
    rows.append(
        dict(
            supplier_id="SUP-PAR2",
            name="Lianhe Industrial Group",
            supplier_type="parent_company",
            parent_supplier_id=None,
            country_code="CN",
            city="Guangzhou",
            families_supplied=None,
            origin_port_id=None,
            currency="USD",
            incoterms=None,
            payment_terms_days=None,
            risk_score=49,
            source_erp=None,
            source_key=None,
        )
    )
    g.put("supplier", pd.DataFrame(rows))


# ---------------------------------------------------------------------------------------------- products
def products(g: Gen) -> None:
    rng = g.rng
    rows, models = [], []
    for fam, f in FAMILY.items():
        w, vol, pack = UNIT[fam]
        for i in range(f["models"]):
            mid = f"{fam}{i + 1:03d}"
            tier = rng.choice(["value", "core", "premium"], p=[0.25, 0.5, 0.25])
            brand = {"value": "Hearthmate", "core": "Ostrand", "premium": "Ostrand Pro"}[tier]
            price = f["price"] * {"value": 0.7, "core": 1.0, "premium": 1.55}[tier] * rng.uniform(0.85, 1.15)
            spec = rng.choice(SPEC[fam])
            name = f"{brand} {rng.choice(SERIES)} {spec} {NOUN[fam]}"
            regs = [r for r in REGION_IDS if rng.random() < REGION_SALE_P[r]] or ["NA"]
            ncol = int(rng.choice([1, 2, 3], p=[0.35, 0.35, 0.30]))
            cols = [COLORS[j] for j in sorted(rng.choice(len(COLORS), ncol, replace=False))]
            launch = date(int(rng.integers(2019, 2026)), int(rng.integers(1, 13)), 1)
            size = rng.lognormal(0, 1.0)
            models.append(dict(model_id=mid, family_id=fam, name=name, tier=tier, size=size, list_price_usd=round(price, 2)))
            cw = rng.dirichlet(np.ones(ncol) * 2)
            for r in regs:
                for (cc, cname), share in zip(cols, cw):
                    rows.append(
                        dict(
                            sku_id=f"{mid}-{r}-{cc}",
                            model_id=mid,
                            description=f"{name}, {cname}, {REGIONS[r]['volt'].split()[0]}",
                            brand=brand,
                            family_id=fam,
                            family_name=f["name"],
                            category=f["category"],
                            region_id=r,
                            color=cname,
                            lifecycle_status="active",
                            launch_date=launch,
                            end_of_life_date=None,
                            unit_weight_kg=round(w * rng.uniform(0.85, 1.2), 2),
                            unit_volume_m3=round(vol * rng.uniform(0.85, 1.2), 4),
                            case_pack=pack,
                            make_or_buy="make" if f["make"] else "buy",
                            is_bundle=False,
                            plan_units=size * REGIONS[r]["share"] * share * f["share"],
                            price_usd=price,
                        )
                    )
        # A few older models that are discontinued but still hold stock.
        for i in range(3):
            mid = f"{fam}9{i + 1:02d}"
            r = rng.choice(["NA", "EU", "UK"])
            name = f"Ostrand {rng.choice(SERIES)} {rng.choice(SPEC[fam])} {NOUN[fam]} (previous generation)"
            models.append(dict(model_id=mid, family_id=fam, name=name, tier="core", size=0.0, list_price_usd=f["price"]))
            rows.append(
                dict(
                    sku_id=f"{mid}-{r}-BK",
                    model_id=mid,
                    description=f"{name}, Black",
                    brand="Ostrand",
                    family_id=fam,
                    family_name=f["name"],
                    category=f["category"],
                    region_id=r,
                    color="Black",
                    lifecycle_status="discontinued",
                    launch_date=date(2018, int(rng.integers(1, 13)), 1),
                    end_of_life_date=date(2026, int(rng.integers(1, 10)), 1),
                    unit_weight_kg=w,
                    unit_volume_m3=vol,
                    case_pack=pack,
                    make_or_buy="make" if f["make"] else "buy",
                    is_bundle=False,
                    plan_units=0.0,
                    price_usd=f["price"],
                )
            )
    df = pd.DataFrame(rows)
    # Each region's volume share of each family is balanced, then the whole is scaled to 8.6 million units a year.
    active = df.lifecycle_status == "active"
    for (fam, r), idx in df[active].groupby(["family_id", "region_id"]).groups.items():
        df.loc[idx, "plan_units"] = df.loc[idx, "plan_units"] / df.loc[idx, "plan_units"].sum() * FAMILY[fam]["share"] * REGIONS[r]["share"]
    df.loc[active, "plan_units"] = df.loc[active, "plan_units"] / df.loc[active, "plan_units"].sum() * TARGET_ANNUAL_UNITS
    df["cases_per_pallet"] = np.maximum(1, (1.6 / (df.unit_volume_m3 * df.case_pack)).astype(int))
    g.work["models"] = pd.DataFrame(models)
    g.work["sku"] = df
    bundles(g)


def bundles(g: Gen) -> None:
    """Retailer-exclusive bundles: a base SKU plus an accessory kit, sold to one customer only."""
    rng, df, cust = g.rng, g.work["sku"], g.tables["customer"]
    acc = {
        "AF": "Silicone liner and rack kit",
        "CM": "Reusable filter and 2 mugs",
        "BL": "2 travel cups",
        "KT": "Tea infuser set",
        "TS": "Bagel and bun warmer rack",
        "SC": "Liners 10-pack",
        "ES": "Milk jug and tamper",
        "HD": "Diffuser and 2 concentrators",
        "IR": "Ironing mat",
        "FP": "Spiralizer disc",
        "SM": "Pasta roller attachment",
        "HM": "Whisk and dough hooks",
    }
    base = df[(df.lifecycle_status == "active") & df.region_id.isin(["NA", "EU", "UK", "AP"])].nlargest(400, "plan_units")
    pick = base.sample(60, random_state=int(rng.integers(1e9)))
    rows, comp = [], []
    for j, (_, b) in enumerate(pick.iterrows()):
        sold_to = cust[(cust.region_id == b.region_id) & (cust.level == "sold_to") & cust.channel.isin(["club", "mass", "online", "department"])]
        if sold_to.empty:
            continue
        c = sold_to.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
        bid = f"BND{j + 1:03d}-{b.region_id}"
        accessory = f"ACC-{b.family_id}-{j + 1:03d}"
        start = date(2026, int(rng.choice([3, 6, 9, 10])), 1)
        rows.append(
            {
                **b.to_dict(),
                "sku_id": bid,
                "model_id": b.model_id,
                "description": f"{b.description} + {acc[b.family_id]} ({c['name']} exclusive)",
                "is_bundle": True,
                "make_or_buy": "kit",
                "launch_date": start,
                "plan_units": b.plan_units * rng.uniform(0.08, 0.2),
                "price_usd": b.price_usd * 1.12,
            }
        )
        comp.append(
            dict(
                bundle_sku_id=bid,
                component_id=b.sku_id,
                component_type="sku",
                component_description=b.description,
                quantity=1,
                exclusive_customer_id=c.customer_id,
                valid_from=start,
                valid_to=date(2027, 12, 31),
            )
        )
        comp.append(
            dict(
                bundle_sku_id=bid,
                component_id=accessory,
                component_type="accessory",
                component_description=acc[b.family_id],
                quantity=1,
                exclusive_customer_id=c.customer_id,
                valid_from=start,
                valid_to=date(2027, 12, 31),
            )
        )
    g.work["sku"] = pd.concat([df, pd.DataFrame(rows)], ignore_index=True)
    g.put("bundle_component", pd.DataFrame(comp))


def finish_sku(g: Gen) -> None:
    """Write the SKU master and the tables that hang off it (compliance, crosswalk, units, HS codes)."""
    rng, df = g.rng, g.work["sku"]
    erp = df.region_id.map(lambda r: REGIONS[r]["erp"])
    df["source_erp"] = erp
    df["source_key"] = [erp_key(e, "material", i + 1) for i, e in enumerate(erp)]
    out = df[
        [
            "sku_id",
            "model_id",
            "description",
            "brand",
            "family_id",
            "family_name",
            "category",
            "region_id",
            "color",
            "lifecycle_status",
            "launch_date",
            "end_of_life_date",
            "unit_weight_kg",
            "unit_volume_m3",
            "case_pack",
            "cases_per_pallet",
            "make_or_buy",
            "is_bundle",
            "source_erp",
            "source_key",
        ]
    ].copy()
    g.put("sku", out)

    rows = []
    for s in df.itertuples():
        markets_ = (
            [s.region_id] + (["LA"] if s.region_id == "NA" and rng.random() < 0.3 else []) + (["ME"] if s.region_id == "UK" and rng.random() < 0.6 else [])
        )
        for m in markets_:
            reg = REGIONS[m]
            exp = AS_OF + timedelta(days=int(rng.integers(20, 1100)))
            rows.append(
                dict(
                    sku_id=s.sku_id,
                    region_id=m,
                    voltage=REGIONS[s.region_id]["volt"],
                    plug_type=REGIONS[s.region_id]["plug"],
                    certification=reg["cert"],
                    certificate_number=f"{reg['cert'].split('/')[0]}-{rng.integers(10**6, 10**7)}",
                    certificate_expiry=exp,
                    sellable=bool(exp > AS_OF),
                    label_languages="es,en" if m == "LA" else {"NA": "en,fr", "EU": "de,fr,it,es,nl,pl", "UK": "en", "AP": "en", "ME": "ar,en"}[m],
                )
            )
    g.put("sku_compliance", pd.DataFrame(rows))

    cw = []
    for s in df.itertuples():
        cw.append(
            dict(
                sku_id=s.sku_id,
                source_erp=s.source_erp,
                local_material_number=s.source_key,
                global_erp_material=f"GM{int(rng.integers(10**7, 10**8))}",
                mapping_status="mapped",
            )
        )
        if s.region_id == "NA" and s.make_or_buy == "make":
            cw.append(
                dict(
                    sku_id=s.sku_id,
                    source_erp="ERP-LA",
                    local_material_number=erp_key("ERP-LA", "material", 5000 + len(cw)),
                    global_erp_material=cw[-1]["global_erp_material"],
                    mapping_status="mapped",
                )
            )
    cwdf = pd.DataFrame(cw)
    # A handful of SKUs are not yet mapped to the future global ERP.
    cwdf.loc[cwdf.sample(frac=0.02, random_state=1).index, ["global_erp_material", "mapping_status"]] = [None, "pending"]
    g.put("sku_crosswalk", cwdf)

    uom = []
    for s in df.itertuples():
        uom += [
            dict(sku_id=s.sku_id, uom="EA", units_per_uom=1),
            dict(sku_id=s.sku_id, uom="CS", units_per_uom=int(s.case_pack)),
            dict(sku_id=s.sku_id, uom="PL", units_per_uom=int(s.case_pack * s.cases_per_pallet)),
        ]
    g.put("uom_conversion", pd.DataFrame(uom))


def hs_and_origin(g: Gen) -> None:
    df, sa = g.work["sku"], g.tables["sourcing_agreement"]
    sup = g.tables["supplier"].set_index("supplier_id")["country_code"]
    first = sa.groupby("sku_id").supplier_id.first()
    rows = []
    for s in df.itertuples():
        origin = "MX" if s.make_or_buy in ("make", "kit") else sup.get(first.get(s.sku_id), "CN")
        rows.append(
            dict(
                sku_id=s.sku_id,
                source_id="LOC-PLT-QRO" if s.make_or_buy != "buy" else first.get(s.sku_id),
                hs_code=FAMILY[s.family_id]["hs"] + ".00",
                country_of_origin=origin,
                usmca_eligible=origin == "MX",
                classification_date=date(2025, 7, 1),
            )
        )
    g.put("hs_classification", pd.DataFrame(rows))


# ---------------------------------------------------------------------------------------------- factory master, BOMs
def lines_and_boms(g: Gen) -> None:
    rng, df = g.rng, g.work["sku"]
    lines, n = [], 0
    base_rate = {"AF": 55, "CM": 70, "BL": 60, "FP": 35, "SM": 22, "HM": 90}
    for fam, k in LINES_PER_FAMILY.items():
        for j in range(k):
            n += 1
            lines.append(
                dict(
                    line_id=f"L{n:02d}",
                    name=f"{FAMILY[fam]['name']} line {j + 1}",
                    primary_family_id=fam,
                    nominal_rate_units_per_hour=int(base_rate[fam] * rng.uniform(0.85, 1.2)),
                    efficiency_pct=round(float(rng.uniform(78, 92)), 1),
                    crew_size=int(rng.integers(8, 18)),
                    shift_pattern="2x8h Mon-Fri",
                    max_shifts_per_day=3,
                    status="active",
                )
            )
    lines_df = g.put("assembly_line", pd.DataFrame(lines))

    make = df[(df.make_or_buy == "make")]
    elig = []
    for m in g.work["models"][g.work["models"].family_id.isin(LINES_PER_FAMILY)].itertuples():
        fam_lines = lines_df[lines_df.primary_family_id == m.family_id]
        chosen = fam_lines.sample(min(len(fam_lines), int(rng.integers(2, 4))), random_state=int(rng.integers(1e9)))
        group = "ABCD"[int(rng.integers(0, 4))]
        for k, ln in enumerate(chosen.itertuples()):
            for s in make[make.model_id == m.model_id].sku_id:
                elig.append(
                    dict(
                        sku_id=s,
                        line_id=ln.line_id,
                        rate_units_per_hour=int(ln.nominal_rate_units_per_hour * rng.uniform(0.85, 1.1)),
                        crew_size=ln.crew_size,
                        preferred=k == 0,
                        changeover_group=f"{m.family_id}-{group}",
                    )
                )
    g.put("line_eligibility", pd.DataFrame(elig))

    # Components: shared within a family where real products share them; cords, packaging and manuals by region.
    sup_for = {
        "motor": ["SUP-C01", "SUP-C02", "SUP-C03"],
        "pcb": ["SUP-C04", "SUP-C05", "SUP-C06"],
        "housing": ["SUP-C07", "SUP-C08"],
        "glass": ["SUP-C09"],
        "metal": ["SUP-C10"],
        "cord": ["SUP-C11", "SUP-C12"],
        "packaging": ["SUP-C13", "SUP-C14"],
        "heating": ["SUP-C15"],
        "blade": ["SUP-C16"],
    }
    templates = {
        "AF": [("motor", "Fan motor", 2), ("heating", "Heating element", 2), ("pcb", "Control board", 2), ("metal", "Basket assembly", 3)],
        "CM": [("heating", "Heating plate", 2), ("pcb", "Control board", 2), ("glass", "Carafe", 2), ("housing", "Water tank", 3)],
        "BL": [("motor", "Motor 1200W", 3), ("glass", "Jar", 2), ("blade", "Blade assembly", 2), ("pcb", "Speed control board", 2)],
        "FP": [("motor", "Motor 700W", 2), ("housing", "Work bowl", 2), ("blade", "Blade and disc kit", 1)],
        "SM": [("motor", "Motor 450W", 2), ("metal", "Gearbox", 1), ("metal", "Stainless bowl", 2), ("metal", "Attachment kit", 1)],
        "HM": [("motor", "Motor 250W", 1), ("metal", "Beater set", 1)],
    }
    comp_rows, bom = {}, []
    models = g.work["models"].set_index("model_id")
    for s in make.itertuples():
        fam = s.family_id
        msize = int(int(s.model_id[2:]) % 7)
        parts = []
        for typ, desc, variants in templates[fam]:
            v = msize % variants + 1
            cid = f"CMP-{fam}-{typ.upper()[:3]}-{v}"
            parts.append((cid, f"{desc} type {v}", typ, 1))
        parts.append((f"CMP-{s.model_id}-HSG-{s.sku_id[-2:]}", f"Housing, {models.loc[s.model_id, 'name']}, {s.color}", "housing", 1))
        parts.append((f"CMP-CORD-{s.region_id}", f"Cord set {REGIONS[s.region_id]['plug']} {REGIONS[s.region_id]['volt'].split()[0]}", "cord", 1))
        parts.append((f"CMP-PKG-{s.model_id}-{s.region_id}", f"Printed carton, {s.model_id}, {s.region_id}", "packaging", 1))
        parts.append((f"CMP-MAN-{fam}-{s.region_id}", f"Instruction manual, {FAMILY[fam]['name']}, {s.region_id}", "packaging", 1))
        for cid, desc, typ, q in parts:
            if cid not in comp_rows:
                share = {"motor": 0.08, "heating": 0.05, "pcb": 0.05, "housing": 0.06, "glass": 0.05, "metal": 0.05, "blade": 0.03, "packaging": 0.015}.get(
                    typ, 0.0
                )
                unit_cost = 1.8 if typ == "cord" else 0.4 if cid.startswith("CMP-MAN") else FAMILY[fam]["price"] * share * rng.uniform(0.85, 1.15)
                comp_rows[cid] = dict(
                    component_id=cid,
                    description=desc,
                    component_type=typ,
                    supplier_id=sup_for[typ][len(comp_rows) % len(sup_for[typ])],
                    vmi=typ in ("motor", "pcb"),
                    unit_cost=round(float(unit_cost), 2),
                )
            c = comp_rows[cid]
            bom.append(
                dict(
                    parent_sku_id=s.sku_id,
                    component_id=cid,
                    component_description=c["description"],
                    component_type=typ,
                    quantity_per=q,
                    uom="EA",
                    scrap_pct=round(float(rng.uniform(0.2, 2.0)), 2),
                    supplier_id=c["supplier_id"],
                    held_at_vmi_hub=c["vmi"],
                    valid_from=date(2025, 1, 1),
                    valid_to=None,
                )
            )
    g.work["components"] = pd.DataFrame(comp_rows.values())
    g.put("bom", pd.DataFrame(bom))


# ---------------------------------------------------------------------------------------------- sourcing, locations, routes
def sourcing(g: Gen) -> None:
    rng, df = g.rng, g.work["sku"]
    cms = g.tables["supplier"][g.tables["supplier"].supplier_type == "contract_manufacturer"]
    fam_cms = {fam: [c.supplier_id for c in cms.itertuples() if fam in c.families_supplied.split(",")] for fam in FAMILY}
    sa, n = [], 0
    for m in g.work["models"].itertuples():
        if FAMILY[m.family_id]["make"]:
            continue
        opts = fam_cms[m.family_id]
        primary = opts[int(rng.integers(len(opts)))]
        dual = rng.random() < 0.15 and len(opts) > 1
        second = [o for o in opts if o != primary][0] if dual else None
        fob = m.list_price_usd * rng.uniform(0.27, 0.36)
        moq_model = int(rng.choice([1000, 1500, 2000, 3000]))
        for s in df[(df.model_id == m.model_id) & (df.make_or_buy == "buy")].itertuples():
            for sup, pct in [(primary, 0.7), (second, 0.3)] if dual else [(primary, 1.0)]:
                n += 1
                sa.append(
                    dict(
                        agreement_id=f"SA-{n:05d}",
                        supplier_id=sup,
                        sku_id=s.sku_id,
                        destination_region_id=s.region_id,
                        allocation_pct=pct,
                        fob_price_usd=round(fob * rng.uniform(0.97, 1.03), 2),
                        moq_units_per_model=moq_model,
                        moq_scope="model, pooled across regions",
                        order_multiple=int(s.case_pack * s.cases_per_pallet),
                        production_lead_time_days=int(rng.integers(35, 61)),
                        incoterm="FOB" if sup != "SUP-CM12" else "FCA",
                        valid_from=date(2026, 7, 1),
                        valid_to=date(2027, 6, 30),
                    )
                )
    g.put("sourcing_agreement", pd.DataFrame(sa))


def sku_locations(g: Gen) -> None:
    rng, df = g.rng, g.work["sku"]
    sa = g.tables["sourcing_agreement"]
    prim = sa.sort_values("allocation_pct", ascending=False).groupby("sku_id").supplier_id.first()
    planners = {r: [f"USR-{r}-P{i}" for i in (1, 2)] for r in REGION_IDS}
    act = df[df.lifecycle_status != "discontinued"].copy()
    act["abc"] = "C"
    for r, idx in act.groupby("region_id").groups.items():
        u = act.loc[idx, "plan_units"].sort_values(ascending=False)
        cum = u.cumsum() / u.sum()
        act.loc[cum[cum <= 0.8].index, "abc"] = "A"
        act.loc[cum[(cum > 0.8) & (cum <= 0.95)].index, "abc"] = "B"
    xyz = rng.choice(["X", "Y", "Z"], len(act), p=[0.35, 0.45, 0.20])
    g.work["xyz"] = dict(zip(act.sku_id, xyz))
    g.work["abc"] = dict(zip(act.sku_id, act.abc))
    rows = []
    for s, x in zip(act.itertuples(), xyz):
        dcs = REGION_DCS[s.region_id]
        if s.region_id == "NA":
            dcs = dcs if s.abc == "A" else dcs[: 2 if s.abc == "B" else 1]
        receive = None
        if s.make_or_buy == "buy" and s.region_id == "NA":
            receive = "LOC-DC-NAW" if rng.random() < 0.65 or prim.get(s.sku_id) == "SUP-CM12" else "LOC-DC-NAE"
            if receive not in dcs:
                dcs = list(dcs) + [receive]
        for loc in dcs:
            is_recv = s.make_or_buy == "buy" and (loc == receive or s.region_id != "NA")
            rows.append(
                dict(
                    sku_id=s.sku_id,
                    location_id=loc,
                    role="receiving_and_stocking" if is_recv else "stocking",
                    make_or_buy=s.make_or_buy,
                    primary_source_id=prim.get(s.sku_id) if s.make_or_buy == "buy" else "LOC-PLT-QRO",
                    planner_id=planners[s.region_id][hash_int(s.sku_id) % 2],
                    abc_class=s.abc,
                    xyz_class=x,
                    moq_units=int(s.case_pack * s.cases_per_pallet) if is_recv else int(s.case_pack),
                    order_multiple=int(s.case_pack),
                    lead_time_days=None,
                    safety_stock_method="service_level" if s.abc != "C" else "days_of_supply",
                    planning_time_fence_days=14,
                    source_erp=s.source_erp,
                )
            )
        if s.make_or_buy == "make":
            rows.append(
                dict(
                    sku_id=s.sku_id,
                    location_id="LOC-PLT-QRO",
                    role="production",
                    make_or_buy="make",
                    primary_source_id="LOC-PLT-QRO",
                    planner_id="USR-PLT-S1",
                    abc_class=s.abc,
                    xyz_class=x,
                    moq_units=int(s.case_pack * s.cases_per_pallet),
                    order_multiple=int(s.case_pack * s.cases_per_pallet),
                    lead_time_days=3,
                    safety_stock_method="none",
                    planning_time_fence_days=14,
                    source_erp="ERP-NA",
                )
            )
    g.put("sku_location", pd.DataFrame(rows))


def hash_int(s: str) -> int:
    """A stable small hash (Python's hash() changes between runs)."""
    return sum(ord(c) * (i + 1) for i, c in enumerate(s))


def routes(g: Gen) -> None:
    rng = g.rng
    sup = g.tables["supplier"].set_index("supplier_id")
    ocean = {
        ("PORT-CNYTN", "PORT-USLGB"): 16,
        ("PORT-CNNGB", "PORT-USLGB"): 18,
        ("PORT-VNCLI", "PORT-USLGB"): 22,
        ("PORT-THLCH", "PORT-USLGB"): 24,
        ("PORT-INMAA", "PORT-USLGB"): 32,
        ("PORT-CNYTN", "PORT-USSAV"): 33,
        ("PORT-CNNGB", "PORT-USSAV"): 34,
        ("PORT-VNCLI", "PORT-USSAV"): 36,
        ("PORT-THLCH", "PORT-USSAV"): 38,
        ("PORT-INMAA", "PORT-USSAV"): 30,
        ("PORT-MXVER", "PORT-NLRTM"): 18,
        ("PORT-MXVER", "PORT-GBFXT"): 17,
        ("PORT-MXZLO", "PORT-AUBTB"): 24,
        ("PORT-MXZLO", "PORT-AEJEA"): 34,
    }
    for o in ["PORT-CNYTN", "PORT-CNNGB", "PORT-VNCLI", "PORT-THLCH", "PORT-INMAA"]:
        base = {"PORT-CNYTN": 0, "PORT-CNNGB": 2, "PORT-VNCLI": 3, "PORT-THLCH": 4, "PORT-INMAA": -3}[o]
        ocean[(o, "PORT-NLRTM")] = 30 + base
        ocean[(o, "PORT-GBFXT")] = 31 + base
        ocean[(o, "PORT-AUBTB")] = 14 + max(base, 0)
        ocean[(o, "PORT-AEJEA")] = 17 + base
        ocean[(o, "PORT-MXZLO")] = 21 + max(base, 0)
    carriers = ["Pacific Crest Lines", "Meridian Ocean", "BlueWake Shipping", "Orient Star Line"]
    legs, rid = [], 0

    def add(route, seq, a, b, mode, days, carrier, sail=None):
        legs.append(
            dict(
                route_id=route,
                leg_seq=seq,
                from_location_id=a,
                to_location_id=b,
                mode=mode,
                carrier=carrier,
                transit_days_mean=days,
                transit_days_p90=round(days * rng.uniform(1.15, 1.45), 1),
                sailings_per_week=sail,
                cutoff_weekday="Thu" if mode == "ocean" else None,
                valid_from=date(2026, 10, 1),
            )
        )

    for s in sup[sup.supplier_type == "contract_manufacturer"].itertuples():
        for dc, port in DEST_PORT.items():
            rid += 1
            route = f"RTE-{rid:03d}"
            if s.Index == "SUP-CM12":
                if dc.startswith("LOC-DC-NA") or dc == "LOC-DC-LAM":
                    add(route, 1, s.Index, dc, "truck", 3 if dc != "LOC-DC-LAM" else 1, "Cordillera Transportes")
                continue
            o = s.origin_port_id
            consol = {"PORT-CNYTN": "LOC-CFS-YTN", "PORT-CNNGB": "LOC-CFS-NGB"}.get(o)
            seq = 1
            add(route, seq, s.Index, consol or o, "truck", 1, "Local drayage")
            if consol:
                seq += 1
                add(route, seq, consol, o, "truck", 1, "Local drayage")
            seq += 1
            add(route, seq, o, port, "ocean", ocean[(o, port)], carriers[rid % len(carriers)], sail=int(rng.integers(2, 6)))
            seq += 1
            add(
                route,
                seq,
                port,
                dc,
                "rail" if dc == "LOC-DC-NAE" and port == "PORT-USLGB" else "truck",
                {"LOC-DC-NAW": 1, "LOC-DC-NAS": 4, "LOC-DC-NAE": 2}.get(dc, 2),
                "Interstate Haul Co.",
            )
    for dc, days in [("LOC-DC-NAE", 5), ("LOC-DC-NAW", 4), ("LOC-DC-NAS", 3), ("LOC-DC-LAM", 1)]:
        rid += 1
        add(f"RTE-{rid:03d}", 1, "LOC-PLT-QRO", dc, "truck", days, "Cordillera Transportes")
    for dc, port, out in [
        ("LOC-DC-EUV", "PORT-NLRTM", "PORT-MXVER"),
        ("LOC-DC-UKD", "PORT-GBFXT", "PORT-MXVER"),
        ("LOC-DC-APS", "PORT-AUBTB", "PORT-MXZLO"),
        ("LOC-DC-MED", "PORT-AEJEA", "PORT-MXZLO"),
    ]:
        rid += 1
        route = f"RTE-{rid:03d}"
        add(route, 1, "LOC-PLT-QRO", out, "truck", 1 if out == "PORT-MXVER" else 2, "Cordillera Transportes")
        add(route, 2, out, port, "ocean", ocean[(out, port)], carriers[rid % len(carriers)], sail=int(rng.integers(1, 3)))
        add(route, 3, port, dc, "truck", 2, "Interstate Haul Co.")
    for a, b, d in [
        ("LOC-VMI-SLP", "LOC-PLT-QRO", 0.1),
        ("LOC-DC-NAW", "LOC-DC-NAE", 4),
        ("LOC-DC-NAE", "LOC-DC-NAW", 4),
        ("LOC-DC-NAW", "LOC-DC-NAS", 2),
        ("LOC-DC-NAE", "LOC-DC-NAS", 2),
    ]:
        rid += 1
        add(f"RTE-{rid:03d}", 1, a, b, "truck", d, "Interstate Haul Co." if a != "LOC-VMI-SLP" else "Componex shuttle")
    g.put("route_leg", pd.DataFrame(legs))
    g.work["ocean_days"] = ocean


CONTAINERS = {"20GP": (28.0, 21700), "40GP": (58.0, 26500), "40HC": (68.0, 26500)}


def container_rules(g: Gen) -> None:
    df = g.work["sku"]
    rows = []
    for s in df[df.lifecycle_status != "discontinued"].itertuples():
        case_m3 = s.unit_volume_m3 * s.case_pack * 1.08
        for ct, (m3, kg) in CONTAINERS.items():
            by_cube = int(m3 * 0.85 / case_m3) * s.case_pack
            by_weight = int(kg / (s.unit_weight_kg * 1.1))
            rows.append(
                dict(
                    sku_id=s.sku_id,
                    container_type=ct,
                    container_max_m3=m3,
                    container_max_kg=kg,
                    units_per_container=int(min(by_cube, by_weight)),
                    limited_by="cube" if by_cube <= by_weight else "weight",
                    floor_loaded=s.unit_volume_m3 < 0.02,
                    mixing_allowed=True,
                )
            )
    g.put("container_load_rule", pd.DataFrame(rows))


def rates_and_tariffs(g: Gen) -> None:
    rng = g.rng
    legs = g.tables["route_leg"]
    rows, n = [], 0
    dest_base = {"PORT-USLGB": 2600, "PORT-USSAV": 3900, "PORT-NLRTM": 3400, "PORT-GBFXT": 3500, "PORT-AUBTB": 2200, "PORT-AEJEA": 2000, "PORT-MXZLO": 2400}
    for a, b, mode in legs[["from_location_id", "to_location_id", "mode"]].drop_duplicates().itertuples(index=False):
        if mode == "ocean":
            base = dest_base.get(b, 1800) * (1.1 if a in ("PORT-INMAA", "PORT-THLCH") else 1.0) * (0.85 if a.startswith("PORT-MX") else 1)
            for ct, f in [("20GP", 0.62), ("40GP", 0.94), ("40HC", 1.0)]:
                n += 1
                rows.append(
                    dict(
                        rate_id=f"FR-{n:05d}",
                        from_location_id=a,
                        to_location_id=b,
                        mode=mode,
                        charge_type="ocean_freight",
                        equipment=ct,
                        rate=round(base * f * rng.uniform(0.93, 1.07), 0),
                        currency="USD",
                        uom="per_container",
                        valid_from=date(2027, 1, 1),
                        valid_to=date(2027, 3, 31),
                    )
                )
        else:
            n += 1
            rows.append(
                dict(
                    rate_id=f"FR-{n:05d}",
                    from_location_id=a,
                    to_location_id=b,
                    mode=mode,
                    charge_type="linehaul",
                    equipment="53ft trailer" if mode == "truck" else "rail container",
                    rate=round(float(rng.uniform(450, 3800)), 0),
                    currency="USD",
                    uom="per_load",
                    valid_from=date(2027, 1, 1),
                    valid_to=date(2027, 12, 31),
                )
            )
    for port in ["PORT-USLGB", "PORT-USSAV", "PORT-NLRTM", "PORT-GBFXT", "PORT-AUBTB", "PORT-AEJEA"]:
        for charge, lo, hi in [("terminal_handling", 280, 420), ("drayage", 450, 900), ("customs_clearance", 120, 220)]:
            n += 1
            rows.append(
                dict(
                    rate_id=f"FR-{n:05d}",
                    from_location_id=port,
                    to_location_id=None,
                    mode=None,
                    charge_type=charge,
                    equipment="40HC",
                    rate=round(float(rng.uniform(lo, hi)), 0),
                    currency="USD",
                    uom="per_container",
                    valid_from=date(2027, 1, 1),
                    valid_to=date(2027, 12, 31),
                )
            )
    for loc in [lc for lc in g.tables["location"].location_id if lc.startswith("LOC-DC") or lc.startswith("LOC-CFS")]:
        for charge, lo, hi in [("handling_in", 6, 11), ("handling_out", 7, 13), ("storage", 14, 26)]:
            n += 1
            rows.append(
                dict(
                    rate_id=f"FR-{n:05d}",
                    from_location_id=loc,
                    to_location_id=None,
                    mode=None,
                    charge_type=charge,
                    equipment="pallet",
                    rate=round(float(rng.uniform(lo, hi)), 2),
                    currency="USD",
                    uom="per_pallet" if charge != "storage" else "per_pallet_month",
                    valid_from=date(2027, 1, 1),
                    valid_to=date(2027, 12, 31),
                )
            )
    for o in ["PORT-CNYTN", "PORT-VNCLI", "PORT-THLCH"]:
        for d in ["LOC-DC-NAW", "LOC-DC-NAE", "LOC-DC-EUV"]:
            n += 1
            rows.append(
                dict(
                    rate_id=f"FR-{n:05d}",
                    from_location_id=o,
                    to_location_id=d,
                    mode="air",
                    charge_type="air_freight_expedite",
                    equipment="loose",
                    rate=round(float(rng.uniform(5.5, 8.5)), 2),
                    currency="USD",
                    uom="per_kg",
                    valid_from=date(2027, 1, 1),
                    valid_to=date(2027, 3, 31),
                )
            )
    g.put("freight_rate", pd.DataFrame(rows))

    # Duty rates are illustrative: realistic in shape, not legal advice or current law.
    hs = sorted({f["hs"] + ".00" for f in FAMILY.values()})
    dests = [c for r in REGIONS.values() for c, _ in r["countries"]]
    trows = []
    for h in hs:
        for o in ["CN", "VN", "TH", "IN", "MX"]:
            for d in dests:
                if o == d:
                    continue
                mfn = {
                    "US": 2.7,
                    "CA": 6.0,
                    "MX": 15.0,
                    "CO": 10.0,
                    "CL": 6.0,
                    "GB": 2.0,
                    "IE": 2.7,
                    "AU": 5.0,
                    "NZ": 5.0,
                    "AE": 5.0,
                    "SA": 5.0,
                    "ZA": 15.0,
                }.get(d, 2.7)
                add, prog = 0.0, "MFN"
                if d == "US" and o == "CN":
                    add, prog = 25.0, "US additional duty on CN origin (illustrative)"
                if o == "MX" and d in ("US", "CA"):
                    mfn, prog = 0.0, "USMCA"
                if d in ("AU", "NZ") and o in ("CN", "VN", "TH"):
                    mfn, prog = 0.0, "Free trade agreement"
                trows.append(
                    dict(
                        hs_code=h,
                        origin_country=o,
                        destination_country=d,
                        duty_pct=mfn,
                        additional_duty_pct=add,
                        trade_program=prog,
                        effective_from=date(2026, 1, 1),
                        effective_to=None,
                    )
                )
    g.put("tariff_rate", pd.DataFrame(trows))


def warehouse_capacity(g: Gen) -> None:
    rng = g.rng
    rows = []
    loc = g.tables["location"]
    for lc in loc[loc.location_type.isin(["distribution_center", "plant", "vmi_hub"])].itertuples():
        for k in range(26):
            wk = AS_OF + timedelta(weeks=k)
            peak = 1.0 if wk.month not in (9, 10, 11) else 0.92
            rows.append(
                dict(
                    location_id=lc.location_id,
                    week_start=wk,
                    pallet_positions=int(lc.capacity_pallets),
                    available_pallet_positions=int(lc.capacity_pallets * rng.uniform(0.12, 0.35) * peak),
                    max_outbound_units_per_day=int(lc.capacity_pallets * rng.uniform(4, 7)),
                    labor_hours_per_week=int(lc.capacity_pallets * rng.uniform(0.18, 0.3)),
                    prebuild_reserved_pallets=int(lc.capacity_pallets * 0.1) if lc.location_type == "plant" and wk.month >= 6 else 0,
                )
            )
    g.put("warehouse_capacity", pd.DataFrame(rows))


def all_master(g: Gen) -> None:
    markets(g)
    locations(g)
    customers(g)
    suppliers(g)
    products(g)
    sourcing(g)
    finish_sku(g)
    hs_and_origin(g)
    lines_and_boms(g)
    sku_locations(g)
    routes(g)
    container_rules(g)
    rates_and_tariffs(g)
    warehouse_capacity(g)
    g.work["fx"] = FX_TO_USD
    g.work["erps"] = ERPS
