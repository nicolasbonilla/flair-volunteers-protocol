"""Tests of the region check with artificial data (no answer of the author is read). Run: pytest posthoc/test_region_check.py"""
import random
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import region_check as rc
from region_check_draw import REPEATS, draw

KINDS = [["PV"], ["JC"], ["PV", "JC"], [], ["IT"]]
KEY = {frozenset(v): k for k, v in rc.ANSWER.items()}


def made_up_study(seed=3):
    """74 and 73 people; 16 of the first site without a mark, as in the study."""
    rng, people = random.Random(seed), []
    for site, n, empty in (("Leipzig", 74, 16), ("NIMH", 73, 0)):
        for i in range(n):
            marks = [] if i < empty else [{"regions": rng.choice(KINDS)} for _ in range(rng.randint(1, 6))]
            people.append({"scan": f"{site}_{i:02d}", "group": site, "components": marks})
    return people


def answers(study, order, reader, blocks=(1,), finished=True, doubt=lambda r: False):
    regions = {(p["scan"], i): frozenset(c["regions"]) for p in study for i, c in enumerate(p["components"])}
    lines = [{"event": "answer", "block": 0, "position": 1, "code": "abc", "mark": 0, "answer": 4, "doubt": False, "seconds": 5, "t1_seen": True}]
    lines += [{"event": "answer", "block": r["block"], "position": r["position"], "code": r["code"], "mark": r["mark"], "answer": reader(regions[r["scan"], r["mark"]], r),
               "doubt": doubt(r), "seconds": 7, "t1_seen": False} for r in order if r["block"] in blocks]
    return lines + ([{"event": "finished"}] if finished else [])


@pytest.fixture(scope="module")
def data():
    study = made_up_study()
    rc.DRAWS = 200
    return study, [{**r, "repeat": bool(r["repeat"])} for r in draw(study)]


def test_the_rules():
    pv, jc, it, both, none = (frozenset(k) for k in (["PV"], ["JC"], ["IT"], ["PV", "JC"], []))
    assert rc.pattern([pv, jc]) and rc.pattern([both]) and rc.pattern([it, jc, none])
    assert not rc.pattern([pv, pv]) and not rc.pattern([none]) and not rc.pattern([])
    assert not rc.pattern_once([both]) and not rc.pattern_once([both, pv]) and rc.pattern_once([both, jc]) and rc.pattern_once([pv, it])


def test_the_draw(data):
    study, order = data
    assert order == [{**r, "repeat": bool(r["repeat"])} for r in draw(study)]                                    # the same every time
    shown = Counter((r["scan"], r["mark"]) for r in order if not r["repeat"])
    assert set(shown.values()) == {1} and len(shown) == sum(len(p["components"]) for p in study)                 # every mark, once
    block = {r["scan"]: r["block"] for r in order}
    assert all(block[r["scan"]] == r["block"] for r in order)                                                    # a person is in one block only
    assert Counter((s.split("_")[0], b) for s, b in block.items())["Leipzig", 1] == 20 == Counter((s.split("_")[0], b) for s, b in block.items())["NIMH", 1]
    where = {(r["scan"], r["mark"]): r["position"] for r in order if not r["repeat"]}
    again = [r for r in order if r["repeat"]]
    assert len(again) == REPEATS and all(r["block"] == 1 and r["position"] - where[r["scan"], r["mark"]] >= 50 for r in again)
    assert len({r["code"] for r in order}) == len(block) and [r["position"] for r in order] == list(range(1, len(order) + 1))


def test_a_reader_who_agrees(data):
    study, order = data
    r = rc.count(answers(study, order, lambda regions, _: KEY[regions]), order, study)
    p = r["planned"]
    assert (r["people"], p["lost"], p["gained"], p["software"]) == (40, 0, 0, p["author"]) and r["same_answer"] == r["marks"]
    assert abs(p["estimate"]["proportion"] - p["software_of_the_147"] / 147) < 1e-9 and p["estimate"]["ci"][0] < p["estimate"]["proportion"] < p["estimate"]["ci"][1]
    assert r["shown_twice"] == {"marks": 30, "same_answer": 30, "same_by_region": {"PV": 30, "JC": 30, "IT": 30}}
    assert all(v["kappa"] == 1 for v in r["regions"].values()) and r["no_region_for_the_software"]["author_gives_one"] == 0
    assert r["consistent"] and not r["one_decision_in_ten_changed"] and r["above_the_margin"] == {"planned": True, "each_mark_counted_once": True} and r["block_1_alone"] == p


