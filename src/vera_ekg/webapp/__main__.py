"""`python -m vera_ekg.webapp`: start Vera IBP on http://127.0.0.1:8000 and open it in the browser.

Build the warehouse first (make build). Options: --port 8000, --no-browser.
"""

from __future__ import annotations

import argparse
import threading
import webbrowser

import uvicorn

from ..lakehouse.catalog import WAREHOUSE
from .app import create_app
from .service import Workspace


def _warm(ws) -> None:
    """Prepare the control tower, the planned disruption and the reveal for every role while the browser opens.

    The work runs in a second workspace with its own warehouse connections, so it never holds up a click: requests
    use the app's connections, and each finished result is copied into the app's cache.
    """
    bg = Workspace(ws.cat)
    for role in bg.policy:
        try:
            features = bg.me(role)["features"]
        except Exception:  # noqa: BLE001 - warming is best effort
            continue
        for build in (lambda: bg.tower(role),
                      lambda: features["simulate"] and bg.simulate(role, "port", "SITE-USLGB", "FY27-W02"),
                      lambda: features["reveal"] and bg.reveal(role)):
            try:
                build()
            except Exception:  # noqa: BLE001 - a role that can't see something simply isn't warmed for it
                continue
            with ws.lock:
                for key, value in bg._cache.items():
                    ws._cache.setdefault(key, value)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    if not (WAREHOUSE / "catalog.db").exists():
        raise SystemExit("No warehouse yet: run `make build` (on Windows, the build steps in the README) first.")
    app = create_app()
    print("Loading the knowledge graph…", flush=True)
    ws = app.state.workspace
    _ = ws.answers  # compute the insights once, before the first click
    for role in ws.policy:
        ws.home(role)
    threading.Thread(target=_warm, args=(ws,), daemon=True).start()
    url = f"http://127.0.0.1:{args.port}"
    print(f"Vera IBP is running at {url}  (Ctrl+C to stop)", flush=True)
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
