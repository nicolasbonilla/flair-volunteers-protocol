"""The counts of posthoc/GROUPS_PLAN.md, parts A and B. Written and tested with artificial data on 2026-12-23, before any image of these groups was downloaded.

Usage: python groups.py <groups_people.csv> <folder> <out.json> [--not-run "tool: reason" ...]
  folder: rows_groups.jsonl (code/scan_decide.py), zones_groups.jsonl (the frozen zone rule), e1_groups.jsonl (minimum sizes), and
          without_lesion_groups.jsonl (posthoc/without_lesion.py; only the people with epilepsy)
Computed once, when every scan of both groups is finished. A failed scan is left out of each estimate and counted both ways in the bounds; a
missing or repeated row stops the program.
"""
import csv, json, sys
from pathlib import Path

import numpy as np
from scipy.stats import fisher_exact, norm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from statistics_p1 import exact_interval, failure_bounds, holm, reading  # noqa: E402  (the study's own functions)

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
SIEMENS, NIMH = (33, 121), (24, 28)          # FLAMeS as produced at 19 to 30 years: Leipzig, Bonn, and Copenhagen together, and NIMH (practical_questions.py)
CONTROLS = (37, 76)                          # FLAMeS as produced in the Bonn controls of the confirmation


def share(k, n):
    if n == 0: return {"k": 0, "n": 0}
    low, high = exact_interval(k, n); return {"k": int(k), "n": int(n), "pct": round(100 * k / n, 1), "ci95": [round(100 * low, 1), round(100 * high, 1)]}


def difference(a, b):
    """a minus b in points, with Newcombe's interval (1998, method 10)."""
    (x, n), (y, m), z = a, b, norm.ppf(.975)
    def wilson(k, t):
        p, c = k / t, 1 + z * z / t; mid, half = (p + z * z / (2 * t)) / c, z * np.sqrt(p * (1 - p) / t + z * z / (4 * t * t)) / c; return p, mid - half, mid + half
    (p, l1, u1), (q, l2, u2) = wilson(x, n), wilson(y, m); d = p - q
    return {"points": round(100 * d, 1), "ci95": [round(100 * (d - np.hypot(p - l1, u2 - q)), 1), round(100 * (d + np.hypot(u1 - p, q - l2)), 1)]}


def estimate(decisions):
    """decisions: {scan: 0, 1, or None for a failed scan}."""
    ok = [v for v in decisions.values() if v is not None]; failed = len(decisions) - len(ok)
    out = {**share(sum(ok), len(ok)), "failed": failed, "reading": reading(sum(ok), len(ok)) if ok else "no usable scan"}
    if failed and ok:
        low, high = failure_bounds(sum(ok), len(ok), failed); out["bounds_pct"] = [round(100 * low[0], 1), round(100 * high[0], 1)]
    return out


def same_model(count):
    """The fixed readings of part A."""
    k, n = count["k"], count["n"]
    p = [float(fisher_exact([[k, n - k], [a, b - a]])[1]) for a, b in (SIEMENS, NIMH)]; adjusted = [float(x) for x in holm(p)]
    from_siemens, from_nimh = ("not shown" if q >= .05 else "higher" if k / n > a / b else "lower" for q, (a, b) in zip(adjusted, (SIEMENS, NIMH)))
    if from_siemens == "higher" and from_nimh == "lower":
        text = "On the scanner model of NIMH in another hospital, the proportion lay between those of the three Siemens sites and that of NIMH at the same ages, and differed from both."
    elif from_siemens == "higher":
        text = "On the scanner model of NIMH in another hospital, the proportion was again higher than at the three Siemens sites at the same ages; no difference from NIMH was shown."
    elif from_nimh == "lower":
        text = "The high proportion of NIMH did not return on the same scanner model in another hospital" + (": it was even lower than at the three Siemens sites." if from_siemens == "lower" else ".")
    else:
        text = "The proportion on the scanner model of NIMH in another hospital could not be told from that of NIMH or from that of the three Siemens sites."
    return {"p_holm_against_siemens_sites": adjusted[0], "p_holm_against_nimh": adjusted[1], "minus_siemens_sites": difference((k, n), SIEMENS), "minus_nimh": difference((k, n), NIMH), "read": text}


