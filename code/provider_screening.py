"""Post hoc (2026-12-23): how often each tool's map met the brain DIS pattern in the people whom their own providers had kept as healthy.
Leipzig: on the final list of included participants of that study (INDI, MPI-LEMON, name_match.csv), which used the FLAIR images for clinical
screening of incidental findings and excluded one person for brain pathology (Babayan et al., 2019).
NIMH: coded eligible (ds005752, phenotype/eligibility.tsv), a code based on all assessments, MRI included when performed (Nugent et al., 2022).
Prints and writes totals only, nothing per person.
Usage: python provider_screening.py <results/decisions.csv> <cohort_list.csv> [out.json]
"""
import csv, io, json, sys, urllib.request
from statistics_p1 import exact_interval

LEMON = "https://fcp-indi.s3.amazonaws.com/data/Projects/INDI/MPI-LEMON/name_match.csv"
NIMH = "https://raw.githubusercontent.com/OpenNeuroDatasets/ds005752/main/phenotype/eligibility.tsv"
TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-urllib"}), timeout=40).read().decode("utf-8-sig")


def kept_as_healthy():
    lemon = {r["Initial_ID"].strip() for r in csv.DictReader(io.StringIO(get(LEMON)))}
    codes = {}
    for r in csv.DictReader(io.StringIO(get(NIMH)), delimiter="\t"):
        codes.setdefault(r["participant_id"], set()).add(r["eligibility"])
    return {"Leipzig": lemon, "NIMH": {p for p, c in codes.items() if c == {"1"}}}


def count(decisions, cohort_list):
    group = {(r["cohort"], r["person"]): r["age_group"] for r in csv.DictReader(open(cohort_list, encoding="utf-8"))}
    healthy, out = kept_as_healthy(), {}
    rows = [r for r in csv.DictReader(open(decisions, encoding="utf-8")) if r["cohort"] in healthy and r["visit"] == "1" and r["status"] == "ok"]
    for name, g in (("under_50", "<50"), ("50_or_more", ">=50")):
        out[name] = {}
        for tool in TOOLS:
            v = {}
            for cohort in ("Leipzig", "NIMH"):
                mine = [r for r in rows if r["cohort"] == cohort and r["tool"] == tool and group[(cohort, r["person"])] == g]
                kept = [r for r in mine if r["person"] in healthy[cohort]]
                v[cohort] = {"analysed": len(mine), "met_all": sum(r["pattern"] == "1" for r in mine), "kept": len(kept), "met_kept": sum(r["pattern"] == "1" for r in kept)}
            k, n = sum(x["met_kept"] for x in v.values()), sum(x["kept"] for x in v.values())
            lo, hi = exact_interval(k, n)
            v["both"] = {"kept": n, "met_kept": k, "pct": 100 * k / n, "ci95": [100 * lo, 100 * hi]}
            out[name][tool] = v
    return out


if __name__ == "__main__":
    result = count(*sys.argv[1:3])
    for g, tools in result.items():
        for t, v in tools.items():
            b = v["both"]
            print(g, t, "Leipzig", v["Leipzig"], "NIMH", v["NIMH"], f"both {b['met_kept']}/{b['kept']} = {b['pct']:.1f}% ({b['ci95'][0]:.1f}-{b['ci95'][1]:.1f})")
    if len(sys.argv) > 3:
        json.dump(result, open(sys.argv[3], "w", encoding="utf-8"), indent=1)
