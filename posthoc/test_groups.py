"""posthoc/GROUPS_PLAN.md on invented data. Usage: python -m pytest test_groups.py -q"""
import csv, gzip, io, json, sys, tarfile
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import expert_normal as en
import groups as g
import without_lesion as wl


def study(met, epilepsy=range(20), stay=range(12), failed=()):
    """45 people in Stockholm, of whom `met` meet the pattern; 58 with epilepsy, of whom `epilepsy` do and `stay` still do without their lesion."""
    people, rows, zones, sizes, lesion = [], [], [], [], []
    for group, n in (("Stockholm", 45), ("Bonn epilepsy", 58)):
        for i in range(n):
            s = f"G_{group.replace(' ', '')}_{i:02d}"; yes = i < met if group == "Stockholm" else i in epilepsy; bad = s in failed
            people.append({"scan_id": s, "group": group, "flair": "x_acq-T2sel_FLAIR.nii.gz" if i < 34 else "x_acq-tse3dvfl_FLAIR.nii.gz", "reading": "none" if group != "Stockholm" and i in (1, 2, 3, 40, 41) else "suspicion"})
            rows += [{"scan": s, "tool": t, "status": "failed"} if bad else {"scan": s, "tool": t, "status": "ok", "pattern": yes, "pattern_separate": False, "components": int(yes), "components_3mm": int(yes), "volume_ml": .3 * yes} for t in g.TOOLS]
            zones.append({"scan": s, "tool": "all" if bad else "FLAMeS", "status": "failed" if bad else "ok", "without_both": False}); sizes.append({"scan": s, "tool": "all" if bad else "FLAMeS", "status": "failed" if bad else "ok", "by_lambda": {"15": False}})
            if group != "Stockholm": lesion.append({"scan": s, "status": "failed"} if bad else {"scan": s, "status": "ok", "pattern_without": i in stay, "marks_removed": int(i in epilepsy and i not in stay)})
    return people, rows, zones, sizes, lesion


def test_the_readings_of_the_same_scanner_model():
    read = lambda k: g.analyse(*study(k))["Stockholm"]["same_scanner_model"]["read"]
    assert read(38) == "On the scanner model of NIMH in another hospital, the proportion was again higher than at the three Siemens sites at the same ages; no difference from NIMH was shown."
    assert read(25).endswith("and that of NIMH at the same ages, and differed from both.") and read(12) == "The high proportion of NIMH did not return on the same scanner model in another hospital."
    assert read(0).endswith("it was even lower than at the three Siemens sites.") and g.same_model({"k": 5, "n": 9})["read"].startswith("The proportion on the scanner model of NIMH in another hospital could not be told")


def test_the_known_counts_and_the_margin():
    r = g.analyse(*study(38))["Stockholm"]; f = r["tools"]["FLAMeS"]
    assert (f["k"], f["n"], f["reading"]) == (38, 45, "above the margin") and r["zone_rule"]["reading"] == "below the margin" and set(r["tools"]) == set(g.TOOLS)
    assert g.difference((38, 45), (33, 121))["ci95"][0] > 40


def test_epilepsy_with_and_without_the_lesion():
    r = g.analyse(*study(20))["Bonn epilepsy"]
    assert r["tools"]["FLAMeS"]["k"] == 20 and r["without_the_drawn_lesion"]["k"] == 12 and r["marks_on_the_drawn_lesion"] == {"people": 8, "marks": 8}
    assert r["protocol_of_the_controls"]["every_mark"]["n"] == 34 and r["other_protocol"]["every_mark"]["n"] == 24 and r["clinical_reading_without_pathology"]["every_mark"]["n"] == 5
    assert r["read"] == "In people examined for epilepsy, the result was inconclusive once the marks on their own lesion were left out."


def test_a_failed_scan_is_never_a_negative():
    r = g.analyse(*study(38, failed=("G_Stockholm_00", "G_Bonnepilepsy_00")))
    a, b = r["Stockholm"]["tools"]["FLAMeS"], r["Bonn epilepsy"]["without_the_drawn_lesion"]
    assert (a["k"], a["n"], a["failed"], a["bounds_pct"]) == (37, 44, 1, [82.2, 84.4]) and (b["n"], b["failed"]) == (57, 1)


def test_a_missing_or_repeated_row_stops():
    p, rows, *rest = study(38)
    with pytest.raises(AssertionError): g.analyse(p, rows[1:], *rest)
    with pytest.raises(AssertionError): g.analyse(p, rows + rows[:1], *rest)


def brain():
    """A small anatomy: ventricle (4), cortex (3), brainstem (16), white matter (2); 1 mm."""
    a = np.full((40, 40, 40), 2, np.int16); a[18:22, 10:30, 18:22] = 4; a[:4] = 3; a[18:22, 18:22, :6] = 16; return a


