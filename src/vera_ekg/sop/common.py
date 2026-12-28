"""Shared constants, calendar and helpers for the S&OP demo data (Ostrand Home, a fictional small-appliance maker)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

COMPANY = "Ostrand Home"
SEED = 20270104
AS_OF = date(2027, 1, 4)  # Monday of 2027-W01: the data snapshot the demo opens on (pilot start)
HIST_WEEKS = 52  # weekly history before AS_OF
FWD_WEEKS = 78  # 18 months of forward horizon
FIRM_WEEKS = 2  # the nominal two-week firm production window
TARGET_ANNUAL_UNITS = 8_600_000  # active SKUs, all regions
EMAIL_DOMAIN = "ostrand.example"  # reserved example domain, never a real mailbox

# Six planning regions. Each runs on one of four regional ERPs (EU and UK share one, AP and ME share one).
REGIONS = {
    "NA": dict(
        name="North America",
        home=True,
        erp="ERP-NA",
        volt="120V 60Hz",
        plug="A/B",
        cert="UL/ETL",
        cur="USD",
        share=0.42,
        countries=[("US", "United States"), ("CA", "Canada")],
    ),
    "LA": dict(
        name="Latin America",
        home=False,
        erp="ERP-LA",
        volt="127V 60Hz",
        plug="A/B",
        cert="NOM",
        cur="MXN",
        share=0.10,
        countries=[("MX", "Mexico"), ("CO", "Colombia"), ("CL", "Chile")],
    ),
    "EU": dict(
        name="Europe",
        home=False,
        erp="ERP-EU",
        volt="230V 50Hz",
        plug="C/F",
        cert="CE",
        cur="EUR",
        share=0.22,
        countries=[("DE", "Germany"), ("FR", "France"), ("IT", "Italy"), ("ES", "Spain"), ("NL", "Netherlands"), ("PL", "Poland")],
    ),
    "UK": dict(
        name="UK and Ireland",
        home=False,
        erp="ERP-EU",
        volt="230V 50Hz",
        plug="G",
        cert="UKCA",
        cur="GBP",
        share=0.08,
        countries=[("GB", "United Kingdom"), ("IE", "Ireland")],
    ),
    "AP": dict(
        name="Asia Pacific",
        home=False,
        erp="ERP-AP",
        volt="230V 50Hz",
        plug="I",
        cert="RCM",
        cur="AUD",
        share=0.11,
        countries=[("AU", "Australia"), ("NZ", "New Zealand")],
    ),
    "ME": dict(
        name="Middle East and Africa",
        home=False,
        erp="ERP-AP",
        volt="230V 50Hz",
        plug="G",
        cert="G-Mark",
        cur="AED",
        share=0.07,
        countries=[("AE", "United Arab Emirates"), ("SA", "Saudi Arabia"), ("ZA", "South Africa")],
    ),
}
REGION_IDS = list(REGIONS)
PILOT_REGIONS = ["NA", "EU"]  # the home region and one export region served by contract manufacturers
ERPS = {
    "ERP-NA": dict(platform="SAP ECC 6.0", instance="PN1", regions=["NA"]),
    "ERP-LA": dict(platform="Oracle E-Business Suite 12.2", instance="LAPROD", regions=["LA"]),
    "ERP-EU": dict(platform="SAP ECC 6.0", instance="PE1", regions=["EU", "UK"]),
    "ERP-AP": dict(platform="Microsoft Dynamics 365 F&O", instance="AP-PROD", regions=["AP", "ME"]),
}
FX_TO_USD = {"USD": 1.0, "MXN": 0.055, "EUR": 1.08, "GBP": 1.27, "AUD": 0.66, "AED": 0.272}

# Product families: code, name, category, HS code, made in-house?, models, typical US list price, share of units.
FAMILIES = [
    ("AF", "Air fryers", "Kitchen electrics", "8516.60", True, 38, 99, 0.16),
    ("CM", "Drip coffee makers", "Kitchen electrics", "8516.71", True, 45, 59, 0.12),
    ("ES", "Espresso machines", "Kitchen electrics", "8516.71", False, 24, 249, 0.04),
    ("BL", "Blenders", "Kitchen electrics", "8509.40", True, 42, 69, 0.10),
    ("KT", "Electric kettles", "Kitchen electrics", "8516.79", False, 35, 39, 0.10),
    ("TS", "Toasters", "Kitchen electrics", "8516.72", False, 35, 45, 0.09),
    ("FP", "Food processors", "Kitchen electrics", "8509.40", True, 24, 99, 0.05),
    ("SM", "Stand mixers", "Kitchen electrics", "8509.40", True, 18, 279, 0.03),
    ("HM", "Hand mixers", "Kitchen electrics", "8509.40", True, 25, 35, 0.06),
    ("SC", "Slow cookers", "Kitchen electrics", "8516.60", False, 32, 49, 0.08),
    ("IR", "Steam irons", "Garment care", "8516.40", False, 32, 39, 0.09),
    ("HD", "Hair dryers", "Personal care", "8516.31", False, 28, 45, 0.08),
]
FAMILY = {f[0]: dict(name=f[1], category=f[2], hs=f[3], make=f[4], models=f[5], price=f[6], share=f[7]) for f in FAMILIES}
LINES_PER_FAMILY = {"AF": 5, "CM": 4, "BL": 4, "FP": 2, "SM": 2, "HM": 3}  # 20 assembly lines
COLORS = [("BK", "Black"), ("WH", "White"), ("SS", "Stainless"), ("RD", "Red"), ("SG", "Sage")]


# ---------------------------------------------------------------------------------------------- calendar
def monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def week_id(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def month_id(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


WEEKS = [AS_OF + timedelta(weeks=k) for k in range(-HIST_WEEKS, FWD_WEEKS)]  # Mondays
HIST = [w for w in WEEKS if w < AS_OF]
FWD = [w for w in WEEKS if w >= AS_OF]
FIRM_END = AS_OF + timedelta(weeks=FIRM_WEEKS, days=-1)  # last day of the firm window (Sunday 2027-01-17)


def season(d: date) -> float:
    """Relative weekly demand for small appliances: holiday peak, January dip, gifting events."""
    w = d.isocalendar()[1]
    f = 1.0
    if 45 <= w <= 48:
        f = 1.9 if w >= 47 else 1.45  # Black Friday and Cyber Monday build
    elif 49 <= w <= 51:
        f = 1.5
    elif w in (52, 53, 1, 2):
        f = 0.8
    elif 3 <= w <= 9:
        f = 0.78
    elif 17 <= w <= 19:
        f = 1.12  # Mother's Day
    elif 23 <= w <= 25:
        f = 1.06  # Father's Day, weddings
    elif 31 <= w <= 36:
        f = 1.05  # back to school
    return f


_SEASON_MEAN = float(np.mean([season(date(2026, 1, 5) + timedelta(weeks=k)) for k in range(52)]))


def season_n(d: date) -> float:
    return season(d) / _SEASON_MEAN


# ---------------------------------------------------------------------------------------------- the generator state
@dataclass
class Gen:
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(SEED))
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    # Working data shared between builders; not written out.
    work: dict = field(default_factory=dict)
    stories: dict = field(default_factory=dict)

    def put(self, name: str, df: pd.DataFrame) -> pd.DataFrame:
        self.tables[name] = df.reset_index(drop=True)
        return self.tables[name]


def erp_key(erp: str, kind: str, n: int) -> str:
    """A local key in each ERP's own style, so the four regional systems look different."""
    if erp in ("ERP-NA", "ERP-EU"):  # SAP: zero-padded numbers, different ranges per instance
        base = {"material": 40_000_000, "customer": 1_000_000, "vendor": 100_000, "plant": 1000}[kind]
        base += 5_000_000 if erp == "ERP-EU" and kind == "material" else 0
        base += 500_000 if erp == "ERP-EU" and kind == "customer" else 0
        base += 50_000 if erp == "ERP-EU" and kind == "vendor" else 0
        width = {"material": 18, "customer": 10, "vendor": 10, "plant": 4}[kind]
        return str(base + n).zfill(width)
    if erp == "ERP-LA":  # Oracle EBS: prefixed segments
        return {"material": "OST-", "customer": "CUST-", "vendor": "SUPP-", "plant": "ORG-"}[kind] + str(10000 + n)
    return {"material": "ITM", "customer": "C", "vendor": "V", "plant": "WH"}[kind] + str(n).zfill(6)  # D365


def round_to(x, m):
    m = np.maximum(np.asarray(m, dtype=float), 1)
    return (np.round(np.asarray(x, dtype=float) / m) * m).astype(int)
