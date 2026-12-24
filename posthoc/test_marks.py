"""Tests with artificial data for marks.py (written before any result of the scanner plan or of the groups plan was seen)."""
import gzip
import io
import json
import sys
import tarfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marks as M

nib = pytest.importorskip("nibabel")
CENTERS = {2: (-25, 0, 20), 41: (25, 0, 20), 3: (-45, 5, 30), 42: (45, 5, 30), 4: (-12, 0, 10), 43: (12, 0, 10), 7: (-10, -50, -35), 46: (10, -50, -35), 8: (-25, -55, -35), 47: (25, -55, -35),
           10: (-10, -15, 5), 49: (10, -15, 5), 11: (-13, 15, 8), 50: (13, 15, 8), 12: (-25, 5, 0), 51: (25, 5, 0), 16: (0, -25, -30), 17: (-25, -20, -15), 53: (25, -20, -15)}


def person(*marks, turn=0.0, shift=(0, 0, 0), stretch=1.0):
    """A scan made by hand: structure centers and marks (center, extent, zone, regions), all moved together."""
    c, s = np.cos(turn), np.sin(turn); move = lambda p: (np.atleast_2d(np.asarray(p, float) * stretch) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + shift)
    return {"status": "ok", "structures": {str(k): move(v)[0].tolist() for k, v in CENTERS.items()},
            "marks": [{"extent_mm": e, "zone": z, "regions": list(r), "points": move([np.asarray(p) + (0, i, 0) for i in range(3)]).tolist()} for p, e, z, r in marks]}


CAP, BACK, FAR = ((-12, 30, 10), 6.0, "cap", ("PV",)), ((-12, -40, 10), 20.0, "posterior", ("PV", "JC")), ((40, 10, 40), 5.0, "other", ("JC",))


def test_a_turned_and_shifted_head_is_the_same_place():
    a, b = person(CAP, BACK), person(CAP, turn=0.4, shift=(12, -7, 30)); left, found = M.pair(a, b)
    assert left < 1e-6 and [z for z, _, _ in found] == ["cap", "posterior"] and found[0][2] < 1e-6 and found[1][2] > 60
    assert M.pair(a, person())[1][0][2] == np.inf                                    # an empty map marks nothing again


def test_a_mirrored_head_is_not_accepted_as_a_turn():
    b = person(CAP); b["structures"] = {k: [-v[0], v[1], v[2]] for k, v in b["structures"].items()}; b["structures"]["2"][2] += 9; b["structures"]["41"][2] -= 9
    assert M.alignment(person(), b)[1] > 5


def test_two_people_are_aligned_with_stretch():
    a, b = person(CAP), person(CAP, stretch=1.2, turn=0.2); assert M.alignment(a, b)[1] > 2 and M.alignment(a, b, one_person=False)[1] < 1e-6 and M.pair(a, b, False)[1][0][2] < 1e-6


def listed(plan): return [{"scan_id": f"{p}|{s}|{i}", "person": p, "scanner": s, "session": str(i)} for p, s, i in plan]


def test_places_by_hand():
    plan = [(p, s, 1) for p in "ab" for s in M.FOUR] + [("a", "OXF1PRI", 2)]; people = listed(plan)
    marks = {r["scan_id"]: person(CAP, FAR) if r["person"] == "a" else person(BACK) for r in people}; marks["a|NOT1ACH|1"] = person(CAP); marks["a|OXF1PRI|2"] = person(); marks["b|OXF2PRI|1"] = person()
    r = M.places(people, marks); two = r["same_person_two_scanners"]
    # a: scans with (CAP, FAR) on 3 scanners and (CAP) on the Achieva: CAP 12 of 12; FAR 6 of 9. b: 3 scans with BACK, one empty: 6 of 9.
    assert (two["pairs_listed"], two["all_marks"]["marks"], two["all_marks"]["marked_again"]) == (24, 30, 24)
    assert two["by_zone"]["cap"] == {"marks": 12, "marked_again": 12, "pct": 100.0} and two["by_zone"]["other"]["marked_again"] == 6 and two["by_size"]["15_mm_or_more"] == {"marks": 9, "marked_again": 6, "pct": 66.7}
    assert two["over_people"]["mean_pct"] == round(100 * (18 / 21 + 6 / 9) / 2, 1)
    own = r["same_person_same_scanner"]; assert (own["pairs_listed"], own["all_marks"]["marks"], own["all_marks"]["marked_again"]) == (2, 2, 0)
    assert r["other_people_two_scanners"]["all_marks"]["marked_again"] == 0 and r["other_people_two_scanners"]["pairs_listed"] == 24


def test_failed_scans_and_poor_alignments_are_left_out_and_counted():
    people = listed([("a", s, 1) for s in M.FOUR]); marks = {r["scan_id"]: person(CAP) for r in people}; del marks["a|NOT1ACH|1"]
    marks["a|NOT2ING|1"]["structures"] = {k: [v[0] * 1.3, v[1], v[2]] for k, v in marks["a|NOT2ING|1"]["structures"].items()}
    two = M.places(people, marks)["same_person_two_scanners"]; assert (two["pairs_listed"], two["pairs_with_a_failed_scan"], two["pairs_poorly_aligned"], two["all_marks"]["marks"]) == (12, 6, 4, 2)


