"""Tests of scanners.py with artificial data (written before any image of SCANNER_PLAN.md was downloaded)."""
import csv
import json
import sys
from functools import partial
from itertools import combinations, permutations, product
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "posthoc"), str(HERE.parent / "code")]
import scanners as sc  # noqa: E402

nan = np.nan


def test_same_decision_everywhere_is_no_change_and_p_is_one():
    x = np.array([[1, 1, 1, 1]] * 5 + [[0, 0, 0, 0]] * 15, float)
    assert sc.changed(x)["k"] == 0 and sc.changed(x)["n"] == 20
    assert sc.exchange_test(x) == {"Q": 0.0, "P": 1.0, "people": 20}


def test_changed_counts_people_and_gives_the_exact_interval():
    x = np.array([[1, 0, 0, 0]] * 10 + [[0, 0, 0, 0]] * 10, float)
    r = sc.changed(x)
    assert (r["k"], r["n"], r["pct"], r["ci95"]) == (10, 20, 50.0, [27.2, 72.8]) and r["bounds"] == [10, 10]
    assert r["people_by_number_of_scanners_with_the_pattern"] == [10, 10, 0, 0, 0]


def test_a_failed_scan_is_never_a_negative():
    x = np.array([[1, 1, 1, nan], [1, 0, nan, 1], [0, 0, 0, 0], [0, 0, 0, nan]])
    r = sc.changed(x)
    assert (r["k"], r["n"]) == (0, 1) and r["people_with_a_failed_scan"] == 3       # people with a failed scan leave the estimate
    assert r["bounds"] == [1, 3]                                         # the second changed whatever its failed scan would say; the others may have
    t = sc.test_of_the_plan(x)
    assert t["people"] == 1 and t["failed_scans_counted_as_met"]["people"] == t["failed_scans_counted_as_not_met"]["people"] == 4


def test_when_the_test_is_not_read():
    four_changed = np.array([[1, 0, 0, 0]] * 4 + [[0, 0, 0, 0]] * 16, float)
    three_changed = np.array([[1, 0, 0, 0]] * 3 + [[1, 1, 1, 1]] * 17, float)
    one_scanner_failed = np.column_stack([four_changed[:, :3], np.full(20, nan)])
    assert sc.test_of_the_plan(four_changed)["read"] == "yes" and "failed_scans_counted_as_met" not in sc.test_of_the_plan(four_changed)
    assert sc.test_of_the_plan(three_changed)["read"] == "no: too few people changed"
    assert sc.test_of_the_plan(one_scanner_failed)["read"] == "no: too few people without a failed scan"


def test_q_is_the_textbook_value():
    # Cochran's Q worked by hand: columns 3, 1, 0 of 3 people; rows 2, 1, 1 -> Q = 2*(3*10-16)/(3*4-6) = 4.667
    x = np.array([[1, 1, 0], [1, 0, 0], [1, 0, 0]], float)
    assert sc.exchange_test(x)["Q"] == 4.67


def test_exchange_p_equals_full_enumeration():
    x = np.array([[1, 1, 0], [1, 0, 0], [1, 0, 0], [0, 1, 0]], float)
    all_rows = [sorted(set(permutations(row))) for row in x]
    sums = [(np.sum(rows, 0) ** 2).sum() for rows in product(*all_rows)]
    exact = np.mean(np.array(sums) >= (x.sum(0) ** 2).sum())
    assert abs(sc.exchange_test(x)["P"] - exact) < 0.006


def test_a_strong_scanner_effect_is_found_and_no_effect_is_not():
    rng = np.random.default_rng(1)
    strong = np.column_stack([np.zeros(20), np.zeros(20), rng.random(20) < .8, rng.random(20) < .8]).astype(float)
    assert sc.exchange_test(strong)["P"] < .001
    false = np.mean([sc.exchange_test((rng.random((20, 4)) < .4).astype(float), exchanges=1000)["P"] < .05 for _ in range(300)])
    assert false < .09                                                  # 5% expected


