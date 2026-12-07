"""Hand-written master data for Halvern Home Appliances (fictional).

Everything here is invented for the prototype. Company, supplier, customer
and person names are fictional; any resemblance to real organizations is
coincidental. Locations are real places used only as geography.
"""

from __future__ import annotations

COMPANY = "Halvern Home Appliances"

# ---------------------------------------------------------------- geography
# (region_id, name, region_type, country_code, parent_region_id)
REGIONS = [
    ("REG-NA", "North America", "macro_region", None, None),
    ("REG-APAC", "Asia Pacific", "macro_region", None, None),
    ("REG-EU", "Europe", "macro_region", None, None),
    ("REG-SA", "South America", "macro_region", None, None),
    ("REG-US", "United States", "country", "US", "REG-NA"),
    ("REG-MX", "Mexico", "country", "MX", "REG-NA"),
    ("REG-CN", "China", "country", "CN", "REG-APAC"),
    ("REG-HK", "Hong Kong", "country", "HK", "REG-APAC"),
    ("REG-TW", "Taiwan", "country", "TW", "REG-APAC"),
    ("REG-VN", "Vietnam", "country", "VN", "REG-APAC"),
    ("REG-JP", "Japan", "country", "JP", "REG-APAC"),
    ("REG-KR", "South Korea", "country", "KR", "REG-APAC"),
    ("REG-TH", "Thailand", "country", "TH", "REG-APAC"),
    ("REG-IN", "India", "country", "IN", "REG-APAC"),
    ("REG-DE", "Germany", "country", "DE", "REG-EU"),
    ("REG-IT", "Italy", "country", "IT", "REG-EU"),
    ("REG-BR", "Brazil", "country", "BR", "REG-SA"),
    ("REG-CL", "Chile", "country", "CL", "REG-SA"),
    ("REG-CN-GD", "Guangdong", "subregion", "CN", "REG-CN"),
    ("REG-CN-ZJ", "Zhejiang", "subregion", "CN", "REG-CN"),
    ("REG-MX-COA", "Coahuila", "state", "MX", "REG-MX"),
    ("REG-MX-JAL", "Jalisco", "state", "MX", "REG-MX"),
    ("REG-MX-NLE", "Nuevo Leon", "state", "MX", "REG-MX"),
]
US_STATES = {
    "TN": "Tennessee", "KY": "Kentucky", "GA": "Georgia", "TX": "Texas", "OH": "Ohio", "CA": "California",
    "PA": "Pennsylvania", "IL": "Illinois", "NC": "North Carolina", "FL": "Florida", "AZ": "Arizona",
    "CO": "Colorado", "WA": "Washington", "MI": "Michigan", "NY": "New York", "MN": "Minnesota",
    "MO": "Missouri", "VA": "Virginia", "IN": "Indiana", "WI": "Wisconsin", "SC": "South Carolina",
    "AL": "Alabama", "OR": "Oregon", "NJ": "New Jersey", "MA": "Massachusetts", "LA": "Louisiana",
}
for _code, _name in US_STATES.items():
    REGIONS.append((f"REG-US-{_code}", _name, "state", "US", "REG-US"))

# ---------------------------------------------------------------- network
# (werks_or_locode, name, site_type, city, region_id, country, lat, lon)
SITES = [
    ("1010", "Jackson Refrigeration Plant", "plant", "Jackson", "REG-US-TN", "US", 35.61, -88.81),
    ("1020", "Saltillo Laundry Plant", "plant", "Saltillo", "REG-MX-COA", "MX", 25.42, -101.00),
    ("1030", "Lexington Cooking Plant", "plant", "Lexington", "REG-US-KY", "US", 38.04, -84.50),
    ("1040", "Ningbo Contract Manufacturing", "contract_manufacturer", "Ningbo", "REG-CN-ZJ", "CN", 29.87, 121.54),
    ("2010", "Atlanta Distribution Center", "distribution_center", "McDonough", "REG-US-GA", "US", 33.45, -84.15),
    ("2020", "Dallas Distribution Center", "distribution_center", "Lancaster", "REG-US-TX", "US", 32.59, -96.76),
    ("2030", "Columbus Distribution Center", "distribution_center", "Groveport", "REG-US-OH", "US", 39.85, -82.88),
    ("2040", "Ontario Distribution Center", "distribution_center", "Ontario", "REG-US-CA", "US", 34.06, -117.65),
    ("2050", "Harrisburg Distribution Center", "distribution_center", "Harrisburg", "REG-US-PA", "US", 40.27, -76.88),
    ("2060", "Joliet Distribution Center", "distribution_center", "Joliet", "REG-US-IL", "US", 41.53, -88.08),
    ("USLGB", "Port of Long Beach", "port", "Long Beach", "REG-US-CA", "US", 33.75, -118.22),
    ("USSAV", "Port of Savannah", "port", "Savannah", "REG-US-GA", "US", 32.08, -81.09),
    ("USHOU", "Port of Houston", "port", "Houston", "REG-US-TX", "US", 29.73, -95.27),
]
PLANT_BY_FAMILY = {"REF": "1010", "LAU": "1020", "COOK": "1030"}
DCS = ["2010", "2020", "2030", "2040", "2050", "2060"]
# DC that serves each US state (nearest, roughly)
DC_FOR_STATE = {
    "GA": "2010", "FL": "2010", "AL": "2010", "SC": "2010", "NC": "2010", "TN": "2010", "LA": "2020",
    "TX": "2020", "AZ": "2040", "CO": "2020", "MO": "2060", "OH": "2030", "MI": "2030", "KY": "2030",
    "IN": "2060", "IL": "2060", "WI": "2060", "MN": "2060", "CA": "2040", "WA": "2040", "OR": "2040",
    "PA": "2050", "NY": "2050", "NJ": "2050", "MA": "2050", "VA": "2050",
}

