"""posthoc/GROUPS_PLAN.md, part D: TimeLesSeg, a tool released in 2026 that was designed to work whatever the scanner and the contrast.

Usage: python newer_tool.py decide <map.nii.gz> <flair.nii.gz> <labels_on_flair.nii.gz> <scan id>          prints one row; run where the map is made
       python newer_tool.py count <newer_tool.csv> <scanners_people.csv> <groups_people.csv> <rows.jsonl> <out.json>
The decision is that of the study, unchanged: registration check of scan_decide.py, then decide_person.py, which is given the map as a mask on its own
grid in the space of the FLAIR image (any value above zero is a lesion voxel). A failed check or a missing map is a failure, never a negative.
Written and tested with artificial data on 2026-12-23, before the tool was run on any scan that is counted here.
"""
import csv, json, sys
from pathlib import Path

import nibabel as nib
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "code"), str(HERE)]

TOOL = "TimeLesSeg"


def decide(map_file, flair_file, labels_file, scan):
    from decide_person import person                 # frozen study code
    from scan_decide import registration_check
    flair, labels = nib.load(str(flair_file)), nib.load(str(labels_file)); row = {"scan": scan, "tool": TOOL, "registration": registration_check(flair, labels)}
    try:
        if not row["registration"]["passed"]: raise ValueError("registration check failed")
        image = nib.load(str(map_file)); data = np.asanyarray(image.dataobj)
        if data.ndim != 3 or not np.isfinite(data).all(): raise ValueError("the map is not a 3D mask")
        lesion = nib.Nifti1Image((77 * (data > 0)).astype(np.int16), image.affine)          # 77 is the label that decide_person.py reads on a grid of its own
        row.update(status="ok", **{k: int(v) if isinstance(v, (bool, np.bool_)) else v for k, v in person(flair, labels, lesion, "WMH-SynthSeg").items()})
    except Exception as error: row.update(status="failed", error=f"{type(error).__name__}: {error}"[:300])
    return row


def difference_read(d):
    low, high = d["ci95"]
    return ("The proportion was again higher at NIMH than at Leipzig." if low > 0 else "The proportion was lower at NIMH than at Leipzig." if high < 0 else "No difference between NIMH and Leipzig was shown.")


def count(study, scanner_people, group_people, rows):
    from groups import difference, estimate
    from scanners import FOUR, changed, share, table, test_of_the_plan
    seen = {r["scan"]: r for r in rows}; assert len(seen) == len(rows), "a scan has two rows"
    def one(scan): r = seen[scan]; return int(r["pattern"]) if r["status"] == "ok" else None                      # a scan without a row stops the program
    out = {"tool": TOOL}; both = {}
    for site in ("Leipzig", "NIMH"): both[site] = {r["scan_id"]: one(r["scan_id"]) for r in study if r["site"] == site}
    everybody = {**both["Leipzig"], **both["NIMH"]}; main = estimate(everybody); out["healthy_adults_younger_than_50"] = main
    main["read"] = {"above the margin": "The excess was also found with a tool released in 2026 that was designed to work whatever the scanner and the contrast.",
                    "below the margin": "The excess was not found with a tool released in 2026 that was designed to work whatever the scanner and the contrast.",
                    "inconclusive": "With a tool released in 2026 that was designed to work whatever the scanner and the contrast, the result was inconclusive."}.get(main["reading"], "No usable scan.")
    out["by_site"] = {s: estimate(d) for s, d in both.items()}; a, b = out["by_site"]["NIMH"], out["by_site"]["Leipzig"]
    out["NIMH_minus_Leipzig"] = d = difference((a["k"], a["n"]), (b["k"], b["n"])); d["read"] = difference_read(d)
    ok = [seen[s] for s in everybody if seen[s]["status"] == "ok"]
    out["marks"] = {"mean_per_person": round(float(np.mean([r["components_3mm"] for r in ok])), 1), "median_volume_ml": round(float(np.median([r["volume_ml"] for r in ok])), 3), "empty_maps": sum(r["components"] == 0 for r in ok)}
    where = {r["scan_id"]: (r["person"], r["scanner"], int(r["session"])) for r in scanner_people}; people = sorted({p for p, _, _ in where.values()})
    decision = {k: one(s) for s, k in where.items()}; decision = {k: v for k, v in decision.items() if v is not None}; x = table(decision, people, FOUR)
    by = {}
    for s in sorted({s for _, s, _ in where.values()}, key=lambda s: (s not in FOUR, s)):
        got = [v for (p, scanner, session), v in decision.items() if scanner == s and session == 1]; by[s] = share(sum(got), len(got))
    out["same_people_on_four_scanners"] = {"changed": changed(x), "exchange_test_outside_the_family_of_the_plan": test_of_the_plan(x), "by_scanner_first_sessions": by}
    out["new_groups"] = {g: estimate({r["scan_id"]: one(r["scan_id"]) for r in group_people if r["group"] == g}) for g in ("Stockholm", "Bonn epilepsy")}
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "decide": print(json.dumps(decide(*a[1:5])))
    else:
        read = lambda f: list(csv.DictReader(open(f, encoding="utf-8"))); rows = [json.loads(x) for x in open(a[4], encoding="utf-8") if x.strip()]
        r = count(read(a[1]), read(a[2]), read(a[3]), rows); Path(a[5]).write_text(json.dumps(r, indent=1), encoding="utf-8"); print(json.dumps(r, indent=1))
