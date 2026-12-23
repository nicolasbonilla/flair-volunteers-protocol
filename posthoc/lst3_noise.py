"""PROTOCOL_v6 section 6, secondary (4): noise floor of LST-AI from three runs on the same inputs (cloud/vm_lst_repeat.sh).
For the 29 PAN people with two visits (58 scans): scans whose decision differs among the three runs; agreement of the three runs with
the study's run (results/decisions.csv); per run, people whose decision changed between visits. Failures are counted, never negatives.
Usage: python posthoc/lst3_noise.py <rows_lst3.jsonl> <out.json>
"""
import csv, json, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows_path, out = sys.argv[1:3]
runs = defaultdict(dict)                                   # scan -> run -> pattern (True/False) or None when failed
for l in open(rows_path, encoding="utf-8"):
    if l.strip():
        r = json.loads(l)
        runs[r["scan"]][r["run"]] = bool(r["pattern"]) if r.get("status") == "ok" else None
study = {}
for r in csv.DictReader(open(ROOT / "results/decisions.csv", encoding="utf-8")):
    if r["cohort"] == "PAN" and r["tool"] == "LST-AI":
        study[f"PAN_{r['person']}_v{r['visit']}"] = (r["pattern"] == "1") if r["status"] == "ok" else None
listed = [l.split("\t")[0] for l in open(ROOT / "worklists/pan_lst3.tsv", encoding="utf-8") if l.strip() and not l.startswith("#")]
assert len(listed) == 58 and not set(runs) - set(listed), "rows of scans outside the list"
complete = [s for s in listed if s in runs and all(runs[s].get(k) is not None for k in (1, 2, 3))]
differ = [s for s in complete if len({runs[s][k] for k in (1, 2, 3)}) > 1]
with_study = [s for s in complete if study.get(s) is not None]
study_differs = [s for s in with_study if any(runs[s][k] != study[s] for k in (1, 2, 3))]
people = sorted({s[:-3] for s in listed})
change = {}
for k in (1, 2, 3):
    pairs = [(runs[p + "_v1"].get(k), runs[p + "_v2"].get(k)) for p in people if p + "_v1" in runs and p + "_v2" in runs]
    pairs = [x for x in pairs if None not in x]
    change[f"run{k}"] = {"people": len(pairs), "changed": sum(a != b for a, b in pairs)}
sp = [(study.get(p + "_v1"), study.get(p + "_v2")) for p in people]
sp = [x for x in sp if None not in x]
change["study"] = {"people": len(sp), "changed": sum(a != b for a, b in sp)}
res = {"listed_scans": len(listed), "scans_with_rows": len(runs), "scans_all_three_runs_ok": len(complete),
       "scans_failed_or_incomplete": sorted(set(listed) - set(complete)),
       "scans_decision_differs_among_three_runs": {"k": len(differ), "n": len(complete), "scans": differ},
       "scans_pattern_met_in_all_three": sum(all(runs[s][k] for k in (1, 2, 3)) for s in complete),
       "scans_any_run_differs_from_study_run": {"k": len(study_differs), "n": len(with_study), "scans": study_differs},
       "people_decision_changed_between_visits": change}
Path(out).write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != "scans_failed_or_incomplete"}, indent=1)[:1500])
