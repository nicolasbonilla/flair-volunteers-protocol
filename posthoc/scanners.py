"""The counts of posthoc/SCANNER_PLAN.md: the same healthy people on several scanners.

Usage: python scanners.py <people.csv> <folder> <out.json> [--primary] [--not-run "SAMSEG,MindGlide"]
  people.csv: scanners_people.csv (one row per scan: person, scanner, session)
  folder: rows_scanners.jsonl (decisions as produced), zones_scanners.jsonl (zone rule), e1_scanners.jsonl (minimum lesion size)
  --primary: only the 80 scans of the primary set     --not-run: tools that could not be run on these machines, named by hand
Written and tested with artificial data (test_scanners.py) before any image of the plan was downloaded. A failure is never a negative, and
a missing or repeated result stops the program.
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from math import comb
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "code"))
from statistics_p1 import exact_interval, paired_difference  # noqa: E402  (the study's own functions)

FOUR = ("NOT1ACH", "NOT2ING", "OXF1PRI", "OXF2PRI")                     # the scanners on which all 20 people were imaged
GE, SIEMENS = ("NOT4GEP", "OXF4GEP"), ("OXF1PRI", "OXF2PRI")
TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
SEED, EXCHANGES = 20261223, 100_000
FEWEST_PEOPLE, FEWEST_CHANGES = 15, 4                                   # below either, the test is given but not read (plan)


def share(k, n):
    """k of n with the exact 95% interval, in percent."""
    if n == 0:
        return {"k": 0, "n": 0}
    low, high = exact_interval(k, n)
    return {"k": int(k), "n": int(n), "pct": round(100 * k / n, 1), "ci95": [round(100 * low, 1), round(100 * high, 1)]}


def table(decision, people, scanners):
    """people x scanners, first session: 1 met, 0 not met, nan failed."""
    return np.array([[decision.get((p, s, 1), np.nan) for s in scanners] for p in people], float)


def differs(x):
    """For each person: do the decisions that exist differ?"""
    return np.array([len(set(row[~np.isnan(row)])) > 1 for row in x], bool)


def changed(x):
    """How many people did not have the same decision on every scanner. People with a failed scan leave the estimate; the bounds
    are its smallest and largest possible value over what the failed scans could have said."""
    complete = ~np.isnan(x).any(1)
    return {**share(differs(x)[complete].sum(), complete.sum()), "people_with_a_failed_scan": int((~complete).sum()),
            "bounds": [int(differs(x).sum()), int((differs(x) | ~complete).sum())], "of": len(x),
            "people_by_number_of_scanners_with_the_pattern": [int((x[complete].sum(1) == n).sum()) for n in range(x.shape[1] + 1)]}


def exchange_test(x, seed=SEED, exchanges=EXCHANGES):
    """Cochran's Q for equal proportions on all scanners; P from exchanging the scanners within each person."""
    x = x[~np.isnan(x).any(1)]
    k, person, scanner = x.shape[1], x.sum(1), x.sum(0)
    below = k * person.sum() - (person ** 2).sum()
    if below == 0:                                                      # everybody had the same decision on every scanner
        return {"Q": 0.0, "P": 1.0, "people": len(x)}
    q = (k - 1) * (k * (scanner ** 2).sum() - scanner.sum() ** 2) / below
    rng, as_large = np.random.default_rng(seed), 0
    for start in range(0, exchanges, 5000):                             # the row totals stay fixed, so Q grows with this sum of squares
        size = min(5000, exchanges - start)
        places = np.argsort(rng.random((size, *x.shape)), axis=2)       # a random order of the scanners for each person
        totals = (places < person[None, :, None]).sum(1)                # each person keeps the same number of maps with the pattern
        as_large += int(((totals ** 2).sum(1) >= (scanner ** 2).sum()).sum())
    return {"Q": round(float(q), 2), "P": round((1 + as_large) / (1 + exchanges), 5), "people": len(x)}


