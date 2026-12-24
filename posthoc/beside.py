"""Counts given next to those of SCANNER_PLAN.md and GROUPS_PLAN.md: posthoc/PLANS_NOTE.md, items 1, 2, 3, 6, 7, and 8. They replace none of them.

Usage:
  python beside.py scanners <scanners_people.csv> <folder> <out.json> [--primary]
  python beside.py groups   <groups_people.csv> <folder> <out.json>
  python beside.py ms       <folder with the maps, <person>.nii.gz> <folder with mslesseg_<person>_T1_labels_on_flair.nii.gz> <ms_pos.jsonl> <out.json>
folder: rows_X.jsonl (decisions), zones_X.jsonl (frozen zone rule), marks_X.jsonl (marks.py measure), and viewed_X.csv (scan,outlines: "on" or "off";
one line for every scan that failed the registration check, filled in before its decision is known), with X = scanners or groups.
Written and tested with artificial data (test_beside.py) before any result of either plan was seen. A missing scan stops the program.
"""
import csv, json, sys
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "code")]
import groups as G  # noqa: E402  (the sealed programs of the two plans)
import marks as M  # noqa: E402
from scanners import FEWEST_PEOPLE, FOUR, changed, share, table, test_of_the_plan  # noqa: E402

MR750, SEED = "NOT3GEM", 20261223
SIEMENS, NIMH = (33, 121), (28, 32)                                      # FLAMeS as produced at 19 to 30 years; the plan gave NIMH as 24 of 28, without the 4 people aged 30 (item 8)
SIEMENS_1MM, NIMH_1MM = (37, 121), (28, 32)                              # the same with contact within 1 mm (item 6, contact.py): 22 of 68 at Leipzig instead of 18; voxels of 1 mm elsewhere


def against_repeat(value, exchanges=100_000, draws=10_000):
    """People with several sessions on one scanner. value: {(person, scanner, session): number}.
    For each: the mean difference over the pairs of a session on that scanner and one on another, minus the mean difference over the pairs of sessions on that
    scanner. P: which of the sessions of a person are called "that scanner" is drawn again at random; one-sided, because only a larger change can mean the scanner."""
    people, observed, possible = [], [], []
    for person, own in sorted({(p, s) for p, s, i in value if i > 1}):
        o = [v for (p, s, i), v in sorted(value.items()) if (p, s) == (person, own)]; t = [v for (p, s, i), v in sorted(value.items()) if p == person and s not in (own, MR750) and i == 1]
        if len(o) < 2 or not t: continue
        v = np.array(o + t, float); d = np.abs(v[:, None] - v[None]); k, n = len(o), len(v); pick = np.zeros((0, n)); pick = np.array([[i in c for i in range(n)] for c in combinations(range(n), k)], float)
        inside = np.einsum("ci,ij,cj->c", pick, d, pick) / (k * (k - 1)); across = np.einsum("ci,ij,cj->c", pick, d, 1 - pick) / (k * (n - k)); gain = across - inside
        people.append({"person": person, "scanner": own, "sessions": k, "other_scanners": n - k, "one_scanner": round(float(inside[0]), 3), "two_scanners": round(float(across[0]), 3)}); observed.append(gain[0]); possible.append(gain)       # combination 0 is the real one
    if not people: return {"people": 0}
    rng = np.random.default_rng(SEED); drawn = sum(g[rng.integers(0, len(g), exchanges)] for g in possible) / len(possible); observed = np.array(observed)
    low, high = np.percentile(observed[rng.integers(0, len(observed), (draws, len(observed)))].mean(1), [2.5, 97.5])
    return {"people": len(people), "one_scanner": round(float(np.mean([p["one_scanner"] for p in people])), 3), "two_scanners": round(float(np.mean([p["two_scanners"] for p in people])), 3), "difference": round(float(observed.mean()), 3), "ci95": [round(float(low), 3), round(float(high), 3)],
            "P": round((1 + int((drawn >= observed.mean() - 1e-12).sum())) / (1 + exchanges), 5), "each_person": people}


