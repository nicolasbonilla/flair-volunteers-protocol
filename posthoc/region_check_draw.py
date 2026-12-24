"""Which marks the author looks at, and in which order (REGION_CHECK_PLAN.md). Written before any mark was shown.

Reads results/brightness_healthy.json, which holds, for the first scan of each of the 147 healthy adults younger than 50, every mark of
FLAMeS of at least 3 mm with its size and its regions. People without such a mark cannot meet the pattern and are not drawn.
Block 1 holds 20 people per site drawn at random; blocks 2 to 8 hold the other people, in the same random order. The marks of the people of
one block are mixed. Thirty marks of block 1 are shown a second time, half a block later.

Usage: python region_check_draw.py results/brightness_healthy.json posthoc/region_check_order.csv
"""
import csv
import json
import random
import sys

SEED, FIRST, REPEATS = 20261224, 20, 30
LATER = {"Leipzig": (6, 6, 6, 5, 5, 5, 5), "NIMH": (8, 8, 8, 8, 7, 7, 7)}          # people of blocks 2 to 8


def blocks(scans, rng):
    """scans: {site: {scan: number of marks}}. Eight lists of scans, each a random draw from both sites."""
    out = [[] for _ in range(1 + len(LATER["NIMH"]))]
    for site in sorted(scans):
        order = sorted(s for s, n in scans[site].items() if n)
        rng.shuffle(order)
        assert len(order) == FIRST + sum(LATER[site]), (site, len(order))
        for block, size in zip(out, (FIRST, *LATER[site])):
            block += [order.pop(0) for _ in range(size)]
    return out


def with_repeats(marks, rng):
    """The marks of block 1 in random order, with 30 of the first half shown again in the second half, in the same order among them."""
    rng.shuffle(marks)
    half = len(marks) // 2
    again = [marks[i] for i in sorted(rng.sample(range(half), REPEATS))]
    later = [(m, 0) for m in marks[half:]]
    places = sorted(rng.sample(range(len(later) + REPEATS), REPEATS))
    for place, mark in zip(places, again):
        later.insert(place, (mark, 1))
    return [(m, 0) for m in marks[:half]] + later


def draw(people):
    """people: the list of brightness_healthy.json. Rows of the order file."""
    rng = random.Random(SEED)
    count = {p["scan"]: len(p["components"]) for p in people}
    scans = {site: {p["scan"]: count[p["scan"]] for p in people if p["group"] == site} for site in LATER}
    in_block = blocks(scans, rng)
    letters = [a + b + c for a in "bcdfghjklmnpqrstvwxyz" for b in "aeiou" for c in "bcdfghjklmnpqrstvwxyz"]
    code = dict(zip(sorted(count), rng.sample(letters, len(count))))
    rows = []
    for number, members in enumerate(in_block, start=1):
        marks = [(scan, i) for scan in members for i in range(count[scan])]
        shown = with_repeats(marks, rng) if number == 1 else [(m, 0) for m in rng.sample(marks, len(marks))]
        rows += [{"position": len(rows) + k, "block": number, "code": code[scan], "scan": scan, "mark": i, "repeat": again}
                 for k, ((scan, i), again) in enumerate(shown, start=1)]
    return rows


if __name__ == "__main__":
    table = draw(json.load(open(sys.argv[1], encoding="utf-8")))
    with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, table[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    for b in range(1, 9):
        rows = [r for r in table if r["block"] == b]
        print("block", b, "people", len({r["scan"] for r in rows}), "marks", sum(not r["repeat"] for r in rows), "shown twice", sum(r["repeat"] for r in rows))
    print("marks in all", sum(not r["repeat"] for r in table))
