"""Counts added on December 24, 2026, in the last review of the text. All post hoc: written after the results of the two study sites and of the independent
data were known. No scan is processed here: everything comes from the stored marks and rows of the study. No result of posthoc/scanners.py or posthoc/groups.py is read.

Usage: python review_counts.py <study folder> <mat_files.zip of MSLesSeg> <folder with the NIMH tables, or "-"> <out.json>

mat_files.zip is the file of that name at https://doi.org/10.6084/m9.figshare.27919209.v1 (the matrices with which the providers registered each image to the MNI152 template).
The NIMH tables are participants.tsv, phenotype/clinical_variable_form.tsv, phenotype/health_history_questions.tsv of ds005752, version 2.1.0; only totals are written.
"""
import csv, gzip, hashlib, json, re, sys, zipfile
from pathlib import Path

import numpy as np

P1 = Path(sys.argv[1]); sys.path.insert(0, str(P1 / "code"))
from statistics_p1 import exact_interval  # noqa: E402

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"); EPS = 1e-6


def rows(name):
    f = P1 / name
    if name.endswith(".csv"): return list(csv.DictReader(open(f, encoding="utf-8")))
    return [json.loads(x) for x in (gzip.open(f, "rt", encoding="utf-8") if name.endswith(".gz") else open(f, encoding="utf-8")) if x.strip()]


def share(k, n):
    lo, hi = exact_interval(k, n); return {"k": int(k), "n": int(n), "pct": round(100 * k / n + 1e-9, 1), "ci95": [round(100 * lo + 1e-9, 1), round(100 * hi + 1e-9, 1)],
                                          "reading": "above the margin" if lo > .12 else "below the margin" if hi < .12 else "inconclusive"}
def of(v): v = [int(x) for x in v]; return share(sum(v), len(v))


# ---------- the ways of counting one person's marks (each mark: its regions, its zone, its largest extent)
big = lambda marks, least=3: [m for m in marks if m["extent_mm"] >= least - EPS]
planned = lambda marks: len({r for m in marks for r in m["regions"]}) >= 2
strict = lambda marks: len({"PV" if "PV" in m["regions"] else m["regions"][0] for m in marks if m["regions"]}) >= 2
def two_marks(marks):
    r = [set(m["regions"]) for m in marks if m["regions"]]
    return any(a | b >= {x, y} and ((x in a and y in b) or (y in a and x in b)) for i, a in enumerate(r) for b in r[i + 1:] for x, y in (("PV", "JC"), ("PV", "IT"), ("JC", "IT")))
three_periventricular = lambda marks: len({r for m in marks for r in m["regions"] if r != "PV"} | ({"PV"} if sum("PV" in m["regions"] for m in marks) >= 3 else set())) >= 2
WAYS = {"as_planned": planned, "two_different_marks": two_marks, "strict_count": strict, "three_or_more_periventricular_marks": three_periventricular}
in_zones = lambda m: m["zone"] != "other"


def boot(people, top, bottom, seed=20261224, draws=10_000):
    a, b = np.array([sum(map(top, p)) for p in people], float), np.array([sum(map(bottom, p)) for p in people], float); pick = np.random.default_rng(seed).integers(0, len(people), (draws, len(people)))
    return {"k": int(a.sum()), "n": int(b.sum()), "pct": round(100 * a.sum() / b.sum() + 1e-9, 1), "ci95_people_resampled": [round(float(x), 1) for x in np.percentile(100 * a[pick].sum(1) / b[pick].sum(1), [2.5, 97.5])]}


