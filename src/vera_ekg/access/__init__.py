"""The access layer: the functions agents and apps call to use the knowledge graph.

    ekg = open_ekg(persona="supply_planner")
    ekg.find_entity("main control board")
    ekg.traverse("ITM-30000001", hops=2, direction="in")
    ekg.get_metrics("KPI-CAP-UTIL", by=["resource_id"], where={"plan_version_id": "PV-FY26M12-CONS-SUP"})
    ekg.explain_change("KPI-GM-PCT", "PV-FY26M11-POR-FIN", "PV-FY26M12-CONS-FIN")

Every result is plain data (dicts and lists) carrying `as_of`: the planning cycle and data snapshot it was
read from, so an agent can cite where a number came from. tools.py describes the same functions as tool
definitions with JSON schemas, ready to serve over MCP.
"""

from __future__ import annotations

from .ekg import EKG, AccessDenied, open_ekg

__all__ = ["EKG", "AccessDenied", "open_ekg"]
