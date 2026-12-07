"""EKG: find_entity, get_entity, traverse, list_metrics, get_metrics, explain_change."""

from __future__ import annotations

import re
from functools import cached_property

import duckdb
import yaml
from rapidfuzz import fuzz, process

from ..graph import connect
from ..graph.spec import spec
from ..lakehouse.catalog import expose, get_catalog
from ..ontology import REPO_ROOT, load_ontology

MACROS = REPO_ROOT / "semantic" / "macros.sql"
METRICS = REPO_ROOT / "ontology" / "metrics.yaml"
POLICY = REPO_ROOT / "spec" / "access_policy.yaml"
MAX_TRAVERSE = 2000


class AccessDenied(PermissionError):
    pass


def _rows(cur: duckdb.DuckDBPyConnection) -> list[dict]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _num(x):
    return None if x is None else float(x)


class EKG:
    def __init__(self, con: duckdb.DuckDBPyConnection, persona: str | None = None):
        self.con = con
        con.execute(MACROS.read_text(encoding="utf-8"))
        self.persona = persona
        onto = load_ontology()
        self._domain = {c.name: c.domain for c in onto.classes.values()}
        self._table = {n.name: n.table for n in spec().nodes}
        if persona is None:
            self.domains = set(self._domain.values())
        else:
            personas = yaml.safe_load(POLICY.read_text(encoding="utf-8"))["personas"]
            if persona not in personas:
                raise AccessDenied(f"unknown persona {persona!r}; known: {sorted(personas)}")
            d = personas[persona]["domains"]
            self.domains = set(self._domain.values()) if d == "all" else set(d)
        self.metrics = {m["id"]: m for m in yaml.safe_load(METRICS.read_text(encoding="utf-8"))["metrics"]}

    # ------------------------------------------------------------------ context
    @cached_property
    def as_of(self) -> dict:
        cycle, tag = self.con.execute(
            "SELECT id, data_snapshot_tag FROM graph.planning_cycle WHERE status = 'in_progress'").fetchone()
        return dict(cycle=cycle, snapshot_tag=tag)

    def _visible(self, label: str) -> bool:
        return self._domain.get(label) in self.domains

    def _visible_labels(self) -> list[str]:
        return [n for n in self._table if self._visible(n)]

    # ------------------------------------------------------------------ entities
    def find_entity(self, text: str, label: str | None = None, limit: int = 10) -> dict:
        """Find entities by ID or by name (typo-tolerant). Returns candidates with a match score from 0 to 1."""
        labels = [lb for lb in self._visible_labels() if label is None or lb == label]
        if not labels:
            return dict(query=text, matches=[], as_of=self.as_of)
        nodes = self.con.execute("SELECT id, label, name FROM graph.node WHERE label IN (SELECT unnest(?))",
                                 [labels]).fetchall()
        exact = [dict(id=i, label=lb, name=n, score=1.0) for i, lb, n in nodes if i.lower() == text.strip().lower()]
        if exact:
            return dict(query=text, matches=exact, as_of=self.as_of)
        clean = lambda s: re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())  # noqa: E731
        hits = process.extract(clean(text), {k: clean(n) for k, (_i, _lb, n) in enumerate(nodes)}, scorer=fuzz.WRatio,
                               limit=limit, score_cutoff=60)
        return dict(query=text, as_of=self.as_of, matches=[
            dict(id=nodes[k][0], label=nodes[k][1], name=nodes[k][2], score=round(score / 100, 2)) for _s, score, k in hits])

    def _label_of(self, entity_id: str) -> str:
        row = self.con.execute("SELECT label FROM graph.node WHERE id = ?", [entity_id]).fetchone()
        if row is None:
            raise KeyError(f"no entity {entity_id!r}")
        if not self._visible(row[0]):
            raise AccessDenied(f"persona {self.persona!r} cannot see {row[0]} entities")
        return row[0]

    def get_entity(self, entity_id: str) -> dict:
        """One entity with all its properties and a count of its relationships by type and direction."""
        label = self._label_of(entity_id)
        props = _rows(self.con.execute(f"SELECT * FROM graph.{self._table[label]} WHERE id = ?", [entity_id]))[0]
        rel = self.con.execute("""
            SELECT 'out' AS direction, label, target_label AS other, count(*) AS n FROM graph.edge WHERE source_id = ? GROUP BY ALL
            UNION ALL
            SELECT 'in', label, source_label, count(*) FROM graph.edge WHERE target_id = ? GROUP BY ALL
            ORDER BY 1, 2, 3""", [entity_id, entity_id]).fetchall()
        relationships = [dict(direction=d, edge=e, other=o, count=n) for d, e, o, n in rel if self._visible(o)]
        return dict(id=entity_id, label=label, properties={k: _plain(v) for k, v in props.items()},
                    relationships=relationships, as_of=self.as_of)

    def traverse(self, start_id: str, hops: int = 1, direction: str = "both", edges: list[str] | None = None,
                 labels: list[str] | None = None, limit: int = 500) -> dict:
        """Entities reachable from start_id within `hops` steps, with the first path found to each.

        direction: 'out' follows edges from source to target, 'in' the reverse, 'both' either way.
        edges: only follow these edge labels (e.g. ["SUPPLIES", "COMPONENT_OF"]).
        labels: only return entities of these types (traversal still passes through others it may see).
        """
        if direction not in ("out", "in", "both"):
            raise ValueError("direction must be 'out', 'in' or 'both'")
        hops = max(1, min(int(hops), 4))
        self._label_of(start_id)
        visible = self._visible_labels()
        seen = {start_id: dict(depth=0, path=[])}
        frontier = [start_id]
        truncated = False
        for depth in range(1, hops + 1):
            if not frontier:
                break
            parts = []
            if direction in ("out", "both"):
                parts.append("SELECT source_id AS here, target_id AS there, label, target_label AS there_label, 'out' AS dir "
                             "FROM graph.edge WHERE source_id IN (SELECT unnest($f))")
            if direction in ("in", "both"):
                parts.append("SELECT target_id, source_id, label, source_label, 'in' FROM graph.edge "
                             "WHERE target_id IN (SELECT unnest($f))")
            sql = " UNION ALL ".join(parts)
            sql = (f"SELECT * FROM ({sql}) WHERE there_label IN (SELECT unnest($v))"
                   + (" AND label IN (SELECT unnest($e))" if edges else "") + " ORDER BY here, label, there")
            params = dict(f=frontier, v=visible) | (dict(e=edges) if edges else {})
            nxt = []
            for here, there, label, there_label, d in self.con.execute(sql, params).fetchall():
                if there in seen:
                    continue
                step = f"-[{label}]->" if d == "out" else f"<-[{label}]-"
                seen[there] = dict(depth=depth, label=there_label, path=seen[here]["path"] + [step, there])
                nxt.append(there)
                if len(seen) > MAX_TRAVERSE:
                    truncated = True
                    break
            frontier = nxt
            if truncated:
                break
        found = [dict(id=k, label=v["label"], depth=v["depth"], path=[start_id] + v["path"])
                 for k, v in seen.items() if k != start_id and (labels is None or v["label"] in labels)]
        names = dict(self.con.execute("SELECT id, name FROM graph.node WHERE id IN (SELECT unnest(?))",
                                      [[f["id"] for f in found]]).fetchall()) if found else {}
        for f in found:
            f["name"] = names.get(f["id"])
        found.sort(key=lambda f: (f["depth"], f["label"], f["id"]))
        counts: dict[str, int] = {}
        for f in found:
            counts[f["label"]] = counts.get(f["label"], 0) + 1
        return dict(start=start_id, hops=hops, direction=direction, counts=counts, total=len(found),
                    truncated=truncated or len(found) > limit, entities=found[:limit], as_of=self.as_of)

    # ------------------------------------------------------------------ metrics
    def list_metrics(self) -> list[dict]:
        return [dict(id=m["id"], name=m["name"], definition=m["definition"], unit=m["unit"], direction=m["direction"],
                     dimensions=m.get("dimensions", []), available="sql" in m, missing=m.get("missing"))
                for m in self.metrics.values() if m["domain"] in self.domains]

    def _metric(self, metric_id: str) -> dict:
        m = self.metrics.get(metric_id)
        if m is None:
            raise KeyError(f"no metric {metric_id!r}")
        if m["domain"] not in self.domains:
            raise AccessDenied(f"persona {self.persona!r} cannot see {m['domain']} metrics")
        if "sql" not in m:
            raise LookupError(f"{metric_id} cannot be computed yet: {m['missing']}")
        return m

    def get_metrics(self, metric_id: str, by: list[str] | None = None, where: dict | None = None) -> dict:
        """A metric's value, optionally grouped by dimensions and filtered (a filter value may be a list)."""
        m = self._metric(metric_id)
        by, where = list(by or []), dict(where or {})
        bad = [d for d in by + list(where) if d not in m["dimensions"]]
        if bad:
            raise ValueError(f"{metric_id} has no dimension {bad}; available: {m['dimensions']}")
        if "plan_version_id" in m["dimensions"] and "plan_version_id" not in by + list(where):
            raise ValueError(f"{metric_id} needs a plan version: filter or group by plan_version_id "
                             "(a plan version ID, 'BUDGET' or 'ACTUAL')")
        value = m.get("value", "sum(num) / sum(den)")
        conds, params = [], {}
        for i, (k, v) in enumerate(where.items()):
            params[f"p{i}"] = v if isinstance(v, list) else [v]
            conds.append(f"{k} IN (SELECT unnest($p{i}))")
        sel = ", ".join(by + [f"{value} AS value", "sum(num) AS numerator", "sum(den) AS denominator"])
        sql = (f"SELECT {sel} FROM ({m['sql']}) m" + (f" WHERE {' AND '.join(conds)}" if conds else "")
               + (f" GROUP BY {', '.join(by)} ORDER BY {', '.join(by)}" if by else ""))
        rows = _rows(self.con.execute(sql, params))
        for r in rows:
            for k in ("value", "numerator", "denominator"):
                r[k] = _num(r[k])
        return dict(metric=metric_id, name=m["name"], unit=m["unit"], by=by, where=where, rows=rows,
                    lineage=self._lineage(where.get("plan_version_id")), as_of=self.as_of)

    def _lineage(self, plan_versions) -> list[dict]:
        if not plan_versions:
            return []
        ids = plan_versions if isinstance(plan_versions, list) else [plan_versions]
        return _rows(self.con.execute("""
            SELECT v.id AS plan_version, v.status, r.id AS run, r.tool_name, r.input_snapshot_tag,
                   o.target_id AS owner, s.id AS scenario
            FROM graph.plan_version v
            LEFT JOIN graph.run_produced p ON p.target_id = v.id LEFT JOIN graph.run r ON r.id = p.source_id
            LEFT JOIN graph.plan_owned_by o ON o.source_id = v.id
            LEFT JOIN graph.version_of_scenario vs ON vs.source_id = v.id LEFT JOIN graph.scenario s ON s.id = vs.target_id
            WHERE v.id IN (SELECT unnest(?)) ORDER BY v.id""", [ids]))

    # ------------------------------------------------------------------ explanations
    def explain_change(self, metric_id: str, base: str, compare: str, by: str = "product_family_id",
                       where: dict | None = None) -> dict:
        """Why a metric differs between two plan versions: the change, where it comes from, and what changed in
        the plans' scenarios (assumptions added, removed or changed, and the decisions behind them)."""
        m = self._metric(metric_id)
        if "plan_version_id" not in m["dimensions"]:
            raise ValueError(f"{metric_id} is not by plan version")
        where = {k: v for k, v in (where or {}).items() if k != "plan_version_id"}
        total = {pv: self.get_metrics(metric_id, where=where | {"plan_version_id": pv})["rows"][0] for pv in (base, compare)}
        split = {pv: {r[by]: r for r in self.get_metrics(metric_id, by=[by], where=where | {"plan_version_id": pv})["rows"]}
                 for pv in (base, compare)} if by in m["dimensions"] else {}
        contributions = []
        for key in sorted(set(split.get(base, {})) | set(split.get(compare, {}))):
            b, c = split[base].get(key), split[compare].get(key)
            contributions.append(dict(**{by: key}, base=b and b["value"], compare=c and c["value"],
                                      change=(c["value"] if c else 0) - (b["value"] if b else 0),
                                      numerator_change=(c["numerator"] if c else 0) - (b["numerator"] if b else 0),
                                      denominator_change=(c["denominator"] if c else 0) - (b["denominator"] if b else 0)))
        contributions.sort(key=lambda r: -abs(r["numerator_change"]))
        lines = []
        if m["domain"] == "finance":
            lines = _rows(self.con.execute(f"""
                SELECT pnl_line_id, sum(amount) FILTER (WHERE plan_version_id = $c) - sum(amount) FILTER (WHERE plan_version_id = $b) AS change
                FROM pnl_all() WHERE plan_version_id IN ($b, $c) {''.join(f' AND {k} IN (SELECT unnest(${k}))' for k in where)}
                GROUP BY 1 ORDER BY abs(change) DESC""", dict(b=base, c=compare) | {k: v if isinstance(v, list) else [v]
                                                                                    for k, v in where.items()}))
            for r in lines:
                r["change"] = _num(r["change"])
        return dict(metric=metric_id, name=m["name"], unit=m["unit"], base=base, compare=compare, where=where,
                    base_value=total[base]["value"], compare_value=total[compare]["value"],
                    change=_num((total[compare]["value"] or 0) - (total[base]["value"] or 0)),
                    contributions=contributions, pnl_lines=lines, drivers=self._drivers(base, compare),
                    lineage=self._lineage([base, compare]), as_of=self.as_of)

    def _drivers(self, base: str, compare: str) -> dict:
        used = _rows(self.con.execute("""
            SELECT vs.source_id AS plan_version, a.id, a.name, a.assumption_type, a.value, a.unit, a.statement,
                   list(DISTINCT ab.target_id ORDER BY ab.target_id) FILTER (WHERE ab.target_id IS NOT NULL) AS about
            FROM graph.version_of_scenario vs JOIN graph.scenario_uses u ON u.source_id = vs.target_id
            JOIN graph.assumption a ON a.id = u.target_id
            LEFT JOIN (SELECT source_id, target_id FROM graph.edge WHERE label = 'ABOUT') ab ON ab.source_id = a.id
            WHERE vs.source_id IN (?, ?) GROUP BY ALL""", [base, compare]))
        b = {r["id"]: r for r in used if r["plan_version"] == base}
        c = {r["id"]: r for r in used if r["plan_version"] == compare}
        new = [c[k] for k in sorted(set(c) - set(b))]
        gone = [b[k] for k in sorted(set(b) - set(c))]
        changed = [dict(previous=g["id"], current=n["id"], name=n["name"], from_value=_num(g["value"]),
                        to_value=_num(n["value"]), unit=n["unit"])
                   for g in gone for n in new if g["assumption_type"] == n["assumption_type"] and g["about"] == n["about"]]
        changed_ids = {x["current"] for x in changed} | {x["previous"] for x in changed}
        decisions = _rows(self.con.execute("""
            SELECT d.id, d.name, d.status, dc.target_id AS assumption,
                   list(a.target_id ORDER BY a.target_id) FILTER (WHERE a.target_id IS NOT NULL) AS approved_by
            FROM graph.decision_changes dc JOIN graph.decision d ON d.id = dc.source_id
            LEFT JOIN graph.approved_by a ON a.source_id = d.id
            WHERE dc.target_id IN (SELECT unnest(?)) GROUP BY ALL ORDER BY d.id""", [[x["id"] for x in new + gone] or [""]]))
        strip = lambda r: {k: _plain(v) for k, v in r.items() if k != "plan_version"}  # noqa: E731
        return dict(assumptions_added=[strip(x) for x in new if x["id"] not in changed_ids],
                    assumptions_removed=[strip(x) for x in gone if x["id"] not in changed_ids],
                    assumptions_changed=changed, decisions=decisions)


def _plain(v):
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, float) or v.__class__.__name__ == "Decimal":
        return float(v)
    return v


def open_ekg(cat=None, persona: str | None = None) -> EKG:
    """Connect to the built warehouse (gold, graph views and silver crosswalks) as a persona (None = unrestricted)."""
    cat = cat or get_catalog()
    con = connect(cat)
    expose(con, cat, "silver")
    return EKG(con, persona)
