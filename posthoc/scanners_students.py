"""The count of posthoc/SCANNER_NOTE.md: FLAMeS as produced in the 12 participants aged 19 to 30 years on the Siemens Prisma with 64 channels.

Usage: python scanners_students.py <scanners_people.csv> <rows_scanners.jsonl> <out.json>
Written and tested with artificial data on 2026-12-23, before any image of the primary set was downloaded. A failed scan is left out and named;
a missing or repeated row stops the program. There is no test: the count is descriptive.
"""
import csv, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from statistics_p1 import exact_interval  # noqa: E402  (the study's own function)

TWELVE = {"sub-16793", "sub-16842", "sub-16841", "sub-16745", "sub-12813", "sub-14482", "sub-14230", "sub-16794", "sub-10975", "sub-14221", "sub-16974", "sub-16766"}
KNOWN = (33, 121)                                                       # the same ages at Leipzig, Bonn, and Copenhagen (practical_questions.py)


def share(k, n):
    if n == 0: return {"k": 0, "n": 0}
    low, high = exact_interval(k, n); return {"k": k, "n": n, "pct": round(100 * k / n, 1), "ci95": [round(100 * low, 1), round(100 * high, 1)]}


def count(people, rows):
    scans = {s: {r["person"]: r["scan_id"] for r in people if r["scanner"] == s and int(r["session"]) == 1 and 19 <= int(r["age"]) <= 30} for s in ("OXF2PRI", "OXF1PRI")}
    out = {}
    for s, who in scans.items():
        assert set(who) == TWELVE, (s, sorted(set(who) ^ TWELVE)); met, failed = 0, []
        for person, scan in sorted(who.items()):
            found = [r for r in rows if r["scan"] == scan and r["tool"] == "FLAMeS"]; assert len(found) == 1, (scan, len(found))
            if found[0]["status"] != "ok": failed.append(person)
            else: met += int(found[0]["pattern"])
        out[s] = {**share(met, len(who) - len(failed)), "failed": failed}
    a = out["OXF2PRI"]; out["with_the_three_sites"] = share(KNOWN[0] + a["k"], KNOWN[1] + a["n"])
    return out


def sentence(r):
    """The sentence of the Discussion, fixed before the count."""
    a, b, c = r["OXF2PRI"], r["with_the_three_sites"], r["OXF1PRI"]; ci = lambda d: f"95% CI {d['ci95'][0]:.1f}–{d['ci95'][1]:.1f}"
    left = f" ({len(a['failed'])} failed)" if a["failed"] else ""
    return (f"On the scanner model and head coil used for the students, a count fixed before those images were downloaded, the maps of {a['k']} of {a['n']} other participants of these ages met it{left}, "
            f"which gives {b['k']} of {b['n']} ({b['pct']:.1f}%; {ci(b)}) with the three sites; on the second Siemens Prisma, the maps of the same people met it in {c['k']} of {c['n']}.")


if __name__ == "__main__":
    people = list(csv.DictReader(open(sys.argv[1], encoding="utf-8"))); rows = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8") if l.strip()]
    r = count(people, rows); r["sentence"] = sentence(r); Path(sys.argv[3]).write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8"); print(json.dumps(r, indent=1, ensure_ascii=False))
