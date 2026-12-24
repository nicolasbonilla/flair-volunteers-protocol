"""The count of the region check (REGION_CHECK_PLAN.md). Run once, after the author has pressed "I have finished" in the window and the answers have been timestamped.

What the author answered for each mark: 1 touches a lateral ventricle, 2 touches or lies in the cortex, 3 both, 4 brainstem or cerebellum, 5 none.
Only complete blocks count. The last answer to each mark is the one that counts; the second showing of a mark serves only to measure consistency.
A line of the file that cannot be read (a power failure while it was being written) is left out and counted.
Usage: python region_check.py <answers.jsonl> <order.csv> <brightness_healthy.json> <out.json>
"""
import csv
import json
import random
import sys

from scipy.stats import beta

ANSWER = {1: frozenset({"PV"}), 2: frozenset({"JC"}), 3: frozenset({"PV", "JC"}), 4: frozenset({"IT"}), 5: frozenset()}
REGIONS = ("PV", "JC", "IT")
PEOPLE = {"Leipzig": 74, "NIMH": 73}                       # healthy adults younger than 50 in the primary analysis
MARGIN, SEED, DRAWS = 0.12, 20261224, 10000
CONSISTENT = 24                                            # of the 30 marks shown twice: with fewer equal answers, the reading supports nothing


def exact(k, n):
    """95% confidence interval of Clopper and Pearson; k and n need not be whole numbers."""
    return (0.0 if k <= 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k >= n else float(beta.ppf(0.975, k + 1, n - k)))


def pattern(marks):
    """Marks in at least 2 of the 3 regions; a mark that touches a ventricle and the cortex counts for both."""
    return len(frozenset().union(*marks)) >= 2


def pattern_once(marks):
    """The same with every mark counted for one region only: periventricular if it touches both."""
    return pattern([frozenset({"PV"}) if "PV" in m else m for m in marks])


def estimate(read, with_marks, software):
    """Proportion of the 147 with the pattern when the author assigns the regions, and its 95% confidence interval.

    read: {site: [(software decision, author's decision), ...]} for the people read; with_marks: {site: people with a mark};
    software: how many of the 147 met the pattern with the regions of the software. People without a mark cannot meet it.
    Everybody read: exact interval. A random draw read: the software's proportion plus the mean change, weighted by site; its variance adds that of
    the 147 people and that of the draw, and the interval is the exact one for the number of people that would give that variance (Korn and Graubard).
    A site where nobody changed is given the variance of one change, so that the interval is not too narrow.
    """
    n = sum(PEOPLE.values())
    if all(len(read[s]) == with_marks[s] for s in with_marks):
        k = sum(author for s in read for _, author in read[s])
        return {"met": k, "of": n, "proportion": k / n, "ci": exact(k, n), "everybody_read": True}
    p, drawn = software / n, 0.0
    for s, pairs in read.items():
        m, change = len(pairs), [int(a) - int(b) for b, a in pairs]
        mean, weight = sum(change) / m, with_marks[s] / n
        variance = max(sum((c - mean) ** 2 for c in change) / (m - 1), 1 / m)
        p += weight * mean
        drawn += weight ** 2 * (1 - m / with_marks[s]) * variance / m
    p = min(max(p, 0.0), 1.0)
    spread = max(p * (1 - p), 0.5 / n * (1 - 0.5 / n))
    size = spread / (spread / n + drawn)
    return {"of": n, "proportion": p, "ci": exact(p * size, size), "effective_size": size, "everybody_read": False}


def kappa(pairs):
    """Cohen's kappa of two yes/no answers, or None when it is not defined."""
    n = len(pairs)
    if not n:
        return None
    same = sum(a == b for a, b in pairs) / n
    a, b = sum(x for x, _ in pairs) / n, sum(y for _, y in pairs) / n
    chance = a * b + (1 - a) * (1 - b)
    return None if chance == 1 else (same - chance) / (1 - chance)


def kappa_ci(by_person, rng):
    """95% interval of kappa from people drawn with replacement."""
    people, values = list(by_person), []
    for _ in range(DRAWS):
        k = kappa([pair for person in rng.choices(people, k=len(people)) for pair in by_person[person]])
        if k is not None:
            values.append(k)
    values.sort()
    return (values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]) if values else None


def read_answers(lines, order):
    """The last answer to each position, for the complete blocks only. lines: what the window wrote, one dictionary per event."""
    if not any(e.get("event") == "finished" for e in lines):
        raise SystemExit("The author has not pressed 'I have finished': nothing is counted.")
    last = {}
    for e in lines:
        if e.get("event") == "answer" and e["block"] > 0:                       # block 0 is the practice
            last[e["position"]] = e
    asked = {r["position"]: r for r in order}
    if any((e["block"], e["code"], e["mark"]) != tuple(asked[p][k] for k in ("block", "code", "mark")) for p, e in last.items()):
        raise SystemExit("An answer belongs to another mark than the one in the order: nothing is counted.")
    whole = {b for b in {r["block"] for r in order} if all(r["position"] in last for r in order if r["block"] == b)}
    if 1 not in whole:
        raise SystemExit("The first block is not complete: nothing is counted.")
    return {p: e for p, e in last.items() if e["block"] in whole}, sorted(whole)


