"""Tests of the sentences with made-up regions (no region of the study is read). Run: pytest article/test_region_labels_text.py"""
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "posthoc"), str(HERE.parent / "code")]
import region_check as rc
import region_labels as rl
import region_labels_text as rt
from test_region_labels import made_up

BANNED = re.compile(r"\b(first|false|specificity|equivalent|likelihood ratio|as often as)\b", re.I)


@pytest.fixture(scope="module", autouse=True)
def quick(): rc.DRAWS = 100


def well_formed(r):
    out, table = rt.sentences(r), rt.table(r)
    assert not any("  " in text for text in out.values())
    for text in (*out.values(), table):
        assert not any(bad in text for bad in ("None", "nan", "{")) and not BANNED.search(text), text
    widths = {line.count("|") for line in table.splitlines() if line.startswith("|")}
    assert widths == {5}, widths
    assert not any(re.search(r"\bmarks?\b", x) for x in (table, *(v for k, v in out.items() if "SUPPLEMENT" in k)))          # Online Resource 1 calls them components
    return out, table


def test_the_same_regions():
    out, table = well_formed(rl.count(*made_up()))
    assert out["LABELS: ABSTRACT"] == out["LABELS: CONCLUSION"] == "" and out["LABELS: RESULTS"].count("both above the margin") == 2 and "147 of 147 people had the same decision" in out["LABELS: RESULTS"]
    assert "changed the decision in 0 and 0 people" in out["LABELS: LIMITS"] and "No scan lacked usable labels" in table


def test_no_regions_with_either():
    out, _ = well_formed(rl.count(*made_up(change=0.95)))
    assert out["LABELS: RESULTS"].count("neither shown to exceed the margin") == 2 and "of WMH-SynthSeg and of SAMSEG, the proportion was not shown" in out["LABELS: ABSTRACT"]
    assert out["LABELS: CONCLUSION"].startswith(out["LABELS: ABSTRACT"]) and "depends on the program that draws the regions" in out["LABELS: CONCLUSION"]


def test_only_one_of_them():
    rows, stored, site = made_up()
    for r in rows:
        for by_source in r["regions"].values():
            by_source["SAMSEG"] = [[] for _ in by_source["study"]]                 # SAMSEG puts no mark in any region
    out, _ = well_formed(rl.count(rows, stored, site))
    assert out["LABELS: RESULTS"].count("the one with SAMSEG not shown to exceed the margin") == 2 and "labels of SAMSEG, the proportion was not shown" in out["LABELS: ABSTRACT"] and "(WMH-SynthSeg)" not in out["LABELS: CONCLUSION"]


def test_changes_but_stays_above():
    r = rl.count(*made_up(change=0.3))
    out, _ = well_formed(r)
    assert all(r["above_the_margin_with_both"].values()) and out["LABELS: ABSTRACT"] == "" and out["LABELS: CONCLUSION"].startswith("The decision for one person depends") and "margin" not in out["LABELS: CONCLUSION"]


def test_failed_labels_are_named():
    rows, stored, site = made_up()
    for t in rows[0]["regions"].values(): del t["SAMSEG"]
    out, table = well_formed(rl.count(rows, stored, site))
    assert "of 146" in out["LABELS: RESULTS"] and "SAMSEG, 1 (FLAMeS)" in table
