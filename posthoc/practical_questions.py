"""Post hoc counts proposed on 2026-12-23 for the journal version, all from stored per-person rows. Reads only; standard library only.
Usage: python -I -B practical_questions.py <folder with code/, results/, posthoc/, and worklists/>"""
import csv, json, random, sys
from math import comb
from pathlib import Path

P1 = Path(sys.argv[1]); TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")


def rows(name):
    with open(P1 / name, encoding="utf-8") as f:
        return list(csv.DictReader(f)) if name.endswith(".csv") else [json.loads(line) for line in f if line.strip()]


def root(f):
    a, b = 0.0, 1.0
    for _ in range(70):
        m = (a + b) / 2; a, b = (m, b) if f(m) < 0 else (a, m)
    return (a + b) / 2


def tail(x, n, p): return sum(comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(x, n + 1))
def share(x, n):
    """x/n, percent, exact (Clopper-Pearson) 95% interval"""
    lo = 0.0 if x == 0 else root(lambda p: tail(x, n, p) - .025); hi = 1.0 if x == n else root(lambda p: .025 - 1 + tail(x + 1, n, p))
    return f"{x}/{n}, {100*x/n:.1f} ({100*lo:.1f}-{100*hi:.1f})"
def of(v): v = list(v); return share(sum(v), len(v))
def exact(groups):
    """Freeman-Halton exact test for k groups of (with, all)"""
    m, n = sum(a for a, _ in groups), [b for _, b in groups]
    def ways(i, left):
        if i == len(n) - 1: return [comb(n[i], left)] if left <= n[i] else []
        return [comb(n[i], x) * w for x in range(min(n[i], left) + 1) for w in ways(i + 1, left - x)]
    seen = 1
    for a, b in groups: seen *= comb(b, a)
    return sum(w for w in ways(0, m) if w <= seen) / comb(sum(n), m)


# ---------- one table: scan -> site, age, and what every tool gave
info = {f"{r['cohort']}_{r['person']}_v{r['visit']}": (r["cohort"], r["age"], r["age_group"]) for r in rows("code/cohort_list.csv")}
info.update({r["scan_id"]: (r["source"], r["age_years"], r["age_group"]) for r in rows("worklists/confirm_v2_people.csv") if r["set"].startswith("CH")})
dec = {}
for r in rows("results/decisions.csv"):
    if r["visit"] == "1": dec[f"{r['cohort']}_{r['person']}_v1", r["tool"]] = r
for r in rows("posthoc/conf2/rows_conf2-h.jsonl"): dec[r["scan"], r["tool"]] = r
site = lambda s: "Copenhagen" if "_Copenhagen_" in s else info[s][0]
def band(s):
    a = info[s][1]; return tuple(int(float(x)) for x in (a.split("-") if "-" in a else (a, a))) if a not in ("", "n/a") else (0, 0)
young30 = lambda s: 19 <= band(s)[0] and band(s)[1] <= 30  # corrected on 2026-12-24: "< 30" had left out the four NIMH participants aged 30
pattern = lambda r: int(r["pattern"]); region = lambda r: int(any(int(r[q]) for q in ("PV", "JC", "IT")))
def pick(tool, who): return [r for (s, t), r in dec.items() if t == tool and who(s)]
def show(name, tool, who, what=pattern):
    every = pick(tool, who); ok = [what(r) for r in every if r["status"] == "ok"]; f = len(every) - len(ok)
    print(f"  {name:34s} {tool:13s} {share(sum(ok), len(ok))}; failed {f}, bounds {100*sum(ok)/len(every):.1f}-{100*(sum(ok)+f)/len(every):.1f}")


