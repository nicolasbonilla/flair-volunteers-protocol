"""Counts of CONFIRMATION_PLAN_v2.md, outcomes 1-3, from the frozen zone rule's rows (run_zones_v2.py), the study's decision rows
(vm_scans.sh) and the 15 mm cut (run_e1_v2.py). Nothing is chosen here: every number the plan names is computed and written.
Usage: python confirm_v2.py <people.csv> <conf2 dir> <out.json>
  conf2 dir holds rows_conf2-{m,h}.jsonl, zones_conf2-{m,h}.jsonl, e1_conf2-h.jsonl
Failures (a failed scan, or a failed tool/rule row) are counted and reported, never as a negative (PROTOCOL_v6 section 6).
"""
import csv, json, sys
from pathlib import Path
from scipy.stats import beta, binom

people_csv, d, out_path = sys.argv[1:4]
d = Path(d)
TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")


def load(name):
    p = d / name
    return [json.loads(l) for l in open(p) if l.strip()] if p.exists() else []


def exact(k, n):
    if n == 0:
        return {"k": 0, "n": 0}
    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
    return {"k": k, "n": n, "pct": round(100 * k / n, 1), "ci95": [round(100 * lo, 1), round(100 * hi, 1)]}


people = {r["scan_id"]: r for r in csv.DictReader(open(people_csv))}
rows = {(r["scan"], r["tool"]): r for r in load("rows_conf2-m.jsonl") + load("rows_conf2-h.jsonl")}
zones = {(r["scan"], r["tool"]): r for r in load("zones_conf2-m.jsonl") + load("zones_conf2-h.jsonl")}
e1 = {(r["scan"], r["tool"]): r for r in load("e1_conf2-h.jsonl")}
ok = lambda r: r is not None and r.get("status") == "ok"


def flames_pairs(scans):
    """FLAMeS as produced (zone-rule rows, cross-checked against the decision rows) and with the rule (without cap and posterior)."""
    pairs, failed, mismatch = [], [], []
    for s in scans:
        z, r = zones.get((s, "FLAMeS")), rows.get((s, "FLAMeS"))
        if not ok(z) or not ok(r):
            failed.append(s)
            continue
        if bool(z["pattern"]) != bool(r["pattern"]):
            mismatch.append(s)
        pairs.append((s, bool(z["pattern"]), bool(z["without_both"])))
    return pairs, failed, mismatch


def healthy_block(scans):
    pairs, failed, mismatch = flames_pairs(scans)
    n = len(pairs)
    produced = sum(p for _, p, _ in pairs)
    rule = sum(q for _, _, q in pairs)
    b = sum(1 for _, p, q in pairs if p and not q)              # lost by the rule
    c = sum(1 for _, p, q in pairs if q and not p)              # gained (impossible by construction; counted anyway)
    p_one_sided = float(binom.sf(b - 1, b + c, 0.5)) if b + c else 1.0
    young = [s for s, _, _ in pairs if people[s]["band_ends_at_45_or_less"] == "1"]
    young_rule = sum(1 for s, _, q in pairs if q and s in young)
    block = {"listed": len(scans), "failed": len(failed), "failed_scans": failed, "decision_vs_zone_mismatch": mismatch,
             "FLAMeS_as_produced": exact(produced, n), "FLAMeS_with_rule": exact(rule, n),
             "mcnemar_exact_one_sided": {"lost": b, "gained": c, "P": p_one_sided},
             "confirmed_P_below_.05": p_one_sided < 0.05,
             "secondary_upper_limit_with_rule_below_12": exact(rule, n).get("ci95", [0, 100])[1] < 12,
             "band_ends_at_45_or_less": {"FLAMeS_as_produced": exact(sum(1 for s, p, _ in pairs if p and s in young), len(young)),
                                         "FLAMeS_with_rule": exact(young_rule, len(young)),
                                         "upper_limit_with_rule_below_12": exact(young_rule, len(young)).get("ci95", [0, 100])[1] < 12}}
    block["every_tool_as_produced"] = {}
    block["every_tool_15mm"] = {}
    for t in TOOLS:
        good = [s for s in scans if ok(rows.get((s, t)))]
        block["every_tool_as_produced"][t] = exact(sum(1 for s in good if rows[(s, t)]["pattern"]), len(good))
        good15 = [s for s in scans if ok(e1.get((s, t)))]
        block["every_tool_15mm"][t] = exact(sum(1 for s in good15 if e1[(s, t)]["by_lambda"]["15"]), len(good15))
    return block


sets = {}
for s, p in people.items():
    sets.setdefault(p["set"], []).append(s)
result = {"plan": "CONFIRMATION_PLAN_v2.md", "C-H": healthy_block(sorted(sets.get("CH", []))),
          "C-H2": healthy_block(sorted(sets.get("CH2", [])))}
pairs, failed, mismatch = flames_pairs(sorted(sets.get("CM", [])))
met = [x for x in pairs if x[1]]
kept = sum(1 for x in met if x[2])
result["C-M"] = {"listed": len(sets.get("CM", [])), "failed": len(failed), "decision_vs_zone_mismatch": mismatch,
                 "FLAMeS_as_produced": exact(len(met), len(pairs)), "kept_with_rule_among_met": exact(kept, len(met)),
                 "acceptable_point_estimate_at_least_75": bool(met) and kept / len(met) >= 0.75}
Path(out_path).write_text(json.dumps(result, indent=1))
print(json.dumps({k: {kk: v[kk] for kk in v if kk in ("listed", "failed")} for k, v in result.items() if isinstance(v, dict)}))
