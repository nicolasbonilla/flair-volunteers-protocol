"""The 18 scans that the registration check set aside in the main analysis (descriptive; added December 23, 2026, after all results).
Reads results/set_aside_rows.json (the study's decision code applied to their stored maps as if they had not been set aside) and
results/ventricle_volumes.json (volume of SynthSeg labels 4 and 43 on the FLAIR grid, every processed scan), both written by
cloud/set_aside_scans_kernel.py, and writes how many of the 18 met the pattern, the size of their ventricles, and the two FLAMeS
proportions with them. Usage: python code/set_aside_scans.py <out.json>
"""
import csv, json, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from statistics_p1 import exact_interval

TOOLS = ["FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"]
rows = json.load(open(ROOT / "results/set_aside_rows.json", encoding="utf-8"))
volume = {r["scan"]: r["ventricles_ml"] for r in json.load(open(ROOT / "results/ventricle_volumes.json", encoding="utf-8"))}
table = lambda p: csv.DictReader(open(ROOT / p, encoding="utf-8"))
age = {(r["cohort"], r["person"]): {"<50": "under 50", ">=50": "50 or older"}.get(r["age_group"]) for r in table("code/cohort_list.csv")}
done = {"under 50": {}, "50 or older": {}}
analyzed = {"Leipzig": set(), "PAN": set()}
for r in table("results/decisions.csv"):
    group = age.get((r["cohort"], r["person"]))
    if r["tool"] != "FLAMeS" or r["status"] != "ok" or r["cohort"] not in ("Leipzig", "NIMH", "PAN") or r["visit"] != "1" or not group:
        continue
    done[group][r["person"]] = int(r["pattern"])
    if (r["cohort"], group) in (("Leipzig", "under 50"), ("PAN", "50 or older")):
        analyzed[r["cohort"]].add(r["person"])
assert (len(done["under 50"]), sum(done["under 50"].values()), len(done["50 or older"]), sum(done["50 or older"].values())) == (147, 85, 329, 288)
out = {"set_aside": {}, "with_them": {}}
for cohort, group in (("Leipzig", "under 50"), ("PAN", "50 or older")):
    mine = [r for r in rows if r["scan"].startswith(cohort)]
    scans = sorted({r["scan"] for r in mine})
    size = lambda names: [round(float(x), 1) for x in np.percentile([volume[n] for n in names], (50, 25, 75))]
    kept = [n for n in volume if n.startswith(cohort) and n.endswith("_v1") and n.split("_")[1] in analyzed[cohort]]
    out["set_aside"][cohort] = {
        "scans": len(scans), "ratio_range": [min(r["ratio"] for r in mine), max(r["ratio"] for r in mine)],
        "pattern": {t: [sum(r["pattern"] for r in mine if r["tool"] == t and "pattern" in r), sum(1 for r in mine if r["tool"] == t and "pattern" in r)] for t in TOOLS},
        "ventricles_ml_median_quartiles": size(scans), "analyzed_people": len(kept), "analyzed_ventricles_ml_median_quartiles": size(kept)}
    k = sum(done[group].values()) + out["set_aside"][cohort]["pattern"]["FLAMeS"][0]
    n = len(done[group]) + len(scans)
    out["with_them"][group] = {"pattern": k, "people": n, "percent": round(100 * k / n, 1), "ci95": [round(100 * x, 1) for x in exact_interval(k, n)]}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=1)
print(json.dumps(out, indent=1))