def test_marks_on_the_drawn_lesion_are_left_out(tmp_path):
    a = brain(); marks, lesion = np.zeros(a.shape, np.uint8), np.zeros(a.shape, np.uint8)
    marks[22:26, 12:15, 18:21] = 1                                     # touches the ventricle
    marks[3:8, 20:24, 20:24] = 1; lesion[8:12, 20:24, 20:24] = 1        # touches the cortex and, by a face, the drawn lesion
    every, without, removed = wl.without_lesion(marks, lesion, a, (1., 1., 1.)); assert (every, without, removed) == (True, False, 1)
    lesion[:] = 0; lesion[30:33, 30:33, 30:33] = 1; assert wl.without_lesion(marks, lesion, a, (1., 1., 1.)) == (True, True, 0)
    pack = lambda x: gzip.compress(nib.Nifti1Image(x, np.eye(4)).to_bytes())
    def tgz(files):
        with tarfile.open(tmp_path / "s.tgz", "w:gz") as t:
            for n, b in files.items(): i = tarfile.TarInfo(n); i.size = len(b); t.addfile(i, io.BytesIO(b))
    tgz({"flames.nii.gz": pack(marks), "labels_on_flair.nii.gz": pack(a)}); (tmp_path / "s.nii.gz").write_bytes(pack(lesion))
    with open(tmp_path / "p.csv", "w", newline="") as f: csv.writer(f).writerows([["scan_id", "lesion"], ["s", "x"], ["not_there", "x"], ["healthy", ""]])
    wl.main(tmp_path, tmp_path, tmp_path / "p.csv", tmp_path / "o.jsonl"); rows = [json.loads(x) for x in open(tmp_path / "o.jsonl")]
    assert rows[0] == {"scan": "s", "status": "ok", "pattern": True, "pattern_without": True, "marks_removed": 0} and rows[1]["status"] == "failed" and len(rows) == 2


SPACING = np.diag([.9, .9, 7., 1.])


def drawn(flip=False):
    """Two ventricles that diverge towards the back, on 20 slices of 7 mm."""
    m = np.zeros((200, 200, 20), np.int16)
    for j in range(40, 141):                                             # 91 mm from back (40) to front (140)
        away = int(6 + (140 - j) * .2); m[100 - away - 6:100 - away, j, 8:12] = 1; m[100 + away:100 + away + 6, j, 8:12] = 1
    return m[:, ::-1] if flip else m


def test_the_zones_of_a_drawn_mask():
    m = drawn(); m[88:96, 142:145, 9] = 2; m[104:112, 142:145, 9] = 2      # rims at the two frontal horns
    m[70:78, 34:38, 9] = 2                                                # behind the left occipital horn
    m[60:66, 90:96, 9] = 3; m[96:98, 150:151, 15] = 3                     # a lesion beside the middle of the ventricle; one below 3 mm
    r = en.person(m, SPACING); assert r["normal"]["regions"] == {"cap": 2, "posterior": 1, "other": 0} and r["lesion"]["regions"] == {"cap": 0, "posterior": 0, "other": 1}
    assert r["normal"]["mm3"]["cap"] > 0 and r["lesion"]["mm3"]["other"] > 0
    s = en.summary({f"p{i}": r for i in range(5)}); assert s["regions"]["normal"]["pct"] == 100 and s["regions"]["lesion"]["pct"] == 0 and s["regions"]["read"].startswith("The two zones held a larger share")


def test_a_mask_turned_back_to_front_or_without_ventricles_is_left_out():
    assert en.person(drawn(flip=True), SPACING) == {"left_out": "orientation"} and "left_out" in en.person(np.zeros((9, 9, 9), np.int16), SPACING)


def save_person(folder, who, mask, affine, high=1):
    """The three files of one person, as the data set gives them."""
    for value, kind in en.KINDS.items():
        d = folder / f"{kind}_Masks" / who; d.mkdir(parents=True, exist_ok=True); nib.save(nib.Nifti1Image(((mask == value) * high).astype(np.float32), affine), d / f"{who}_{kind}_Mask.nii.gz")


def test_reading_the_three_files_in_another_orientation(tmp_path):
    m = drawn(); m[88:96, 142:145, 9] = 2; m[60:66, 90:96, 9] = 3; turned = SPACING.copy(); turned[0, 0], turned[0, 3] = -.9, .9 * 199
    save_person(tmp_path, "001", m[::-1], turned, 255); mask, affine, twice = en.read_person(tmp_path, "001")
    assert np.array_equal(mask, m) and twice == 0 and en.person(mask, affine)["normal"]["regions"]["cap"] == 1 and en.everybody(tmp_path) == ["001"]
    x = (m == 3) | (m == 2); moved = SPACING.copy(); moved[1, 3] = 5; nib.save(nib.Nifti1Image(x.astype(np.uint8), moved), tmp_path / "abWMH_Masks/001/001_abWMH_Mask.nii.gz")
    with pytest.raises(ValueError): en.read_person(tmp_path, "001")                    # one of the three files is on another grid
    save_person(tmp_path, "002", m, SPACING); nib.save(nib.Nifti1Image(x.astype(np.uint8), SPACING), tmp_path / "abWMH_Masks/002/002_abWMH_Mask.nii.gz")
    mask, _, twice = en.read_person(tmp_path, "002"); assert twice == int((m == 2).sum()) and not (mask == 2).any()      # drawn twice: the lesion wins
    nib.save(nib.Nifti1Image(m.astype(np.uint8), SPACING), tmp_path / "nWMH_Masks/002/002_nWMH_Mask.nii.gz")
    with pytest.raises(ValueError): en.read_person(tmp_path, "002")                    # three values in one file
    (tmp_path / "nWMH_Masks/001/001_nWMH_Mask.nii.gz").rename(tmp_path / "gone.nii.gz")
    with pytest.raises(ValueError): en.read_person(tmp_path, "001")