def read_all(folder, name, people):
    """Marks and decision of every scan listed; the scans that failed the registration check with what was seen on them."""
    lines = lambda f: [json.loads(x) for x in open(Path(folder) / f, encoding="utf-8") if x.strip()]; wanted = {r["scan_id"] for r in people}
    rows = [r for r in lines(f"rows_{name}.jsonl") if r["tool"] == "FLAMeS" and r["scan"] in wanted]; assert len(rows) == len(wanted) == len({r["scan"] for r in rows}), "missing or repeated decisions"
    aside = {r["scan"] for r in rows if r["status"] != "ok" and "registration" in str(r.get("error", "")).lower()}; passed = {r["scan"]: int(r["pattern"]) for r in rows if r["status"] == "ok"}
    marks = {s: M.big(r["marks"]) for s, r in M.checked(Path(folder) / f"marks_{name}.jsonl", Path(folder) / f"zones_{name}.jsonl", set(passed) | aside).items()}; assert set(marks) == set(passed) | aside, "a scan has no marks"
    assert all(int(M.met(marks[s])) == d for s, d in passed.items()), "the marks do not give the decision of the study"
    seen = {r["scan"]: r["outlines"] for r in csv.DictReader(open(Path(folder) / f"viewed_{name}.csv", encoding="utf-8"))}; assert set(seen) == aside and set(seen.values()) <= {"on", "off"}, f"to be viewed: {sorted(aside ^ set(seen))[:5]}"
    return marks, passed, {s for s in aside if seen[s] == "on"}, sorted(aside), sorted(wanted - set(passed) - aside)


def scanners(people, folder):
    marks, passed, on, aside, technical = read_all(folder, "scanners", people); where = {r["scan_id"]: (r["person"], r["scanner"], int(r["session"])) for r in people}; persons = sorted({r["person"] for r in people})
    def both(decide, scans):
        d = {where[s]: int(decide(marks[s])) for s in scans}; x = table(d, persons, FOUR); by = {}
        for s in sorted({r["scanner"] for r in people}, key=lambda s: (s not in FOUR, s)): got = [v for (_, a, i), v in d.items() if a == s and i == 1]; by[s] = share(sum(got), len(got))
        return {"changed": changed(x), "exchange_test": test_of_the_plan(x), "by_scanner_first_sessions": by}
    good = set(passed) | on
    out = {"scans_set_aside_by_the_registration_check": aside, "of_them_with_the_outlines_on_the_brain": sorted(on), "technical_failures": technical, "as_planned": both(M.met, passed), "each_mark_once": both(M.met_once, passed),
           "with_the_scans_set_aside": both(M.met, good), "each_mark_once_with_the_scans_set_aside": both(M.met_once, good)}
    enough = out["as_planned"]["exchange_test"]["people"] >= FEWEST_PEOPLE; out["read_in"] = "as_planned" if enough else "with_the_scans_set_aside"
    a, b = (out["as_planned"], out["each_mark_once"]) if enough else (out["with_the_scans_set_aside"], out["each_mark_once_with_the_scans_set_aside"]); shown = lambda x: x["exchange_test"]["read"] == "yes" and x["exchange_test"]["P"] < .05
    out["read"] = ("not read" if a["exchange_test"]["read"] != "yes" else "a difference between scanners was not shown" if not shown(a) else "the proportion differed between scanners, also with each mark counted once" if shown(b) else "the proportion differed between scanners as planned, but this was not shown with each mark counted once")
    out["scanner_against_repeat"] = {"decision": against_repeat({where[s]: d for s, d in passed.items()}), "log_1_plus_marks": against_repeat({where[s]: float(np.log1p(len(marks[s]))) for s in passed})}
    return out


