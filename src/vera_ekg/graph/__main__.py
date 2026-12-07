"""`python -m vera_ekg.graph`: regenerate the graph DDL and docs, then run the examples on the built warehouse."""

from __future__ import annotations

from ..ontology import REPO_ROOT
from . import connect
from .examples import EXAMPLES
from .generate import write_all
from .spec import spec


def main() -> None:
    for path in write_all():
        print("wrote", path.relative_to(REPO_ROOT))
    g = spec()
    print(f"{len(g.nodes)} node elements, {len(g.edges)} edge elements "
          f"({sum(e.split for e in g.edges)} from splitting polymorphic edges)")
    try:
        con = connect()
    except Exception as exc:  # warehouse not built yet
        print(f"skipping examples: {exc}")
        return
    n, m = con.execute("SELECT (SELECT count(*) FROM graph.node), (SELECT count(*) FROM graph.edge)").fetchone()
    print(f"graph: {n:,} nodes, {m:,} edges")
    for ex in EXAMPLES:
        print(f"\n{ex['question']}")
        for row in con.execute(ex["sql"]).fetchall():
            print("  ", row)


if __name__ == "__main__":
    main()