def test_random_removal():
    both = [CAP, FAR]; marks = {f"s{i}": person(*both) for i in range(40)}; marks["t"] = person(FAR, BACK); r = M.at_random({"g": sorted(marks), "none": ["absent"]}, marks)
    g = r["g"]; assert (g["people"], g["as_produced"], g["zone_rule"], g["marks"], g["marks_in_the_two_zones_pct"]) == (41, 41, 0, 82, 50.0)
    # one of two marks removed at random never leaves two regions in "s"; in "t" the mark left is BACK (two regions by itself) half of the time
    assert g["at_random_mean_pct"] == pytest.approx(100 * 0.5 / 41, abs=.3) and r["none"] == {"people": 0}


def brain(turn=False):
    """A label map and a mask with one mark at a frontal horn, one at the cortex, and one voxel alone."""
    lab = np.zeros((60, 80, 60), np.int16); lab[5:55, 5:75, 5:55] = 2; lab[30:55, 5:75, 5:55] = 41; lab[20:26, 15:65, 28:34] = 4; lab[34:40, 15:65, 28:34] = 43; lab[5:8, 5:75, 5:55] = 3; lab[52:55, 5:75, 5:55] = 42; lab[25:35, 5:12, 5:12] = 16
    mask = np.zeros(lab.shape, np.uint8); mask[22, 65:69, 30] = 1; mask[8, 40:44, 30] = 1; mask[45, 40, 30] = 1
    return lab, mask


def test_measure_reads_the_files_and_follows_the_frozen_definitions(tmp_path):
    lab, mask = brain(); affine = np.array([[1, 0, 0, -30], [0, 1, 0, -40], [0, 0, 1, -30], [0, 0, 0, 1.0]])
    with tarfile.open(tmp_path / "x.tgz", "w:gz") as t:
        for name, data in (("labels_on_flair.nii.gz", lab), ("flames.nii.gz", mask)):
            b = gzip.compress(nib.Nifti1Image(data, affine).to_bytes()); m = tarfile.TarInfo(name); m.size = len(b); t.addfile(m, io.BytesIO(b))
    (tmp_path / "bad.tgz").write_bytes(b"nothing"); (tmp_path / "list").write_text("x\nbad\nabsent\n"); out = tmp_path / "marks.jsonl"
    M.measure(tmp_path, tmp_path / "list", out); M.measure(tmp_path, tmp_path / "list", out); rows = [json.loads(x) for x in open(out)]
    assert [(r["scan"], r["status"]) for r in rows] == [("x", "ok"), ("bad", "failed")]
    got = {(m["zone"], tuple(m["regions"]), m["extent_mm"]) for m in rows[0]["marks"]}; assert got == {("cap", ("PV",), 3.5), ("other", ("JC",), 3.5), ("other", (), 0.5)}
    assert all(m["regions"] == m["regions_1mm"] for m in rows[0]["marks"])            # voxels of 1 mm: the same thing
    assert rows[0]["structures"]["4"] == [-7.5, -0.5, 0.5] and min(p[1] for m in rows[0]["marks"] if m["zone"] == "cap" for p in m["points"]) == 25.0
    z = {"scan": "x", "tool": "FLAMeS", "status": "ok", "pattern": True, "without_both": False, "n3mm": {"cap": 1, "posterior": 0, "other": 1}}; zones = tmp_path / "zones.jsonl"
    write = lambda **k: zones.write_text(json.dumps({**z, **k}) + "\n" + json.dumps({"scan": "bad", "tool": "FLAMeS", "status": "failed"}) + "\n")
    write(); assert set(M.checked(out, zones, {"x", "bad"})) == {"x"}
    write(pattern=False)
    with pytest.raises(AssertionError): M.checked(out, zones, {"x", "bad"})
    write()
    with pytest.raises(AssertionError): M.checked(out, zones, {"x", "bad", "absent"})
    decided = tmp_path / "rows.jsonl"; decided.write_text("".join(json.dumps({"scan": s, "tool": "FLAMeS", "status": "failed"}) + "\n" for s in ("x", "bad"))); assert M.checked(out, zones, {"x", "bad"}, decided) == {}


def test_contact_within_1_mm_where_voxels_are_small():
    lab, mask = brain(); assert M.reach((1.0, 0.49, 0.49)) == (1, 2, 2) and M.reach((0.6, 0.47, 0.47)) == (2, 2, 2) and M.reach((1.2, 1.0, 0.8)) == (1, 1, 1)
    mask[:] = 0; mask[22, 66:76, 30] = 1; mask[22, 40:47, 36] = 1                          # one voxel is left between the first mark and the tip of the ventricle, two between the second and its roof
    small = np.diag([1, 0.49, 0.49, 1]); m = M.describe(mask, lab, small)["marks"]; assert [(x["regions"], x["regions_1mm"]) for x in m] == [([], []), ([], ["PV"])] or [(x["regions"], x["regions_1mm"]) for x in m] == [([], ["PV"]), ([], [])]
    assert all(x["regions"] == x["regions_1mm"] for x in M.describe(mask, lab, np.eye(4))["marks"])


def test_each_mark_once():
    both, pv, jc, it = ({"regions": r, "regions_1mm": r} for r in (["PV", "JC"], ["PV"], ["JC"], ["IT"]))
    assert M.met([both]) and not M.met_once([both]) and not M.met_once([both, pv]) and M.met_once([both, jc]) and M.met_once([pv, it]) and not M.met_once([]) and not M.met_once([{"regions": []}])