def test_of_the_plan(x):
    """The test, whether the plan allows it to be read, and the same test with every failed scan counted as met and as not met."""
    main, change = exchange_test(x), changed(x)
    main["read"] = ("no: too few people without a failed scan" if main["people"] < FEWEST_PEOPLE else
                    "no: too few people changed" if change["k"] < FEWEST_CHANGES else "yes")
    if np.isnan(x).any():
        main["failed_scans_counted_as_met"] = exchange_test(np.where(np.isnan(x), 1, x))
        main["failed_scans_counted_as_not_met"] = exchange_test(np.where(np.isnan(x), 0, x))
    return main


def holm(p):
    """Holm-adjusted P values, in the order given."""
    order, adjusted, highest = np.argsort(p), np.empty(len(p)), 0.0
    for rank, i in enumerate(order):
        highest = max(highest, min(1.0, (len(p) - rank) * p[i])); adjusted[i] = highest
    return [round(float(v), 5) for v in adjusted]


def four_of_them(values):
    """Chance that four of these decisions, drawn at random, are not all equal (failed ones left out)."""
    good = [int(v) for v in values if not np.isnan(v)]
    n, met = len(good), sum(good)
    return np.nan if n < 4 else 1 - (comb(met, 4) + comb(n - met, 4)) / comb(n, 4)


