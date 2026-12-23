"""Post hoc counts of 2026-12-23, asked by two critical readings of the draft. They use only rows that were already stored (no image, no
tool run, no new decision rule) and never replace a prespecified result. Totals only.
Usage (from the root of the repository): python code/posthoc_2026_12_23.py [results/posthoc_2026-12-23.json]

  15 mm        every tool with a 15-mm minimum size and with the zone rule, by site and in the confirmation sets
  mechanism    FLAMeS, healthy people younger than 50: how the pattern is completed; one region per component
  zones_in_MS  share of the components that touch a lateral ventricle and lie in the two zones
  random       the same number of components as the rule sets aside, removed at random in each person (400 repeats, seed 7)
  burden       components of at least 3 mm per person, marked volume, and scans with an empty map
  limit_0.5    the primary result with the original limit of the registration check (0.5)
"""
import csv, json, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "code"))
from statistics_p1 import exact_interval

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
rows = lambda p: [json.loads(l) for l in open(R / p, encoding="utf-8") if l.strip()]
table = lambda p: list(csv.DictReader(open(R / p, encoding="utf-8")))


def share(x, n):
    lo, hi = exact_interval(x, n)
    return {"x": int(x), "n": int(n), "pct": round(100 * x / n, 1), "ci95": [round(100 * lo, 1), round(100 * hi, 1)]}


def met(components, one_region=False):
    """Pattern of a list of components of at least 3 mm; one_region: a component that touches both counts as periventricular only."""
    sets = [set(c["regions"]) for c in components]
    if one_region:
        sets = [{"PV"} if {"PV", "JC"} <= s else s for s in sets]
    return len(set().union(*sets)) >= 2


def scan_of(r): return f"{r['cohort']}_{r['person']}_v{r['visit']}"


