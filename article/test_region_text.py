"""Tests of the sentences of the region check with made-up answers (no answer of the author is read). Run: pytest article/test_region_text.py"""
import random
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "posthoc")]
import region_check as rc
import region_text as rt
from region_check_draw import draw
from test_region_check import KEY, answers, made_up_study

BANNED = re.compile(r"\b(first|false|specificity|equivalent|likelihood ratio|as often as)\b", re.I)


@pytest.fixture(scope="module")
def data():
    rc.DRAWS = 200
    study = made_up_study()
    return study, [{**r, "repeat": bool(r["repeat"])} for r in draw(study)]


def result(data, reader, blocks=(1,), **more):
    return rc.count(answers(*data, reader, blocks=blocks, **more), data[1], data[0])


def well_formed(r):
    out, table = rt.sentences(r), rt.table(r)
    assert not any("  " in text for text in out.values())
    for text in (*out.values(), table):
        assert not any(bad in text for bad in ("None", "nan", "{")) and not BANNED.search(text), text
    widths = {line.count("|") for line in table.splitlines() if line.startswith("|")}
    assert len(widths) == 1, widths
    assert not any(re.search(r"\bmarks?\b", x) for x in (table, *(v for k, v in out.items() if "SUPPLEMENT" in k)))          # Online Resource 1 calls them components
    return out, table


def test_agrees(data):
    out, table = well_formed(result(data, lambda regions, _: KEY[regions]))
    assert out["REGION: CONCLUSION"] == "" and out["REGION: RESULTS"].count("above the margin") == 2 and "0 people lost it and 0 gained it" in out["REGION: RESULTS"]
    assert "an estimated" in out["REGION: ABSTRACT"] and "margin" not in out["REGION: ABSTRACT"] and "40 people drawn at random" in out["REGION: METHODS"]
    assert "completed block 1:" in out["REGION: SUPPLEMENT"] and "Block 1 alone" not in out["REGION: SUPPLEMENT"] and "The proportion of the 147" in table


def test_sees_no_contact(data):
    out, table = well_formed(result(data, lambda *_: 5, blocks=range(1, 9)))
    assert "0 of 147 met the pattern (0.0%" in out["REGION: RESULTS"] and "not shown to exceed the margin" in out["REGION: ABSTRACT"] and "not shown to exceed the margin" in out["REGION: CONCLUSION"]
    assert "source of error" in out["REGION: CONCLUSION"] and "all 131 people who had any" in out["REGION: METHODS"] and "Exact 95% CI." in table and "all eight blocks" in out["REGION: SUPPLEMENT"]


def test_changes_many_but_stays_above(data):
    r = result(data, lambda regions, row: KEY[regions] if row["scan"][-1] in "01234567" else 5, blocks=(1, 2, 3))
    out, _ = well_formed(r)
    p = r["planned"]
    assert r["above_the_margin"]["planned"] and r["one_decision_in_ten_changed"] and out["REGION: CONCLUSION"].startswith("The regions given by software are a source of error")
    assert "3 of the eight blocks" in out["REGION: SUPPLEMENT"] and "Block 1 alone gave" in out["REGION: SUPPLEMENT"]
    assert p["lost"] == sum(v["lost"] for v in p["by_site"].values()) and p["software"] - p["lost"] + p["gained"] == p["author"]


def test_above_only_with_the_doubtful_answers(data):
    out, _ = well_formed(result(data, lambda regions, _: KEY[regions], doubt=lambda _: True))
    assert "not shown to exceed the margin" in out["REGION: ABSTRACT"] and "not shown to exceed the margin" in out["REGION: CONCLUSION"]


def test_not_consistent(data):
    rng = random.Random(1)
    out, _ = well_formed(result(data, lambda *_: rng.randint(1, 5)))
    assert "supports no conclusion" in out["REGION: RESULTS"] and out["REGION: CONCLUSION"] == "" and "margin" not in out["REGION: ABSTRACT"] + out["REGION: RESULTS"] and "not consistent enough" in out["REGION: LIMITS"]
