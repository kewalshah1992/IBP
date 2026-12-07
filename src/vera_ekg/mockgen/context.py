"""Shared state for building the canonical truth.

The truth is the clean, resolved, ontology-shaped version of Halvern's data,
keyed by master IDs. Source-system tables are rendered from it (with each
system's own keys and quirks), and later phases are tested against it.

Master IDs follow deterministic minting rules from each entity's system of
record, so entity resolution can reproduce them exactly (see spec/sources.yaml).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

SEED = 20261206


def sfdc_id(prefix: str, n: int) -> str:
    """Salesforce-style 18-character record ID (fictional)."""
    h = hashlib.sha1(f"{prefix}{n}".encode()).hexdigest().upper()
    return f"{prefix}{h[:12]}{n % 1000:03d}"[:18].ljust(18, "A")


def item_id(matnr: int) -> str:
    return f"ITM-{matnr}"


def supplier_id(lifnr: int) -> str:
    return f"SUP-{lifnr}"


def ext_supplier_id(duns: str) -> str:
    return f"SUP-X{duns}"


def customer_id(kunnr: int) -> str:
    return f"CUS-{kunnr}"


def site_id(code: str) -> str:
    return f"SITE-{code}"


def resource_id(arbpl: str) -> str:
    return f"RES-{arbpl}"


def channel_id(vtweg: str) -> str:
    return f"CH-{vtweg}"


@dataclass
class Context:
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(SEED))
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    # lookups filled while building
    item_by_code: dict[str, dict] = field(default_factory=dict)  # code -> item row (incl. matnr, family)
    supplier_by_key: dict[str, dict] = field(default_factory=dict)  # key -> supplier info
    customer_by_key: dict[str, dict] = field(default_factory=dict)
    leaf_customers: list[dict] = field(default_factory=list)
    assortment: pd.DataFrame | None = None  # leaf customer x item pairs with base rate
    bom: dict[str, list[tuple[str, float]]] = field(default_factory=dict)  # code -> [(component code, qty)]
    exploded: dict[str, dict[str, float]] = field(default_factory=dict)  # FG code -> {purchased code: qty}
    supplies: list[dict] = field(default_factory=list)  # (supplier key, item code, share, price, lead time ...)
    arrays: dict[str, object] = field(default_factory=dict)  # demand arrays, plans, etc.
    stories: dict[str, object] = field(default_factory=dict)  # facts needed by the answer key

    def put(self, name: str, rows) -> pd.DataFrame:
        df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
        self.tables[name] = df
        return df

    def add(self, name: str, rows) -> None:
        df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
        if name in self.tables:
            self.tables[name] = pd.concat([self.tables[name], df], ignore_index=True)
        else:
            self.tables[name] = df
