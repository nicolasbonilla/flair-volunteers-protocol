"""Does an automated lesion map place healthy people in the brain DIS pattern on this scanner? The check of the study, for another site, scanner, or program.

Usage: python site_check.py <people.csv> [rows.csv]
people.csv has one line per scan, with the columns
  person    any code
  group     healthy, or ms for people with known multiple sclerosis (their maps must still find the lesions)
  flair     the FLAIR image (NIfTI)
  anatomy   the SynthSeg labels, or any others with the FreeSurfer numbers, already in the space of the FLAIR image (README.md says how)
  lesions   the lesion map of the program: 0 is background and one other number is lesion; on the FLAIR grid
Paths are relative to the folder of people.csv. It prints the summary and, if asked, writes one line per scan. No image leaves the computer.

The regions, the 3-mm size, and the registration check are those of the study (code/regions.py, code/decide_person.py, code/scan_decide.py), without changes.
"""
import csv
import json
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy.stats import beta

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from decide_person import on_grid, same_grid
from regions import REGIONS, components, large_enough
from scan_decide import registration_check

MARGIN = 0.12                                              # upper limit for 4 of 82 healthy people in a blinded human reading (Gabelic 2014)
CAUTION = ("This is a proposal, not a validated test. A proportion below the margin does not show that the program is safe in people referred for suspected MS, "
           "and healthy people alone are not enough: a program that marks nothing would pass.")


def interval(k, n):
    """Exact 95% confidence interval (Clopper-Pearson)."""
    return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))


def reading(k, n):
    low, high = interval(k, n)
    return "above the margin" if low > MARGIN else "below the margin" if high < MARGIN else "inconclusive against the margin"


def one_scan(flair, anatomy, lesions):
    """The decision about one scan. Whatever is wrong with the images raises an error: a failure, never a negative."""
    for name, image in (("flair", flair), ("anatomy", anatomy), ("lesions", lesions)):
        if len(image.shape) != 3:
            raise ValueError(f"{name} is not 3D: {image.shape}")
    if not same_grid(lesions, flair):
        raise ValueError("the lesion map is not on the grid of the FLAIR image")
    values = np.unique(np.asanyarray(lesions.dataobj))
    if not np.isfinite(values).all() or len(values[values != 0]) > 1:
        raise ValueError("the lesion map must hold 0 and one other number")
    if not same_grid(anatomy, flair):
        anatomy = nib.Nifti1Image(on_grid(anatomy, flair).astype(np.int16), flair.affine)
    check = registration_check(flair, anatomy)
    if not check["passed"]:
        raise ValueError(f"registration check failed: {check}")
    sides = tuple(float(v) for v in np.sqrt((flair.affine[:3, :3] ** 2).sum(0)))
    marks = [c["regions"] for c in components(np.asanyarray(lesions.dataobj), np.asanyarray(anatomy.dataobj), sides) if large_enough(c)]
    reached = set().union(*marks)
    once = {"PV" if "PV" in m else next(iter(m)) for m in marks if m}          # each mark in one region only: periventricular if it touches both
    return {"pattern": len(reached) >= 2, "pattern_each_mark_once": len(once) >= 2, **{r: r in reached for r in REGIONS}, "marks_3mm": len(marks), "empty": not (values != 0).any()}


def run(table):
    folder, rows = Path(table).resolve().parent, []
    for r in csv.DictReader(open(table, encoding="utf-8-sig")):
        row = {"person": r["person"], "group": r["group"].strip().lower()}
        if row["group"] not in ("healthy", "ms"):
            raise SystemExit(f"{r['person']}: the group must be healthy or ms")
        try:
            row |= {"status": "ok", **one_scan(*(nib.load(str(folder / r[k].strip())) for k in ("flair", "anatomy", "lesions")))}
        except Exception as error:
            row |= {"status": "failed", "error": f"{type(error).__name__}: {error}"}
        rows.append(row)
    return rows


def summary(rows):
    out = {}
    for group in ("healthy", "ms"):
        every = [r for r in rows if r["group"] == group]
        good = [r for r in every if r["status"] == "ok"]
        if not every:
            continue
        n, out[group] = len(good), {"scans": len(every), "failed": len(every) - len(good)}
        for name in ("pattern", "pattern_each_mark_once") if n else ():
            k = sum(r[name] for r in good)
            out[group][name] = {"met": k, "of": n, "ci": interval(k, n)} | ({"against_the_margin": reading(k, n)} if group == "healthy" else {})
        out[group] |= {"at_least_one_region": sum(any(r[q] for q in REGIONS) for r in good), "empty_maps": sum(r["empty"] for r in good)}
        if len(good) < len(every) and n:                                       # what the failed scans could change
            k = out[group]["pattern"]["met"]
            out[group]["if_failed_scans_did_not_or_did_meet_it"] = [k / len(every), (k + len(every) - n) / len(every)]
    return out


def text(s):
    lines = []
    for group, title in (("healthy", "Healthy people"), ("ms", "People with known MS")):
        if group not in s:
            continue
        g = s[group]
        lines.append(f"{title}: {g['scans']} scans, {g['failed']} failed")
        for name, label in (("pattern", "in the brain DIS pattern"), ("pattern_each_mark_once", "the same, each mark counted for one region only")):
            if name in g:
                p = g[name]
                lines.append(f"  {label}: {p['met']} of {p['of']} ({100 * p['met'] / p['of']:.1f}%; 95% CI {100 * p['ci'][0]:.1f}-{100 * p['ci'][1]:.1f})" + (f", {p['against_the_margin']} of {MARGIN:.0%}" if group == "healthy" else ""))
        lines.append(f"  with at least one region marked: {g['at_least_one_region']}; empty maps: {g['empty_maps']}")
        if "if_failed_scans_did_not_or_did_meet_it" in g:
            a, b = g["if_failed_scans_did_not_or_did_meet_it"]
            lines.append(f"  counting the failed scans: between {100 * a:.1f}% and {100 * b:.1f}%")
    if "ms" not in s:
        lines.append("No people with known MS: this run cannot show whether the program still finds their lesions.")
    return "\n".join([*lines, CAUTION])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    result = run(sys.argv[1])
    print(text(summary(result)))
    for r in result:
        if r["status"] == "failed":
            print("failed:", r["person"], r["error"])
    if len(sys.argv) > 2:
        names = list(dict.fromkeys(k for r in result for k in r))
        with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, names, lineterminator="\n")
            w.writeheader()
            w.writerows([{k: json.dumps(v) if isinstance(v, bool) else v for k, v in r.items()} for r in result])
