"""`python -m vera_ekg.demo`: start the demo on http://127.0.0.1:8000 and open it in the browser.

Build the warehouse first (make build). Options: --port 8000, --no-browser.
"""

from __future__ import annotations

import argparse
import threading
import webbrowser

import uvicorn

from ..lakehouse.catalog import WAREHOUSE
from .app import create_app


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    if not (WAREHOUSE / "catalog.db").exists():
        raise SystemExit("No warehouse yet: run `make build` (on Windows, the build steps in the README) first.")
    url = f"http://127.0.0.1:{args.port}"
    app = create_app()
    print("Preparing every story for every role…", flush=True)
    app.state.warm_up()
    print(f"Vera IBP demo running at {url}  (Ctrl+C to stop)", flush=True)
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