# ---------- people
listed = {f"{r['cohort']}_{r['person']}_v{r['visit']}": r for r in rows("code/cohort_list.csv")}
young = {r["case"]: big(r["components"]) for r in rows("posthoc/young_pos.jsonl")}
independent = {r["scan_id"]: r for r in rows("worklists/confirm_v2_people.csv")}
done = {r["scan"]: r for r in rows("posthoc/conf2/rows_conf2-h.jsonl") if r["tool"] == "FLAMeS" and r["status"] == "ok"}
marks = {r["scan"]: big(r["marks"]) for r in rows("posthoc/marks_confirm.jsonl.gz") if r["status"] == "ok" and r["scan"] in done}
bonn = {s: m for s, m in marks.items() if "_Bonn_" in s}; copenhagen = {s: m for s, m in marks.items() if "_Copenhagen_" in s}
GROUPS = {"Leipzig": {s: m for s, m in young.items() if s.startswith("Leipzig")}, "NIMH": {s: m for s, m in young.items() if s.startswith("NIMH")}, "both": young, "Bonn": bonn}
decisions = {(f"{r['cohort']}_{r['person']}_v{r['visit']}", r["tool"]): r for r in rows("results/decisions.csv")}
for s, m in young.items(): assert int(planned(m)) == int(decisions[s, "FLAMeS"]["pattern"]) and int(two_marks(m)) == int(decisions[s, "FLAMeS"]["pattern_separate"]), s
for s, m in marks.items(): assert int(planned(m)) == int(done[s]["pattern"]), s
assert len(young) == 147 and len(bonn) == 76

out = {"what": "Counts added on December 24, 2026, in the last review of the text; all post hoc. FLAMeS maps, marks of 3 mm or more, unless another tool or size is named."}

# ---------- 1. the ways of counting, by site
out["ways_of_counting"] = {g: {w: of(f(m) for m in people.values()) for w, f in WAYS.items()} for g, people in GROUPS.items()}
out["pattern_rests_on_one_mark"] = {g: int(sum(planned(m) and not two_marks(m) for m in people.values())) for g, people in GROUPS.items()}
out["two_different_marks_by_site_every_tool"] = {t: {g: of(int(decisions[s, t]["pattern_separate"]) for s in people if decisions[s, t]["status"] == "ok") for g, people in GROUPS.items() if g != "Bonn"} for t in TOOLS}
out["volume_rule_by_site_every_tool"] = {t: {g: of(int(decisions[s, t]["pattern_volume_rule"]) for s in people if decisions[s, t]["status"] == "ok") for g, people in GROUPS.items() if g != "Bonn"} for t in TOOLS}

# ---------- 2. ages 19 to 30 at the three Siemens sites
def in_band(s):
    r = listed.get(s) or independent[s]; a = r["age_years"] if "age_years" in r else r["age"]; lo, hi = ([int(float(x)) for x in a.split("-")] if "-" in a else [int(float(a))] * 2)
    return hi <= 30 if "-" in a else 19 <= lo <= 30
same_age = {**{s: m for s, m in GROUPS["Leipzig"].items() if in_band(s)}, **{s: m for s, m in {**bonn, **copenhagen}.items() if in_band(s)}}
out["ages_19_to_30_three_Siemens_sites"] = {w: of(f(m) for m in same_age.values()) for w, f in WAYS.items()}; assert out["ages_19_to_30_three_Siemens_sites"]["as_planned"]["k"] == 33 and len(same_age) == 121
out["ages_21_to_30_Bonn"] = {w: of(f(m) for s, m in bonn.items() if in_band(s)) for w, f in WAYS.items()}
out["ages_19_to_30_NIMH"] = {w: of(f(m) for s, m in GROUPS["NIMH"].items() if in_band(s)) for w, f in WAYS.items()}; assert out["ages_19_to_30_NIMH"]["as_planned"]["k"] == 28 and out["ages_19_to_30_NIMH"]["as_planned"]["n"] == 32

