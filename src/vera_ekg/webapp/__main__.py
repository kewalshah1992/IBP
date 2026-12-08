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


def _warm(ws) -> None:
    """Prepare the control tower, the planned disruption and the reveal for every role while the browser opens."""
    for role in ws.policy:
        features = ws.me(role)["features"]
        for build in (lambda: ws.tower(role),
                      lambda: features["simulate"] and ws.simulate(role, "port", "SITE-USLGB", "FY27-W02"),
                      lambda: features["reveal"] and ws.reveal(role)):
            try:
                build()
            except Exception:  # noqa: BLE001 - a role that can't see something simply isn't warmed for it
                pass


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
