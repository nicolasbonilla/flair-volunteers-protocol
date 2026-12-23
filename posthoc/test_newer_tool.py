"""posthoc/GROUPS_PLAN.md, parts C (marks), D, and E, on invented data. Usage: python -m pytest test_newer_tool.py -q"""
import csv, json, sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import expert_marks as em
import newer_tool as nt
import own_settings as own
from test_groups import SPACING, drawn, save_person


def save(path, x, affine=np.eye(4)): nib.save(nib.Nifti1Image(x, affine), path); return path


def head():
    """A small head: cortex around white matter, two lateral ventricles, brainstem; and a FLAIR in which the ventricles are dark."""
    a = np.full((40, 40, 40), 2, np.int16); a[:, 38:] = 41; a[:4] = 3; a[36:] = 42; a[16:18, 10:30, 18:24] = 4; a[22:24, 10:30, 18:24] = 43; a[18:22, 18:22, :6] = 16
    flair = np.full(a.shape, 100., np.float32); flair[np.isin(a, (4, 43))] = 30; return a, flair


def test_the_decision_is_that_of_the_study_whatever_the_grid_of_the_map(tmp_path):
    a, flair = head(); marks = np.zeros(a.shape, np.uint8); marks[12:16, 12:15, 19:22] = 1; marks[4:8, 20:24, 20:24] = 1          # one touches the ventricle and the other the cortex
    f, l, m = save(tmp_path / "f.nii.gz", flair), save(tmp_path / "l.nii.gz", a), save(tmp_path / "m.nii.gz", marks); r = nt.decide(m, f, l, "s")
    assert (r["status"], r["pattern"], r["PV"], r["JC"], r["IT"], r["components_3mm"]) == ("ok", 1, 1, 1, 0, 2)
    fine = np.repeat(np.repeat(np.repeat(marks, 2, 0), 2, 1), 2, 2); grid = np.diag([.5, .5, .5, 1.]); grid[:3, 3] = -.25                 # the same map on a grid of 0.5 mm
    assert {k: v for k, v in nt.decide(save(tmp_path / "g.nii.gz", fine, grid), f, l, "s").items()} == r
    assert nt.decide(save(tmp_path / "e.nii.gz", 0 * marks), f, l, "s")["pattern"] == 0
    bright = np.full(a.shape, 100., np.float32); assert nt.decide(m, save(tmp_path / "b.nii.gz", bright), l, "s")["status"] == "failed"          # the check of the registration
    assert nt.decide(tmp_path / "missing.nii.gz", f, l, "s")["status"] == "failed"


def study(leipzig, nimh, changing=6, failed=()):
    people = [dict(scan_id=f"Leipzig_{i}", site="Leipzig") for i in range(81)] + [dict(scan_id=f"NIMH_{i}", site="NIMH") for i in range(73)]
    scanners = [dict(scan_id=f"O_{p}_{s}", person=str(p), scanner=s, session="1") for p in range(20) for s in ("NOT1ACH", "NOT2ING", "OXF1PRI", "OXF2PRI")]
    groups = [dict(scan_id=f"G_{g}_{i}", group=g) for g, n in (("Stockholm", 45), ("Bonn epilepsy", 58)) for i in range(n)]
    met = lambda s: (int(s.split("_")[1]) < leipzig if s[0] == "L" else int(s.split("_")[1]) < nimh if s[0] == "N" else s.endswith("ACH") and int(s.split("_")[1]) < changing if s[0] == "O" else False)
    rows = [dict(scan=r["scan_id"], tool="TimeLesSeg", status="failed") if r["scan_id"] in failed or (r["scan_id"][0] == "L" and int(r["scan_id"].split("_")[1]) >= 74) else
            dict(scan=r["scan_id"], tool="TimeLesSeg", status="ok", pattern=int(met(r["scan_id"])), components=2, components_3mm=1, volume_ml=.5) for r in people + scanners + groups]
    return people, scanners, groups, rows


def test_the_count_and_the_fixed_readings():
    r = nt.count(*study(20, 65)); h = r["healthy_adults_younger_than_50"]
    assert (h["k"], h["n"], h["failed"]) == (85, 147, 7) and h["read"].startswith("The excess was also found") and r["NIMH_minus_Leipzig"]["read"] == "The proportion was again higher at NIMH than at Leipzig."
    four = r["same_people_on_four_scanners"]; assert four["changed"]["k"] == 6 and four["by_scanner_first_sessions"]["NOT1ACH"]["k"] == 6 and four["exchange_test_outside_the_family_of_the_plan"]["read"] == "yes" and r["new_groups"]["Stockholm"]["n"] == 45
    r = nt.count(*study(2, 3)); assert r["healthy_adults_younger_than_50"]["read"].startswith("The excess was not found") and r["NIMH_minus_Leipzig"]["read"].startswith("No difference")
    assert nt.count(*study(12, 12))["healthy_adults_younger_than_50"]["read"].endswith("the result was inconclusive.")
    people, scanners, groups, rows = study(20, 65)
    with pytest.raises(KeyError): nt.count(people, scanners, groups, rows[1:])
    with pytest.raises(AssertionError): nt.count(people, scanners, groups, rows + rows[:1])