# (arbpl, name, werks, resource_type, weekly_capacity_hours)
RESOURCES = [
    ("REF-A", "French door and side-by-side line", "1010", "assembly_line", 120.0),
    ("REF-B", "Top and bottom freezer line", "1010", "assembly_line", 100.0),
    ("LAU-W", "Washer line", "1020", "assembly_line", 120.0),
    ("LAU-D", "Dryer line", "1020", "assembly_line", 100.0),
    ("COOK-R", "Range line", "1030", "assembly_line", 100.0),
    ("COOK-O", "Oven and cooktop line", "1030", "assembly_line", 80.0),
    ("CM-1", "Contract manufacturer line", "1040", "assembly_line", 100.0),
]

# ---------------------------------------------------------------- product
CATEGORY = ("PC-MAJOR", "Major Appliances")
FAMILIES = [("PF-REF", "Refrigeration", "REF"), ("PF-LAU", "Laundry", "LAU"), ("PF-COOK", "Cooking", "COOK")]

# Finished goods: (model, name, family, resource, list_price_usd, weight_kg, base_rate, lifecycle)
# base_rate = relative weekly demand weight within the family
FINISHED_GOODS = [
    ("HV-FD36-SS", "36in French Door Refrigerator, Stainless", "REF", "REF-A", 2499, 145, 1.4, "mature"),
    ("HV-FD36-BS", "36in French Door Refrigerator, Black Stainless", "REF", "REF-A", 2599, 145, 0.8, "mature"),
    ("HV-FD36-FR", "36in French Door Refrigerator, Fingerprint-Resistant", "REF", "REF-A", 2699, 146, 0.9, "growth"),
    ("HV-FD33-SS", "33in French Door Refrigerator, Stainless", "REF", "REF-A", 2199, 132, 0.9, "mature"),
    ("HV-FD33-WH", "33in French Door Refrigerator, White", "REF", "REF-A", 1999, 132, 0.5, "mature"),
    ("HV-4D36-SS", "36in 4-Door Refrigerator, Stainless", "REF", "REF-A", 3199, 160, 0.6, "growth"),
    ("HV-4D36-BS", "36in 4-Door Refrigerator, Black Stainless", "REF", "REF-A", 3299, 160, 0.4, "growth"),
    ("HV-SXS36-SS", "36in Side-by-Side Refrigerator, Stainless", "REF", "REF-A", 1899, 138, 0.9, "mature"),
    ("HV-SXS36-WH", "36in Side-by-Side Refrigerator, White", "REF", "REF-A", 1699, 138, 0.5, "mature"),
    ("HV-CD36-SS", "36in Counter-Depth French Door Refrigerator", "REF", "REF-A", 2899, 140, 0.5, "growth"),
    ("HV-TF30-WH", "30in Top-Freezer Refrigerator, White", "REF", "REF-B", 899, 85, 1.6, "mature"),
    ("HV-TF30-SS", "30in Top-Freezer Refrigerator, Stainless", "REF", "REF-B", 999, 85, 1.0, "mature"),
    ("HV-BF30-WH", "30in Bottom-Freezer Refrigerator, White", "REF", "REF-B", 1299, 98, 0.6, "mature"),
    ("HV-BF30-SS", "30in Bottom-Freezer Refrigerator, Stainless", "REF", "REF-B", 1399, 98, 0.6, "mature"),
    ("HV-FLW45-WH", "4.5 cu ft Front-Load Washer, White", "LAU", "LAU-W", 899, 82, 1.3, "phase_out"),
    ("HV-FLW52-WH", "5.2 cu ft Front-Load Washer with Steam, White", "LAU", "LAU-W", 1099, 86, 0.0, "pre_launch"),
    ("HV-FLW48-CS", "4.8 cu ft Front-Load Washer, Chrome Shadow", "LAU", "LAU-W", 1049, 84, 0.8, "mature"),
    ("HV-TLW45-WH", "4.5 cu ft Top-Load Washer, Agitator", "LAU", "LAU-W", 699, 60, 1.6, "mature"),
    ("HV-TLW48-WH", "4.8 cu ft Top-Load Washer, Impeller", "LAU", "LAU-W", 799, 62, 1.2, "mature"),
    ("HV-TLW52-WH", "5.2 cu ft Top-Load Washer, Impeller", "LAU", "LAU-W", 899, 65, 0.7, "growth"),
    ("HV-DRE74-WH", "7.4 cu ft Electric Dryer, White", "LAU", "LAU-D", 699, 55, 1.4, "mature"),
    ("HV-DRE78-CS", "7.8 cu ft Electric Dryer with Steam, Chrome Shadow", "LAU", "LAU-D", 999, 58, 0.7, "mature"),
    ("HV-DRG74-WH", "7.4 cu ft Gas Dryer, White", "LAU", "LAU-D", 799, 56, 0.6, "mature"),
    ("HV-DRG78-CS", "7.8 cu ft Gas Dryer with Steam, Chrome Shadow", "LAU", "LAU-D", 1099, 59, 0.3, "mature"),
    ("HV-LC27-WH", "27in Electric Laundry Center", "LAU", "LAU-W", 1599, 110, 0.3, "mature"),
    ("HV-CW24-WH", "24in Compact Front-Load Washer", "LAU", "CM-1", 999, 65, 0.3, "mature"),
    ("HV-CD24-WH", "24in Compact Electric Dryer", "LAU", "CM-1", 849, 50, 0.3, "mature"),
    ("HV-DRE80-WH", "8.0 cu ft Front-Load Electric Dryer, White", "LAU", "LAU-D", 1049, 60, 0.4, "growth"),
    ("HV-ER30-CL", "30in Electric Range, Coil Top", "COOK", "COOK-R", 599, 68, 1.2, "mature"),
    ("HV-ER30-ST", "30in Electric Range, Smooth Top", "COOK", "COOK-R", 799, 70, 1.4, "mature"),
    ("HV-IR30-SS", "30in Induction Range, Stainless", "COOK", "COOK-R", 1599, 78, 0.5, "growth"),
    ("HV-GR30-WH", "30in Gas Range, White", "COOK", "COOK-R", 749, 72, 0.9, "mature"),
    ("HV-GR30-SS", "30in Gas Range, Stainless", "COOK", "COOK-R", 999, 74, 1.0, "mature"),
    ("HV-GR30S-SS", "30in Slide-In Gas Range, Stainless", "COOK", "COOK-R", 1799, 80, 0.5, "mature"),
    ("HV-ER30S-SS", "30in Slide-In Electric Range, Stainless", "COOK", "COOK-R", 1699, 78, 0.5, "mature"),
    ("HV-WO30S-SS", "30in Single Wall Oven, Stainless", "COOK", "COOK-O", 1899, 70, 0.4, "mature"),
    ("HV-WO30D-SS", "30in Double Wall Oven, Stainless", "COOK", "COOK-O", 2899, 115, 0.3, "mature"),
    ("HV-GC30-SS", "30in Gas Cooktop, Stainless", "COOK", "COOK-O", 899, 18, 0.4, "mature"),
    ("HV-EC30-BK", "30in Electric Cooktop, Black Glass", "COOK", "COOK-O", 799, 16, 0.4, "mature"),
    ("HV-IC36-BK", "36in Induction Cooktop, Black Glass", "COOK", "CM-1", 1499, 19, 0.3, "growth"),
]
LAUNCH_MODEL = "HV-FLW52-WH"
PHASE_OUT_MODEL = "HV-FLW45-WH"
LAUNCH_WEEK_ID = "FY27-W09"
PHASE_OUT_END_WEEK_ID = "FY27-W30"
CANNIBALIZATION_RATE = 0.7

