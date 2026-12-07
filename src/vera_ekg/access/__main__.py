"""`python -m vera_ekg.access`: a short tour of the access layer on the built warehouse."""

from __future__ import annotations

import json

from . import open_ekg
from .tools import call


def show(title, result, keys=None):
    print(f"\n== {title}")
    if keys:
        result = {k: result[k] for k in keys}
    print(json.dumps(result, default=str, indent=1)[:1500])


def main() -> None:
    ekg = open_ekg(persona="fpa")
    show("find_entity: 'main controll board' (typo on purpose)", call(ekg, "find_entity", dict(text="main controll board", limit=3)), ["matches"])
    show("traverse: what the air-freight decision touches", call(ekg, "traverse", dict(start_id="DEC-FY26M12-001", hops=1)), ["counts"])
    show("get_metrics: capacity utilization by resource, consensus supply plan, Black Friday build",
         call(ekg, "get_metrics", dict(metric_id="KPI-CAP-UTIL", by=["resource_id"],
                                       where=dict(plan_version_id="PV-FY26M12-CONS-SUP", fiscal_week=["FY27-W40", "FY27-W41", "FY27-W42", "FY27-W43"]))),
         ["rows"])
    show("explain_change: next-quarter gross margin %, last cycle vs this cycle",
         call(ekg, "explain_change", dict(metric_id="KPI-GM-PCT", base="PV-FY26M11-POR-FIN", compare="PV-FY26M12-CONS-FIN",
                                          where=dict(fiscal_month=["FY27-M01", "FY27-M02", "FY27-M03"]))),
         ["base_value", "compare_value", "change", "drivers"])
    show("persona 'sales' asking for a supplier", call(open_ekg(persona="sales"), "get_entity", dict(entity_id="SUP-100001")))


if __name__ == "__main__":
    main()