def main():
    out = {}
    group = {(r["cohort"], r["person"]): r["age_group"] for r in table("code/cohort_list.csv")}
    D = [r for r in table("results/decisions.csv") if r["visit"] == "1" and r["status"] == "ok"]
    young = {s: [scan_of(r) for r in D if r["cohort"] == s and r["tool"] == "FLAMeS" and group[(s, r["person"])] == "<50"] for s in ("Leipzig", "NIMH")}
    older = [scan_of(r) for r in D if r["cohort"] in ("Leipzig", "NIMH", "PAN") and r["tool"] == "FLAMeS" and group[(r["cohort"], r["person"])] == ">=50"]
    assert [len(v) for v in young.values()] == [74, 73] and len(older) == 329

    # every tool with a 15-mm minimum size and with the zone rule
    E = {(r["scan"], r["tool"]): r for r in rows("results/exploratory/rows/e_rows/all.jsonl")}
    Z = {(r["scan"], r["tool"]): r for r in rows("posthoc/young.jsonl")}
    EC = {(r["scan"], r["tool"]): r for r in rows("posthoc/conf2/e1_conf2-h.jsonl")}
    ZC = {(r["scan"], r["tool"]): r for r in rows("posthoc/conf2/zones_conf2-h.jsonl")}
    people = {r["scan_id"]: r for r in table("worklists/confirm_v2_people.csv")}
    done = [s for s in people if (s, "FLAMeS") in {(r["scan"], r["tool"]) for r in rows("posthoc/conf2/rows_conf2-h.jsonl") if r["status"] == "ok"}]
    bonn, other = [s for s in done if "_Bonn_" in s], [s for s in done if s.startswith("CH2_")]
    assert (len(bonn), len(other)) == (76, 32)
    size = {}
    for t in TOOLS:
        at15 = lambda table_, scans: share(sum(bool(table_[(s, t)]["by_lambda"]["15"]) for s in scans), len(scans))
        rule = lambda table_, scans: share(sum(bool(table_[(s, t)]["without_both"]) for s in scans), len(scans))
        raw = lambda table_, scans: share(sum(bool(table_[(s, t)]["pattern"]) for s in scans), len(scans))
        both = young["Leipzig"] + young["NIMH"]
        size[t] = {"study_under_50": {"15mm": at15(E, both), "rule": rule(Z, both), "15mm_Leipzig": at15(E, young["Leipzig"]), "15mm_NIMH": at15(E, young["NIMH"])},
                   "study_50_or_more": {"15mm": at15(E, older)},
                   "Bonn": {"as_produced": raw(ZC, bonn), "15mm": at15(EC, bonn), "rule": rule(ZC, bonn)},
                   "other_four": {"as_produced": raw(ZC, other), "15mm": at15(EC, other), "rule": rule(ZC, other)}}
    out["15mm_and_rule_every_tool"] = size

    # how the pattern is completed (FLAMeS), and the two zones in people with MS
    Y, P = rows("posthoc/young_pos.jsonl"), rows("posthoc/ms_pos.jsonl")
    L, N = [r for r in Y if r["case"].startswith("Leipzig")], [r for r in Y if r["case"].startswith("NIMH")]
    X, F = [r for r in P if r["tool"] == "expert"], [r for r in P if r["tool"] == "FLAMeS"]
    mech = {}
    for name, g in (("Leipzig", L), ("NIMH", N), ("both", L + N), ("MS_expert", X), ("MS_FLAMeS", F)):
        pos = [r for r in g if met(r["components"])]
        mech[name] = {"met": share(len(pos), len(g)), "met_with_a_component_in_both_regions": sum(any({"PV", "JC"} <= set(c["regions"]) for c in r["components"]) for r in pos),
                      "one_region_per_component": share(sum(met(r["components"], True) for r in g), len(g)),
                      "posterior_zone_components": sum(c["zone"] == "posterior" for r in g for c in r["components"]),
                      "posterior_zone_components_touching_cortex": sum(c["zone"] == "posterior" and "JC" in c["regions"] for r in g for c in r["components"])}
    out["mechanism"] = mech
    zones = {}
    for name, g in (("Leipzig", L), ("NIMH", N), ("MS_expert", X), ("MS_FLAMeS", F)):
        C = [c for r in g for c in r["components"]]; pv = [c for c in C if "PV" in c["regions"]]
        zones[name] = {"of_all": share(sum(c["zone"] != "other" for c in C), len(C)), "of_periventricular": share(sum(c["zone"] != "other" for c in pv), len(pv)),
                       "smaller_than_15mm": share(sum(c["extent_mm"] < 15 - 1e-6 for c in C), len(C)),
                       "pattern_15mm": share(sum(met([c for c in r["components"] if c["extent_mm"] >= 15 - 1e-6]) for r in g), len(g)),
                       "pattern_rule": share(sum(met([c for c in r["components"] if c["zone"] == "other"]) for r in g), len(g)),
                       "components_per_person": [round(float(v), 1) for v in np.percentile([len(r["components"]) for r in g], [50, 25, 75])]}
    assert zones["MS_expert"]["of_all"]["n"] == 1443 and zones["NIMH"]["of_all"]["n"] == 643 and zones["Leipzig"]["of_all"]["n"] == 146
    out["zones"] = zones

    # as many components as the rule sets aside, removed at random
    rng, rnd = np.random.default_rng(7), {}
    for name, g in (("Leipzig", L), ("NIMH", N), ("both", L + N), ("MS_expert", X), ("MS_FLAMeS", F)):
        v = []
        for _ in range(400):
            k = 0
            for r in g:
                c = r["components"]; keep = rng.permutation(len(c))[sum(q["zone"] != "other" for q in c):]
                k += met([c[i] for i in keep])
            v.append(100 * k / len(g))
        rnd[name] = {"mean_pct": round(float(np.mean(v)), 1), "p2.5_p97.5": [round(float(q), 1) for q in np.percentile(v, [2.5, 97.5])]}
    out["random_removal"] = rnd

    # burden and empty maps
    byscan = {(scan_of(r), r["tool"]): r for r in D}; med = lambda v: [round(float(q), 3) for q in np.percentile(v, [50, 25, 75])]
    conf = {(r["scan"], r["tool"]): r for r in rows("posthoc/conf2/rows_conf2-h.jsonl")}
    sets = {"Leipzig_under_50": (byscan, young["Leipzig"]), "NIMH_under_50": (byscan, young["NIMH"]), "both_under_50": (byscan, young["Leipzig"] + young["NIMH"]),
            "GRAND_under_50": (byscan, [scan_of(r) for r in D if r["cohort"] == "GRAND" and r["tool"] == "FLAMeS" and group[("GRAND", r["person"])] == "<50"]),
            "PAN_50_or_more": (byscan, [s for s in older if s.startswith("PAN")]), "Bonn": (conf, bonn)}
    for src in ("ONHarmony", "Copenhagen", "FSM", "Cornell"):
        sets[src] = (conf, [s for s in other if f"_{src}_" in s])
    out["burden"] = {g: {t: {"n": len(s), "volume_ml": med([float(d[(x, t)]["volume_ml"]) for x in s]), "components_3mm": med([float(d[(x, t)]["components_3mm"]) for x in s]),
                             "empty_maps": sum(int(d[(x, t)]["components"]) == 0 for x in s), "pattern": share(sum(int(d[(x, t)]["pattern"]) for x in s), len(s))} for t in TOOLS} for g, (d, s) in sets.items()}

    # the original limit of the registration check
    lim = {}
    for name, s in (("Leipzig", young["Leipzig"]), ("NIMH", young["NIMH"]), ("both", young["Leipzig"] + young["NIMH"])):
        k = [x for x in s if float(byscan[(x, "FLAMeS")]["ventricle_to_white_matter"]) < 0.5]; lim[name] = share(sum(int(byscan[(x, "FLAMeS")]["pattern"]) for x in k), len(k))
    out["registration_limit_0.5"] = lim
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else R / "results/posthoc_2026-12-23.json", "w", encoding="utf-8"), indent=1)
    return out


if __name__ == "__main__":
    o = main()
    for k, v in o.items():
        print("==", k)
        for a, b in (v.items() if isinstance(v, dict) else enumerate(v)): print("  ", a, json.dumps(b))
