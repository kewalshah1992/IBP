"""The demo web app: a small API over the stories and the access layer, plus the static frontend.

Everything runs on this machine against the built warehouse; nothing is sent anywhere.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ..access import AccessDenied, open_ekg
from ..access.ekg import POLICY
from .stories import STORIES, Stories

STATIC = Path(__file__).parent / "static"
DEFAULT_PERSONA = "executive"


def create_app(cat=None) -> FastAPI:
    app = FastAPI(title="Vera IBP knowledge graph demo", docs_url="/api/docs")
    personas = yaml.safe_load(POLICY.read_text(encoding="utf-8"))["personas"]

    @lru_cache(maxsize=None)
    def ekg(persona: str):
        if persona not in personas:
            raise HTTPException(404, f"unknown persona {persona!r}")
        return open_ekg(cat, persona=persona)

    @lru_cache(maxsize=None)
    def story(story_id: str, persona: str) -> dict:
        return Stories(ekg(persona)).get(story_id)

    @app.get("/api/meta")
    def meta():
        e = ekg(DEFAULT_PERSONA)
        return dict(stories=STORIES, as_of=e.as_of, default_persona=DEFAULT_PERSONA,
                    personas=[dict(id=k, description=v["description"],
                                   domains=sorted(e._domain.values()) if v["domains"] == "all" else v["domains"])
                              for k, v in personas.items()])

    @app.get("/api/stories/{story_id}")
    def get_story(story_id: str, persona: str = DEFAULT_PERSONA):
        try:
            return story(story_id, persona)
        except KeyError:
            raise HTTPException(404, f"no story {story_id!r}") from None

    @app.get("/api/entity/{entity_id}")
    def get_entity(entity_id: str, persona: str = DEFAULT_PERSONA):
        try:
            return ekg(persona).get_entity(entity_id)
        except AccessDenied as exc:
            raise HTTPException(403, str(exc)) from None
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from None

    @app.get("/api/search")
    def search(q: str, persona: str = DEFAULT_PERSONA):
        return ekg(persona).find_entity(q, limit=8)

    def warm_up():
        """Compute every story for every role, so nothing pauses during a live demo."""
        for persona in personas:
            for s in STORIES:
                story(s["id"], persona)

    app.state.warm_up = warm_up
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    return app
