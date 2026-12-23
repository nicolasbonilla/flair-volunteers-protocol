"""Age, sex, and dates of every set of the paper, from the public participant tables (added 2026-12-23 for STARD-AI items 8, 20, and 21a).
Totals only. Usage (root of the repository): python code/people_of_every_set.py <folder with <data set>.tsv> [results/people_of_every_set.json]
The folder holds the participants.tsv of ds000221, ds005752, ds007522, ds007831, ds004199, ds004712, ds004332, ds004958, and ds007908.
"""
import csv, json, statistics as st, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
tsv = lambda f, d: {r["participant_id"]: r for r in csv.DictReader(open(Path(f) / f"{d}.tsv", encoding="utf-8-sig"), delimiter="\t")}
band = lambda k: f"{5 * int(k) - 4}-{5 * int(k)}"


def main(folder, out=None):
    done = {json.loads(l)["scan"] for f in ("rows_conf2-h.jsonl", "rows_conf2-m.jsonl") for l in open(R / "posthoc/conf2" / f, encoding="utf-8")
            if json.loads(l)["tool"] == "FLAMeS" and json.loads(l)["status"] == "ok"}
    res = {}
    for r in csv.DictReader(open(R / "worklists/confirm_v2_people.csv", encoding="utf-8")):
        if r["set"] in ("CH", "CH2", "CM"): res.setdefault(f"{r['set']}_{r['source']}", []).append(r)
    tables, summary = {d: tsv(folder, d) for d in ("ds004199", "ds004712", "ds004332", "ds004958", "ds007908", "ds007522")}, {}
    for name, people in res.items():
        t = tables[people[0]["dataset"]]; sex = [t[p["person"]]["sex"].strip().upper()[:1] for p in people]
        s = {"listed": len(people), "analysed": sum(p["scan_id"] in done for p in people), "women": sex.count("F"), "sex_known": sum(x in "FM" for x in sex if x)}
        if "Bonn" in name:
            k = sorted(int(t[p["person"]]["age_scan"]) for p in people); s["age_bands"] = {"range": f"{band(k[0]).split('-')[0]}-{band(k[-1]).split('-')[1]}", "median_band": band(st.median_low(k))}
        else:
            a = [float(t[p["person"]]["age"]) for p in people]; s["age"] = {"median": st.median(a), "min": min(a), "max": max(a), "50_or_more": sum(x >= 50 for x in a)}
        summary[name] = s
    seen = {r["person"] for r in csv.DictReader(open(R / "results/decisions.csv", encoding="utf-8")) if r["cohort"] == "PAN" and r["visit"] == "1" and r["tool"] == "FLAMeS"}
    d = sorted(tables["ds007522"][p]["baseline_scan_datetime"][:10] for p in seen); summary["PAN_dates"] = [d[0], d[-1]]
    if out: json.dump(summary, open(out, "w", encoding="utf-8"), indent=1)
    return summary


if __name__ == "__main__":
    for k, v in main(*sys.argv[1:3]).items(): print(k, json.dumps(v))
