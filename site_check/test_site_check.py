"""Tests of site_check.py on artificial heads. Run: python -m pytest site_check"""
import csv
import subprocess
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1] / "code")]
import phantom
import site_check as sc

EYE = np.eye(4)


def image(data, affine=EYE, kind=np.int16):
    return nib.Nifti1Image(np.asarray(data).astype(kind), affine)


def flair(ventricle=40):
    lab = phantom.anatomy()
    return image(np.where(np.isin(lab, (4, 43)), ventricle, np.where(lab > 0, 100, 0)))


@pytest.mark.parametrize("sites,met", [((), False), (("PV",), False), (("PV", "JC"), True), (("JC", "IT"), True), (("DEEP", "PV"), False)])
def test_one_scan(sites, met):
    r = sc.one_scan(flair(), image(phantom.anatomy()), image(phantom.lesions(sites) * 7))
    assert r["pattern"] is met and r["marks_3mm"] == len(sites) and r["empty"] is (not sites)


def test_a_mark_that_touches_both_counts_once():
    bridge = np.zeros(phantom.SHAPE, bool)
    bridge[8:33, 47:50, 49:52] = True                                          # from the cortex to the ventricle
    r = sc.one_scan(flair(), image(phantom.anatomy()), image(bridge))
    assert r["PV"] and r["JC"] and r["pattern"] and not r["pattern_each_mark_once"] and r["marks_3mm"] == 1


def test_what_is_wrong_is_a_failure():
    good, lesions = image(phantom.anatomy()), image(phantom.lesions(("PV", "JC")))
    moved = np.eye(4)
    moved[0, 3] = 15
    for f, a, m in ((flair(ventricle=100), good, lesions), (flair(), good, image(phantom.lesions(()), moved)), (flair(), image(phantom.anatomy(), moved), lesions),
                    (flair(), good, image(phantom.lesions(("PV",)) + 2 * phantom.lesions(("JC",)).astype(int))), (flair(), good, image(np.zeros((4, 4))))):
        with pytest.raises(ValueError):
            sc.one_scan(f, a, m)


def test_labels_on_another_grid_of_the_same_space():
    lab = phantom.anatomy()
    padded, shift = np.zeros([n + 6 for n in lab.shape], np.int16), np.eye(4)
    padded[3:-3, 3:-3, 3:-3], shift[:3, 3] = lab, -3
    marks = image(phantom.lesions(("PV", "JC")))
    assert sc.one_scan(flair(), image(padded, shift), marks) == sc.one_scan(flair(), image(lab), marks)


def test_the_readings_of_the_article():
    assert sc.reading(4, 10) == "above the margin" and sc.reading(3, 10) == "inconclusive against the margin"
    assert sc.reading(0, 29) == "below the margin" and sc.reading(0, 28) == "inconclusive against the margin"
    assert [round(x, 3) for x in sc.interval(85, 147)] == [0.494, 0.659]


def test_from_the_table_to_the_summary(tmp_path):
    nib.save(flair(), tmp_path / "f.nii.gz")
    nib.save(image(phantom.anatomy()), tmp_path / "a.nii.gz")
    for name, sites in (("both", ("PV", "JC")), ("none", ())):
        nib.save(image(phantom.lesions(sites)), tmp_path / f"{name}.nii.gz")
    lines = ["person,group,flair,anatomy,lesions"] + [f"h{i},healthy,f.nii.gz,a.nii.gz,{'both' if i < 4 else 'none'}.nii.gz" for i in range(10)]
    lines += ["h10,Healthy,f.nii.gz,a.nii.gz,missing.nii.gz", "m0,ms,f.nii.gz,a.nii.gz,both.nii.gz", "m1,ms,f.nii.gz,a.nii.gz,none.nii.gz"]
    (tmp_path / "people.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("site_check.py")), str(tmp_path / "people.csv"), str(tmp_path / "rows.csv")], capture_output=True, text=True, check=True)
    assert "Healthy people: 11 scans, 1 failed" in r.stdout and "in the brain DIS pattern: 4 of 10 (40.0%; 95% CI 12.2-73.8), above the margin of 12%" in r.stdout
    assert "counting the failed scans: between 36.4% and 45.5%" in r.stdout and "1 of 2 (50.0%" in r.stdout and "failed: h10 FileNotFoundError" in r.stdout and "not a validated test" in r.stdout
    rows = list(csv.DictReader(open(tmp_path / "rows.csv", encoding="utf-8")))
    assert len(rows) == 13 and rows[0]["pattern"] == "true" and rows[4]["empty"] == "true" and rows[10]["status"] == "failed"
