"""Tests of the regions from other labels, with artificial heads and made-up decisions. Run: pytest posthoc/test_region_labels.py"""
import json
import random
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "code")]
import phantom
import region_check as rc
import region_labels as rl
import regions as r

MM = (1.0, 1.0, 1.0)


def image(data, affine=None):
    return nib.Nifti1Image(np.asarray(data).astype(np.int16), np.eye(4) if affine is None else affine)


@pytest.mark.parametrize("sides", [MM, (0.5, 0.5, 1.0)])
def test_the_same_regions_as_the_code_of_the_study(sides):
    """Random marks all over the head: the same marks, in the same order, in the same regions."""
    rng, lab = np.random.default_rng(4), phantom.anatomy()
    for _ in range(4):
        mask = np.zeros(phantom.SHAPE, bool)
        for _ in range(14):
            mask |= phantom.ball([rng.integers(4, n - 4) for n in phantom.SHAPE], rng.uniform(0.5, 5), sides)
        theirs = [sorted(c["regions"]) for c in r.components(mask, lab, sides) if r.large_enough(c)]
        assert [sorted(m) for m in rl.regions_of(mask, lab, sides)] == theirs and theirs
    assert rl.regions_of(np.zeros(phantom.SHAPE, bool), lab, sides) == []


def test_choroid_plexus_counts_as_ventricle():
    lab, mask = phantom.anatomy(), phantom.lesions(("PV",))
    assert rl.regions_of(mask, np.where(lab == 4, 31, lab), MM) == [["PV"]] and rl.regions_of(mask, np.where(lab == 4, 2, lab), MM) == [[]]


@pytest.mark.parametrize("lesion", rl.LESION)
def test_a_mark_labeled_as_lesion_in_the_cerebellum_is_still_infratentorial(lesion):
    lab, mask = phantom.anatomy(), phantom.lesions(("IT",))
    lab[mask] = lesion
    assert not np.isin(lab[mask], r.INFRATENTORIAL).any() and rl.regions_of(mask, lab, MM) == [["IT"]]
    deep, lab = phantom.lesions(("DEEP",)), phantom.anatomy()
    lab[deep] = lesion
    assert rl.regions_of(deep, lab, MM) == [[]]


def test_the_displacement():
    vent = np.isin(phantom.anatomy(), (4, 43))
    assert rl.best_shift(vent, vent, MM) == (0.0, 1.0)
    for move, sides in (((3, 0, 0), MM), ((-2, 4, 1), (0.5, 0.5, 1.0)), ((0, 0, -5), MM)):
        shift, dice = rl.best_shift(vent, np.roll(vent, move, (0, 1, 2)), sides)
        assert abs(shift - np.sqrt(sum((m * s) ** 2 for m, s in zip(move, sides)))) < 1e-6 and dice < 1
    grown = rl.grow(vent)                                                      # a program that draws them larger, in the same place
    assert rl.best_shift(vent, grown, MM)[0] == 0


def files(sites, moved=0):
    lab, mask = phantom.anatomy(), phantom.lesions(sites)
    fine = image(np.roll(lab, moved, 0))
    # WMH-SynthSeg writes on its own grid: one voxel more on the left
    own, shift = np.zeros([n + 1 for n in phantom.SHAPE], np.int16), np.eye(4)
    own[1:, 1:, 1:], shift[:3, 3] = np.where(mask, 77, lab), -1
    return {"labels_on_flair.nii.gz": fine, "wmhsynthseg.nii.gz": image(own, shift), "samseg_on_flair.nii.gz": image(np.where(mask, 99, lab)), "flames.nii.gz": image(mask), "lstai.nii.gz": image(mask),
            "mindglide.nii.gz": image(mask * 18)}


@pytest.mark.parametrize("sites", [(), ("PV",), ("PV", "JC"), ("JC", "IT"), ("PV", "JC", "IT", "DEEP")])
def test_one_scan(sites):
    out = rl.one_scan(files(sites), tuple(rl.MASKS))
    assert not out["failed"] and set(out["regions"]) == set(rl.MASKS)
    for by_source in out["regions"].values():
        assert set(by_source) == set(rl.LABELS)
        for marks in by_source.values():
            assert sorted(sum(marks, [])) == sorted(s for s in sites if s != "DEEP") and len(marks) == len(sites)
    seen = out["against_the_labels_on_flair"]["ventricles"]                    # the mark takes a few voxels of the ventricle in the labels on FLAIR
    assert seen["shift_mm"] == 0 and seen["dice"] > 0.99
    json.dumps(out)


