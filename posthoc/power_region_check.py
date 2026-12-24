"""What the first block of the region check can show (REGION_CHECK_PLAN.md): simulation written before any mark was shown.

A made-up reader keeps each contact found by the software with probability 1 - loss and adds each missing one with probability gain. For each pair, 2,000 draws
of 20 people per site from people drawn with replacement from the study: the share of the people read whose decision changes, the mean estimate, how often its 95% interval
holds the true proportion, and how often its lower limit lies above the 12% margin. Usage: python power_region_check.py results/brightness_healthy.json
"""
import json
import random
import sys

from region_check import MARGIN, PEOPLE, estimate, exact, pattern

STUDIES = 2000


def reader(regions, loss, gain, rng):
    if "IT" in regions:
        return regions
    return frozenset(r for r in ("PV", "JC") if (rng.random() >= loss if r in regions else rng.random() < gain))


def simulate(study, loss, gain, rng, studies=STUDIES):
    people = {s: [[frozenset(c["regions"]) for c in p["components"]] for p in study if p["group"] == s] for s in PEOPLE}
    decide = lambda marks: (pattern(marks), pattern([reader(m, loss, gain, rng) for m in marks])) if marks else (False, False)
    truth = sum(sum(decide(m)[1] for m in people[s]) for s in PEOPLE for _ in range(200)) / 200 / sum(PEOPLE.values())
    mean = inside = above = changed = 0
    for _ in range(studies):
        drawn = {s: [decide(m) + (bool(m),) for m in rng.choices(people[s], k=PEOPLE[s])] for s in PEOPLE}
        marked = {s: [d[:2] for d in v if d[2]] for s, v in drawn.items()}
        read = {s: rng.sample(v, 20) for s, v in marked.items()}
        e = estimate(read, {s: len(v) for s, v in marked.items()}, sum(d[0] for v in drawn.values() for d in v))
        changed += sum(a != b for v in read.values() for a, b in v) / 40
        mean, inside, above = mean + e["proportion"], inside + (e["ci"][0] <= truth <= e["ci"][1]), above + (e["ci"][0] > MARGIN)
    return truth, changed / studies, mean / studies, inside / studies, above / studies


if __name__ == "__main__":
    data, rng = json.load(open(sys.argv[1], encoding="utf-8")), random.Random(20261224)
    print("loss  gain  true   decisions changed  mean estimate  interval holds it  lower limit above the margin")
    for loss, gain in ((0, 0), (.1, .05), (.25, .05), (.25, 0), (.5, .05), (.5, 0), (.65, 0), (.75, 0), (.83, 0), (.9, 0)):
        t, c, m, i, a = simulate(data, loss, gain, rng)
        print(f"{loss:4.2f}  {gain:4.2f}  {t:5.1%}  {c:17.1%}  {m:13.1%}  {i:17.1%}  {a:28.1%}")
