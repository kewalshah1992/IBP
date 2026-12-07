"""Shared fixtures: one generated dataset and one fresh warehouse for the whole test session."""

from __future__ import annotations

import duckdb
import pytest

from vera_ekg.lakehouse.build import build_all
from vera_ekg.lakehouse.catalog import expose, get_catalog
from vera_ekg.lakehouse.compare import compare
from vera_ekg.mockgen.__main__ import generate


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    generate(data)
    cat = get_catalog(tmp_path_factory.mktemp("warehouse"), fresh=True)
    summary = build_all(cat, raw=data / "raw")
    return dict(cat=cat, summary=summary, data=data, results=compare(cat, data / "truth"))


@pytest.fixture(scope="session")
def gold(built):
    con = duckdb.connect()
    expose(con, built["cat"], "gold")
    return con