# Commodities: (id, name, group, hs_prefix, usd_per_kg)
COMMODITIES = [
    ("COM-CRS", "Cold-rolled steel", "steel", "7209", 0.95),
    ("COM-SS", "Stainless steel", "steel", "7219", 2.60),
    ("COM-ALU", "Aluminum", "nonferrous", "7606", 2.40),
    ("COM-CU", "Copper", "nonferrous", "7411", 9.50),
    ("COM-ABS", "ABS resin", "resin", "3903", 2.10),
    ("COM-HIPS", "HIPS resin", "resin", "3903", 1.80),
    ("COM-PP", "Polypropylene", "resin", "3902", 1.40),
    ("COM-GLASS", "Glass", "glass", "7007", 1.10),
    ("COM-SEMI", "Semiconductors", "electronics", "8542", 900.0),
    ("COM-PU", "Polyurethane foam chemicals", "chemicals", "3909", 2.40),
]

# Raw materials: (code, name, commodity, uom)
# (code, name, commodity, uom, usd_per_kg, supplier_category)
RAW_MATERIALS = [
    ("RM-CRS-COIL", "Cold-rolled steel coil", "COM-CRS", "KG", 1.05, "coil_crs"),
    ("RM-SS-COIL", "Stainless steel coil", "COM-SS", "KG", 2.85, "coil_ss"),
    ("RM-PU-FOAM", "Polyurethane foam system", "COM-PU", "KG", 2.70, "foam"),
]
# Raw material kg per finished good, by family (plants stamp cabinets and foam refrigerators in-house)
RAW_PER_FG = {
    "REF": {"RM-CRS-COIL": 30.0, "RM-PU-FOAM": 9.0},
    "LAU": {"RM-CRS-COIL": 6.0},
    "COOK": {"RM-CRS-COIL": 8.0, "RM-SS-COIL": 3.0},
}