def test_a_reader_who_sees_no_contact(data):
    study, order = data
    r = rc.count(answers(study, order, lambda *_: 5, blocks=range(1, 9)), order, study)
    p = r["planned"]
    assert (r["people"], r["blocks"], p["author"], p["gained"], p["lost"]) == (131, list(range(1, 9)), 0, 0, p["software_of_the_147"])
    assert p["estimate"] == {"met": 0, "of": 147, "proportion": 0, "ci": rc.exact(0, 147), "everybody_read": True} and not any(r["above_the_margin"].values())
    assert r["one_decision_in_ten_changed"] and r["block_1_alone"]["people_read"] == 40 and not r["block_1_alone"]["estimate"]["everybody_read"]


def test_everybody_read_is_a_plain_count(data):
    study, order = data
    r = rc.count(answers(study, order, lambda regions, _: 3 if regions else 5, blocks=range(1, 9)), order, study)
    met = sum(any(c["regions"] for c in p["components"]) for p in study)
    assert r["planned"]["estimate"]["met"] == met and r["each_mark_counted_once"]["author"] == 0
    assert r["above_the_margin"] == {"planned": True, "each_mark_counted_once": False}


def test_doubt(data):
    study, order = data
    r = rc.count(answers(study, order, lambda *_: 3, doubt=lambda _: True), order, study)
    assert r["doubtful_marks_as_the_software_says"]["planned"]["author"] == r["planned"]["software"] and r["doubtful_marks_in_no_region"]["planned"]["author"] == 0 and r["planned"]["author"] == 40
    assert r["planned"]["estimate"]["ci"][0] > rc.MARGIN and not r["above_the_margin"]["planned"]                # above only thanks to doubtful answers is not above


def test_a_reader_who_answers_at_random(data):
    study, order = data
    rng = random.Random(1)
    r = rc.count(answers(study, order, lambda *_: rng.randint(1, 5)), order, study)
    assert r["shown_twice"]["same_answer"] < rc.CONSISTENT and not r["consistent"]


def test_what_counts(data):
    study, order = data
    first = [r for r in order if r["block"] == 1]
    lines = answers(study, order, lambda regions, _: KEY[regions])
    with pytest.raises(SystemExit): rc.count(lines[:-1], order, study)                                           # not finished
    with pytest.raises(SystemExit): rc.count([e for e in lines if e.get("position") != first[7]["position"]], order, study)          # first block incomplete
    changed = lines[:-1] + [{**lines[1], "answer": 5}, lines[-1]]
    assert lines[1]["position"] == first[0]["position"]
    assert rc.read_answers(changed, order)[0][first[0]["position"]]["answer"] == 5                               # the last answer counts
    with pytest.raises(SystemExit): rc.count([{**e, "mark": 99} if e.get("position") == first[7]["position"] and e["block"] else e for e in lines], order, study)          # an answer to another mark
    half = answers(study, order, lambda regions, _: KEY[regions], blocks=(1, 2))
    half = [e for e in half if e.get("position") != next(r["position"] for r in order if r["block"] == 2)]
    assert rc.count(half, order, study)["blocks"] == [1]                                                         # an incomplete block does not


def test_a_line_cut_short(tmp_path):
    f = tmp_path / "a.jsonl"
    f.write_bytes(b'{"event": "opened"}\n{"event": "answer", "blo\n{"event": "finished"}\n')
    assert rc.events(f) == ([{"event": "opened"}, {"event": "finished"}], 1)


def test_the_estimate():
    sure = rc.estimate({"Leipzig": [(1, 1)] * 5 + [(0, 0)] * 15, "NIMH": [(1, 1)] * 18 + [(0, 0)] * 2}, {"Leipzig": 58, "NIMH": 73}, 85)
    assert abs(sure["proportion"] - 85 / 147) < 1e-12 and .4 < sure["ci"][0] < .52 and .63 < sure["ci"][1] < .75
    half = rc.estimate({"Leipzig": [(1, 0)] * 5 + [(0, 0)] * 15, "NIMH": [(1, 0)] * 18 + [(0, 0)] * 2}, {"Leipzig": 58, "NIMH": 73}, 85)
    assert abs(half["proportion"] - (85 / 147 - 58 / 147 * 5 / 20 - 73 / 147 * 18 / 20)) < 1e-9 and half["ci"][0] < rc.MARGIN
    assert 60 < sure["effective_size"] < 147 and half["effective_size"] < 60 and rc.estimate({"Leipzig": [(1, 0)] * 20, "NIMH": [(1, 0)] * 20}, {"Leipzig": 58, "NIMH": 73}, 85)["proportion"] == 0
    assert rc.exact(0, 10)[0] == 0 and rc.exact(10, 10)[1] == 1 and abs(rc.exact(85, 147)[0] - .494) < .001


def test_kappa():
    assert rc.kappa([(1, 1), (0, 0)]) == 1 and rc.kappa([(1, 0), (0, 1)]) == -1 and rc.kappa([(1, 1)]) is None and rc.kappa([]) is None
    assert abs(rc.kappa([(1, 1)] * 20 + [(1, 0)] * 5 + [(0, 1)] * 10 + [(0, 0)] * 15) - .4) < 1e-9