def test_what_a_tool_marks_of_the_drawings(tmp_path):
    m = drawn(); m[88:96, 142:145, 9] = 2; m[104:112, 142:145, 9] = 2; m[60:66, 90:96, 9] = 3; m[96:98, 150:151, 15] = 3          # two rims, one lesion, one lesion below 3 mm
    marks = np.zeros(m.shape, np.uint8); marks[88:96, 142:145, 9] = 1; marks[104:106, 142:145, 9] = 1; marks[60:63, 90:96, 9] = 1; marks[20:30, 20:24, 3] = 1
    r = em.person(m, SPACING, marks); assert r["normal"]["half"] == [1, 2] and r["normal"]["any"] == [2, 2] and r["lesion"]["half"] == [1, 1] and r["marks"] == {"lesion": 1, "normal": 1, "neither": 1}
    turned = SPACING.copy(); turned[0, 0], turned[0, 3] = -.9, .9 * 199
    for who in ("001", "002", "003"): save_person(tmp_path / "masks", who, m, SPACING)
    (tmp_path / "maps/FLAMeS").mkdir(parents=True); save(tmp_path / "maps/FLAMeS/001.nii.gz", marks, SPACING); save(tmp_path / "maps/FLAMeS/002.nii.gz", marks[::-1], turned)
    s = em.main(tmp_path / "masks", tmp_path / "maps", tmp_path / "o.json")["FLAMeS"]
    assert (s["people"], s["people_without_a_map"]) == (2, 1) and s["half"]["normal"]["pct"] == 50 and s["half"]["lesion"]["pct"] == 100 and s["marks"]["neither"]["n"] == 6 and s["people_with_a_normal_region_marked"] == {"k": 2, "of_people_with_a_normal_region": 2}
    assert s["read"] == "FLAMeS marked 50.0% (95% CI 50.0 to 50.0) of the regions that the experts had drawn as normal and 100.0% (100.0 to 100.0) of those they had drawn as MS lesion."


def test_the_regions_that_lst_ai_writes(tmp_path):
    x = np.zeros((30, 30, 30), np.uint8); x[2:6, 2:6, 2:6] = 1; x[20:24, 20:24, 20:24] = 3; x[12, 12, 12] = 2          # periventricular; subcortical; a juxtacortical voxel
    assert own.own_regions(x, (1., 1., 1.)) == {"pattern": False, "pattern_any_size": True, "PV": True, "JC": False, "IT": False, "components": 3, "components_with_more_than_one_label": 0}
    x[12:16, 12:16, 12:16] = 4; r = own.row(save(tmp_path / "a.nii.gz", x), "s"); assert (r["status"], r["pattern"], r["IT"]) == ("ok", 1, 1)
    assert own.row(save(tmp_path / "b.nii.gz", x + 5), "s")["status"] == "failed" and own.row(tmp_path / "c.nii.gz", "s")["status"] == "failed"


def test_what_changed_with_the_other_settings():
    d = [dict(cohort="NIMH", person=str(i), visit="1", tool=t, status="failed" if i == 9 else "ok", pattern=str(int(i < 6))) for i in range(10) for t in ("FLAMeS", "LST-AI")]; people = [dict(scan_id=f"NIMH_{i}_v1", analyzed=str(int(i < 9))) for i in range(10)]
    scans = [f"NIMH_{i}_v1" for i in range(8)]; nine = [f"NIMH_{i}_v1" for i in range(9)]; rows = lambda s, met: [dict(scan=x, tool="LST-AI", status="ok", pattern=int(int(x.split("_")[1]) in met)) for x in s]
    r = own.count(d, scans, rows(scans, (0, 1, 2, 3, 4, 7)), people, rows(nine, (0, 1, 2, 3, 4)) + [dict(scan=nine[0], tool="FLAMeS", status="failed")], rows(nine, (0, 1)))
    f, l, again = r["FLAMeS_with_its_default_mirroring"], r["LST_AI_with_its_own_regions"], r["LST_AI_from_one_run_to_the_next"]
    assert (f["stored"]["k"], f["now"]["k"], f["changed"]["k"], f["changed"]["from_met_to_not"], f["changed"]["from_not_to_met"]) == (6, 6, 2, 1, 1)
    assert (l["k"], l["n"], l["reading"], l["same_map_with_the_regions_of_the_study"]["changed"]["k"]) == (2, 9, "inconclusive", 3) and (again["stored"]["k"], again["now"]["k"], again["changed"]["from_met_to_not"]) == (6, 5, 1)
    with pytest.raises(AssertionError): own.count(d, scans, rows(scans[1:], ()), people, rows(nine, ()), rows(nine, ()))


def test_the_lists():
    here = Path(__file__).resolve().parent.parent / "worklists"; people = list(csv.DictReader(open(here / "newer_tool.csv", encoding="utf-8"))); drawn_scans = [x.split("\t")[0] for x in open(here / "mirroring.tsv", encoding="utf-8")]
    assert len(people) == 154 and sum(r["analyzed"] == "1" for r in people) == 147 and len(set(drawn_scans)) == 30 and set(drawn_scans) <= {r["scan_id"] for r in people if r["analyzed"] == "1"} and sum(s.startswith("NIMH") for s in drawn_scans) == 15