main = lambda s: site(s) in ("Leipzig", "NIMH") and info[s][2] == "<50"
SAME = ("Leipzig", "Bonn", "Copenhagen")
print("A. Ages 19-30, three sites with nearly the same FLAIR sequence on Siemens 3 T, and NIMH")
zone = {(r["scan"], r["tool"]): int(r["without_both"]) for f in ("posthoc/young.jsonl", "posthoc/conf2/zones_conf2-h.jsonl") for r in rows(f) if r["status"] == "ok"}
size = {(r["scan"], r["tool"]): int(r["by_lambda"]["15"]) for f in ("results/exploratory/rows/e_rows/all.jsonl", "posthoc/conf2/e1_conf2-h.jsonl") for r in rows(f) if "by_lambda" in r}
for t in TOOLS:
    show("three Siemens sites", t, lambda s: site(s) in SAME and young30(s)); show("NIMH", t, lambda s: site(s) == "NIMH" and young30(s))
    ok = {g: [s for (s, u), r in dec.items() if u == t and site(s) == g and young30(s) and r["status"] == "ok"] for g in SAME + ("NIMH",)}
    counts = [(sum(pattern(dec[s, t]) for s in ok[g]), len(ok[g])) for g in SAME]
    print("     by site", counts, f"exact P across the three = {exact(counts):.3f}")
    for name, d in (("zone rule", zone), ("15 mm", size)):
        print(f"     {name}: three Siemens sites {of(d[s, t] for g in SAME for s in ok[g])}; without Leipzig {of(d[s, t] for g in SAME[1:] for s in ok[g])}; NIMH {of(d[s, t] for s in ok['NIMH'])}")
print("B. At least one brain region marked (enough for DIS when the optic nerve or the spinal cord supplies the other)")
for t in TOOLS: show("Leipzig and NIMH, younger than 50", t, main, region); show("Bonn", t, lambda s: site(s) == "Bonn", region)
print("C. Age within one scanner and protocol")
for t in TOOLS:
    for name, who in (("Leipzig, younger than 50", lambda s: site(s) == "Leipzig" and info[s][2] == "<50"), ("Leipzig, 55-75", lambda s: site(s) == "Leipzig" and info[s][2] == ">=50"),
                      ("Bonn, 21-30", lambda s: site(s) == "Bonn" and band(s)[1] <= 30), ("Bonn, 31-45", lambda s: site(s) == "Bonn" and 31 <= band(s)[0] <= 41), ("Bonn, 46-65", lambda s: site(s) == "Bonn" and band(s)[0] >= 46)):
        show(name, t, who)
print("D. Share of the FLAMeS components of 3 mm or more that lie in the two zones (interval: people resampled)")
passed = {r["scan"] for f in "hm" for r in rows(f"posthoc/conf2/rows_conf2-{f}.jsonl") if r["tool"] == "FLAMeS" and r["status"] == "ok"}
Z = [r for f in "hm" for r in rows(f"posthoc/conf2/zones_conf2-{f}.jsonl") if r["tool"] == "FLAMeS" and r["scan"] in passed]
MS = rows("posthoc/ms.jsonl")
for name, g in (("Leipzig and NIMH, younger than 50", [r for r in rows("posthoc/young.jsonl") if r["tool"] == "FLAMeS" and r["status"] == "ok"]), ("Bonn", [r for r in Z if "_Bonn_" in r["scan"]]),
                ("four other healthy sets", [r for r in Z if r["scan"].startswith("CH2_")]), ("MS, Cornell, 3D FLAIR", [r for r in Z if r["scan"].startswith("CM_")]),
                ("MS, MSLesSeg, FLAMeS", [r for r in MS if r["tool"] == "FLAMeS"]), ("MS, MSLesSeg, expert", [r for r in MS if r["tool"] == "expert"])):
    q = [(r["n3mm"]["cap"] + r["n3mm"]["posterior"], sum(r["n3mm"].values())) for r in g]; rnd = random.Random(20261223)
    b = sorted(sum(x for x, _ in m) / max(1, sum(n for _, n in m)) for m in (rnd.choices(q, k=len(q)) for _ in range(4000)))
    print(f"  {name:34s} {sum(x for x, _ in q)}/{sum(n for _, n in q)}, {100*sum(x for x, _ in q)/sum(n for _, n in q):.1f} ({100*b[100]:.1f}-{100*b[3899]:.1f}); {len(q)} people")