def analyse(people, rows, zones, sizes, lesion, not_run=()):
    out = {"not_run": list(not_run)}; skipped = {x.split(":")[0] for x in not_run}
    def one(table, tool, scan, key):
        found = [r for r in table if r["scan"] == scan and r["tool"] in (tool, "all")]; assert len(found) == 1, (scan, tool, len(found))
        return int(key(found[0])) if found[0]["status"] == "ok" else None
    for group in ("Stockholm", "Bonn epilepsy"):
        scans = [r["scan_id"] for r in people if r["group"] == group]; res = {"people": len(scans), "tools": {}}
        res["tools"] = {t: estimate({s: one(rows, t, s, lambda r: r["pattern"]) for s in scans}) for t in TOOLS if t not in skipped}
        res["one_region_per_mark"] = estimate({s: one(rows, "FLAMeS", s, lambda r: r["pattern_separate"]) for s in scans})
        res["zone_rule"] = estimate({s: one(zones, "FLAMeS", s, lambda r: r["without_both"]) for s in scans}); res["size_15_mm"] = estimate({s: one(sizes, "FLAMeS", s, lambda r: r["by_lambda"]["15"]) for s in scans})
        ok = [r for r in rows if r["tool"] == "FLAMeS" and r["scan"] in set(scans) and r["status"] == "ok"]
        res["marks"] = {"mean_per_person": round(float(np.mean([r["components_3mm"] for r in ok])), 1), "median_volume_ml": round(float(np.median([r["volume_ml"] for r in ok])), 3), "empty_maps": sum(r["components"] == 0 for r in ok)}
        out[group] = res
    out["Stockholm"]["same_scanner_model"] = same_model(out["Stockholm"]["tools"]["FLAMeS"])
    b, scans = out["Bonn epilepsy"], {r["scan_id"]: r for r in people if r["group"] == "Bonn epilepsy"}
    seen = {r["scan"]: r for r in lesion}; assert set(seen) == set(scans) and len(seen) == len(lesion), (len(seen), len(scans))
    kept = {s: int(r["pattern_without"]) if r["status"] == "ok" else None for s, r in seen.items()}; every = {s: one(rows, "FLAMeS", s, lambda r: r["pattern"]) for s in scans}
    b["without_the_drawn_lesion"] = estimate(kept); b["marks_on_the_drawn_lesion"] = {"people": sum(r.get("marks_removed", 0) > 0 for r in seen.values()), "marks": sum(r.get("marks_removed", 0) for r in seen.values())}
    for name, keep in (("protocol_of_the_controls", lambda r: "_acq-T2sel_" in r["flair"]), ("other_protocol", lambda r: "_acq-T2sel_" not in r["flair"]), ("clinical_reading_without_pathology", lambda r: r["reading"] == "none")):
        mine = [s for s, r in scans.items() if keep(r)]; b[name] = {"every_mark": estimate({s: every[s] for s in mine}), "without_the_drawn_lesion": estimate({s: kept[s] for s in mine})}
    c = b["protocol_of_the_controls"]["without_the_drawn_lesion"]; b["protocol_of_the_controls"]["minus_the_controls"] = difference((c["k"], c["n"]), CONTROLS)
    read = b["without_the_drawn_lesion"]["reading"]
    b["read"] = {"above the margin": "The excess is not limited to healthy volunteers: it was also found in people examined for epilepsy, without the marks on their own lesion.",
                 "below the margin": "In people examined for epilepsy, the proportion was below the margin once the marks on their own lesion were left out.",
                 "inconclusive": "In people examined for epilepsy, the result was inconclusive once the marks on their own lesion were left out."}.get(read, "No usable scan.")
    return out


if __name__ == "__main__":
    a = sys.argv; no = a[a.index("--not-run") + 1:] if "--not-run" in a else []; load = lambda f: [json.loads(x) for x in Path(a[2], f"{f}_groups.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    r = analyse(list(csv.DictReader(open(a[1], encoding="utf-8"))), load("rows"), load("zones"), load("e1"), load("without_lesion"), no)
    Path(a[3]).write_text(json.dumps(r, indent=1), encoding="utf-8"); print(json.dumps(r, indent=1))
