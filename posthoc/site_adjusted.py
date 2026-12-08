"""POST HOC (written 2026-12-08, after all results): does the Leipzig/NIMH difference in the FLAMeS proportion (primary population,
healthy adults younger than 50) remain after adjusting for age and sex? Logistic regression, one row per person:
pattern ~ site (NIMH vs Leipzig) + age (per 10 years) + sex (women vs men). Leipzig publishes 5-year age bands: the band midpoint
from code/cohort_list.csv (e.g. 25-30 -> 27.5) is used, and a second model drops age in favour of the 20-30 band only (where both sites have people).
Population and decisions are exactly those of the registered analysis (code/cohort_list.csv, results/decisions.csv).
Usage (from papers/P1_independent): python posthoc/site_adjusted.py posthoc/site_adjusted.json
"""
import csv, json, sys
import numpy as np
import statsmodels.api as sm

out = sys.argv[1]
people = {(r["cohort"], r["person"]): r for r in csv.DictReader(open("code/cohort_list.csv", encoding="utf-8"))
          if r["visit"] == "1" and r["development"] == "0" and r["cohort"] in ("Leipzig", "NIMH") and r["age_group"] == "<50"}
sex = {}
for r in csv.DictReader(open("work/participants/ds000221.tsv", encoding="utf-8"), delimiter="\t"):
    sex[("Leipzig", r["participant_id"])] = {"F": 1, "M": 0}.get(r["gender"].strip())
for r in csv.DictReader(open("work/participants/ds005752.tsv", encoding="utf-8"), delimiter="\t"):
    sex[("NIMH", r["participant_id"])] = {"female": 1, "male": 0}.get(r["sex"].strip().lower())
def age(s):
    a = s.split("-")
    return (float(a[0]) + float(a[1])) / 2 if len(a) == 2 else float(s)

rows = []
for r in csv.DictReader(open("results/decisions.csv", encoding="utf-8")):
    k = (r["cohort"], r["person"])
    if k in people and r["visit"] == "1" and r["tool"] == "FLAMeS" and r["status"] == "ok":
        rows.append({"nimh": int(r["cohort"] == "NIMH"), "age": age(people[k]["age"]), "female": sex.get(k), "y": int(r["pattern"])})
assert len(rows) == 147, len(rows)
missing = [x for x in rows if x["female"] is None]
print("sex not stated:", len(missing))
rows_sex = [x for x in rows if x["female"] is not None]

def fit(data, cols):
    X = sm.add_constant(np.array([[x[c] if c != "age10" else x["age"] / 10 for c in cols] for x in data], float))
    y = np.array([x["y"] for x in data])
    m = sm.Logit(y, X).fit(disp=0)
    ci = m.conf_int()
    return {c: {"OR": round(float(np.exp(m.params[i + 1])), 2), "ci95": [round(float(np.exp(ci[i + 1][0])), 2),
            round(float(np.exp(ci[i + 1][1])), 2)], "P": float(m.pvalues[i + 1])} for i, c in enumerate(cols)} | {"n": len(data)}

res = {"population": "Leipzig + NIMH, younger than 50, first visit, FLAMeS completed scans (the registered primary population)",
       "n": len(rows), "events": sum(x["y"] for x in rows),
       "crude": fit(rows, ["nimh"]),
       "sex_not_stated": len(missing),
       "adjusted_age_sex": fit(rows_sex, ["nimh", "age10", "female"]),
       "ages_20_30_sex": fit([x for x in rows_sex if x["age"] <= 30], ["nimh", "female"])}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1))
