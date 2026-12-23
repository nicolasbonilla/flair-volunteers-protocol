"""Tests of scanners_students.py with artificial decisions (written before any image of the primary set was downloaded)."""
import csv, sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "code")]
import scanners_students as st  # noqa: E402

LIST = next(p for p in (HERE.parent / "worklists/scanners_people.csv", HERE / "scanners_people.csv") if p.exists())
PEOPLE = list(csv.DictReader(open(LIST, encoding="utf-8")))


def rows(met_b, met_a=0, failed=()):
    out = []
    for s, met in (("OXF2PRI", met_b), ("OXF1PRI", met_a)):
        twelve = sorted(r["scan_id"] for r in PEOPLE if r["scanner"] == s and r["session"] == "1" and r["person"] in st.TWELVE)
        out += [{"scan": x, "tool": "FLAMeS", "status": "failed" if x in failed else "ok", "pattern": int(i < met)} for i, x in enumerate(twelve)]
    return out


def test_the_twelve_are_those_of_the_note_and_the_sum_stays_in_its_range():
    low, high = st.count(PEOPLE, rows(0)), st.count(PEOPLE, rows(12))
    assert (low["OXF2PRI"]["k"], low["OXF2PRI"]["n"]) == (0, 12) and (high["OXF2PRI"]["k"], high["OXF2PRI"]["n"]) == (12, 12)
    assert (low["with_the_three_sites"]["k"], low["with_the_three_sites"]["n"], low["with_the_three_sites"]["pct"]) == (33, 133, 24.8)
    assert (high["with_the_three_sites"]["k"], high["with_the_three_sites"]["pct"]) == (45, 33.8)


def test_the_other_prisma_is_not_added_and_a_failed_scan_is_left_out():
    r = st.count(PEOPLE, rows(3, met_a=12)); assert r["with_the_three_sites"]["k"] == 36 and r["OXF1PRI"]["k"] == 12
    lost = next(x["scan_id"] for x in PEOPLE if x["scanner"] == "OXF2PRI" and x["session"] == "1" and x["person"] == "sub-16974")
    r = st.count(PEOPLE, rows(0, failed=(lost,))); assert (r["OXF2PRI"]["n"], r["OXF2PRI"]["failed"], r["with_the_three_sites"]["n"]) == (11, ["sub-16974"], 132)
    assert "0 of 11" in st.sentence(r) and "(1 failed)" in st.sentence(r)


def test_a_missing_or_repeated_row_stops_the_count():
    with pytest.raises(AssertionError): st.count(PEOPLE, rows(2)[1:])
    with pytest.raises(AssertionError): st.count(PEOPLE, rows(2) + rows(2)[:1])