def compared(count, siemens, nimh):
    """The fixed readings of part A with other yardsticks; and the case the plan did not name, a proportion higher than that of NIMH."""
    kept = G.SIEMENS, G.NIMH; G.SIEMENS, G.NIMH = siemens, nimh
    try: r = G.same_model(count)
    finally: G.SIEMENS, G.NIMH = kept
    if r["p_holm_against_nimh"] < .05 and count["k"] / count["n"] > nimh[0] / nimh[1]: r["read"] = "On the scanner model of NIMH in another hospital, the proportion was even higher than at NIMH at the same ages."
    return {**r, "against": {"three_siemens_sites": list(siemens), "NIMH": list(nimh)}}


def groups(people, folder, siemens_1mm=SIEMENS_1MM):
    marks, passed, on, aside, technical = read_all(folder, "groups", people); out = {}
    for group in ("Stockholm", "Bonn epilepsy"):
        scans = {r["scan_id"] for r in people if r["group"] == group}; count = lambda decide, also=(): G.estimate({s: int(decide(marks[s])) if s in passed or s in also else None for s in scans})
        out[group] = {"set_aside": sorted(scans & set(aside)), "of_them_with_the_outlines_on_the_brain": sorted(scans & on), "technical_failures": sorted(scans & set(technical)), "as_planned": count(M.met), "each_mark_once": count(M.met_once), "with_the_scans_set_aside": count(M.met, on)}
    a = out["Stockholm"]; a["contact_within_1_mm"] = G.estimate({r["scan_id"]: int(M.met(marks[r["scan_id"]], "regions_1mm")) if r["scan_id"] in passed else None for r in people if r["group"] == "Stockholm"})
    a["same_scanner_model"] = {"as_planned_with_28_of_32_at_NIMH": compared(a["as_planned"], SIEMENS, NIMH), "with_the_scans_set_aside": compared(a["with_the_scans_set_aside"], SIEMENS, NIMH)}
    if siemens_1mm: a["same_scanner_model"]["contact_within_1_mm"] = compared(a["contact_within_1_mm"], siemens_1mm, NIMH_1MM)
    return out


def people_with_ms(maps, regions, stored):
    """The newer tool in the people with MS whose expert map meets the pattern (51 of 53), next to FLAMeS in the same people."""
    import nibabel as nib
    from decide_person import on_grid, same_grid
    rows = [json.loads(x) for x in open(stored, encoding="utf-8") if x.strip()]; known = {t: {r["case"].split("_")[1]: M.met(M.big(r["components"])) for r in rows if r["tool"] == t} for t in ("expert", "FLAMeS")}; found = {}
    for person in known["expert"]:
        seg = nib.load(str(Path(maps) / f"{person}.nii.gz")); lab = nib.load(str(Path(regions) / f"mslesseg_{person}_T1_labels_on_flair.nii.gz")); anatomy = np.asanyarray(lab.dataobj) if same_grid(lab, seg) else on_grid(lab, seg)
        found[person] = M.met(M.big(M.describe(np.squeeze(np.asanyarray(seg.dataobj)) > 0, np.rint(anatomy).astype(np.int16), seg.affine)["marks"]))
    those = [p for p, yes in known["expert"].items() if yes]; kept = share(sum(found[p] for p in those), len(those))
    return {"people": len(found), "met_on_the_expert_map": len(those), "of_them_met_with_TimeLesSeg": kept, "of_them_met_with_FLAMeS": share(sum(known["FLAMeS"][p] for p in those), len(those)), "kept_75_percent": bool(kept["k"] >= .75 * kept["n"])}


if __name__ == "__main__":
    what, *a = sys.argv[1:]; table_of = lambda f: list(csv.DictReader(open(f, encoding="utf-8")))
    if what == "scanners": result, out = scanners([r for r in table_of(a[0]) if "--primary" not in a or r["primary_set"] == "1"], a[1]), a[2]
    elif what == "groups": result, out = groups(table_of(a[0]), a[1]), a[2]
    elif what == "ms": result, out = people_with_ms(*a[:3]), a[3]
    else: sys.exit(__doc__)
    Path(out).write_text(json.dumps(result, indent=1), encoding="utf-8"); print(json.dumps(result, indent=1))