# Components and subassemblies are expanded from templates in truth.py.
# (code, name, item_type, commodity, kg_of_commodity, base_price_usd, supplier_key, families)
# supplier_key refers to SUPPLIER_CATEGORIES; families says which families use it.
COMPONENTS = [
    # shared electronics
    ("CB-MAIN", "Main control board", "component", "COM-SEMI", 0.004, 48.0, "boards_main", ["REF", "LAU"]),
    ("CB-COOK", "Cooking control board", "component", "COM-SEMI", 0.003, 36.0, "boards_cook", ["COOK"]),
    ("WIFI-MOD", "Wi-Fi connectivity module", "component", "COM-SEMI", 0.001, 9.0, "wifi", ["REF", "LAU", "COOK"]),
    ("DISP-LCD", "LCD user interface display", "component", "COM-GLASS", 0.10, 22.0, "displays", ["REF", "LAU", "COOK"]),
    ("DISP-LED", "LED indicator panel", "component", None, 0.0, 6.5, "displays", ["REF", "LAU", "COOK"]),
    ("HARN-MAIN", "Main wire harness", "component", "COM-CU", 0.6, 14.0, "harness", ["REF", "LAU", "COOK"]),
    ("HARN-DOOR", "Door wire harness", "component", "COM-CU", 0.2, 5.0, "harness", ["REF", "LAU", "COOK"]),
    ("CORD-PWR", "Power cord", "component", "COM-CU", 0.3, 4.0, "harness", ["REF", "LAU", "COOK"]),
    ("FAST-KIT", "Fastener kit", "component", "COM-CRS", 0.4, 2.2, "fasteners", ["REF", "LAU", "COOK"]),
    ("PKG-CARTON", "Shipping carton and foam", "component", None, 0.0, 11.0, "packaging", ["REF", "LAU", "COOK"]),
    ("MANUAL-KIT", "Literature kit", "component", None, 0.0, 0.8, "packaging", ["REF", "LAU", "COOK"]),
    # refrigeration
    ("COMP-VS", "Variable-speed compressor", "component", "COM-CU", 1.2, 118.0, "compressors", ["REF"]),
    ("COMP-STD", "Standard compressor", "component", "COM-CU", 1.1, 74.0, "compressors", ["REF"]),
    ("COIL-EVAP", "Evaporator coil", "component", "COM-ALU", 1.4, 21.0, "coils", ["REF"]),
    ("COIL-COND", "Condenser coil", "component", "COM-CU", 1.0, 26.0, "coils", ["REF"]),
    ("FAN-ECM", "ECM fan motor", "component", "COM-CU", 0.3, 12.5, "motors_small", ["REF", "LAU", "COOK"]),
    ("ICE-MAKER", "Ice maker assembly", "component", "COM-ABS", 0.5, 31.0, "ice_water", ["REF"]),
    ("VALVE-WATER", "Water inlet valve", "component", "COM-ABS", 0.1, 7.5, "ice_water", ["REF", "LAU"]),
    ("FILTER-HSG", "Water filter housing", "component", "COM-ABS", 0.2, 6.0, "ice_water", ["REF"]),
    ("GASKET-REF", "Refrigerator door gasket", "component", None, 0.0, 9.0, "gaskets", ["REF"]),
    ("GLASS-SHELF", "Tempered glass shelf", "component", "COM-GLASS", 2.2, 8.5, "glass", ["REF"]),
    ("DRAWER-CRISP", "Crisper drawer", "component", "COM-ABS", 0.9, 7.0, "molding", ["REF"]),
    ("LINER-FD", "French door interior liner", "component", "COM-HIPS", 7.5, 34.0, "molding", ["REF"]),
    ("LINER-STD", "Standard interior liner", "component", "COM-HIPS", 5.5, 25.0, "molding", ["REF"]),
    ("LED-LIGHT", "LED light module", "component", None, 0.0, 3.5, "displays", ["REF", "COOK"]),
    ("SENSOR-THERM", "Thermistor sensor", "component", None, 0.0, 1.8, "sensors", ["REF", "LAU", "COOK"]),
    ("DAMPER", "Air damper", "component", "COM-ABS", 0.2, 6.5, "molding", ["REF"]),
    ("HINGE-SET", "Door hinge set", "component", "COM-CRS", 1.2, 9.0, "hardware", ["REF", "LAU", "COOK"]),
    ("HANDLE-SS", "Stainless handle set", "component", "COM-SS", 1.0, 14.0, "hardware", ["REF", "COOK"]),
    ("HANDLE-PL", "Plastic handle set", "component", "COM-ABS", 0.4, 4.5, "hardware", ["REF"]),
    ("PANEL-DOOR-SS", "Stainless door panel", "component", "COM-SS", 6.0, 38.0, "stamping", ["REF"]),
    ("PANEL-DOOR-WH", "Painted door panel", "component", "COM-CRS", 6.0, 22.0, "stamping", ["REF"]),
    # laundry
    ("MOTOR-DD", "Direct-drive washer motor", "component", "COM-CU", 2.5, 64.0, "motors_large", ["LAU"]),
    ("MOTOR-BELT", "Belt-drive motor", "component", "COM-CU", 2.0, 38.0, "motors_large", ["LAU"]),
    ("INV-BOARD", "Motor inverter board", "component", "COM-SEMI", 0.002, 27.0, "boards_main", ["LAU"]),
    ("DRUM-SS-FL", "Stainless front-load drum", "component", "COM-SS", 6.5, 41.0, "drums", ["LAU"]),
    ("DRUM-SS-TL", "Stainless top-load basket", "component", "COM-SS", 5.0, 33.0, "drums", ["LAU"]),
    ("DRUM-DRYER", "Dryer drum", "component", "COM-CRS", 7.0, 24.0, "drums", ["LAU"]),
    ("TUB-PP", "Polypropylene outer tub", "component", "COM-PP", 4.5, 19.0, "molding_mx", ["LAU"]),
    ("BEARING-KIT", "Drum bearing and seal kit", "component", "COM-CRS", 0.8, 11.0, "bearings", ["LAU"]),
    ("SHOCK-SET", "Suspension shock set", "component", "COM-CRS", 1.0, 9.5, "drive_parts", ["LAU"]),
    ("PUMP-DRAIN", "Drain pump", "component", "COM-ABS", 0.4, 13.0, "pumps", ["LAU"]),
    ("BOOT-GASKET", "Front-load door boot", "component", None, 0.0, 12.0, "gaskets", ["LAU"]),
    ("DOOR-GLASS-FL", "Front-load door glass bowl", "component", "COM-GLASS", 2.0, 10.0, "glass", ["LAU"]),
    ("HEATER-DRY", "Dryer heating element", "component", "COM-CU", 0.4, 15.0, "heating", ["LAU"]),
    ("GASVALVE-DRY", "Dryer gas valve assembly", "component", "COM-ALU", 0.5, 24.0, "gas", ["LAU"]),
    ("BLOWER-WHEEL", "Dryer blower wheel", "component", "COM-PP", 0.3, 5.0, "molding_mx", ["LAU"]),
    ("BELT-DRY", "Dryer drive belt", "component", None, 0.0, 3.0, "drive_parts", ["LAU"]),
    ("LID-LOCK", "Lid and door lock", "component", "COM-ABS", 0.1, 6.0, "hardware", ["LAU"]),
    ("CAB-LAU", "Laundry cabinet wrapper", "component", "COM-CRS", 14.0, 29.0, "stamping_vn", ["LAU"]),
    # cooking
    ("CAVITY-OVEN", "Porcelain-enamel oven cavity", "component", "COM-CRS", 16.0, 46.0, "stamping", ["COOK"]),
    ("ELEM-BAKE", "Bake element", "component", "COM-CU", 0.3, 9.0, "heating", ["COOK"]),
    ("ELEM-BROIL", "Broil element", "component", "COM-CU", 0.3, 9.0, "heating", ["COOK"]),
    ("FAN-CONV", "Convection fan assembly", "component", "COM-CU", 0.3, 17.0, "motors_small", ["COOK"]),
    ("IGNITER", "Hot-surface igniter", "component", None, 0.0, 8.0, "gas", ["COOK"]),
    ("GASVALVE-COOK", "Cooktop gas valve set", "component", "COM-ALU", 0.8, 28.0, "gas", ["COOK"]),
    ("BURNER-SEALED", "Sealed burner set", "component", "COM-ALU", 1.5, 22.0, "gas", ["COOK"]),
    ("GRATE-CI", "Cast-iron grate set", "component", "COM-CRS", 9.0, 26.0, "castings", ["COOK"]),
    ("GLASS-CERAMIC", "Ceramic glass cooktop surface", "component", "COM-GLASS", 4.0, 58.0, "ceramic_glass", ["COOK"]),
    ("COIL-INDUCT", "Induction coil set", "component", "COM-CU", 2.0, 62.0, "induction", ["COOK"]),
    ("BOARD-INDUCT", "Induction power board", "component", "COM-SEMI", 0.003, 54.0, "induction", ["COOK"]),
    ("DOOR-GLASS-OVEN", "Oven door glass pack", "component", "COM-GLASS", 5.0, 16.0, "glass", ["COOK"]),
    ("PROBE-TEMP", "Oven temperature probe", "component", None, 0.0, 4.0, "sensors", ["COOK"]),
    ("RACK-OVEN", "Oven rack set", "component", "COM-CRS", 2.5, 7.0, "castings", ["COOK"]),
    ("KNOB-SET", "Control knob set", "component", "COM-ABS", 0.2, 3.0, "molding", ["COOK"]),
    ("PANEL-SIDE-COOK", "Range side panels", "component", "COM-CRS", 9.0, 18.0, "stamping_vn", ["COOK"]),
    ("COIL-ELEM", "Coil surface element set", "component", "COM-CU", 0.5, 12.0, "heating", ["COOK"]),
]

