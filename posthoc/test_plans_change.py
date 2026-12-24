"""Tests with artificial data for what posthoc/PLANS_CHANGE.md changes: the counts of the second note and the prediction with nine groups when the four other tools were not run everywhere."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scanners_pairs as S
import scanners_pairs_change as C
from site_prediction import MET
from site_prediction_nine import nine


def example():
    """Three people on the four scanners of the primary set and one of them also five times on one scanner."""
    people, rows = [], []
    for person, decisions in {"a": (1, 0, 1, 1), "b": (0, 0, 0, 0), "c": (1, 1, 1, 1)}.items():
        for scanner, d in zip(S.FOUR, decisions):
            i = f"{person}_{scanner}_1"; people.append({"scan_id": i, "person": person, "scanner": scanner, "session": "1", "primary_set": "1"})
            rows += [{"scan": i, "tool": t, "status": "ok", "pattern": d if t == "FLAMeS" else 1 - d} for t in S.TOOLS]
    for k in range(2, 7):
        i = f"a_NOT1ACH_{k}"; people.append({"scan_id": i, "person": "a", "scanner": "NOT1ACH", "session": str(k), "primary_set": "0"}); rows.append({"scan": i, "tool": "FLAMeS", "status": "ok", "pattern": k % 2})
    return people, rows, [{"scan": r["scan_id"], "cortex_to_white_matter": 1.1, "ventricles_to_white_matter": .2} for r in people]


def test_pairs_of_flames_are_those_of_the_sealed_program():
    people, rows, contrast = example(); full = [*rows, *({"scan": r["scan_id"], "tool": t, "status": "ok", "pattern": 0} for r in people if r["primary_set"] == "0" for t in S.TOOLS[1:])]
    sealed, now = S.analyse(people, full, contrast), C.analyse(people, rows, contrast)
    assert now["pairs"] == {"FLAMeS": sealed["pairs"]["FLAMeS"]} and now["failed"] == {"FLAMeS": 0}
    assert now["lst_ai_first_sessions"] == sealed["lst_ai_first_sessions"]
    assert {s: c["pattern"]["FLAMeS"] for s, c in now["contrast"].items()} == {s: c["pattern"]["FLAMeS"] for s, c in sealed["contrast"].items()}


def test_the_sealed_program_is_left_as_it_was():
    before = S.TOOLS; C.analyse(*example()); assert S.TOOLS == before and len(before) == 5


def test_a_missing_tool_in_the_primary_set_stops_it():
    people, rows, contrast = example(); rows = [r for r in rows if not (r["tool"] == "LST-AI" and r["scan"] == "b_NOT1ACH_1")]
    try: C.analyse(people, rows, contrast)
    except AssertionError: return
    raise AssertionError("it counted an incomplete set")


def test_nine_groups_with_flames_alone():
    every = nine({t: {"k": 30, "n": 45} for t in MET}); alone = nine({"FLAMeS": {"k": 30, "n": 45}}); assert set(alone["result"]) == {"FLAMeS"} and alone["result"]["FLAMeS"] == every["result"]["FLAMeS"]