# ---------- 3. where the marks are
out["marks_per_person"] = {g: {"all": round(sum(map(len, p.values())) / len(p), 2), "in_the_regions_that_count": round(sum(sum(bool(m["regions"]) for m in q) for q in p.values()) / len(p), 2)} for g, p in GROUPS.items()}
ms = {t: {r["case"]: r["components"] for r in rows("posthoc/ms_pos.jsonl") if r["tool"] == t} for t in ("FLAMeS", "expert")}
where = {**GROUPS, "MSLesSeg_FLAMeS": {s: big(m) for s, m in ms["FLAMeS"].items()}, "MSLesSeg_expert": {s: big(m) for s, m in ms["expert"].items()}}
touches = lambda m: "PV" in m["regions"]
out["marks_that_touch_a_ventricle_and_lie_in_the_two_zones"] = {g: boot(list(p.values()), lambda m: touches(m) and in_zones(m), touches) for g, p in where.items()}
out["marks_in_the_two_zones"] = {g: boot(list(p.values()), in_zones, lambda m: True) for g, p in where.items()}
flat = [m for q in young.values() for m in q]; both = [m for m in flat if {"PV", "JC"} <= set(m["regions"])]
out["study_marks"] = {"all": len(flat), "touching_a_ventricle_and_the_cortex": len(both), "of_these_in_the_posterior_zone": sum(m["zone"].startswith("post") for m in both),
                      "in_the_two_zones": sum(map(in_zones, flat)), "in_the_two_zones_without_touching_a_ventricle": sum(in_zones(m) and not touches(m) for m in flat)}

# ---------- 4. people with MS: the strict count, and every size and distance returned to the scale of the person
z = zipfile.ZipFile(sys.argv[2]); scale = {}
for n in z.namelist():
    k = re.fullmatch(r"mat_files/(P\d+)/T1/flair_matrix\.mat", n)
    if k: a = np.array([[float(x) for x in line.split()] for line in z.read(n).decode().strip().splitlines()])[:3, :3]; sv = np.linalg.svd(a)[1]; scale[k.group(1)] = (abs(np.linalg.det(a)) ** (1 / 3), sv.min(), sv.max())
who = lambda case: case.split("_")[1]
def zone_at(m, s): d = m["d"] / s; return "cap" if m["t"] >= .85 and d <= 5 else "posterior" if m["t"] <= .30 and d <= 12 else "other"
def resized(case, i): s = scale[who(case)][i]; return [dict(m, extent_mm=m["extent_mm"] / s, zone=zone_at(m, s)) for m in ms_t[case]]
result = {}
for t, ms_t in ms.items():
    result[t] = {}
    for name, i in (("in_the_template_as_analyzed", None), ("scale_of_the_person_mean", 0), ("scale_of_the_person_smallest_axis", 1), ("scale_of_the_person_largest_axis", 2)):
        p = [big(ms_t[c] if i is None else resized(c, i)) for c in ms_t]; n_marks = sum(map(len, p))
        met = [planned(q) for q in p]; keep = lambda f: {"met": sum(map(f, p)), "of_those_who_met_the_pattern_as_produced": sum(met), "lost_it": sum(a and not f(q) for a, q in zip(met, p))}
        result[t][name] = {"people": len(p), "pattern": sum(met), "strict_count": keep(strict), "zone_rule": keep(lambda q: planned([m for m in q if not in_zones(m)])), "at_least_15_mm": keep(lambda q: planned(big(q, 15))),
                           "marks": n_marks, "marks_under_15_mm_pct": round(100 * sum(m["extent_mm"] < 15 - EPS for q in p for m in q) / n_marks, 1), "marks_in_the_two_zones_pct": round(100 * sum(in_zones(m) for q in p for m in q) / n_marks, 1)}
first = sorted(scale[who(c)][0] for c in ms["FLAMeS"]); out["MSLesSeg"] = {"scale_of_the_template": {"what": "length in the template / length in the person (cube root of the determinant of the published matrix of the FLAIR image, first visit)", "people": len(first), "median": round(float(np.median(first)), 3),
    "range": [round(first[0], 3), round(first[-1], 3)], "3_mm_in_the_template_are": round(3 / float(np.median(first)), 1), "15_mm_in_the_template_are": round(15 / float(np.median(first)), 1), "sha256_of_mat_files.zip": hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()}, **result}
few = {c for c, m in ms["expert"].items() if len(big(m)) <= 16}; out["MSLesSeg"]["people_with_16_or_fewer_expert_marked_lesions"] = {"people": len(few), **{t: {"pattern": sum(planned(big(ms[t][c])) for c in few), "strict_count": sum(strict(big(ms[t][c])) for c in few)} for t in ms}}