# Subassemblies: (code, name, family, components with qty)
SUBASSEMBLIES = [
    ("SA-SEAL-FD", "Sealed system, French door", "REF", [("COMP-VS", 1), ("COIL-EVAP", 1), ("COIL-COND", 1), ("FAN-ECM", 2)]),
    ("SA-SEAL-STD", "Sealed system, standard", "REF", [("COMP-STD", 1), ("COIL-EVAP", 1), ("COIL-COND", 1), ("FAN-ECM", 1)]),
    ("SA-CTRL-REF", "Refrigerator control assembly", "REF", [("CB-MAIN", 1), ("SENSOR-THERM", 3), ("HARN-MAIN", 1)]),
    ("SA-CTRL-LAU", "Laundry control assembly", "LAU", [("CB-MAIN", 1), ("SENSOR-THERM", 1), ("HARN-MAIN", 1)]),
    ("SA-DRUM-FL", "Front-load drum and tub assembly", "LAU", [("DRUM-SS-FL", 1), ("TUB-PP", 1), ("BEARING-KIT", 1), ("SHOCK-SET", 1)]),
    ("SA-DRUM-TL", "Top-load basket and tub assembly", "LAU", [("DRUM-SS-TL", 1), ("TUB-PP", 1), ("BEARING-KIT", 1)]),
    ("SA-DRUM-DRY", "Dryer drum assembly", "LAU", [("DRUM-DRYER", 1), ("BELT-DRY", 1), ("BLOWER-WHEEL", 1)]),
    ("SA-CTRL-COOK", "Cooking control assembly", "COOK", [("CB-COOK", 1), ("SENSOR-THERM", 1), ("HARN-MAIN", 1)]),
    ("SA-CAVITY", "Oven cavity assembly", "COOK", [("CAVITY-OVEN", 1), ("ELEM-BAKE", 1), ("ELEM-BROIL", 1), ("PROBE-TEMP", 1)]),
    ("SA-BURNER", "Gas burner assembly", "COOK", [("BURNER-SEALED", 1), ("GASVALVE-COOK", 1), ("IGNITER", 4)]),
    ("SA-INDUCT", "Induction cooking module", "COOK", [("COIL-INDUCT", 1), ("BOARD-INDUCT", 1)]),
]

