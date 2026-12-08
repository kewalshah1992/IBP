"""The web app: a JSON API over the workspace, plus the single-page frontend.

The signed-in role travels with every request (the `role` query parameter). In a real deployment it comes from the
user's identity, never from the browser; here the sign-in screen stands in for that.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ..access import AccessDenied
from .service import Forbidden, Workspace

STATIC = Path(__file__).parent / "static"


def create_app(cat=None) -> FastAPI:
    ws = Workspace(cat)
    app = FastAPI(title="Vera IBP", docs_url="/api/docs")
    app.state.workspace = ws

    def guard(fn, *args):
        try:
            with ws.lock:
                return fn(*args)
        except (Forbidden, AccessDenied, PermissionError) as exc:
            raise HTTPException(403, f"Your role can't see this ({exc}).") from None
        except KeyError as exc:
            raise HTTPException(404, f"Not found: {exc}") from None
        except (ValueError, LookupError) as exc:
            raise HTTPException(400, str(exc)) from None

    @app.get("/api/people")
    def people():
        return guard(ws.people)

    @app.get("/api/me")
    def me(role: str):
        return guard(ws.me, role)

    @app.get("/api/home")
    def home(role: str):
        return guard(ws.home, role)

    @app.get("/api/insights")
    def insights(role: str):
        return guard(ws.insights, role)

    @app.get("/api/insights/{cq}")
    def insight(cq: str, role: str):
        return guard(ws.insight, role, cq)

    @app.get("/api/search")
    def search(q: str, role: str):
        return guard(ws.search, role, q)

    @app.get("/api/entities/{entity_id}")
    def entity(entity_id: str, role: str):
        return guard(ws.entity, role, entity_id)

    @app.get("/api/metrics")
    def metrics(role: str):
        return guard(ws.metrics, role)

    @app.get("/api/metrics/{metric_id}")
    def metric(metric_id: str, role: str, by: str | None = None, plan: str | None = None, period: str | None = None):
        return guard(ws.metric, role, metric_id, by, plan, period)

    @app.get("/api/plans")
    def plans(role: str):
        return guard(ws.plans, role)

    @app.get("/api/compare")
    def compare(role: str, metric: str = "KPI-GM-PCT", base: str = Query(...), compare: str = Query(...), period: str | None = None):
        return guard(ws.compare, role, metric, base, compare, period)

    @app.get("/api/tower")
    def tower(role: str):
        return guard(ws.tower, role)

    @app.get("/api/simulate/events")
    def sim_events(role: str):
        return guard(ws.sim_events, role)

    @app.get("/api/simulate")
    def simulate(role: str, kind: str = "port", target: str = "SITE-USLGB", start: str = "FY27-W02"):
        return guard(ws.simulate, role, kind, target, start)

    @app.get("/api/reveal")
    def reveal(role: str):
        return guard(ws.reveal, role)

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    return app
