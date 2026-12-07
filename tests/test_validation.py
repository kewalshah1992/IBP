"""Validation: every competency question answered from the graph matches the answer key, gold passes the
quality checks, and both kinds of check catch a planted problem."""

from __future__ import annotations

import json

import pytest
import yaml

from vera_ekg.graph import connect
from vera_ekg.lakehouse.catalog import expose
from vera_ekg.ontology import REPO_ROOT
from vera_ekg.validation.competency import QUERIES, differences, run_all, validate
from vera_ekg.validation.quality import run_quality

QUESTIONS = [q["id"] for q in yaml.safe_load((REPO_ROOT / "spec" / "competency_questions.yaml").read_text(encoding="utf-8"))["questions"]]


def fresh(built):
    con = connect(built["cat"])
    expose(con, built["cat"], "silver")
    return con


@pytest.fixture(scope="module")
def key(built):
    return json.loads((built["data"] / "truth" / "answer_key.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def results(built, key):
    return validate(fresh(built), key)


def test_every_question_has_exactly_one_query():
    assert sorted(p.stem for p in QUERIES.glob("CQ*.sql")) == sorted(QUESTIONS)


@pytest.mark.parametrize("cq", QUESTIONS)
def test_competency_answer_matches_the_answer_key(results, cq):
    r = results[cq]
    assert r["fields"] > 0
    assert r["differences"] == [], r["differences"]


def test_gold_passes_every_error_level_quality_check(built):
    failing = [q for q in run_quality(fresh(built)) if q["failures"] and q["severity"] == "error"]
    assert failing == []


def test_single_sourced_components_are_reported_as_a_warning(built):
    dq14 = next(q for q in run_quality(fresh(built)) if q["table"] == "DQ14")
    assert dq14["severity"] == "warning" and dq14["failures"] > 0


def test_a_duplicate_supply_row_is_caught(built):
    con = fresh(built)
    con.execute("CREATE TEMP TABLE s AS SELECT * FROM gold.supplies; INSERT INTO s SELECT * FROM s LIMIT 1;"
                "CREATE OR REPLACE VIEW gold.supplies AS SELECT * FROM s")
    failing = {(q["kind"], q["table"]) for q in run_quality(con) if q["failures"] and q["severity"] == "error"}
    assert ("key", "supplies") in failing and ("rule", "DQ01") in failing


def test_without_entity_resolution_the_board_question_gets_a_different_answer(built, key):
    con = fresh(built)
    # put the duplicate Lumen vendor record back as a second supplier of the main control board
    con.execute("""CREATE TEMP TABLE s AS SELECT * FROM gold.supplies;
                   INSERT INTO s BY NAME SELECT * REPLACE ('SUP-100201' AS source_id, 0.4 AS share_pct)
                                         FROM s WHERE target_id = 'ITM-30000001';
                   CREATE OR REPLACE VIEW gold.supplies AS SELECT * FROM s""")
    con.execute("CREATE OR REPLACE VIEW graph.supplies AS SELECT * FROM gold.supplies")
    answer = run_all(con)["CQ01"]
    assert answer["top_component"] != key["CQ01"]["top_component"]


@pytest.mark.parametrize("expected, actual, n", [
    (1.004, 1.0, 0), (1.02, 1.0, 1),                       # money is compared to the cent
    ({"a": [1, 2]}, {"a": [2, 1]}, 0),                      # lists are sets unless the order is the answer
    ({"ranking": [1, 2]}, {"ranking": [2, 1]}, 2),          # rankings are ordered
    ({"a": 1, "b": 2}, {"a": 1}, 1),                        # missing fields are differences
    (True, 1, 1),                                           # a flag is not a number
])
def test_comparison_rules(expected, actual, n):
    assert len(differences(expected, actual)) == n