# ---------------------------------------------------------------- suppliers
# Tier-1 suppliers: (key, name, country, region_id, port_locode_or_None, categories, payment_terms, risk)
TIER1_SUPPLIERS = [
    ("lumen", "Lumen Controls Ltd", "TW", "REG-TW", "USLGB", ["boards_main"], 60, 62),
    ("cascade", "Cascade Electronica S.A. de C.V.", "MX", "REG-MX-JAL", None, ["boards_cook", "wifi", "sensors"], 45, 30),
    ("pacrim", "Pacific Rim Circuits Co", "CN", "REG-CN-GD", "USLGB", ["boards_cook"], 60, 48),
    ("nexa", "Nexa Connect Technology", "CN", "REG-CN-GD", "USLGB", ["wifi"], 60, 40),
    ("brightpanel", "Brightpanel Display Co", "KR", "REG-KR", "USLGB", ["displays"], 60, 35),
    ("harness", "Harness Works de Mexico", "MX", "REG-MX-NLE", None, ["harness"], 45, 22),
    ("allied", "Allied Fastener Supply", "US", "REG-US-OH", None, ["fasteners", "hardware"], 30, 10),
    ("southern", "Southern Corrugated Packaging", "US", "REG-US-GA", None, ["packaging"], 30, 8),
    ("arcwell", "Arcwell Compressores", "BR", "REG-BR", "USSAV", ["compressors"], 60, 38),
    ("kinsei", "Kinsei Compressor Thailand", "TH", "REG-TH", "USLGB", ["compressors"], 60, 33),
    ("heatflow", "Heatflow Coil Products", "US", "REG-US-TN", None, ["coils"], 30, 15),
    ("ningbo_motor", "Ningbo Electric Motor Works", "CN", "REG-CN-ZJ", "USLGB", ["motors_small"], 60, 44),
    ("delmar", "Delmar Motores", "MX", "REG-MX-NLE", None, ["motors_large", "motors_small"], 45, 25),
    ("coldstream", "ColdStream Components", "US", "REG-US-MI", None, ["ice_water"], 30, 18),
    ("sealtech", "Sealtech Gaskets", "US", "REG-US-OH", None, ["gaskets"], 30, 12),
    ("clearline", "Clearline Glass", "US", "REG-US-PA", None, ["glass"], 30, 14),
    ("eurotherm", "Eurotherm Ceramic Glass GmbH", "DE", "REG-DE", "USSAV", ["ceramic_glass"], 60, 28),
    ("midwest", "Midwest Molding Inc", "US", "REG-US-IN", None, ["molding"], 30, 20),
    ("mtyplast", "Plasticos Monterrey", "MX", "REG-MX-NLE", None, ["molding_mx", "molding"], 45, 24),
    ("hardline", "Hardline Hardware Co", "CN", "REG-CN-GD", "USLGB", ["hardware", "fasteners"], 60, 41),
    ("bluegrass", "Bluegrass Metal Stamping", "US", "REG-US-KY", None, ["stamping"], 30, 16),
    ("haiphong", "Hai Phong Steel Components", "VN", "REG-VN", "USLGB", ["stamping_vn"], 60, 46),
    ("steelcraft", "Steelcraft Tambores", "MX", "REG-MX-COA", None, ["drums"], 45, 27),
    ("precision", "Precision Bearing KK", "JP", "REG-JP", "USLGB", ["bearings"], 60, 20),
    ("flexdrive", "Flexdrive Parts", "US", "REG-US-OH", None, ["drive_parts"], 30, 12),
    ("aquapump", "AquaPump Systems", "CN", "REG-CN-ZJ", "USLGB", ["pumps"], 60, 39),
    ("thermacore", "Thermacore Elements", "US", "REG-US-IL", None, ["heating"], 30, 15),
    ("flameline", "Flameline Gas Components", "US", "REG-US-TN", None, ["gas"], 30, 17),
    ("castiron", "Castiron Works Pvt Ltd", "IN", "REG-IN", "USSAV", ["castings"], 60, 34),
    ("inductech", "Ningbo Induction Tech", "CN", "REG-CN-ZJ", "USLGB", ["induction"], 60, 43),
    ("sensorix", "Sensorix Controls", "US", "REG-US-MN", None, ["sensors"], 30, 14),
    ("greatlakes", "Great Lakes Steel Service", "US", "REG-US-OH", None, ["coil_crs", "coil_ss"], 30, 18),
    ("vinacoil", "Vina Coil Processing JSC", "VN", "REG-VN", "USLGB", ["coil_crs"], 60, 47),
    ("polychem", "Polychem Insulation Systems", "US", "REG-US-TX", None, ["foam"], 30, 15),
    ("visionex", "Visionex Display Technology", "CN", "REG-CN-GD", "USLGB", ["displays"], 60, 42),
    ("carolina", "Carolina Wire Harness", "US", "REG-US-NC", None, ["harness"], 30, 16),
    ("termicos", "Termicos del Norte", "MX", "REG-MX-NLE", None, ["heating"], 45, 23),
    ("hydra", "Hydra Valvole Srl", "IT", "REG-IT", "USSAV", ["pumps", "ice_water"], 60, 26),
    ("lonestar", "Lone Star Packaging", "US", "REG-US-TX", None, ["packaging"], 30, 9),
]
# Shares when a category has more than one supplier (first listed gets the first share)
CATEGORY_SHARES = {
    "boards_cook": {"cascade": 0.6, "pacrim": 0.4},
    "wifi": {"nexa": 0.7, "cascade": 0.3},
    "compressors": {"arcwell": 0.7, "kinsei": 0.3},
    "coil_crs": {"greatlakes": 0.7, "vinacoil": 0.3},
    "displays": {"brightpanel": 0.6, "visionex": 0.4},
    "harness": {"harness": 0.7, "carolina": 0.3},
    "motors_small": {"ningbo_motor": 0.6, "delmar": 0.4},
    "molding": {"midwest": 0.7, "mtyplast": 0.3},
    "heating": {"thermacore": 0.7, "termicos": 0.3},
    "hardware": {"hardline": 0.6, "allied": 0.4},
    "sensors": {"sensorix": 0.7, "cascade": 0.3},
    "pumps": {"aquapump": 0.6, "hydra": 0.4},
    "ice_water": {"coldstream": 0.7, "hydra": 0.3},
    "packaging": {"southern": 0.6, "lonestar": 0.4},
    "fasteners": {"allied": 0.7, "hardline": 0.3},
}
SINGLE_SOURCED_COMPONENT = "CB-MAIN"
SINGLE_SOURCE_SUPPLIER = "lumen"

