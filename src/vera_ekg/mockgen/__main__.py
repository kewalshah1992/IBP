"""Generate the Halvern mock dataset.

    python -m vera_ekg.mockgen            # writes data/raw (source systems) and data/truth (answer key)

Output:
  data/raw/<system>/<table>.parquet   ERP, CRM, external feeds and the Vera app
  data/raw/planning_sheet/<name>.csv  spreadsheets, as CSV exports
  data/truth/<table>.parquet          the canonical, resolved truth (ontology-shaped, master IDs)
  data/truth/answer_key.json          expected answers to the competency questions
  data/manifest.json                  row counts and a fingerprint of every file
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path

import pandas as pd

from ..ontology import REPO_ROOT
from .sources import render
from .stories import answer_key, to_jsonable
from .truth import build_truth, check_against_ontology


def _fingerprint(df: pd.DataFrame) -> str:
    h = hashlib.sha256(pd.util.hash_pandas_object(df.astype(str), index=False).values.tobytes()).hexdigest()
    return h[:16]


def generate(out_dir: Path) -> dict:
    t0 = time.time()
    ctx = build_truth()
    problems = check_against_ontology(ctx)
    if problems:
        raise SystemExit("truth does not match the ontology:\n" + "\n".join(problems))
    sources = render(ctx)
    raw, truth = out_dir / "raw", out_dir / "truth"
    for d in (raw, truth):
        if d.exists():
            shutil.rmtree(d)
    manifest = {"raw": {}, "truth": {}}
    for system, tables in sources.items():
        (raw / system).mkdir(parents=True, exist_ok=True)
        for name, df in tables.items():
            if system == "planning_sheet":
                df.to_csv(raw / system / f"{name}.csv", index=False)
            else:
                df.to_parquet(raw / system / f"{name}.parquet", index=False)
            manifest["raw"][f"{system}/{name}"] = dict(rows=len(df), fingerprint=_fingerprint(df))
    truth.mkdir(parents=True, exist_ok=True)
    for name, df in ctx.tables.items():
        df.to_parquet(truth / f"{name}.parquet", index=False)
        manifest["truth"][name] = dict(rows=len(df), fingerprint=_fingerprint(df))
    ak = to_jsonable(answer_key(ctx))
    (truth / "answer_key.json").write_text(json.dumps(ak, indent=2, default=str), encoding="utf-8")
    manifest["seconds"] = round(time.time() - t0, 1)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(REPO_ROOT / "data"), help="output folder (default: data/)")
    args = ap.parse_args()
    m = generate(Path(args.out))
    n_raw = sum(v["rows"] for v in m["raw"].values())
    print(f"wrote {len(m['raw'])} source tables ({n_raw:,} rows) and {len(m['truth'])} truth tables in {m['seconds']}s")


if __name__ == "__main__":
    main()
