"""The descriptive counts of posthoc/SCANNER_NOTE_2.md, computed once, when every scan of SCANNER_PLAN.md is finished.

Usage: python scanners_pairs.py <scanners_people.csv> <folder with rows_scanners.jsonl and contrast_scanners.jsonl> <out.json>
1. Pairs of sessions of one person: the share whose decisions differ, for pairs from two scanners and for pairs from one scanner; the mean over the
   people, with a 95% interval from people drawn with replacement (10,000 draws, seed 20261223). Eight scanners, and without the GE MR750.
2. LST-AI on the scanner model of its training images (Philips Achieva) next to the three others of the primary set, first sessions.
3. The FLAIR contrast of each scanner (median over its first sessions) next to the proportion with the pattern, tool by tool.
A failed scan leaves its pairs out and is counted. Nothing here is a test.
"""
import csv, json, sys
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from statistics_p1 import exact_interval  # noqa: E402  (the study's own function)

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"); FOUR = ("NOT1ACH", "NOT2ING", "OXF1PRI", "OXF2PRI"); MR750 = "NOT3GEM"; SEED, DRAWS = 20261223, 10_000


def share(k, n):
    if n == 0: return {"k": 0, "n": 0}
    low, high = exact_interval(k, n); return {"k": k, "n": n, "pct": round(100 * k / n, 1), "ci95": [round(100 * low, 1), round(100 * high, 1)]}


def over_people(values):
    """Mean over the people of the share of their pairs that differ, with the interval from people drawn with replacement."""
    if not values: return {"people": 0}
    v = np.array([d / n for d, n in values]); draw = np.random.default_rng(SEED).integers(0, len(v), (DRAWS, len(v)))
    low, high = np.percentile(v[draw].mean(axis=1), [2.5, 97.5])
    return {"people": len(v), "pairs": int(sum(n for _, n in values)), "pairs_that_differ": int(sum(d for d, _ in values)), "mean_pct": round(100 * float(v.mean()), 1), "ci95": [round(100 * float(low), 1), round(100 * float(high), 1)]}


def pairs(people, decision, without=()):
    two, one = {}, {}
    for person in sorted({r["person"] for r in people}):
        mine = [(r["scanner"], decision[r["scan_id"]]) for r in people if r["person"] == person and r["scanner"] not in without and r["scan_id"] in decision]
        for (s, a), (t, b) in combinations(mine, 2): (two if s != t else one).setdefault(person, []).append(a != b)
    count = lambda d: over_people([(sum(x), len(x)) for x in d.values()])
    return {"two_scanners": count(two), "one_scanner": count(one)}


def analyse(people, rows, contrast):
    ids = {r["scan_id"] for r in people}; out = {"failed": {}, "pairs": {}, "lst_ai_first_sessions": {}, "contrast": {}}; dec = {}
    for tool in TOOLS:
        mine = [r for r in rows if r["tool"] == tool and r["scan"] in ids]; assert len({r["scan"] for r in mine}) == len(mine) == len(ids), (tool, len(mine), len(ids))
        dec[tool] = {r["scan"]: int(r["pattern"]) for r in mine if r["status"] == "ok"}; out["failed"][tool] = len(ids) - len(dec[tool])
        out["pairs"][tool] = {"eight_scanners": pairs(people, dec[tool]), "without_the_GE_MR750": pairs(people, dec[tool], (MR750,))}
    first = {s: [r["scan_id"] for r in people if r["scanner"] == s and int(r["session"]) == 1] for s in sorted({r["scanner"] for r in people} | set(FOUR))}
    prop = lambda tool, s: share(sum(dec[tool][i] for i in first[s] if i in dec[tool]), sum(i in dec[tool] for i in first[s]))
    out["lst_ai_first_sessions"] = {s: prop("LST-AI", s) for s in FOUR}
    seen = {r["scan"]: r for r in contrast}
    for s, scans in first.items():
        v = [seen[i] for i in scans if i in seen]; med = lambda key: round(float(np.median([x[key] for x in v])), 3) if v else None
        out["contrast"][s] = {"scans_with_contrast": len(v), "cortex_to_white_matter": med("cortex_to_white_matter"), "ventricles_to_white_matter": med("ventricles_to_white_matter"), "pattern": {t: prop(t, s) for t in TOOLS}}
    return out


if __name__ == "__main__":
    read = lambda f: [json.loads(x) for x in Path(f).read_text(encoding="utf-8").splitlines() if x.strip()]; folder = Path(sys.argv[2])
    r = analyse(list(csv.DictReader(open(sys.argv[1], encoding="utf-8"))), read(folder / "rows_scanners.jsonl"), read(folder / "contrast_scanners.jsonl"))
    Path(sys.argv[3]).write_text(json.dumps(r, indent=1), encoding="utf-8"); print(json.dumps(r, indent=1))