# Tier-2 suppliers: (key, name, country, region_id, feeds [(tier1_key, item_code)])
TIER2_SUPPLIERS = [
    ("formosa", "Formosa Microdevices Corp", "TW", "REG-TW", [("lumen", "CB-MAIN")]),
    ("taiyo", "Taiyo Semiconductor KK", "JP", "REG-JP", [("cascade", "CB-COOK"), ("nexa", "WIFI-MOD")]),
    ("pearlriver", "Pearl River Polymers Ltd", "CN", "REG-CN-GD", [("midwest", "LINER-FD"), ("mtyplast", "TUB-PP")]),
    ("goldenbay", "Golden Bay Resins Co", "CN", "REG-CN-GD", [("midwest", "LINER-STD"), ("mtyplast", "BLOWER-WHEEL")]),
    ("southcoast", "Southcoast Steel Strip Co", "CN", "REG-CN-GD", [("steelcraft", "DRUM-SS-FL"), ("hardline", "HINGE-SET"), ("greatlakes", "RM-SS-COIL")]),
    ("andes", "Andes Copper Tube SpA", "CL", "REG-CL", [("heatflow", "COIL-COND")]),
    ("gulfpoly", "Gulf Coast Polymers LLC", "US", "REG-US-TX", [("mtyplast", "TUB-PP")]),
    ("rhine", "Rhine Magnet Wire GmbH", "DE", "REG-DE", [("delmar", "MOTOR-DD")]),
]
# Parent companies (only known from the external business-information feed)
# (key, name, country, region_id, children)
PARENTS = [
    ("meridian", "Meridian Industrial Holdings Ltd", "HK", "REG-HK", ["pearlriver", "goldenbay", "southcoast"]),
    ("lumen_hold", "Lumen Holdings Corp", "TW", "REG-TW", ["lumen"]),
    ("arcwell_group", "Arcwell Group SA", "BR", "REG-BR", ["arcwell"]),
]
SHARED_PARENT = "meridian"

# Suppliers that appear twice in the ERP vendor master (planted duplicates):
# key -> the name variant used for the duplicate record, and share of volume moved to it
ERP_DUPLICATE_VENDORS = {
    "lumen": ("LUMEN CONTROLS LIMITED", 0.4),
    "harness": ("Harness Works Mexico SA", 0.0),
    "midwest": ("MIDWEST MOLDING INCORPORATED", 0.0),
    "aquapump": ("Aqua Pump Systems Co.", 0.0),
}
# (supplier_key, item_code, days the procurement sheet's quoted lead time differs from the ERP)
LEAD_TIME_CONFLICTS = [
    ("lumen", "CB-MAIN", 14),
    ("hardline", "HINGE-SET", 13),
    ("haiphong", "CAB-LAU", 5),
    ("kinsei", "COMP-STD", 2),
    ("aquapump", "PUMP-DRAIN", 6),
]

# ---------------------------------------------------------------- customers
CHANNELS = [("10", "Big Box Retail"), ("20", "Dealer"), ("30", "Builder"), ("40", "E-Commerce")]
# Key-account parents: (key, name, ship-to regions [(suffix, city, state)])
KEY_ACCOUNTS = [
    ("homestead", "Homestead Depot", [("Southeast", "Atlanta", "GA"), ("Central", "Chicago", "IL"), ("West", "Phoenix", "AZ")]),
    ("brightline", "Brightline Home Stores", [("East", "Charlotte", "NC"), ("Central", "Dallas", "TX"), ("West", "Sacramento", "CA")]),
    ("valuemart", "Valuemart Superstores", [("East", "Philadelphia", "PA"), ("South", "Houston", "TX"), ("Midwest", "Columbus", "OH")]),
    ("costway", "Costway Warehouse Club", [("East", "Edison", "NJ"), ("Central", "St. Louis", "MO"), ("West", "Seattle", "WA")]),
    ("galaxy", "Appliance Galaxy", [("Southeast", "Orlando", "FL"), ("Northeast", "Boston", "MA"), ("Mountain", "Denver", "CO")]),
]
BIASED_ACCOUNT = "brightline"
SALES_INPUT_BIAS = 0.15
ECOM_ACCOUNTS = [
    ("ShopDirect Marketplace", "Seattle", "WA"),
    ("HomeGoods Online", "Columbus", "OH"),
    ("Appliance Express Online", "Atlanta", "GA"),
    ("NestCart", "Austin", "TX"),
    ("Kitchen & Laundry Outlet Online", "Newark", "NJ"),
    ("Halvern Direct", "Jackson", "TN"),
]
DEALER_PREFIXES = ["Smith's", "Main Street", "Hometown", "Riverside", "Valley", "Lakeside", "Summit", "Heritage",
                   "Pioneer", "Cornerstone", "Liberty", "Eagle", "Northside", "Bayside", "Prairie", "Keystone",
                   "Blue Ridge", "Sunbelt", "Cardinal", "Granite"]
DEALER_SUFFIXES = ["Appliance", "Appliance & TV", "Home Appliance Center", "Appliance Mart", "Appliance Gallery"]
DEALER_CITIES = [("Knoxville", "TN"), ("Nashville", "TN"), ("Birmingham", "AL"), ("Charleston", "SC"),
                 ("Raleigh", "NC"), ("Tampa", "FL"), ("Jacksonville", "FL"), ("Austin", "TX"), ("San Antonio", "TX"),
                 ("Lubbock", "TX"), ("Flagstaff", "AZ"), ("Tucson", "AZ"), ("Fresno", "CA"), ("San Diego", "CA"),
                 ("Portland", "OR"), ("Spokane", "WA"), ("Eugene", "OR"), ("Colorado Springs", "CO"), ("Springfield", "MO"),
                 ("Kansas City", "MO"), ("Milwaukee", "WI"), ("Madison", "WI"), ("Grand Rapids", "MI"),
                 ("Detroit", "MI"), ("Cleveland", "OH"), ("Cincinnati", "OH"), ("Indianapolis", "IN"),
                 ("Louisville", "KY"), ("Pittsburgh", "PA"), ("Buffalo", "NY"), ("Albany", "NY"), ("Worcester", "MA"),
                 ("Richmond", "VA"), ("Norfolk", "VA"), ("Baton Rouge", "LA"), ("Minneapolis", "MN")]
