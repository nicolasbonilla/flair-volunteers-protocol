"""Tests with artificial data for contrast.py and scanners_pairs.py (written before any image of the plan was downloaded)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contrast as C
import scanners_pairs as S


def scans(plan):
    """plan: {person: [(scanner, session, decision or None if it failed)]}"""
    people, rows = [], []
    for person, items in plan.items():
        for scanner, session, d in items:
            i = f"SC_{scanner}_{person}_s{session}"; people.append({"scan_id": i, "person": person, "scanner": scanner, "session": str(session)})
            rows += [{"scan": i, "tool": t, "status": "failed" if d is None else "ok", **({} if d is None else {"pattern": d})} for t in S.TOOLS]
    return people, rows


def test_pairs_by_hand():
    people, rows = scans({"a": [("NOT1ACH", 1, 1), ("NOT1ACH", 2, 0), ("OXF1PRI", 1, 0)], "b": [("NOT1ACH", 1, 1), ("OXF1PRI", 1, 1)]})
    p = S.analyse(people, rows, [])["pairs"]["FLAMeS"]["eight_scanners"]
    # person a: two scanners -> (1,0) differs, (0,0) does not: 1 of 2; one scanner -> (1,0) differs: 1 of 1. person b: 0 of 1.
    assert (p["two_scanners"]["people"], p["two_scanners"]["pairs"], p["two_scanners"]["pairs_that_differ"], p["two_scanners"]["mean_pct"]) == (2, 3, 1, 25.0)
    assert (p["one_scanner"]["people"], p["one_scanner"]["pairs"], p["one_scanner"]["mean_pct"]) == (1, 1, 100.0)


def test_failed_scan_leaves_its_pairs_out_and_mr750_can_be_left_out():
    people, rows = scans({"a": [("NOT1ACH", 1, 1), ("NOT2ING", 1, None), ("NOT3GEM", 1, 0)]}); r = S.analyse(people, rows, [])
    assert r["failed"]["FLAMeS"] == 1 and r["pairs"]["FLAMeS"]["eight_scanners"]["two_scanners"]["pairs"] == 1
    assert r["pairs"]["FLAMeS"]["without_the_GE_MR750"]["two_scanners"]["people"] == 0


def test_a_missing_or_repeated_row_stops():
    people, rows = scans({"a": [("NOT1ACH", 1, 1), ("NOT2ING", 1, 0)]})
    with pytest.raises(AssertionError): S.analyse(people, rows[1:], [])
    with pytest.raises(AssertionError): S.analyse(people, rows + rows[:1], [])


def test_all_alike_and_never_alike():
    same = {f"p{i}": [("NOT1ACH", 1, i % 2), ("NOT2ING", 1, i % 2)] for i in range(6)}; people, rows = scans(same)
    assert S.analyse(people, rows, [])["pairs"]["SAMSEG"]["eight_scanners"]["two_scanners"]["ci95"] == [0.0, 0.0]
    people, rows = scans({p: [(s, k, int(s == "NOT2ING")) for s, k, _ in v] for p, v in same.items()})
    assert S.analyse(people, rows, [])["pairs"]["SAMSEG"]["eight_scanners"]["two_scanners"]["mean_pct"] == 100.0


def test_lst_ai_and_contrast_use_first_sessions_only():
    people, rows = scans({"a": [("NOT1ACH", 1, 1), ("NOT1ACH", 2, 0)], "b": [("NOT1ACH", 1, 0)]})
    con = [{"scan": "SC_NOT1ACH_a_s1", "cortex_to_white_matter": 1.0, "ventricles_to_white_matter": .2}, {"scan": "SC_NOT1ACH_b_s1", "cortex_to_white_matter": 1.2, "ventricles_to_white_matter": .4}, {"scan": "SC_NOT1ACH_a_s2", "cortex_to_white_matter": 9.0, "ventricles_to_white_matter": 9.0}]
    r = S.analyse(people, rows, con); assert (r["lst_ai_first_sessions"]["NOT1ACH"]["k"], r["lst_ai_first_sessions"]["NOT1ACH"]["n"]) == (1, 2); assert r["contrast"]["NOT1ACH"]["cortex_to_white_matter"] == 1.1


def test_contrast_measure():
    labels = np.zeros((20, 20, 20), int); labels[:5], labels[5:10], labels[10:13] = 2, 3, 4; flair = np.zeros(labels.shape); flair[labels == 2], flair[labels == 3], flair[labels == 4] = 100, 113, 20
    m = C.measure(flair, labels); assert (m["cortex_to_white_matter"], m["ventricles_to_white_matter"]) == (1.13, .2); assert m["regions"]["2"] == [2000, 100.0, 100.0, 100.0]
    with pytest.raises(AssertionError): C.measure(flair[:10], labels)