pos = {"Leipzig": [], "NIMH": [], "expert": [], "FLAMeS": []}
for r in rows("posthoc/young_pos.jsonl"): pos[r["case"].split("_")[0]].append(r["components"])
ms = {t: {r["case"]: r["components"] for r in rows("posthoc/ms_pos.jsonl") if r["tool"] == t} for t in ("expert", "FLAMeS")}
regs = lambda c: {q for x in c for q in x["regions"]}; met = lambda c: len(regs(c)) >= 2
healthy = pos["Leipzig"] + pos["NIMH"]; n_pv = lambda c: sum("PV" in x["regions"] for x in c)
rule = lambda c: [x for x in c if x["zone"] == "other"]; big = lambda c: [x for x in c if x["extent_mm"] >= 15 - 1e-6]
print("E. People with MS by number of expert-marked lesions of 3 mm or more (MSLesSeg)")
for lo, hi in ((0, 10), (0, 16), (17, 29), (30, 999)):
    k = [p for p, c in ms["expert"].items() if lo <= len(c) <= hi]
    print(f"  {lo}-{hi} lesions, n = {len(k)}:", "; ".join(f"{t} as produced {sum(met(ms[t][p]) for p in k)}, zone rule {sum(met(rule(ms[t][p])) for p in k)}, 15 mm {sum(met(big(ms[t][p])) for p in k)}" for t in ms))
print("F. Stricter counts, and dependence on one component (FLAMeS in healthy adults younger than 50; MS)")
three = lambda c: len(regs(c) - (set() if n_pv(c) >= 3 else {"PV"})) >= 2  # MAGNIMS 2016: the periventricular region counts from three lesions
barkhof = lambda c: ((len(c) >= 9) + ("IT" in regs(c)) + ("JC" in regs(c)) + (n_pv(c) >= 3)) >= 3
one = lambda c: min(sum(bool(set(x["regions"]) - {keep}) for x in c) for keep in ("PV", "JC", "IT")) == 1
for name, g in (("Leipzig", pos["Leipzig"]), ("NIMH", pos["NIMH"]), ("both", healthy), ("MS, expert", list(ms["expert"].values())), ("MS, FLAMeS", list(ms["FLAMeS"].values()))):
    print(f"  {name:12s} as produced {of(map(met, g))}; 3 or more periventricular {of(map(three, g))}; Barkhof 3 of 4 without contrast {of(map(barkhof, g))}; undone by removing one component {of(one(c) for c in g if met(c))}")
print("G. Two tools at once")
for a, b in (("FLAMeS", "LST-AI"), ("FLAMeS", "MindGlide"), ("FLAMeS", "SAMSEG"), ("LST-AI", "SAMSEG")):
    for name, who in (("Leipzig and NIMH, younger than 50", main), ("Bonn", lambda s: site(s) == "Bonn")):
        k = [s for (s, t), r in dec.items() if t == a and who(s) and r["status"] == "ok" and dec[s, b]["status"] == "ok"]
        print(f"  {a} + {b}, {name}: {of(pattern(dec[s, a]) & pattern(dec[s, b]) for s in k)}")
print("H. Marked volume of the FLAMeS maps that met the pattern, mL")
for name, who in (("Leipzig, younger than 50", lambda s: site(s) == "Leipzig" and info[s][2] == "<50"), ("NIMH, younger than 50", lambda s: site(s) == "NIMH" and info[s][2] == "<50"), ("Bonn", lambda s: site(s) == "Bonn")):
    done = [r for r in pick("FLAMeS", who) if r["status"] == "ok"]; met = sorted(float(r["volume_ml"]) for r in done if pattern(r)); every = sorted(float(r["volume_ml"]) for r in done)
    median = lambda v: (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2
    print(f"  {name}: all {len(every)} maps, median {median(every):.2f}; the {len(met)} with the pattern, median {median(met):.3f}, smallest {met[0]:.3f}, under 1 mL {sum(v < 1 for v in met)}")
