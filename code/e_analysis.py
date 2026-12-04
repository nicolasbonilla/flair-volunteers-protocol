"""Exploratory analyses E1-E3 of PROTOCOL_v6 section 16, from the rows of cloud/vm_extra.sh. Labelled exploratory everywhere.

Usage: python e_analysis.py cohort_list.csv decisions.csv <out folder of run extra-1> e_results.json
  decisions.csv  the registered rows (collate.py): which scans completed each tool (a failure is never a negative)
  out folder     e_rows/<scan>.jsonl, e3/<person>.jsonl, mslesseg/<case>.jsonl
Populations as in analyse.py: under 50 = Leipzig and NIMH first visits; 50 or more = every first visit except GRAND
(masked input, D3), which is reported apart. A person enters a tool's E1 rows only if that tool completed in the registered
run and in e_rows. Check first: at lambda = 3 mm e_rows must give the registered "pattern" for every completed scan.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from guarantee import ALPHA, DELTA, LAMBDAS, calibrate, transfer
from statistics_p1 import exact_interval

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
PRIMARY_COHORTS = ("Leipzig", "NIMH")
MASKED_INPUT = ("GRAND",)
CALIBRATION_COHORTS = ("Leipzig", "NIMH", "PAN")
E4 = ("Over 50 (and with vascular risk factors or migraine) the 2024 McDonald criteria ask for specific evidence besides "
      "the brain pattern: a spinal cord lesion, positive CSF, or Select 6 CVS (Solomon et al., Neurology 2026).")


def read_jsonl(folder, pattern):
    out = []
    for f in sorted(Path(folder).glob(pattern)):
        out += [json.loads(line) for line in open(f, encoding="utf-8") if line.strip()]
    return out


def share(k, n):
    low, high = exact_interval(k, n) if n else (None, None)
    return {"positives": k, "n": n, "proportion": round(k / n, 4) if n else None, "interval": [low, high]}


def main(list_path, decisions_path, folder, out_path):
    people = {(r["cohort"], r["person"]): r for r in csv.DictReader(open(list_path, encoding="utf-8", newline=""))
              if r["development"] == "0" and r["visit"] == "1"}
    registered = {}
    for r in csv.DictReader(open(decisions_path, encoding="utf-8", newline="")):
        registered[(r["cohort"], r["person"], int(r["visit"]), r["tool"])] = r
    by_scan = defaultdict(dict)
    for r in read_jsonl(Path(folder) / "e_rows", "*.jsonl"):
        by_scan[r["scan"]][r["tool"]] = r
    result = {"label": "EXPLORATORY (PROTOCOL_v6 section 16); never replaces a registered result",
              "alpha": ALPHA, "delta": DELTA, "lambdas_mm": list(LAMBDAS)}

    # check: e_rows at 3 mm against the registered decision
    compared, differ, missing = 0, [], []
    for (cohort, person, visit, tool), r in registered.items():
        if r["status"] != "ok":
            continue
        e = by_scan.get(f"{cohort}_{person}_v{visit}", {}).get(tool)
        if not e or e.get("status") != "ok":
            missing.append(f"{cohort}_{person}_v{visit} {tool}")
            continue
        compared += 1
        if int(e["by_lambda"]["3"]) != int(r["pattern"]):
            differ.append(f"{cohort}_{person}_v{visit} {tool}")
    result["check_3mm"] = {"compared": compared, "differ": len(differ), "differ_list": differ[:20],
                           "missing": len(missing), "missing_list": missing[:20]}

    def rows_for(keys, tool):
        rows = []
        for cohort, person in keys:
            r = registered.get((cohort, person, 1, tool))
            e = by_scan.get(f"{cohort}_{person}_v1", {}).get(tool)
            if r and r["status"] == "ok" and e and e.get("status") == "ok":
                rows.append({int(k): v for k, v in e["by_lambda"].items()})
        return rows

    def group(keys_filter):
        return [k for k, p in people.items() if keys_filter(k[0], p["age_group"])]
    under_50 = group(lambda c, a: c in PRIMARY_COHORTS and a == "<50")
    over_50 = group(lambda c, a: c not in MASKED_INPUT and a == ">=50")
    cohort_keys = {c: group(lambda cc, a, c=c: cc == c and a in ("<50", ">=50")) for c in CALIBRATION_COHORTS + MASKED_INPUT}

    # E1
    e1 = {}
    for tool in TOOLS:
        t = {"curve": {}, "by_age": {}, "by_cohort": {}}
        for name, keys in (("under 50", under_50), ("50 or more", over_50), *((c, k) for c, k in cohort_keys.items())):
            rows = rows_for(keys, tool)
            t["curve"][name] = {str(lam): share(sum(bool(r[lam]) for r in rows), len(rows)) for lam in LAMBDAS}
        for cal, app in (("under 50", "50 or more"), ("50 or more", "under 50")):
            keys = {"under 50": under_50, "50 or more": over_50}
            lam, steps = calibrate(rows_for(keys[cal], tool))
            t["by_age"][f"calibrated {cal}"] = {"lambda_star_mm": lam, "steps": steps,
                                                f"applied to {app}": transfer(rows_for(keys[app], tool), lam)}
        for cal in CALIBRATION_COHORTS:
            lam, steps = calibrate(rows_for(cohort_keys[cal], tool))
            t["by_cohort"][f"calibrated {cal}"] = {
                "lambda_star_mm": lam, "steps": steps,
                **{f"applied to {c}" + (" (masked input)" if c in MASKED_INPUT else ""): transfer(rows_for(cohort_keys[c], tool), lam)
                   for c in CALIBRATION_COHORTS + MASKED_INPUT if c != cal}}
        e1[tool] = t
    result["E1"] = e1

    # E2 (healthy: other tools = those that completed, up to 4)
    def confirmed(keys, m):
        k = n = 0
        for cohort, person in keys:
            r = registered.get((cohort, person, 1, "FLAMeS"))
            e = by_scan.get(f"{cohort}_{person}_v1", {}).get("FLAMeS confirmed")
            if r and r["status"] == "ok" and e and e.get("status") == "ok":
                n += 1
                k += bool(e["by_m"][str(m)])
        return share(k, n)
    result["E2"] = {name: {f"m={m}": confirmed(keys, m) for m in (1, 2, 3)}
                    for name, keys in (("under 50", under_50), ("50 or more", over_50))}

    # MSLesSeg: the price of E1 and E2 (people with MS)
    ms = defaultdict(dict)
    for r in read_jsonl(Path(folder) / "mslesseg", "*.jsonl"):
        ms[r["case"]][r["tool"]] = r
    price = {"cases": len(ms), "label": "people with MS (MSLesSeg first visit); never enters an estimate about healthy people"}
    for tool in ("FLAMeS", "LST-AI", "SAMSEG"):
        ok = [v[tool] for v in ms.values() if v.get(tool, {}).get("status") == "ok"]
        price[tool] = {"curve": {str(lam): share(sum(bool(r["by_lambda"][str(lam)]) for r in ok), len(ok)) for lam in LAMBDAS},
                       "at_lambda_star": {k.replace("calibrated ", "calibrated on "): (v["lambda_star_mm"],
                                          share(sum(bool(r["by_lambda"][str(v["lambda_star_mm"])]) for r in ok), len(ok))
                                          if v["lambda_star_mm"] else None)
                                          for k, v in {**e1[tool]["by_age"], **e1[tool]["by_cohort"]}.items()}}
    conf = [v["FLAMeS confirmed"] for v in ms.values() if v.get("FLAMeS confirmed", {}).get("status") == "ok"]
    price["E2 FLAMeS confirmed (other tools: LST-AI, SAMSEG)"] = {
        f"m={m}": share(sum(bool(r["by_m"][str(m)]) for r in conf), len(conf)) for m in (1, 2)}
    result["MSLesSeg"] = price

    # E3
    e3 = defaultdict(list)
    for r in read_jsonl(Path(folder) / "e3", "*.jsonl"):
        cohort, person = r["person"].split("_", 1)
        both_ok = all(registered.get((cohort, person, v, r["tool"]), {}).get("status") == "ok" for v in (1, 2))
        if r.get("status") == "ok" and both_ok:
            e3[r["tool"]].append(r["new_marks"])
    result["E3"] = {"label": "descriptive; never called false or new disease (section 16)",
                    **{t: {**share(sum(c > 0 for c in e3[t]), len(e3[t])),
                           "marks_per_person": sorted(e3[t])} for t in TOOLS}}
    result["E4"] = E4
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    return result


if __name__ == "__main__":
    r = main(*sys.argv[1:5])
    print(json.dumps(r["check_3mm"]))