def repeats(decision, scans):
    """In people with six sessions on one scanner: change between four sessions on it, and between the four primary scanners."""
    rows = []
    for person in sorted({p for p, _, session in scans if session > 1}):
        own = next(s for p, s, session in scans if p == person and session > 1)
        x = table(decision, [person], FOUR)
        rows.append({"person": person, "scanner": own, "sessions": four_of_them([decision.get((person, own, i), np.nan) for i in range(1, 7)]),
                     "scanners": np.nan if np.isnan(x).any() else float(differs(x)[0])})
    both = [r for r in rows if not np.isnan(r["sessions"] + r["scanners"])]
    mean = lambda name: round(100 * float(np.mean([r[name] for r in both])), 1) if both else None
    clean = [{k: (None if v != v else round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in rows]
    return {"people": clean, "people_compared": len(both), "four_sessions_on_one_scanner_pct": mean("sessions"), "the_four_scanners_pct": mean("scanners")}


def spread(value, people, scans):
    """Where log(1 + value) varies: people, scanners, the rest (20 people x 4 scanners), and sessions on one scanner."""
    x = np.array([[value.get((p, s, 1), np.nan) for s in FOUR] for p in people], float)
    x = np.log1p(x[~np.isnan(x).any(1)])
    n, k = x.shape
    if n < 2:
        return {"people_used": n}
    rest = x - x.mean(1, keepdims=True) - x.mean(0, keepdims=True) + x.mean()
    rest_ms = (rest ** 2).sum() / ((n - 1) * (k - 1))
    again = [np.log1p([value[(p, s, i)] for i in range(1, 7) if (p, s, i) in value]) for p, s in sorted({(p, s) for p, s, i in scans if i > 1})]
    again = [a.var(ddof=1) for a in again if len(a) > 1]
    return {"people_used": n, "people": round(max(0, (k * x.mean(1).var(ddof=1) - rest_ms) / k), 3), "scanners": round(max(0, (n * x.mean(0).var(ddof=1) - rest_ms) / n), 3),
            "rest": round(rest_ms, 3), "sessions_on_one_scanner": round(float(np.mean(again)), 3) if again else None}


def block(decision, people, scans):
    """Everything the plan asks of one way of deciding."""
    x = table(decision, people, FOUR)
    out = {"changed_on_the_four_scanners": changed(x), "exchange_test": test_of_the_plan(x), "by_scanner": {}, "GE_minus_Siemens": {}}
    for s in sorted({s for _, s, _ in scans}, key=lambda s: (s not in FOUR, s)):
        listed = [p for p in people if (p, s, 1) in scans]
        got = [decision[(p, s, 1)] for p in listed if (p, s, 1) in decision]
        out["by_scanner"][s] = {**share(sum(got), len(got)), "failed": len(listed) - len(got)}
    for a in GE:
        for b in SIEMENS:
            pairs = [(decision[(p, a, 1)], decision[(p, b, 1)]) for p in people if (p, a, 1) in decision and (p, b, 1) in decision]
            if pairs:
                d = paired_difference(np.array([q[0] for q in pairs], bool), np.array([q[1] for q in pairs], bool))
                out["GE_minus_Siemens"][f"{a} - {b}"] = {"people": len(pairs), **{k: v for k, v in d.items() if k != "p"}}       # the plan asks for no P value here
    out["repeats"] = repeats(decision, scans)
    return out


def load(path):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def checked(rows, wanted, what):
    """One result for each scan and tool, no more and no less; anything else stops the program."""
    found = Counter((r["scan"], r["tool"]) for r in rows if (r["scan"], r["tool"]) in wanted)
    missing, repeated = sorted(wanted - set(found)), sorted(k for k, n in found.items() if n > 1)
    if missing or repeated:
        sys.exit(f"{what}: {len(missing)} results missing {missing[:3]}, {len(repeated)} repeated {repeated[:3]}")
    return {(r["scan"], r["tool"]): r for r in rows if (r["scan"], r["tool"]) in wanted and r.get("status") == "ok"}


def main(people_csv, folder, out_path, primary=False, not_run=()):
    assert set(not_run) <= set(TOOLS[1:]), "FLAMeS cannot be left out"
    listed = [r for r in csv.DictReader(open(people_csv, encoding="utf-8")) if r["primary_set"] == "1" or not primary]
    where = {r["scan_id"]: (r["person"], r["scanner"], int(r["session"])) for r in listed}
    scans, people = set(where.values()), sorted({r["person"] for r in listed})
    assert len(where) == len(scans) == len(listed), "the list repeats a scan"
    folder, tools = Path(folder), [t for t in TOOLS if t not in not_run]
    good = checked(load(folder / "rows_scanners.jsonl"), {(s, t) for s in where for t in tools}, "rows")
    flames = {(s, "FLAMeS") for s in where if (s, "FLAMeS") in good}       # a scan that failed as produced has failed for every FLAMeS variant
    zones, sizes = (checked(load(folder / f"{n}_scanners.jsonl"), flames, n) for n in ("zones", "e1"))
    of = lambda found, tool, value: {where[s]: int(value(r)) for (s, t), r in found.items() if t == tool}
    ways = {f"{t}, as produced": of(good, t, lambda r: r["pattern"]) for t in tools}
    ways["FLAMeS, each component in one region"] = of(good, "FLAMeS", lambda r: r["pattern_separate"])
    ways["FLAMeS, zone rule"] = of(zones, "FLAMeS", lambda r: r["without_both"])
    ways["FLAMeS, 15-mm minimum lesion size"] = of(sizes, "FLAMeS", lambda r: r["by_lambda"]["15"])
    result = {"plan": "SCANNER_PLAN.md", "scans_listed": len(listed), "primary_set_only": primary, "tools_not_run": list(not_run),
              "ways": {name: block(d, people, scans) for name, d in ways.items()}}
    others = [result["ways"].get(f"{t}, as produced", {}).get("exchange_test", {"P": 1.0}) for t in TOOLS[1:]]      # always four tests
    for test, p in zip(others, holm([t["P"] for t in others])):
        test["P_holm_four_other_tools"] = p
    result["empty_maps_first_sessions"] = {t: {s: sum(r["components"] == 0 for (scan, tool), r in good.items() if tool == t and where[scan][1:] == (s, 1))
                                               for s in sorted({s for _, s, _ in scans})} for t in tools}
    result["failed"] = sorted(f"{where[s][1]} {t} {s}" for s in where for t in tools if (s, t) not in good)
    for name, column, unit in (("components_of_at_least_3_mm", "components_3mm", 1), ("volume_microliters", "volume_ml", 1000)):
        result[f"spread_of_log_1_plus_{name}"] = spread({where[s]: r[column] * unit for (s, t), r in good.items() if t == "FLAMeS"}, people, scans)
    result["decisions"] = {name: {"|".join(map(str, k)): v for k, v in sorted(d.items())} for name, d in ways.items()}
    result["inputs_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(people_csv), *(folder / f"{n}_scanners.jsonl" for n in ("rows", "zones", "e1")))}
    Path(out_path).write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    left_out = sys.argv[sys.argv.index("--not-run") + 1].split(",") if "--not-run" in sys.argv else ()
    main(*sys.argv[1:4], primary="--primary" in sys.argv, not_run=left_out)
