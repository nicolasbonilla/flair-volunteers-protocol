"""Sums up deep_gray.jsonl for the people of the primary analysis and for the Bonn controls, and checks the pattern of every map against the stored decision.
Usage, from the folder of the study: python posthoc/deep_gray_summary.py . results/deep_gray.json"""
import csv, json, sys
from pathlib import Path

P = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(P / "code"))
from statistics_p1 import exact_interval  # noqa: E402

rows = {json.loads(x)["scan"]: json.loads(x) for x in open(P / "posthoc/deep_gray.jsonl", encoding="utf-8")}
stored = {f"{r['cohort']}_{r['person']}_v{r['visit']}": r for r in csv.DictReader(open(P / "results/decisions.csv", encoding="utf-8")) if r["tool"] == "FLAMeS"}
listed = {f"{r['cohort']}_{r['person']}_v{r['visit']}": r for r in csv.DictReader(open(P / "code/cohort_list.csv", encoding="utf-8"))}
bonn = {}
for f in ("rows_conf2-h.jsonl",):
    for x in open(P / "posthoc/conf2" / f, encoding="utf-8"):
        r = json.loads(x)
        if r["tool"] == "FLAMeS" and r["scan"].startswith("CH_Bonn"): bonn[r["scan"]] = r
GROUPS = {"Leipzig and NIMH, younger than 50": [s for s, r in stored.items() if s in listed and listed[s]["age_group"] == "<50" and r["cohort"] in ("Leipzig", "NIMH") and r["status"] == "ok"], "Bonn": [s for s, r in bonn.items() if r["status"] == "ok"]}
GROUPS["Leipzig"] = [s for s in GROUPS["Leipzig and NIMH, younger than 50"] if s.startswith("Leipzig")]; GROUPS["NIMH"] = [s for s in GROUPS["Leipzig and NIMH, younger than 50"] if s.startswith("NIMH")]
out = {}
for name, scans in GROUPS.items():
    missing = [s for s in scans if s not in rows]; assert not missing, (name, len(missing), missing[:3])
    for s in scans:
        want = stored[s] if s in stored else bonn[s]; assert int(want["pattern"]) == rows[s]["pattern"] and int(want["components_3mm"]) == len(rows[s]["marks"]), s
    pv = [m for s in scans for m in rows[s]["marks"] if "PV" in m["regions"]]; n = len(scans)
    say = lambda k: {"met": k, "of": n, "pct": round(100 * k / n + 1e-9, 1), "ci95": [round(100 * v, 1) for v in exact_interval(k, n)]}
    out[name] = {"scans": n, "periventricular_marks": len(pv), "as_produced": say(sum(rows[s]["pattern"] for s in scans)),
                 **{f"without_marks_with_{k}": {"marks": sum(m["deep_gray_share"] >= v for m in pv), **say(sum(rows[s][f"pattern_without_{w}"] for s in scans))} for k, w, v in (("half_or_more", "half", .5), ("a_quarter_or_more", "quarter", .25), ("any", "any", 1e-9))}}
Path(sys.argv[2]).write_text(json.dumps({"what": "FLAMeS marks counted as periventricular that lie in deep gray matter, and the pattern without them; post hoc, December 24, 2026", "result": out}, indent=1), encoding="utf-8", newline="\n")
for k, v in out.items(): print(k, json.dumps(v))
