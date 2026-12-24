"""Removal of marks at random against the zone rule, without a draw: the exact probability for each person (December 24, 2026, post hoc).

From each person's marks of at least 3 mm, as many are removed as the zone rule sets aside in that person, every choice being equally likely. If m marks are left of n,
the pattern is lost when all of them lie in one region or in none, which has the probability [C(n_PV, m) + C(n_JC, m) + C(n_IT, m) - 2 C(n_0, m)] / C(n, m), where n_R is the
number of marks that touch no region other than R, and n_0 the number that touch none. The number of people with the pattern is then a sum of independent yes-or-no variables,
whose distribution is computed exactly. It replaces the 400 draws of posthoc/positions.py and posthoc/marks_known_data.py, which it repeats within their error.

Usage: python random_exact.py <study folder> <out.json>
"""
import csv, gzip, json, sys
from math import comb
from pathlib import Path

import numpy as np

P1 = Path(sys.argv[1]); EPS = 1e-6
rows = lambda name: [json.loads(x) for x in (gzip.open(P1 / name, "rt", encoding="utf-8") if name.endswith(".gz") else open(P1 / name, encoding="utf-8")) if x.strip()]
big = lambda marks: [m for m in marks if m["extent_mm"] >= 3 - EPS]
pattern = lambda marks: len({r for m in marks for r in m["regions"]}) >= 2
zone = lambda m: m["zone"] != "other"


def chance(marks):
    """Probability of the pattern after removing at random as many marks as the zone rule sets aside."""
    n = len(marks); m = n - sum(map(zone, marks)); R = [frozenset(x["regions"]) for x in marks]
    lost = sum(comb(sum(r <= {k} for r in R), m) for k in ("PV", "JC", "IT")) - 2 * comb(sum(not r for r in R), m)
    return 1 - lost / comb(n, m) if n else 0.


def group(people):
    p = [chance(m) for m in people]; dist = np.array([1.])
    for q in p: dist = np.convolve(dist, [1 - q, q])
    c = np.cumsum(dist); n = len(people); lo, hi = int(np.searchsorted(c, .025)), int(np.searchsorted(c, .975)); pct = lambda k: round(100 * k / n + 1e-9, 1)
    rule = sum(pattern([x for x in m if not zone(x)]) for m in people); observed = sum(map(pattern, people))
    return {"people": n, "as_produced": observed, "zone_rule": rule, "zone_rule_pct": pct(rule), "at_random_people_mean": round(sum(p), 1), "at_random_pct_mean": pct(sum(p)), "at_random_pct_2.5_to_97.5": [pct(lo), pct(hi)],
            "probability_of_so_few_or_fewer": float(f"{c[rule]:.2g}")}


young = {r["case"]: big(r["components"]) for r in rows("posthoc/young_pos.jsonl")}
done = {r["scan"] for r in rows("posthoc/conf2/rows_conf2-h.jsonl") if r["tool"] == "FLAMeS" and r["status"] == "ok"}
bonn = {r["scan"]: big(r["marks"]) for r in rows("posthoc/marks_confirm.jsonl.gz") if r["status"] == "ok" and r["scan"] in done and "_Bonn_" in r["scan"]}
ms = rows("posthoc/ms_pos.jsonl"); print("fields of a row of ms_pos:", {k: (v if not isinstance(v, list) else len(v)) for k, v in ms[0].items()}, file=sys.stderr)
source = next(k for k in ms[0] if {r[k] for r in ms if isinstance(r[k], str)} & {"expert", "FLAMeS"})
MS = {s: [big(r["components"]) for r in ms if r[source] == s] for s in sorted({r[source] for r in ms})}
out = {"what": "Exact removal of FLAMeS marks at random, as many per person as the zone rule sets aside; post hoc, December 24, 2026",
       "healthy adults younger than 50": group(list(young.values())), "Leipzig": group([m for s, m in young.items() if s.startswith("Leipzig")]), "NIMH": group([m for s, m in young.items() if s.startswith("NIMH")]),
       "Bonn controls": group(list(bonn.values())), **{f"MSLesSeg, {s}": group(m) for s, m in MS.items()}}
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
for k, v in out.items(): print(k, v)