def test_holm_is_the_textbook_procedure():
    assert sc.holm([.01, .04, .03, .005]) == [.03, .06, .06, .02] and sc.holm([.5, .6]) == [1.0, 1.0]


def test_four_sessions_equals_drawing_them():
    for values in ([1, 0, 0, 0, 0, 0], [1, 1, 0, 0, 0, 1], [1, 1, 1, 1, 1, 1], [0, nan, 0, 0, 1, 1]):
        good = [v for v in values if v == v]
        assert sc.four_of_them(values) == pytest.approx(np.mean([len(set(c)) > 1 for c in combinations(good, 4)]))
    assert np.isnan(sc.four_of_them([1, 0, 1, nan, nan, nan]))


def test_identical_scanners_and_repeated_sessions_give_the_same_figure():
    """The two figures of secondary analysis 3 must agree when a scanner changes nothing: same people, same chance on every scan."""
    rng, sessions, scanners = np.random.default_rng(3), [], []
    for _ in range(4000):
        level = 1 / (1 + np.exp(-(-1 + 1.5 * rng.normal())))
        sessions.append(sc.four_of_them((rng.random(6) < level).astype(float)))
        scanners.append(sc.differs((rng.random((1, 4)) < level).astype(float))[0])
    assert abs(np.mean(sessions) - np.mean(scanners)) < .03


def test_spread_puts_each_source_where_it_belongs():
    people = [f"p{i}" for i in range(20)]
    by_person, by_scanner = {}, {}
    for i, p in enumerate(people):
        for j, s in enumerate(sc.FOUR):
            by_person[(p, s, 1)], by_scanner[(p, s, 1)] = np.expm1(i / 4), np.expm1(j)
    scans = set(by_person) | {("p0", "OXF1PRI", 2)}
    a, b = sc.spread({**by_person, ("p0", "OXF1PRI", 2): 0}, people, scans), sc.spread({**by_scanner, ("p0", "OXF1PRI", 2): np.expm1(2)}, people, scans)
    assert a["people"] > 1 and a["scanners"] == 0 and b["scanners"] > 1 and b["people"] == 0 and b["sessions_on_one_scanner"] == 0


@pytest.fixture
def study(tmp_path, monkeypatch):
    """20 people; the pattern only on the two Prisma, and on the GE Premier in half of the people; one failed scan; repeats that never change."""
    monkeypatch.setattr(sc, "exchange_test", partial(sc.exchange_test, exchanges=5000))          # fewer exchanges only to test sooner
    people, rows, zones, sizes = [], [], [], []
    for i in range(20):
        p = f"sub-{i:02d}"
        for s in sc.FOUR + (("NOT3GEM", "OXF3TRI") if i < 10 else sc.GE):
            for session in range(1, 7 if (i == 0 and s == "OXF1PRI") or (i == 10 and s == "NOT4GEP") else 2):
                scan = f"SC_{s}_{p}_s{session}"
                people.append({"scan_id": scan, "person": p, "scanner": s, "session": session, "primary_set": int(s in sc.FOUR and session == 1)})
                met = int(s.endswith("PRI") or (s in sc.GE and i % 2 == 0))
                failed = scan == "SC_NOT1ACH_sub-19_s1"
                rows += [{"scan": scan, "tool": t, "status": "failed"} if failed else
                         {"scan": scan, "tool": t, "status": "ok", "pattern": met, "pattern_separate": 0, "components": 6 * met, "components_3mm": 5 * met, "volume_ml": .2 * met} for t in sc.TOOLS]
                zones.append({"scan": scan, "tool": "FLAMeS", "status": "ok", "without_both": failed})       # masks may exist although the scan failed its check
                sizes.append({"scan": scan, "tool": "FLAMeS", "status": "ok", "by_lambda": {"15": met == 1}})

    def write(**change):
        with open(tmp_path / "people.csv", "w", newline="") as f:
            w = csv.DictWriter(f, list(people[0])); w.writeheader(); w.writerows(people)
        for name, data in {"rows": rows, "zones": zones, "e1": sizes, **change}.items():
            (tmp_path / f"{name}_scanners.jsonl").write_text("\n".join(map(json.dumps, data)))
        return tmp_path / "people.csv", tmp_path, tmp_path / "out.json"
    return people, rows, zones, sizes, write


