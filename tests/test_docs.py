"""Documentation: generated docs are current, hand-written docs point at files that exist, and the ontology
describes every column (the data dictionary is only as good as those descriptions)."""

from __future__ import annotations

import re

import pytest

from vera_ekg import gen_docs
from vera_ekg.ontology import REPO_ROOT, load_ontology

GENERATED = {
    gen_docs.DOCS: gen_docs.render,
    gen_docs.SOURCES_DOC: gen_docs.render_sources,
    gen_docs.MAPPINGS_DOC: gen_docs.render_mappings,
    gen_docs.DICTIONARY_DOC: gen_docs.render_data_dictionary,
}
HAND_WRITTEN = [REPO_ROOT / "README.md"] + [
    REPO_ROOT / "docs" / f for f in ("app.md", "data.md", "sop-data.md", "playbook.md", "playbook-simple.md", "runbook.md", "porting.md", "plan.md")]


@pytest.mark.parametrize("path", list(GENERATED), ids=lambda p: p.name)
def test_generated_docs_are_up_to_date(path):
    assert path.read_text(encoding="utf-8") == GENERATED[path](), f"run `make docs`: {path.relative_to(REPO_ROOT)} is stale"


def _paths(text: str) -> set[str]:
    out = set()
    for tok in re.findall(r"`([^`\s]+)`", text) + re.findall(r"\]\(([^)\s]+)\)", text):
        tok = tok.split("#")[0].removeprefix("../").removeprefix("./")
        if "/" not in tok or tok.startswith(("http", "data/", "warehouse/", "exports/", "/", "~")) or re.search(r"[*<>{}$]", tok):
            continue
        if re.match(r"^[\w./-]+$", tok) and ("." in tok.rsplit("/", 1)[-1] or tok.endswith("/")):
            out.add(tok)
    return out


@pytest.mark.parametrize("doc", HAND_WRITTEN, ids=lambda p: p.name)
def test_hand_written_docs_point_at_files_that_exist(doc):
    missing = [p for p in sorted(_paths(doc.read_text(encoding="utf-8")))
               if not (REPO_ROOT / p).exists() and not (doc.parent / p).exists()]
    assert missing == []


def test_every_ontology_column_has_a_description():
    onto = load_ontology()
    missing = [f"{c.table_name}.{a.name}" for c in onto.classes.values() for a in c.attributes
               if not a.description and not (c.role == "edge" and a.name in ("source_id", "target_id"))]
    assert missing == []