# ---------- 5. bounds that count the failed scans, for every tool and age group
def bounds(groups, t):
    r = [decisions[s, t] for s, x in listed.items() if x["visit"] == "1" and x["development"] == "0" and (x["cohort"], x["age_group"]) in groups and (s, t) in decisions]; ok = [int(x["pattern"]) for x in r if x["status"] == "ok"]
    return {**share(sum(ok), len(ok)), "failed": len(r) - len(ok), "failed_counted_as_negative_pct": round(100 * sum(ok) / len(r) + 1e-9, 1), "failed_counted_as_positive_pct": round(100 * (sum(ok) + len(r) - len(ok)) / len(r) + 1e-9, 1)}
out["failed_scans"] = {"younger_than_50": {t: bounds({("Leipzig", "<50"), ("NIMH", "<50")}, t) for t in TOOLS}, "50_or_older": {t: bounds({("Leipzig", ">=50"), ("NIMH", ">=50"), ("PAN", ">=50")}, t) for t in TOOLS}}

# ---------- 6. vascular risk at NIMH (public tables of the provider; totals only)
if sys.argv[3] != "-":
    T = Path(sys.argv[3]); find = lambda *names: next(T / n for n in names if (T / n).exists())
    table = lambda f, keep: [{c: r[c] for c in keep} for r in csv.DictReader(open(f, encoding="utf-8-sig", newline=""), delimiter="\t")]
    clinic = {}; history = {}
    for r in table(find("clinical_variable_form.tsv", "phenotype/clinical_variable_form.tsv"), ("participant_id", "BP_SYSTOLIC", "BP_DIASTOLIC", "BMI", "SIG_MED_COND")): clinic.setdefault(r["participant_id"], r)
    for r in table(find("hhq.tsv", "health_history_questions.tsv", "phenotype/health_history_questions.tsv"), ("participant_id", "BP_HIGH", "NEUROLOGICAL_ILLNESS")): history.setdefault(r["participant_id"], []).append(r)
    def number(x):
        try: v = float(x); return v if v > 0 else None
        except (TypeError, ValueError): return None
    people = [s.split("_")[1] for s in GROUPS["NIMH"]]; answered = lambda p, c, v: any(r[c] == v for r in history.get(p, []))
    no = lambda p, c: answered(p, c, "0") and not answered(p, c, "1")
    def under(p, a, b): r = clinic.get(p, {}); s, d = number(r.get("BP_SYSTOLIC")), number(r.get("BP_DIASTOLIC")); return s is not None and d is not None and s < a and d < b
    clean = lambda p, a, b: no(p, "BP_HIGH") and no(p, "NEUROLOGICAL_ILLNESS") and under(p, a, b) and (number(clinic[p]["BMI"]) or 99) < 30 and clinic[p]["SIG_MED_COND"] == "0"
    group = [p for p in people if clean(p, 140, 90)]; tighter = [p for p in people if clean(p, 130, 80)]; got = lambda who, t: of(int(decisions[f"NIMH_{p}_v1", t]["pattern"]) for p in who if decisions[f"NIMH_{p}_v1", t]["status"] == "ok")
    out["NIMH_vascular_risk"] = {"people": len(people), "reported_high_blood_pressure": sum(answered(p, "BP_HIGH", "1") for p in people), "reported_neurological_illness": sum(answered(p, "NEUROLOGICAL_ILLNESS", "1") for p in people),
        "answered_no_to_both": sum(no(p, "BP_HIGH") and no(p, "NEUROLOGICAL_ILLNESS") for p in people), "no_answer": sum(not history.get(p) or not (answered(p, "BP_HIGH", "0") or answered(p, "BP_HIGH", "1")) for p in people),
        "none_of_these": "neither reported, measured blood pressure below 140/90 mm Hg, body mass index below 30, and no significant medical condition", "pattern_in_those_with_none": {t: got(group, t) for t in TOOLS}, "pattern_with_the_limit_of_130_80": got(tighter, "FLAMeS")}

Path(sys.argv[4]).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"); print(json.dumps(out, indent=1, ensure_ascii=False))
