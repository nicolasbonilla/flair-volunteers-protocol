"""Race and ethnicity of the analyzed NIMH and GRAND participants, as the providers publish them (the other data sets publish neither).
Totals only: nothing per person is printed or written. NIMH: ds005752, phenotype/demographics (earliest record of each person);
GRAND: ds007831, participants.tsv.
Usage: python race_ethnicity.py <results/decisions.csv> <ds005752 participants.tsv> <ds007831 participants.tsv> [out.json]
"""
import csv, io, json, sys, urllib.request
from collections import Counter

BASE = "https://raw.githubusercontent.com/OpenNeuroDatasets/ds005752/main/phenotype/demographics"
RACE = ("RACE_1", "RACE_1_2", "RACE_1_3", "RACE_1_4")
MISSING = ("-999", "-777", "n/a", "")
number = lambda a: None if a in ("n/a", "") else float(a.rstrip("+"))
table = lambda f: {r["participant_id"]: r for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t")}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-urllib"}), timeout=40).read().decode("utf-8")


def analysed(decisions, cohort, ages):
    ok = [r["person"] for r in csv.DictReader(open(decisions, encoding="utf-8"))
          if r["cohort"] == cohort and r["tool"] == "FLAMeS" and r["visit"] == "1" and r["status"] == "ok" and ages.get(r["person"]) is not None]
    return {"under_50": [p for p in ok if ages[p] < 50], "50_or_more": [p for p in ok if ages[p] >= 50]}


def main(decisions, nimh_tsv, grand_tsv):
    levels = json.loads(get(BASE + ".json"))
    race, ethnicity = levels["RACE_1"]["Levels"], levels["ETHNICITY_1"]["Levels"]
    first = {}
    for r in csv.DictReader(io.StringIO(get(BASE + ".tsv")), delimiter="\t"):
        first.setdefault(r["participant_id"], r)
    out = {}
    for group, people in analysed(decisions, "NIMH", {p: number(r["age"]) for p, r in table(nimh_tsv).items()}).items():
        c, e = Counter(), Counter()
        for p in people:
            r = first[p]
            named = [race.get(r[k], r[k]) for k in RACE if r[k] not in MISSING]
            c["More than one race" if len(named) > 1 or any("ultiple" in x for x in named) else named[0] if named else "Not answered"] += 1
            e[ethnicity.get(r["ETHNICITY_1"], "Not answered")] += 1
        out[f"NIMH {group}"] = {"n": len(people), "race": dict(c), "ethnicity": dict(e)}
    G = table(grand_tsv)
    for group, people in analysed(decisions, "GRAND", {p: number(r["age_mri"]) for p, r in G.items()}).items():
        out[f"GRAND {group}"] = {"n": len(people), "race": dict(Counter(G[p]["race"] for p in people)), "ethnicity": dict(Counter(G[p]["ethnicity"] for p in people))}
    return out


if __name__ == "__main__":
    result = main(*sys.argv[1:4])
    for k, v in result.items():
        assert sum(v["race"].values()) == v["n"] == sum(v["ethnicity"].values())
        print(k, v)
    if len(sys.argv) > 4:
        json.dump(result, open(sys.argv[4], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
