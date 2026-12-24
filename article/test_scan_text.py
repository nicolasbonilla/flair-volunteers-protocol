"""The readings of the plan and of its note, on invented studies. Usage: python -m pytest test_scan_text.py -q"""
import csv, json, re, sys
from pathlib import Path

import pytest

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / "posthoc"), str(Path(__file__).parent)]
import beside as B
import marks as M
import scanners as sc
from scan_text import files, p_value, sentences

BANNED = ("first", "false", "specificity", "equivalent", "likelihood ratio", "as often as")
KINDS = {2: [("PV",), ("JC",)], 1: [("PV", "JC")], 0: []}                                                          # met also with each mark counted once; met only because one mark touches two regions; not met


def invented(tmp, chance, failed=(), aside=(), once=None, repeats=True):
    """chance[scanner]: which of the 20 people meet the pattern there; once[scanner]: which of them also with each mark counted once (all, if it is not given).
    failed: technical failures; aside: scans that failed the registration check, with their outlines on the brain."""
    people, rows, zones, sizes, marks = [], [], [], [], []
    for i in range(20):
        p = f"sub-{i:02d}"
        for s in sc.FOUR + (("NOT3GEM", "OXF3TRI") if i < 10 else sc.GE):
            for session in range(1, 7 if repeats and ((i < 5 and s == "OXF1PRI") or (i >= 16 and s == "NOT4GEP")) else 2):
                scan = f"SC_{s}_{p}_s{session}"; met = int(i in chance.get(s, ())); two = 2 * met if once is None or i in once.get(s, ()) else met
                people.append({"scan_id": scan, "person": p, "scanner": s, "session": session, "primary_set": int(s in sc.FOUR and session == 1)}); error = "download failed" if scan in failed else "ValueError: registration check failed" if scan in aside else None
                rows += [{"scan": scan, "tool": t, "status": "failed", "error": error} if error else {"scan": scan, "tool": t, "status": "ok", "pattern": met, "pattern_separate": 0, "components": met, "components_3mm": met, "volume_ml": .2 * met} for t in sc.TOOLS]
                ms = [{"extent_mm": 5.0, "zone": "other", "regions": list(k), "regions_1mm": list(k), "points": [[0, 0, 0]]} for k in KINDS[two]]
                zones.append({"scan": scan, "tool": "FLAMeS", "status": "ok", "pattern": bool(met), "without_both": bool(met), "n3mm": {"cap": 0, "posterior": 0, "other": len(ms)}}); marks.append({"scan": scan, "status": "ok", "structures": {}, "marks": ms})
                sizes.append({"scan": scan, "tool": "FLAMeS", "status": "ok", "by_lambda": {"15": False}})
    with open(tmp / "people.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(people[0])); w.writeheader(); w.writerows(people)
    for name, data in {"rows": rows, "zones": zones, "e1": sizes, "marks": marks}.items(): (tmp / f"{name}_scanners.jsonl").write_text("\n".join(map(json.dumps, data)))
    (tmp / "viewed_scanners.csv").write_text("scan,outlines\n" + "".join(f"{s},on\n" for s in aside))
    return sc.main(tmp / "people.csv", tmp, tmp / "scanners.json"), B.scanners(json.loads(json.dumps(people)), tmp)


@pytest.fixture(autouse=True)
def quicker(monkeypatch):
    test = sc.exchange_test; monkeypatch.setattr(sc, "exchange_test", lambda x: test(x, exchanges=5000)); real = B.against_repeat; monkeypatch.setattr(B, "against_repeat", lambda v: real(v, 2000, 500))


def clean(s):
    legend = s["FIGURE 2 LEGEND"]; assert len(legend.split()) <= 120 and not legend.endswith(".") and set(s["TABLE 1"]) == set(sc.FOUR), len(legend.split())
    text = " ".join(v for v in s.values() if v and isinstance(v, str)).lower()
    assert not [w for w in BANNED if w in text.split() or (" " in w and w in text)] and "⟦" not in text and "  " not in text and "etable" not in text and not re.search(r"nan\b|none,|\{|\}", text)
    assert len(s["RESULTS"].split()) < 330 and len(s["ABSTRACT"].split()) <= 34 and len(s["ABSTRACT CONCLUSION"].split()) <= 9 and len(s["DISCUSSION SCANNER"].split()) < 125, (len(s["RESULTS"].split()), len(s["ABSTRACT"].split()), len(s["DISCUSSION SCANNER"].split()))
    return s


DIFFER = {"NOT1ACH": range(2), "NOT2ING": range(4), "OXF1PRI": range(14), "OXF2PRI": range(15)}
over = lambda pct: {"over_people": {"people": 20, "mean_pct": pct, "ci95": [pct - 5, pct + 5]}}
PLACES = lambda two: {"same_person_two_scanners": over(two), "same_person_same_scanner": over(90.0), "other_people_two_scanners": over(25.0)}


def test_a_difference_between_scanners(tmp_path):
    s = clean(sentences(*invented(tmp_path, DIFFER), places=PLACES(81.0)))
    assert s["READING"] == "differ" and "13 of 20 people (65.0%" in s["RESULTS"] and "The proportion of healthy people placed in the pattern differed between scanners, each with its own protocol, in the same people" in s["RESULTS"]
    assert "none of the scanners in 5, one in 1, two in 10, three in 2, and all four in 2" in s["RESULTS"] and "2 of 20 people on the Philips Achieva, 4 on the Philips Ingenia, 14 on the Siemens Prisma A, and 15 on the Siemens Prisma B; Cochran's Q = 33.0, p < 0.001." in s["RESULTS"] and s["ABSTRACT"] == "In 20 healthy people imaged on four scanners, the decision changed in 13 (strict count, 13), and the proportion differed between scanners (10% to 75%) with both counts." and s["ABSTRACT CONCLUSION"] == "The scanner and its protocol matter."
    assert "With the strict count, the decision changed in 13 of 20 people, and the proportion also differed (p < 0.001)." in s["RESULTS"] and s["TABLE 3"] == "; in the same people, 10% to 75% on four scanners"
    assert "Of the 80 FLAMeS maps, 45 were empty." in s["RESULTS"] and "In each of these 13 people, at least one of the four decisions was wrong, unless the brain had changed between the visits." in s["RESULTS"]
    assert "In the nine people with six sessions on one scanner, a change of scanner changed the decision more than a repeat on the same scanner: two sessions gave different decisions in" in s["RESULTS"] and "Most marks lay in the same place on another scanner: 81% (95% CI 76.0–86.0) were marked again within 3 mm, against 90% in another session on the same scanner and 25% in the map of another person." in s["RESULTS"] and s["STRENGTH"] == "Between scanners, each person was their own control." and s["LETTER"].startswith("In 20 healthy people imaged on four scanners")
    assert "seem to follow something in that brain" in s["DISCUSSION SCANNER"] and s["CONCLUSION"].startswith("In the same people, the proportion still changed")


def test_a_difference_that_rests_on_marks_in_two_regions(tmp_path):
    s = clean(sentences(*invented(tmp_path, DIFFER, once={x: range(2) for x in DIFFER}), places=PLACES(41.0)))
    assert s["READING"] == "differ, not strict" and "the decision changed in 0 of 20 people." in s["RESULTS"] and all("not shown" in s[k] for k in ("ABSTRACT", "CONCLUSION", "DISCUSSION OPENING", "DISCUSSION SCANNER", "LETTER")) and s["TABLE 3"] == ""
    assert "Most marks were not marked again on another scanner: 41%" in s["RESULTS"] and "but this was not shown with the strict count" in s["ABSTRACT"] and s["ABSTRACT CONCLUSION"] == "" and "follow the image more than the brain" in s["DISCUSSION SCANNER"]
    s = clean(sentences(*invented(tmp_path, DIFFER, once={"NOT1ACH": (0, 1), "NOT2ING": (0, 1, 2), "OXF1PRI": (0, 3, 4), "OXF2PRI": (1, 5, 6)}))); assert "and a difference between scanners was not shown (p = " in s["RESULTS"] and s["READING"] == "differ, not strict"


def test_changes_without_a_systematic_difference(tmp_path):
    s = clean(sentences(*invented(tmp_path, {"NOT1ACH": (0, 1, 2, 3), "NOT2ING": (4, 5, 6, 7), "OXF1PRI": (8, 9, 10, 11), "OXF2PRI": (12, 13, 14, 15)})))
    assert s["READING"] == "not shown" and "No systematic difference between these four scanners was shown" in s["RESULTS"] and "16 of 20" in s["RESULTS"] and s["ABSTRACT"].endswith("; neither count showed a systematic difference between scanners (20% to 20%).") and s["ABSTRACT CONCLUSION"] == "Two scans of one person could disagree." and s["CONCLUSION"] == "One person could receive different decisions from one scan to another." and s["TABLE 3"] == "" and "a change of scanner still changed the decision more than a repeat" in s["DISCUSSION SCANNER"]


def test_a_difference_that_only_the_strict_count_shows(tmp_path):
    even = {"NOT1ACH": range(0, 10), "NOT2ING": range(2, 12), "OXF1PRI": range(4, 14), "OXF2PRI": range(6, 16)}; s = clean(sentences(*invented(tmp_path, even, once={"NOT1ACH": (), "NOT2ING": (), "OXF1PRI": range(4, 14), "OXF2PRI": range(6, 16)})))
    assert s["READING"] == "not shown, but strict" and all("only with the strict count" in s[k] or "except with the strict" in s[k] for k in ("ABSTRACT", "DISCUSSION OPENING", "DISCUSSION SCANNER", "LETTER")) and s["ABSTRACT"].endswith("scanners differed only with the strict count, not the planned one (50% to 50%).") and "No systematic difference between these four scanners was shown" in s["RESULTS"]
    assert "With the strict count, the decision changed in 12 of 20 people, and the proportion differed (p < 0.001)." in s["RESULTS"] and s["TABLE 3"] == ""


def test_a_difference_that_one_person_does_not_show(tmp_path):
    r, b = invented(tmp_path, DIFFER); b["scanner_against_repeat"]["decision"].update(P=.21, difference=.04, ci95=[-.08, .2]); s = clean(sentences(r, b))
    assert "it was not shown that a change of scanner changes the decision more than a repeat on the same scanner: two sessions gave different decisions in" in s["RESULTS"] and "(difference, 4 points; 95% CI −8 to 20; one-sided p = 0.21)." in s["RESULTS"] and "only nine people allowed that comparison" in s["DISCUSSION SCANNER"]


def test_few_changes(tmp_path):
    s = clean(sentences(*invented(tmp_path, {x: range(6) for x in ("NOT1ACH", "NOT2ING", "OXF1PRI")} | {"OXF2PRI": range(8)})))
    assert s["READING"] == "few changes" and "The decision was the same on the four scanners in 18 of 20 people (6 met the pattern, 12 did not); with so few changes, the test could not show a difference" in s["RESULTS"]
    assert s["CONCLUSION"] == "On four other scanners, most people received the same decision each time." and "18 of 20 people received the same decision" in s["DISCUSSION OPENING"] and "With the strict count, the decision changed in 2 of 20 people, too few to read the test." in s["RESULTS"] and "18 (strict count, 18); 30% to 40% met the pattern on each scanner." in s["ABSTRACT"]
    s = clean(sentences(*invented(tmp_path, {x: range(12) for x in sc.FOUR}, once={"NOT1ACH": (), "NOT2ING": (), "OXF1PRI": range(12), "OXF2PRI": range(12)}))); assert s["READING"] == "few changes" and s["ABSTRACT"].endswith("only the strict count differed between scanners.")


def test_a_failed_scan_is_told(tmp_path):
    chance = {"OXF1PRI": range(12), "OXF2PRI": range(12)}; s = clean(sentences(*invented(tmp_path, chance, failed=("SC_NOT1ACH_sub-19_s1",))))
    assert "Of the 20 people, 19 had four usable scans" in s["RESULTS"] and "between 12 and 13 of 20" in s["RESULTS"] and "With the failed scans counted as met" not in s["RESULTS"] and "Of the 79 FLAMeS maps" in s["RESULTS"] and "0 of 19 people on the Philips Achieva, 0 of 20 on the Philips Ingenia" in s["RESULTS"] and "cross, failed scan" in s["FIGURE 2 LEGEND"] and s["ABSTRACT"].startswith("In 19 healthy people with four usable scans") and "19 people" in s["DISCUSSION OPENING"] and "In the 19 healthy people with a usable scan" in s["LETTER"] and "rests on 19 people" in s["LIMITS"]
    s = clean(sentences(*invented(tmp_path, chance, aside=("SC_NOT1ACH_sub-00_s1",)))); assert "although their outlines lay on the brain, the decision changed in 12 of 20 people (p < 0.001)." in s["RESULTS"]


def test_too_few_people_until_the_scans_set_aside_are_counted(tmp_path):
    aside = tuple(f"SC_NOT1ACH_sub-{i:02d}_s1" for i in range(12, 19)); s = clean(sentences(*invented(tmp_path, DIFFER, aside=aside)))
    assert s["READING"] == "differ" and s["RESULTS"].startswith("Of the 20 people, 13 had four usable scans, too few for the planned test.") and "which left 20 people. FLAMeS did not give the same decision on the four scanners in 13 of 20 people" in s["RESULTS"]
    s = clean(sentences(*invented(tmp_path, DIFFER, failed=aside))); assert s["READING"] == "too few people" and "the test between scanners is not read" in s["RESULTS"] and s["DISCUSSION OPENING"] == s["TABLE 3"] == s["STRENGTH"] == "" and "could not be settled" in s["CONCLUSION"] and "could not be settled" in s["ABSTRACT CONCLUSION"]


def test_the_students_and_the_files(tmp_path):
    share = lambda k, n, low, high, failed=(): {"k": k, "n": n, "pct": round(100 * k / n, 1), "ci95": [low, high], "failed": list(failed)}
    r, b = invented(tmp_path, DIFFER); (tmp_path / "beside.json").write_text(json.dumps(b)); (tmp_path / "students.json").write_text(json.dumps({"OXF2PRI": share(4, 12, 9.9, 65.1), "with_the_three_sites": share(37, 133, 20.4, 36.3)}))
    f = files(tmp_path, ("scanners", "beside", "students", "places")); assert set(f) == {"scanners", "beside", "students"}; s = clean(sentences(f.pop("scanners"), **f))
    assert s["STUDENTS"] == "On the scanner model and head coil used for the students, those of 4 of 12 other participants of these ages met it, 37 of 133 in all (27.8%; 95% CI 20.4–36.3)."
    shown = "\n".join(__import__("make_etable_scan").table(r, None, json.loads((tmp_path / "students.json").read_text()) | {"OXF1PRI": share(3, 12, 5.5, 57.2)})); assert "4 of 12 on the Siemens Prisma B" in shown and "3 of 12 on the Siemens Prisma A (32 channels)" in shown


def test_the_primary_set_with_the_main_tool_only(tmp_path):
    invented(tmp_path, DIFFER, repeats=False); people = [r for r in csv.DictReader(open(tmp_path / "people.csv")) if r["primary_set"] == "1"]
    r = sc.main(tmp_path / "people.csv", tmp_path, tmp_path / "scanners_primary.json", primary=True, not_run=("LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")); s = clean(sentences(r, B.scanners(people, tmp_path)))
    assert s["READING"] == "differ" and "Holm" not in s["RESULTS"] and "six sessions" not in s["RESULTS"] and "\n\n" not in s["RESULTS"] and s["RESULTS"].endswith("(Supplementary Tables 20 and 24).")


def test_two_programs_that_do_not_agree_stop(tmp_path):
    r, b = invented(tmp_path, DIFFER); b["as_planned"]["changed"]["k"] += 1
    with pytest.raises(AssertionError): sentences(r, b)


def test_p_values_are_written_as_in_the_journal():
    assert [p_value(x) for x in (.0004, .0123, .049, .2, .87)] == ["p < 0.001", "p = 0.012", "p = 0.049", "p = 0.20", "p = 0.87"]


def test_the_supplementary_tables(tmp_path):
    import make_etable_scan as T
    r, b = invented(tmp_path, DIFFER, aside=("SC_NOT1ACH_sub-00_s1",)); part = {"marks": 1200, "marked_again": 900, "pct": 75.0}
    places = {k: {**v, "over_people_5_mm": v["over_people"], "by_zone": {z: part for z in ("cap", "posterior", "other")}, "by_size": {z: part for z in ("under_15_mm", "15_mm_or_more")}, "pairs_listed": 240, "pairs_with_a_failed_scan": 6, "pairs_poorly_aligned": 0, "median_distance_left_mm": .52} for k, v in PLACES(81.).items()}
    random = {s: {"at_random_mean_pct": 26.8, "at_random_p2.5_p97.5": [21.8, 30.6], "marks_in_the_two_zones_pct": 62.2} for s in b["as_planned"]["by_scanner_first_sessions"]}
    pairs = {"pairs": {t: {g: {w: {"people": 20, "mean_pct": 31.2, "ci95": [20., 40.]} for w in ("two_scanners", "one_scanner")} for g in ("eight_scanners", "without_the_GE_MR750")} for t in sc.TOOLS},
             "contrast": {s: {"scans_with_contrast": 10, "cortex_to_white_matter": 1.04 + i / 50, "ventricles_to_white_matter": .4 + i / 90, "pattern": {"FLAMeS": {"k": i, "n": 20, "pct": 5. * i}}} for i, s in enumerate(T.NAMES)}}
    groups = {"Leipzig": {"cortex_to_white_matter": 1.2, "ventricles_to_white_matter": .5, "pattern": {"k": 20, "n": 74, "pct": 27.0}}}
    for L in (T.table(r), T.table(r, pairs), T.added(r, b), T.added(r, b, random), T.added(r, b, random, pairs), T.added(r, b, random, pairs, groups), T.pairs_of_scans(b), T.pairs_of_scans(b, places)):
        rows = [x for x in L if x.startswith("|")]; assert len({x.count("|") for x in rows}) == 1, [x.count("|") for x in rows]; assert not re.search(r"nan\b|None|\{|\}", "\n".join(L)) and not [w for w in BANNED if re.search(rf"\b{w}\b", " ".join(L).lower())]
    s = "\n".join(T.added(r, b, random)); assert "The registration check set aside 1 scan of the 164" in s and "| As many components removed at random" in s and "Variance of log(1 + number" in "\n".join(T.table(r)) and "log(1 + FLAMeS volume" in "\n".join(T.table(r)) and "on the Achieva of this set, against" in "\n".join(T.table(r)) and "without the GE Discovery MR750" in "\n".join(T.table(r, pairs))
    s = "\n".join(T.added(r, b, random, pairs, groups)); assert "FLAIR signal of the lateral ventricles" in s and "Leipzig, 1.20 and 0.50, 27.0%" in s and "Rank correlation" in s and "| Strict count |" in s; assert "92.8%" in "\n".join(T.pairs_of_scans(b, places))