def test_the_whole_program_on_an_invented_study(study):
    people, *_, write = study
    r = sc.main(*write())
    made, rule = r["ways"]["FLAMeS, as produced"], r["ways"]["FLAMeS, zone rule"]
    assert made["changed_on_the_four_scanners"]["k"] == 19 and made["changed_on_the_four_scanners"]["bounds"] == [20, 20]
    assert made["exchange_test"]["P"] < .001 and made["exchange_test"]["read"] == "yes" and made["exchange_test"]["failed_scans_counted_as_met"]["people"] == 20
    assert rule["exchange_test"]["P"] == 1.0 and rule["changed_on_the_four_scanners"]["k"] == 0 and rule["changed_on_the_four_scanners"]["n"] == 19
    assert made["by_scanner"]["NOT1ACH"] == {**sc.share(0, 19), "failed": 1} and made["by_scanner"]["OXF1PRI"]["k"] == 20
    pair = made["GE_minus_Siemens"]["NOT4GEP - OXF1PRI"]
    assert (pair["people"], pair["only_a"], pair["only_b"]) == (10, 0, 5) and "p" not in pair and len(made["GE_minus_Siemens"]) == 4
    assert made["repeats"]["people_compared"] == 2 and made["repeats"]["four_sessions_on_one_scanner_pct"] == 0 and made["repeats"]["the_four_scanners_pct"] == 100
    holm = r["ways"]["LST-AI, as produced"]["exchange_test"]["P_holm_four_other_tools"]
    assert holm == pytest.approx(4 * made["exchange_test"]["P"], abs=2e-5) and "P_holm_four_other_tools" not in made["exchange_test"]
    assert r["empty_maps_first_sessions"]["FLAMeS"]["NOT2ING"] == 20 and r["empty_maps_first_sessions"]["FLAMeS"]["OXF1PRI"] == 0
    assert r["failed"] == [f"NOT1ACH {t} SC_NOT1ACH_sub-19_s1" for t in sorted(sc.TOOLS)]
    parts = r["spread_of_log_1_plus_components_of_at_least_3_mm"]
    assert parts["scanners"] > parts["people"] and parts["people_used"] == 19 and r["scans_listed"] == len(people)


def test_the_scanner_whose_results_were_known_enters_no_comparison(study):
    """Whatever the MR750 says, only its own proportion changes."""
    _, rows, *_, write = study
    before = sc.main(*write())["ways"]["FLAMeS, as produced"]
    other = [dict(r, pattern=1) if "NOT3GEM" in r["scan"] else r for r in rows]
    after = sc.main(*write(rows=other))["ways"]["FLAMeS, as produced"]
    assert after["by_scanner"].pop("NOT3GEM")["k"] == 10 and before["by_scanner"].pop("NOT3GEM")["k"] == 0 and after == before


def test_only_the_primary_set(study):
    *_, write = study
    r = sc.main(*write(), primary=True)
    assert r["scans_listed"] == 80 and set(r["ways"]["FLAMeS, as produced"]["by_scanner"]) == set(sc.FOUR)
    assert r["ways"]["FLAMeS, as produced"]["repeats"]["four_sessions_on_one_scanner_pct"] is None


def test_missing_repeated_and_left_out_results(study):
    _, rows, zones, _, write = study
    for change in ({"rows": rows[1:]}, {"rows": rows + rows[:1]}, {"zones": zones[1:]}):
        with pytest.raises(SystemExit):
            sc.main(*write(**change))
    without = [r for r in rows if r["tool"] != "SAMSEG"]
    with pytest.raises(SystemExit):
        sc.main(*write(rows=without))
    r = sc.main(*write(rows=without), not_run=["SAMSEG"])                # named by hand, it still counts as one of the four tests
    p = r["ways"]["LST-AI, as produced"]["exchange_test"]
    assert "SAMSEG, as produced" not in r["ways"] and p["P_holm_four_other_tools"] == pytest.approx(4 * p["P"], abs=2e-5)