BUILDER_NAMES = ["Summit Homes", "Lakeside Builders", "Crestview Communities", "Oakmont Homebuilders",
                 "Redstone Residential", "Meadowbrook Homes", "Harborview Development", "Stonegate Builders",
                 "Willow Creek Homes", "Ironwood Residential", "Silverline Homes", "Brookfield Village Builders",
                 "Canyon Ridge Homes", "Evergreen Living", "Northstar Homes", "Bluebonnet Builders",
                 "Coastal Living Homes", "Sagebrush Communities", "Magnolia Residential", "Timberline Homes",
                 "Prairie Wind Builders", "Highland Park Homes", "Copperfield Communities", "Tidewater Homes",
                 "Aspen Grove Builders"]
# CRM accounts entered twice (planted duplicates): (customer_name, duplicate name variant)
CRM_DUPLICATE_ACCOUNTS = [
    ("Riverside Appliance & TV", "Riverside Appliance and TV"),
    ("Summit Homes", "Summit Homes LLC"),
    ("NestCart", "Nestcart Inc."),
]

# ---------------------------------------------------------------- people, agents, policies
PERSONS = [
    ("PER-001", "Dana Whitfield", "VP Supply Chain", "Supply chain"),
    ("PER-002", "Marcus Chen", "CFO", "Finance"),
    ("PER-003", "Priya Raman", "FP&A manager", "Finance"),
    ("PER-004", "Luis Ortega", "Demand planner", "Demand planning"),
    ("PER-005", "Hannah Brooks", "Supply / master planner", "Supply chain"),
    ("PER-006", "Omar Haddad", "Category buyer, electronics", "Procurement"),
    ("PER-007", "Grace Kim", "Chief Commercial Officer", "Sales"),
    ("PER-008", "Ethan Novak", "Data steward", "IT / data"),
    ("PER-009", "Rachel Stein", "IBP process owner", "Strategy"),
]

AGENTS = [
    ("AGT-ORCH", "IBP orchestrator", "orchestrator", "All steps", "L1"),
    ("AGT-DEMAND", "Demand review agent", "process", "Demand review", "L1"),
    ("AGT-SUPPLY", "Supply review agent", "process", "Supply review", "L1"),
    ("AGT-FIN", "Financial reconciliation agent", "process", "Financial reconciliation", "L1"),
    ("AGT-CT", "Control tower agent", "task", "Supply review", "L2"),
    ("AGT-INV", "Inventory rebalancing agent", "task", "Supply review", "L3"),
    ("AGT-MDM", "Master data agent", "task", "Data foundation", "L3"),
    ("AGT-SENSE", "Demand sensing agent", "task", "Demand review", "L1"),
]
POLICIES = [
    ("POL-EXPEDITE", "Expedite spend above the threshold needs approval by the VP Supply Chain", 25000.0, "USD", "L2", ["AGT-CT"]),
    ("POL-REBAL", "Inventory transfers between distribution centers up to the threshold run automatically", 50000.0, "USD", "L3", ["AGT-INV"]),
    ("POL-MDM", "Master data merges run automatically at or above the match-confidence threshold", 0.97, "confidence", "L3", ["AGT-MDM"]),
    ("POL-FCST", "Forecast changes are recommendations only; planners decide", 0.0, "none", "L1", ["AGT-SENSE", "AGT-DEMAND"]),
    ("POL-PRICE", "Price changes are proposals for the Chief Commercial Officer and CFO", 0.0, "none", "L1", ["AGT-FIN"]),
]

# ---------------------------------------------------------------- finance
# (id, name, line_type, sign_into_parent, is_subtotal, sort, parent, gl_accounts)
PNL_LINES = [
    ("PNL-REV", "Net revenue", "revenue", 1, False, 10, "PNL-GM", ["400100", "400200", "409000"]),
    ("PNL-COGS-MAT", "Material", "cogs_material", 1, False, 20, "PNL-COGS", ["500100", "500150"]),
    ("PNL-COGS-LAB", "Direct labor", "cogs_labor", 1, False, 30, "PNL-COGS", ["510100"]),
    ("PNL-COGS-OH", "Manufacturing overhead", "cogs_overhead", 1, False, 40, "PNL-COGS", ["520100", "520200"]),
    ("PNL-FREIGHT", "Freight", "freight", 1, False, 50, "PNL-COGS", ["530100", "530900"]),
    ("PNL-TARIFF", "Duties and tariffs", "tariff_duty", 1, False, 60, "PNL-COGS", ["540100"]),
    ("PNL-COGS", "Cost of goods sold", "subtotal", -1, True, 70, "PNL-GM", []),
    ("PNL-GM", "Gross margin", "subtotal", 1, True, 80, "PNL-EBITDA", []),
    ("PNL-SGA", "SG&A", "sga", -1, False, 90, "PNL-EBITDA", ["600100", "610100", "620100"]),
    ("PNL-EBITDA", "EBITDA", "subtotal", 1, True, 100, None, []),
]
LABOR_PER_UNIT = {"1010": 38.0, "1020": 22.0, "1030": 26.0, "1040": 18.0}
OVERHEAD_PER_UNIT = {"1010": 46.0, "1020": 30.0, "1030": 33.0, "1040": 0.0}
SGA_PER_MONTH = {"PF-REF": 4_100_000.0, "PF-LAU": 3_300_000.0, "PF-COOK": 2_500_000.0}
FX = {"USD": 1.0, "MXN": 0.055, "CNY": 0.138, "TWD": 0.031, "JPY": 0.0067, "KRW": 0.00072, "EUR": 1.08,
      "BRL": 0.18, "INR": 0.012, "VND": 0.000040, "THB": 0.028}
SUPPLIER_CURRENCY = {"US": "USD", "MX": "USD", "CN": "USD", "TW": "USD", "KR": "USD", "JP": "JPY", "DE": "EUR",
                     "BR": "USD", "IN": "USD", "VN": "USD", "TH": "USD", "CL": "USD", "HK": "USD"}