def count(lines, order, study):
    marks = {(p["scan"], i): frozenset(c["regions"]) for p in study for i, c in enumerate(p["components"])}
    site = {p["scan"]: p["group"] for p in study}
    answers, whole = read_answers(lines, order)
    author, doubt, again = {}, set(), []
    rows = [r for r in order if r["block"] in whole]
    for r in rows:
        key, e = (r["scan"], r["mark"]), answers[r["position"]]
        if r["repeat"]:
            again.append((author[key], ANSWER[e["answer"]]))
        else:
            author[key] = ANSWER[e["answer"]]
            if e["doubt"]:
                doubt.add(key)
    scans = sorted({scan for scan, _ in author})
    of = {scan: [k for k in marks if k[0] == scan] for scan in scans}
    with_marks = {s: sum(p["group"] == s and bool(p["components"]) for p in study) for s in PEOPLE}

    def decisions(rule, regions, scans=scans):
        software_all = sum(rule([frozenset(c["regions"]) for c in p["components"]]) for p in study)
        pairs = {scan: (rule([marks[k] for k in of[scan]]), rule([regions(k) for k in of[scan]])) for scan in scans}
        tally = lambda v: {"people_read": len(v), "software": sum(a for a, _ in v), "author": sum(b for _, b in v),
                           "lost": sum(a and not b for a, b in v), "gained": sum(b and not a for a, b in v)}
        out = {"software_of_the_147": software_all, **tally(pairs.values())}
        out["changed_ci"] = exact(out["lost"] + out["gained"], len(scans))
        by_site = {s: [pairs[scan] for scan in scans if site[scan] == s] for s in PEOPLE}
        out["by_site"] = {s: tally(v) for s, v in by_site.items()}
        out["estimate"] = estimate(by_site, with_marks, software_all)
        return out

    rng = random.Random(SEED)
    as_answered, as_software, nowhere = lambda k: author[k], lambda k: marks[k] if k in doubt else author[k], lambda k: frozenset() if k in doubt else author[k]
    result = {"blocks": whole, "people": len(scans), "marks": len(author), "in_doubt": len(doubt),
              "planned": decisions(pattern, as_answered), "each_mark_counted_once": decisions(pattern_once, as_answered),
              "block_1_alone": decisions(pattern, as_answered, sorted({r["scan"] for r in rows if r["block"] == 1})),
              "doubtful_marks_as_the_software_says": {"planned": decisions(pattern, as_software), "each_mark_counted_once": decisions(pattern_once, as_software)},
              "doubtful_marks_in_no_region": {"planned": decisions(pattern, nowhere), "each_mark_counted_once": decisions(pattern_once, nowhere)},
              "same_answer": sum(marks[k] == author[k] for k in author), "regions": {}}
    for region in REGIONS:
        pair = lambda k: (region in marks[k], region in author[k])
        by_person = {scan: [pair(k) for k in of[scan]] for scan in scans}
        both = [pair(k) for k in author]
        result["regions"][region] = {"software": sum(a for a, _ in both), "author": sum(b for _, b in both), "both": sum(a and b for a, b in both),
                                     "kappa": kappa(both), "kappa_ci": kappa_ci(by_person, rng)}
    none = [k for k in author if not marks[k]]
    result["no_region_for_the_software"] = {"marks": len(none), "author_gives_one": sum(bool(author[k]) for k in none)}
    result["shown_twice"] = {"marks": len(again), "same_answer": sum(a == b for a, b in again),
                             "same_by_region": {q: sum((q in a) == (q in b) for a, b in again) for q in REGIONS}}
    seconds = sorted(e["seconds"] for e in answers.values())
    result["median_seconds_per_mark"] = seconds[len(seconds) // 2]
    result["answers_with_the_t1_image_seen"] = sum(e["t1_seen"] for e in answers.values())
    # what the article will say (REGION_CHECK_PLAN.md)
    lower = lambda d: d["estimate"]["ci"][0] > MARGIN
    result["above_the_margin"] = {k: lower(result[k]) and lower(result["doubtful_marks_in_no_region"][k]) for k in ("planned", "each_mark_counted_once")}
    result["one_decision_in_ten_changed"] = 10 * (result["planned"]["lost"] + result["planned"]["gained"]) >= len(scans)
    result["consistent"] = result["shown_twice"]["same_answer"] >= CONSISTENT
    return result


def events(path):
    """The lines of the file of answers that can be read, and how many cannot."""
    good, bad = [], 0
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            good += [json.loads(line)] if line.strip() else []
        except ValueError:
            bad += 1
    return good, bad


def load(answers, order, study):
    lines, _ = events(answers)
    rows = [{**r, "position": int(r["position"]), "block": int(r["block"]), "mark": int(r["mark"]), "repeat": r["repeat"] == "1"}
            for r in csv.DictReader(open(order, encoding="utf-8"))]
    return lines, rows, json.load(open(study, encoding="utf-8"))


if __name__ == "__main__":
    out = {**count(*load(*sys.argv[1:4])), "lines_that_cannot_be_read": events(sys.argv[1])[1]}
    with open(sys.argv[4], "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