def test_a_wrong_alignment_is_seen():
    out = rl.one_scan(files(("PV", "JC"), moved=4), ("FLAMeS",))
    assert out["against_the_labels_on_flair"]["ventricles"]["shift_mm"] == 4 and out["regions"]["FLAMeS"]["WMH-SynthSeg"] == [["JC"], ["PV"]]


def test_labels_without_ventricles_fail():
    f = files(("PV",))
    f["samseg_on_flair.nii.gz"] = image(np.where(np.isin(phantom.anatomy(), (4, 43)), 2, phantom.anatomy()))
    out = rl.one_scan(f, ("FLAMeS",))
    assert list(out["failed"]) == ["SAMSEG"] and set(out["regions"]["FLAMeS"]) == {"study", "WMH-SynthSeg"}


def made_up(change=0.0, seed=2):
    """74, 73, and 76 people; each region of the study's labels is left out by the other labels with probability `change`."""
    rng, rows, stored, site = random.Random(seed), [], {}, {}
    kinds = [["PV"], ["JC"], ["PV", "JC"], [], ["IT"]]
    for place, n in (("Leipzig", 74), ("NIMH", 73), ("Bonn", 76)):
        for i in range(n):
            scan, tools = f"{place}_{i:02d}", tuple(rl.MASKS) if place != "Bonn" else ("FLAMeS",)
            regions = {}
            for t in tools:
                marks = [rng.choice(kinds) for _ in range(rng.randint(0, 5))]
                regions[t] = {"study": marks, **{s: [[q for q in m if rng.random() >= change] for m in marks] for s in ("WMH-SynthSeg", "SAMSEG")}}
            rows.append({"scan": scan, "regions": regions, "failed": {}, "against_the_labels_on_flair": {p: {"shift_mm": rng.choice([0, 0.5, 1]), "dice": 0.9} for p in ("ventricles", "cortex")}})
            site[scan] = place
            stored[scan] = {t: (rc.pattern([frozenset(m) for m in regions[t]["study"]]), len(regions[t]["study"])) for t in tools}
    return rows, stored, site


def test_the_count():
    rc.DRAWS = 200
    rows, stored, site = made_up()
    same = rl.count(rows, stored, site)
    f = same["tools"]["FLAMeS"]
    assert f["study"] == f["SAMSEG"] == f["WMH-SynthSeg"] and f["study"]["planned"]["of"] == 147 and same["Bonn"]["SAMSEG"]["planned"]["of"] == 76 and same["same_decision_with_the_three"] == [147, 147]
    assert same["marks"]["SAMSEG"]["regions"]["PV"]["kappa"] == 1 and same["alignment"]["NIMH"]["ventricles"]["shift_mm"]["highest"] == 1 and not any(same["one_decision_in_ten_changed"].values())
    rows, stored, site = made_up(change=0.95)
    less = rl.count(rows, stored, site)
    assert not any(less["above_the_margin_with_both"].values()) and all(less["one_decision_in_ten_changed"].values()) and less["tools"]["FLAMeS"]["SAMSEG"]["planned"]["gained"] == 0
    json.dumps(less)


def test_the_count_stops_when_something_is_wrong():
    rows, stored, site = made_up()
    with pytest.raises(AssertionError): rl.count(rows[1:], stored, site)                                   # a scan is missing
    with pytest.raises(AssertionError): rl.count([{"scan": rows[0]["scan"], "error": "x"}, *rows[1:]], stored, site)
    met, n = stored["NIMH_05"]["FLAMeS"]
    stored["NIMH_05"]["FLAMeS"] = (not met, n)
    with pytest.raises(AssertionError): rl.count(rows, stored, site)                                       # the stored decision is not repeated


def test_the_stored_decisions():
    here = Path(__file__).resolve().parents[1]
    stored, site = rl.study_decisions(here / "results", here / "posthoc")
    young = [s for s in stored if site[s] != "Bonn"]
    assert len(young) == 147 and sum(stored[s]["FLAMeS"][0] for s in young) == 85 and [len(stored) - 147, sum(stored[s]["FLAMeS"][0] for s in stored if site[s] == "Bonn")] == [76, 37]
