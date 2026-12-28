"""Generate the S&OP demo data for Ostrand Home, a fictional global small-appliance maker.

Run with:  python -m vera_ekg.sop        (or `make sop-data`)

Writes, under data/sop/ (not committed; the same seed always gives the same data):

  data/sop/sop.duckdb                 every table in one database file, plus a `_catalog` table describing them
  data/sop/csv/<domain>/<table>.csv   every table as CSV, one folder per domain
  data/sop/README.md                  each table with its description, row count and columns
  data/sop/stories.json               the planted demo stories and their expected answers
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

from ..ontology import REPO_ROOT
from .catalog import CATALOG, DOMAIN_TITLES, SEED_TABLES
from .common import AS_OF, COMPANY, Gen
from .demand import all_demand, finish_change_log, finish_orders
from .master import all_master
from .rest import all_rest
from .stories import finish_story_tables, plant_demand_stories, plant_supply_stories, transitions
from .supply import all_supply, finish_inventory, finish_pos

OUT = REPO_ROOT / "data" / "sop"


def build() -> Gen:
    g = Gen()
    all_master(g)
    all_demand(g)
    plant_demand_stories(g)
    _sync_sku(g)
    finish_orders(g)
    finish_change_log(g)
    all_supply(g)
    _drop_prelaunch(g)
    finish_pos(g)
    plant_supply_stories(g)
    finish_inventory(g)
    transitions(g)
    from .supply import finish_schedule

    finish_schedule(g)
    finish_story_tables(g)
    all_rest(g)
    _lead_times(g)
    _story_stats(g)
    return g


def _lead_times(g: Gen) -> None:
    """Lead time into each SKU-location: production plus transit for buys, plant-to-DC transit for made SKUs."""
    sl, sa = g.tables["sku_location"], g.tables["sourcing_agreement"]
    rd = g.work["route_days"]
    prod = sa.groupby("sku_id").production_lead_time_days.max()
    out = []
    for r in sl.itertuples():
        if r.role == "production":
            out.append(3)
        elif r.make_or_buy == "buy" and r.role == "receiving_and_stocking":
            out.append(int(prod.get(r.sku_id, 45) + rd.get((r.primary_source_id, r.location_id), (None, 30))[1]))
        elif r.make_or_buy == "buy":
            out.append(5)  # transfer from the NA receiving DC
        else:
            out.append(int(rd.get(("LOC-PLT-QRO", r.location_id), (None, 30))[1]) + 3)
    sl["lead_time_days"] = out


def _story_stats(g: Gen) -> None:
    ag = g.tables["inventory_aging"]
    flagged = ag[ag.stock_flag != "none"]
    g.stories["S4_portfolio"].update(
        slow_moving_skus=int(flagged[flagged.stock_flag == "slow_moving"].sku_id.nunique()),
        excess_skus=int(flagged[flagged.stock_flag == "excess"].sku_id.nunique()),
        discontinued_skus=int(flagged[flagged.stock_flag == "discontinued"].sku_id.nunique()),
        flagged_stock_value_usd=round(float(flagged.inventory_value_usd.sum()), 0),
        flagged_share_of_stock_value_pct=round(float(100 * flagged.inventory_value_usd.sum() / ag.inventory_value_usd.sum()), 1),
    )
    g.stories["S4_portfolio"].pop("slow_moving_skus_planted", None)
    g.stories["S4_portfolio"].pop("target_flagged_share_of_stock_value_pct", None)


def _sync_sku(g: Gen) -> None:
    """The stories change lifecycle fields on the working SKU list; carry them into the SKU table."""
    w = g.work["sku"].set_index("sku_id")
    t = g.tables["sku"]
    for c in ("lifecycle_status", "launch_date", "end_of_life_date", "description"):
        t[c] = t.sku_id.map(w[c])
    pc = g.tables["priority_commitment"]
    g.tables["priority_commitment"] = pc[~pc.sku_id.isin(g.work["gen"]["gen2"])].reset_index(drop=True)


def _drop_prelaunch(g: Gen) -> None:
    """An unlaunched product has no stock and is only scheduled from mid-February, for the launch build."""
    gen2 = set(g.work["gen"]["gen2"])
    inv = g.work["inv"]
    g.work["inv"] = inv[~inv.sku_id.isin(gen2)].reset_index(drop=True)
    s = g.work["schedule"]
    g.work["schedule"] = s[~(s.sku_id.isin(gen2) & (s.date < date(2027, 2, 15)))].reset_index(drop=True)
    po = g.work["po"]
    g.work["po"] = po[~(po.item_id.isin(gen2) & (po.status == "received"))].reset_index(drop=True)


def write(g: Gen, out: Path = OUT) -> dict:
    missing = set(CATALOG) - set(g.tables)
    extra = set(g.tables) - set(CATALOG)
    if missing or extra:
        raise SystemExit(f"catalog and tables disagree: missing {sorted(missing)}, extra {sorted(extra)}")
    out.mkdir(parents=True, exist_ok=True)
    db = out / "sop.duckdb"
    for f in (db, Path(str(db) + ".wal")):
        if f.exists():
            f.unlink()
    con = duckdb.connect(str(db))
    counts = {}
    for name, (domain, desc) in CATALOG.items():
        df = g.tables[name]
        con.register("_df", df)
        con.execute(f'CREATE TABLE "{name}" AS SELECT * FROM _df')
        con.unregister("_df")
        con.execute(f"COMMENT ON TABLE \"{name}\" IS '{desc.replace(chr(39), chr(39) * 2)}'")
        folder = out / "csv" / domain
        folder.mkdir(parents=True, exist_ok=True)
        con.execute(f"COPY \"{name}\" TO '{(folder / (name + '.csv')).as_posix()}' (HEADER)")
        counts[name] = len(df)
    con.register("_cat", pd.DataFrame([dict(table_name=k, domain=v[0], description=v[1], rows=counts[k], seed=k in SEED_TABLES) for k, v in CATALOG.items()]))
    con.execute("CREATE TABLE _catalog AS SELECT * FROM _cat")
    con.close()
    (out / "stories.json").write_text(
        json.dumps(dict(company=COMPANY, as_of=str(AS_OF), stories=g.stories), indent=2, default=str), encoding="utf-8", newline="\n"
    )
    (out / "README.md").write_text(readme(g, counts), encoding="utf-8", newline="\n")
    return counts


def readme(g: Gen, counts: dict) -> str:
    sku = g.tables["sku"]
    w = [
        "# S&OP demo data: Ostrand Home",
        "",
        "> Generated by `python -m vera_ekg.sop`. Fictional company, made-up data; rerun to rebuild. Don't edit by hand.",
        "",
        f"Data as of **{AS_OF}** (Monday, 2027-W01, the pilot start). {len(CATALOG)} tables, "
        f"{sum(counts.values()):,} rows. {int((sku.lifecycle_status != 'discontinued').sum()):,} live SKUs "
        f"({int((sku.lifecycle_status == 'active').sum()):,} active), six regions on four ERPs, 12 contract manufacturers, "
        "one plant with 20 lines. `stories.json` lists the planted demo stories and their expected answers.",
        "",
    ]
    for d, title in DOMAIN_TITLES.items():
        w += [f"## {title}", "", "| Table | Rows | What it holds | Columns |", "|---|---:|---|---|"]
        for name, (dom, desc) in CATALOG.items():
            if dom != d:
                continue
            cols = ", ".join(f"`{c}`" for c in g.tables[name].columns)
            w.append(f"| `{name}` | {counts[name]:,} | {desc} | {cols} |")
        w.append("")
    return "\n".join(w)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT, help="folder to write to (default: data/sop/)")
    args = ap.parse_args()
    t = time.time()
    g = build()
    try:
        counts = write(g, args.out)
    except duckdb.IOException as exc:
        raise SystemExit(f"Couldn't write {args.out / 'sop.duckdb'}: is it open in another program? ({exc})") from None
    print(f"Wrote {len(counts)} tables ({sum(counts.values()):,} rows) and {len(g.stories)} demo stories to {args.out} in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
