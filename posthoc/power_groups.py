"""The figures of the section Size of posthoc/GROUPS_PLAN.md: chance of each fixed reading, by exact enumeration. Usage: python power_groups.py"""
import sys
from pathlib import Path

from scipy.stats import binom

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from groups import same_model
from statistics_p1 import exact_interval, reading

for n in (45, 40):
    read = {k: same_model({"k": k, "n": n})["read"] for k in range(n + 1)}; kinds = {"like NIMH": [k for k, t in read.items() if "again higher" in t], "between": [k for k, t in read.items() if "differed from both" in t], "did not return": [k for k, t in read.items() if "did not return" in t], "cannot be told": [k for k, t in read.items() if "could not be told" in t]}
    print(f"Stockholm, {n} usable:", {t: (min(k), max(k)) if k else None for t, k in kinds.items()})
    for p in (.15, .27, .35, .45, .5, .6, .7, .89): print(f"   true proportion {p:.0%}:", {t: round(float(sum(binom.pmf(k, n, p) for k in v)), 3) for t, v in kinds.items()})
for n in (58, 52, 34):
    above = [k for k in range(n + 1) if reading(k, n) == "above the margin"]; print(f"Epilepsy, {n} usable: above the margin from {above[0]};", {f"{p:.0%}": round(float(sum(binom.pmf(k, n, p) for k in above)), 3) for p in (.12, .2, .25, .3, .4, .487)}, "interval of 25 people:", [round(100 * x, 1) for x in exact_interval(25, n)] if n > 25 else "")
for n in (147, 140):
    above, below = ([k for k in range(n + 1) if reading(k, n) == t] for t in ("above the margin", "below the margin")); print(f"Newer tool, {n} usable: above the margin from {above[0]}, below it up to {below[-1]};", {f"{p:.0%}": (round(float(sum(binom.pmf(k, n, p) for k in above)), 3), round(float(sum(binom.pmf(k, n, p) for k in below)), 3)) for p in (.03, .05, .12, .2, .22, .25, .3, .578)})
