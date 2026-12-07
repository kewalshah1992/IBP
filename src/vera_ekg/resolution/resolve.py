"""Build the master data crosswalks from silver.

Outputs (written to the silver namespace by the lakehouse build):
  mdm__supplier_xref      every supplier record or name in any system -> supplier master ID
  mdm__customer_xref      every customer record or name in any system -> customer master ID
  mdm__review_queue       matches below the auto-merge threshold, with the steward's decision if any
  mdm__lead_time_conflicts quoted lead times that disagree with the ERP

Master IDs follow spec/sources.yaml: suppliers SUP-{surviving ERP vendor number} (the oldest record of a
merged group) or SUP-X{registry ID}; customers CUS-{ERP customer number}.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import yaml

from ..ontology import REPO_ROOT
from .matching import CHANNEL_WORDS, CONFIDENCE, Match, best_match, normalize

DECISIONS = REPO_ROOT / "spec" / "steward_decisions.yaml"
REVIEW_FLOOR = 0.85  # below this, a candidate is not worth a steward's time


class Resolver:
    def __init__(self, con: duckdb.DuckDBPyConnection, decisions_path: Path = DECISIONS):
        self.con = con
        self.threshold = float(con.execute(
            "SELECT threshold_value FROM silver.vera_app__policy WHERE id = 'POL-MDM'").fetchone()[0])
        raw = yaml.safe_load(decisions_path.read_text(encoding="utf-8")) if decisions_path.exists() else {}
        self.decisions = {(d["entity"], d["system"], str(d["source_key"])): d for d in (raw or {}).get("decisions", [])}
        self.queue: list[dict] = []

    def df(self, sql: str) -> pd.DataFrame:
        """Query silver; missing values become None (NaN is truthy and would match other missing values)."""
        d = self.con.execute(sql).df().astype(object)
        return d.where(d.notna(), None)

    def decide(self, entity: str, system: str, key: str, name: str, m: Match) -> tuple[str | None, str, float, str]:
        """Apply the threshold and any steward decision. Returns (master_id, method, confidence, status)."""
        d = self.decisions.get((entity, system, str(key)))
        if d and d["decision"] == "approve":
            self.queue.append(self._q(entity, system, key, name, m, "approved", d))
            return d["master_id"], m.method or "steward", CONFIDENCE["steward"], "steward_approved"
        if d and d["decision"] == "reject":
            self.queue.append(self._q(entity, system, key, name, m, "rejected", d))
            return None, m.method or "", m.confidence, "steward_rejected"
        if m.master_id and m.confidence >= self.threshold:
            return m.master_id, m.method, m.confidence, "auto"
        if m.master_id and m.confidence >= REVIEW_FLOOR:
            self.queue.append(self._q(entity, system, key, name, m, "pending", None))
        return None, m.method or "", m.confidence, "unresolved"

    @staticmethod
    def _q(entity, system, key, name, m: Match, decision, d) -> dict:
        return dict(entity=entity, system=system, source_key=str(key), source_name=name, candidate_master_id=m.master_id,
                    candidate_name=m.candidate_name, method=m.method, confidence=m.confidence, decision=decision,
                    decided_by=(d or {}).get("decided_by"))

    # ------------------------------------------------------------------ suppliers
    def suppliers(self) -> pd.DataFrame:
        v = self.df("SELECT vendor_number, name, country_code, tax_id, created_on FROM silver.erp__lfa1")
        parent = {n: n for n in v.vendor_number}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        how: dict[int, tuple[str, float, str]] = {}
        rows = list(v.itertuples())
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if a.country_code != b.country_code:
                    continue
                if a.tax_id and a.tax_id == b.tax_id:
                    m = Match(f"V{a.vendor_number}", "tax_id", 1.0, a.name)
                else:
                    m = best_match(b.name, {f"V{a.vendor_number}": [a.name]})
                if not m.master_id:
                    continue
                key = str(b.vendor_number)
                mid, method, conf, status = self.decide("supplier", "erp", key, b.name, m)
                if mid:
                    parent[find(b.vendor_number)] = find(a.vendor_number)
                    how[b.vendor_number] = (method, conf, status)
        clusters: dict[int, list] = {}
        for r in rows:
            clusters.setdefault(find(r.vendor_number), []).append(r)
        xref = []
        master_names: dict[str, list[str]] = {}
        for members in clusters.values():
            survivor = sorted(members, key=lambda r: (r.created_on, r.vendor_number))[0]
            mid = f"SUP-{survivor.vendor_number}"
            master_names[mid] = [survivor.name] + [r.name for r in members if r is not survivor]
            for r in members:
                method, conf, status = ("system_of_record", 1.0, "survivor") if r is survivor else how.get(
                    r.vendor_number, ("merged", 1.0, "auto"))
                xref.append(dict(system="erp", source_key=str(r.vendor_number), source_name=r.name, master_id=mid,
                                 method=method, confidence=conf, status=status))
        by_vendor = {int(x["source_key"]): x["master_id"] for x in xref}
        tax_master = {r.tax_id: by_vendor[r.vendor_number] for r in rows if r.tax_id}

        # business registry: ERP vendors by tax ID, everyone else keeps a registry-based master ID
        reg = self.df("SELECT registry_id, legal_name, country_code, tax_id FROM silver.external__business_registry")
        registry_only: dict[str, list[str]] = {}
        registry_country: dict[str, str] = {}
        for r in reg.itertuples():
            if r.tax_id and r.tax_id in tax_master:
                xref.append(dict(system="registry", source_key=r.registry_id, source_name=r.legal_name,
                                 master_id=tax_master[r.tax_id], method="tax_id", confidence=1.0, status="auto"))
            else:
                mid = f"SUP-X{r.registry_id}"
                registry_only[mid] = [r.legal_name]
                registry_country[mid] = r.country_code
                xref.append(dict(system="registry", source_key=r.registry_id, source_name=r.legal_name, master_id=mid,
                                 method="system_of_record", confidence=1.0, status="survivor"))

        # names typed in the procurement sheets
        names = self.df("SELECT DISTINCT supplier_name AS name FROM silver.planning_sheet__supplier_lead_times "
                        "UNION SELECT DISTINCT tier1_supplier_name FROM silver.planning_sheet__sub_tier_suppliers")
        for n in sorted(names.name):
            m = best_match(n, master_names)
            mid, method, conf, status = self.decide("supplier", "planning_sheet", n, n, m)
            xref.append(dict(system="planning_sheet", source_key=n, source_name=n, master_id=mid, method=method,
                             confidence=conf, status=status))
        tier2 = self.df("SELECT DISTINCT tier2_supplier_name AS name, tier2_country AS country "
                        "FROM silver.planning_sheet__sub_tier_suppliers")
        for r in tier2.itertuples():
            cands = {mid: ns for mid, ns in registry_only.items() if registry_country[mid] == r.country}
            m = best_match(r.name, cands)
            key = f"tier2:{r.name}"
            mid, method, conf, status = self.decide("supplier", "planning_sheet", key, r.name, m)
            xref.append(dict(system="planning_sheet", source_key=key, source_name=r.name, master_id=mid, method=method,
                             confidence=conf, status=status))
        return pd.DataFrame(xref)

    # ------------------------------------------------------------------ customers
    def customers(self) -> pd.DataFrame:
        k = self.df("SELECT customer_number, name, city, state, crm_id FROM silver.erp__kna1")
        a = self.df("SELECT crm_id, name, city, state, erp_customer_number FROM silver.crm__account")
        known = set(k.customer_number)
        by_crm = {r.crm_id: r.customer_number for r in k.itertuples() if r.crm_id}
        xref = [dict(system="erp", source_key=str(r.customer_number), source_name=r.name,
                     master_id=f"CUS-{r.customer_number}", method="system_of_record", confidence=1.0, status="survivor")
                for r in k.itertuples()]
        linked: dict[str, list[str]] = {f"CUS-{r.customer_number}": [r.name] for r in k.itertuples()}
        pending = []
        for r in a.itertuples():
            if r.crm_id in by_crm:
                mid, method = f"CUS-{by_crm[r.crm_id]}", "xref"
            elif r.erp_customer_number is not None and int(r.erp_customer_number) in known:
                mid, method = f"CUS-{int(r.erp_customer_number)}", "xref"
            else:
                pending.append(r)
                continue
            linked[mid].insert(0, r.name)
            xref.append(dict(system="crm", source_key=r.crm_id, source_name=r.name, master_id=mid, method=method,
                             confidence=1.0, status="auto"))
        for r in pending:  # no cross-reference: match by name among ERP customers in the same state
            cands = {f"CUS-{c.customer_number}": linked[f"CUS-{c.customer_number}"] for c in k.itertuples()
                     if c.state == r.state}
            m = best_match(r.name, cands)
            mid, method, conf, status = self.decide("customer", "crm", r.crm_id, r.name, m)
            xref.append(dict(system="crm", source_key=r.crm_id, source_name=r.name, master_id=mid, method=method,
                             confidence=conf, status=status))
            if mid:
                linked[mid].append(r.name)
        # names typed in planning sheets and retailer feeds
        names = self.df("""
            SELECT DISTINCT 'planning_sheet' AS system, account_name AS name FROM silver.planning_sheet__sales_forecast_input
            UNION SELECT DISTINCT 'planning_sheet', account_name FROM silver.planning_sheet__consensus_history
            UNION SELECT DISTINCT 'retail_pos', location_name FROM silver.external__retail_pos""")
        for r in names.sort_values(["system", "name"]).itertuples():
            m = best_match(r.name, linked, noise=CHANNEL_WORDS)
            mid, method, conf, status = self.decide("customer", r.system, r.name, r.name, m)
            xref.append(dict(system=r.system, source_key=r.name, source_name=r.name, master_id=mid, method=method,
                             confidence=conf, status=status))
        return pd.DataFrame(xref)

    # ------------------------------------------------------------------ data quality
    def lead_time_conflicts(self, supplier_xref: pd.DataFrame) -> pd.DataFrame:
        self.con.register("_sx", supplier_xref)
        return self.df("""
            SELECT x.master_id AS supplier_id, 'ITM-' || CAST(m.material_number AS VARCHAR) AS item_id,
                   l.supplier_name AS sheet_supplier_name, max(p.lead_time_days) AS erp_lead_time_days,
                   l.quoted_lead_time_days AS sheet_lead_time_days
            FROM silver.planning_sheet__supplier_lead_times l
            JOIN _sx x ON x.system = 'planning_sheet' AND x.source_key = l.supplier_name
            JOIN silver.erp__mara m ON m.model_code = l.model_code
            JOIN _sx v ON v.system = 'erp' AND v.master_id = x.master_id
            JOIN silver.erp__purchasing_info_record p
              ON CAST(p.vendor_number AS VARCHAR) = v.source_key AND p.material_number = m.material_number AND p.quota_share > 0
            GROUP BY ALL
            HAVING max(p.lead_time_days) <> l.quoted_lead_time_days""")

    def run(self) -> dict[str, pd.DataFrame]:
        sx = self.suppliers()
        cx = self.customers()
        lt = self.lead_time_conflicts(sx)
        cols = ["entity", "system", "source_key", "source_name", "candidate_master_id", "candidate_name", "method",
                "confidence", "decision", "decided_by"]
        queue = pd.DataFrame(self.queue, columns=cols)
        return dict(mdm__supplier_xref=sx, mdm__customer_xref=cx, mdm__review_queue=queue, mdm__lead_time_conflicts=lt)


_ = normalize
