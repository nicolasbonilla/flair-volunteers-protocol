"""Tests with artificial data for beside.py (written before any result of the scanner plan or of the groups plan was seen)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import beside as B
import marks as M

MARK = {"both": ("PV", "JC"), "pv": ("PV",), "jc": ("JC",), "far": ()}
FOUR = B.FOUR


def write(folder, name, scans, viewed=None, wider=None):
    """scans: {scan: list of kinds of mark, or None for a scan that failed the registration check, ("aside", kinds) with its marks, or "technical"}"""
    rows, zones, marks = [], [], []
    for scan, kinds in scans.items():
        if kinds == "technical": rows.append({"scan": scan, "tool": "FLAMeS", "status": "failed", "error": "download failed"}); continue
        aside = isinstance(kinds, tuple); kinds = kinds[1] if aside else kinds
        ms = [{"extent_mm": 5.0, "zone": "other", "regions": list(MARK[k]), "regions_1mm": list(MARK["both"] if wider and k == wider else MARK[k]), "points": [[0, 0, 0]]} for k in kinds]; met = M.met(ms)
        rows.append({"scan": scan, "tool": "FLAMeS", "status": "failed", "error": "ValueError: registration check failed"} if aside else {"scan": scan, "tool": "FLAMeS", "status": "ok", "pattern": int(met)})
        zones.append({"scan": scan, "tool": "FLAMeS", "status": "ok", "pattern": met, "without_both": met, "n3mm": {"cap": 0, "posterior": 0, "other": len(ms)}}); marks.append({"scan": scan, "status": "ok", "structures": {}, "marks": ms})
    for n, d in (("rows", rows), ("zones", zones), ("marks", marks)): (folder / f"{n}_{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in d), encoding="utf-8")
    (folder / f"viewed_{name}.csv").write_text("scan,outlines\n" + "".join(f"{s},{v}\n" for s, v in (viewed or {}).items()), encoding="utf-8")


def study(kinds):
    """20 people, first sessions on the four scanners. kinds(person, scanner) -> list of marks"""
    people = [{"scan_id": f"{p}|{s}", "person": f"p{p:02d}", "scanner": s, "session": "1"} for p in range(20) for s in FOUR]; return people, {f"{p}|{s}": kinds(p, s) for p in range(20) for s in FOUR}


def test_a_difference_that_rests_on_marks_in_two_regions(tmp_path):
    people, scans = study(lambda p, s: ["both"] if s == FOUR[0] else ["pv"]); write(tmp_path, "scanners", scans); r = B.scanners(people, tmp_path)
    assert r["as_planned"]["changed"]["k"] == 20 and r["as_planned"]["exchange_test"]["P"] < .001 and r["each_mark_once"]["changed"]["k"] == 0 and r["read"].endswith("not shown with each mark counted once") and r["read_in"] == "as_planned"
    people, scans = study(lambda p, s: ["pv", "jc"] if s == FOUR[0] else ["pv"]); write(tmp_path, "scanners", scans); assert B.scanners(people, tmp_path)["read"].endswith("also with each mark counted once")
    people, scans = study(lambda p, s: ["pv"]); write(tmp_path, "scanners", scans); assert B.scanners(people, tmp_path)["read"] == "not read"
    people, scans = study(lambda p, s: ["pv", "jc"] if (p + FOUR.index(s)) % 4 == 0 else ["pv"]); write(tmp_path, "scanners", scans); assert B.scanners(people, tmp_path)["read"] == "a difference between scanners was not shown"


def test_scans_set_aside_count_only_after_they_were_viewed(tmp_path):
    people, scans = study(lambda p, s: ["pv", "jc"] if s == FOUR[0] else ["pv"])
    for p in range(8): scans[f"{p}|{FOUR[1]}"] = ("aside", ["pv"])
    seen = {f"{p}|{FOUR[1]}": "on" if p < 6 else "off" for p in range(8)}; scans[f"19|{FOUR[2]}"] = "technical"
    write(tmp_path, "scanners", scans, {**seen, f"0|{FOUR[1]}": "maybe"})
    with pytest.raises(AssertionError): B.scanners(people, tmp_path)
    write(tmp_path, "scanners", scans, dict(list(seen.items())[1:]))
    with pytest.raises(AssertionError): B.scanners(people, tmp_path)
    write(tmp_path, "scanners", scans, seen); r = B.scanners(people, tmp_path)
    assert (r["as_planned"]["exchange_test"]["people"], r["with_the_scans_set_aside"]["exchange_test"]["people"], r["read_in"], r["technical_failures"]) == (11, 17, "with_the_scans_set_aside", [f"19|{FOUR[2]}"])
    assert r["as_planned"]["exchange_test"]["read"].startswith("no") and r["read"].endswith("also with each mark counted once") and len(r["of_them_with_the_outlines_on_the_brain"]) == 6


def test_scanner_against_repeat_by_hand():
    v = {("a", "X", i): d for i, d in enumerate((1, 1, 0), start=1)}; v[("a", "Y", 1)] = 0; v[("a", "Z", 1)] = 0; v[("a", B.MR750, 1)] = 1; v[("b", "X", 1)] = 1
    r = B.against_repeat(v, 2000); assert (r["people"], r["each_person"][0]["sessions"], r["each_person"][0]["other_scanners"]) == (1, 3, 2)         # b was imaged once on each scanner; the MR750 is left out
    assert (r["one_scanner"], r["two_scanners"], r["difference"]) == (round(2 / 3, 3), round(4 / 6, 3), 0.0)


def test_scanner_against_repeat_finds_a_scanner_and_ignores_noise():
    rng = np.random.default_rng(5); names = [f"S{i}" for i in range(6)]
    def sessions(rate): return {(p, s, i): int(rng.random() < rate(p, s)) for p in range(9) for s in names for i in range(1, 7 if s == names[p % 3] else 2)}
    assert B.against_repeat(sessions(lambda p, s: .97 if s == names[p % 3] else .03), 5000)["P"] < .001
    below = np.mean([B.against_repeat(sessions(lambda p, s: .5), 400)["P"] < .05 for _ in range(200)]); assert below < .11
    assert B.against_repeat({("a", "X", 1): 1}) == {"people": 0}


def test_groups(tmp_path):
    people = [{"scan_id": f"S{i}", "group": "Stockholm"} for i in range(45)] + [{"scan_id": f"E{i}", "group": "Bonn epilepsy"} for i in range(58)]
    scans = {f"S{i}": ["both"] if i < 20 else ["pv", "jc"] if i < 40 else ["pv"] for i in range(45)}; scans["S44"] = ("aside", ["pv", "jc"]); scans.update({f"E{i}": ["far"] for i in range(58)}); scans["E0"] = "technical"
    write(tmp_path, "groups", scans, {"S44": "on"}, wider="pv"); r = B.groups(people, tmp_path, (60, 121)); a = r["Stockholm"]
    assert (a["as_planned"]["k"], a["as_planned"]["n"], a["each_mark_once"]["k"], a["with_the_scans_set_aside"]["k"], a["contact_within_1_mm"]["k"]) == (40, 44, 20, 41, 44)
    c = a["same_scanner_model"]; assert c["as_planned_with_28_of_32_at_NIMH"]["against"] == {"three_siemens_sites": [33, 121], "NIMH": [28, 32]} and "again higher" in c["as_planned_with_28_of_32_at_NIMH"]["read"]
    assert c["contact_within_1_mm"]["against"]["three_siemens_sites"] == [60, 121] and "even higher than at NIMH" in c["contact_within_1_mm"]["read"]
    assert (B.G.SIEMENS, B.G.NIMH) == ((33, 121), (24, 28)) and r["Bonn epilepsy"]["as_planned"]["reading"] == "below the margin" and r["Bonn epilepsy"]["technical_failures"] == ["E0"]


def test_people_with_ms(tmp_path):
    nib = pytest.importorskip("nibabel"); from test_marks import brain
    lab, mask = brain(); eye = np.eye(4); stored = []
    for person, full in (("P1", True), ("P2", False), ("P3", True)):
        nib.save(nib.Nifti1Image(lab, eye), tmp_path / f"mslesseg_{person}_T1_labels_on_flair.nii.gz"); nib.save(nib.Nifti1Image(mask if full else np.zeros_like(mask), eye), tmp_path / f"{person}.nii.gz")
        two = [{"extent_mm": 5, "regions": ["PV", "JC"]}]; stored += [{"case": f"mslesseg_{person}_T1", "tool": "expert", "components": [] if person == "P3" else two}, {"case": f"mslesseg_{person}_T1", "tool": "FLAMeS", "components": two}]
    (tmp_path / "ms.jsonl").write_text("".join(json.dumps(r) + "\n" for r in stored)); r = B.people_with_ms(tmp_path, tmp_path, tmp_path / "ms.jsonl")
    assert (r["people"], r["met_on_the_expert_map"], r["of_them_met_with_TimeLesSeg"]["k"], r["of_them_met_with_FLAMeS"]["k"], r["kept_75_percent"]) == (3, 2, 1, 2, False)
