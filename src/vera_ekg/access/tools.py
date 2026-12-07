"""The access functions as tool definitions (name, description, JSON schema) and a dispatcher.

An MCP server, or any agent framework with function calling, serves TOOLS as its tool list and routes each
call to `call(ekg, name, arguments)`. The persona is fixed when the EKG is opened, from the caller's
identity, never taken from the tool arguments.
"""

from __future__ import annotations

from .ekg import EKG

_STR_OR_LIST = {"anyOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]}

TOOLS = [
    dict(name="find_entity",
         description="Find suppliers, items, customers, sites, plans, decisions or any other entity by ID or by name. "
                     "Names are matched loosely, so typos and partial names work. Returns candidates with a score from 0 to 1.",
         input_schema={"type": "object", "required": ["text"], "additionalProperties": False, "properties": {
             "text": {"type": "string", "description": "An ID such as SUP-100001, or a name such as 'main control board'."},
             "label": {"type": "string", "description": "Only this entity type, e.g. Supplier, Item, Customer, Site."},
             "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10}}}),
    dict(name="get_entity",
         description="All properties of one entity, plus how many relationships of each type it has, in and out.",
         input_schema={"type": "object", "required": ["entity_id"], "additionalProperties": False, "properties": {
             "entity_id": {"type": "string"}}}),
    dict(name="traverse",
         description="Entities connected to a starting entity within 1 to 4 steps, with the path to each. Use it for "
                     "questions such as which products use a part, which orders a shipment carries, or what a decision affects.",
         input_schema={"type": "object", "required": ["start_id"], "additionalProperties": False, "properties": {
             "start_id": {"type": "string"},
             "hops": {"type": "integer", "minimum": 1, "maximum": 4, "default": 1},
             "direction": {"type": "string", "enum": ["out", "in", "both"], "default": "both"},
             "edges": {"type": "array", "items": {"type": "string"},
                       "description": "Only follow these relationship types, e.g. ['SUPPLIES', 'COMPONENT_OF']."},
             "labels": {"type": "array", "items": {"type": "string"}, "description": "Only return these entity types."},
             "limit": {"type": "integer", "minimum": 1, "maximum": 2000, "default": 500}}}),
    dict(name="list_metrics",
         description="The KPIs this caller may see: definition, unit, the dimensions they can be broken down by, and "
                     "whether they can be computed yet (and if not, what data is missing).",
         input_schema={"type": "object", "additionalProperties": False, "properties": {}}),
    dict(name="get_metrics",
         description="A KPI's value, optionally broken down by dimensions and filtered. Ratios are computed from summed "
                     "numerators and denominators, so they are correct at any level. Financial and supply KPIs need a "
                     "plan_version_id filter or breakdown (a plan version ID, 'BUDGET' or 'ACTUAL').",
         input_schema={"type": "object", "required": ["metric_id"], "additionalProperties": False, "properties": {
             "metric_id": {"type": "string", "description": "e.g. KPI-EBITDA, KPI-CAP-UTIL, KPI-FCST-BIAS"},
             "by": {"type": "array", "items": {"type": "string"}, "description": "Dimensions to break down by."},
             "where": {"type": "object", "additionalProperties": _STR_OR_LIST,
                       "description": "Filters by dimension; a value may be a list."}}}),
    dict(name="explain_change",
         description="Why a KPI differs between two plan versions: the change, which product families (or other "
                     "dimension) and P&L lines it comes from, which assumptions were added, removed or changed between "
                     "the two plans' scenarios, the decisions behind them, and which runs produced each plan.",
         input_schema={"type": "object", "required": ["metric_id", "base", "compare"], "additionalProperties": False,
                       "properties": {
                           "metric_id": {"type": "string"},
                           "base": {"type": "string", "description": "The earlier or reference plan version ID."},
                           "compare": {"type": "string", "description": "The plan version ID to explain."},
                           "by": {"type": "string", "default": "product_family_id"},
                           "where": {"type": "object", "additionalProperties": _STR_OR_LIST}}}),
]


def call(ekg: EKG, name: str, arguments: dict | None = None) -> dict:
    """Run one tool call. Errors come back as {'error': ...} so an agent can read them and try again."""
    arguments = arguments or {}
    spec = next((t for t in TOOLS if t["name"] == name), None)
    if spec is None:
        return dict(error=f"unknown tool {name!r}")
    unknown = set(arguments) - set(spec["input_schema"]["properties"])
    missing = set(spec["input_schema"].get("required", [])) - set(arguments)
    if unknown or missing:
        return dict(error=f"bad arguments for {name}: unknown {sorted(unknown)}, missing {sorted(missing)}")
    try:
        result = getattr(ekg, name)(**arguments)
        return dict(metrics=result) if name == "list_metrics" else result
    except (KeyError, LookupError, ValueError, PermissionError) as exc:
        return dict(error=f"{type(exc).__name__}: {exc}")
