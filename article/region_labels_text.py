"""Turns the count with the labels of two other programs (posthoc/region_labels.py) into the sentences and the supplementary table of the article. Written on 2026-12-24, before any of these
regions was looked at, so that the wording follows posthoc/REGION_LABELS_PLAN.md ("What the article will say") and not the result.
Usage: python region_labels_text.py <region_labels.json> <out folder> [number of the supplementary table, 29]"""
import json
import re
import sys
from pathlib import Path

NAME = {"PV": "Periventricular", "JC": "Juxtacortical", "IT": "Infratentorial"}
OTHER, STUDY = ("WMH-SynthSeg", "SAMSEG"), ("study", "WMH-SynthSeg", "SAMSEG")


def pct(k, n): return f"{100 * k / n:.1f}%"
def ci(c): return f"{100 * c[0]:.1f}–{100 * c[1]:.1f}"
def k2(v): return "not defined" if v is None else f"{v:.2f}".replace("-", "−")
def mm(v): return f"{v:.1f}"
def share(d): return f"{d['met']}/{d['of']} ({pct(d['met'], d['of'])}; {ci(d['ci'])})"
def words(d): return f"{d['met']} of {d['of']} ({pct(d['met'], d['of'])}; 95% CI {ci(d['ci'])})"
def in_the_supplement(t): return re.sub(r"\b([Mm])ark(s?)\b", lambda m: ("C" if m[1] == "M" else "c") + "omponent" + m[2], t)          # its word for a mark
def changed(d): return d["lost"] + d["gained"]
def listed(x): return ", ".join(x[:-1]) + (", and " if len(x) > 2 else " and ") + x[-1]


def reading(two):
    """What may be said about the margin with both sets of labels."""
    low = [s for s in OTHER if not two[s]["above_the_margin"]]
    return "both above the margin" if not low else "neither shown to exceed the margin" if len(low) == 2 else f"the one with {low[0]} not shown to exceed the margin"


def sentences(r, number=29):
    main, strict = ({s: r["tools"]["FLAMeS"][s][k] for s in OTHER} for k in ("planned", "each_mark_counted_once"))
    a, b = (main[s] for s in OTHER)
    low, moved = [s for s in OTHER if not main[s]["above_the_margin"]], [s for s in OTHER if r["one_decision_in_ten_changed"][s]]
    same, n = r["same_decision_with_the_three"]
    whose = " and in ".join(f"{changed(main[s])} of {main[s]['of']} people ({s})" for s in moved)
    out = {}
    out["LABELS: METHODS"] = "The regions were also assigned with the labels of two other programs, WMH-SynthSeg, computed on the FLAIR image itself, and SAMSEG (Supplementary Methods).†"
    out["LABELS: RESULTS"] = (f"With the regions of WMH-SynthSeg, {words(a)} met the pattern, and with those of SAMSEG, {words(b)}, {reading(main)}; "
                              f"{same} of {n} people had the same decision with the regions of the three programs. With the strict count, the proportions were {pct(strict[OTHER[0]]['met'], strict[OTHER[0]]['of'])} "
                              f"({ci(strict[OTHER[0]]['ci'])}) and {pct(strict[OTHER[1]]['met'], strict[OTHER[1]]['of'])} ({ci(strict[OTHER[1]]['ci'])}), {reading(strict)} (Supplementary Table {number}).†")
    out["LABELS: LIMITS"] = f"The labels of two other programs changed the decision in {changed(a)} and {changed(b)} people."
    out["LABELS: ABSTRACT"] = "" if not low else f"With the anatomical labels of {' and of '.join(low)}, the proportion was not shown to exceed the margin."
    out["LABELS: CONCLUSION"] = " ".join(x for x in (
        "" if not low else f"With the anatomical labels of {' and of '.join(low)}, the proportion was not shown to exceed the margin.",
        "" if not moved else f"The decision for one person depends on the program that draws the regions: the labels of another program changed it in {whose}.") if x)
    out["LABELS: SUPPLEMENT METHODS"] = (
        "In the study, the region of a mark depended on the labels of one program, SynthSeg, computed on the T1-weighted image, and on the alignment that moved them to the FLAIR image. On December 24, 2026, after the results were "
        "known, a plan was timestamped and published (posthoc/REGION_LABELS_PLAN.md) to assign the regions again, to the same marks and with the same rules, with the complete anatomical labels that two of the lesion tools had left for every scan: "
        "WMH-SynthSeg, computed on the FLAIR image itself, so that nothing was aligned, and SAMSEG, which fits an atlas to the intensities of both images and shares the alignment of the study. The choroid plexus, which SAMSEG labels apart, "
        "counted as lateral ventricle. Voxels that these programs label as lesion were neither ventricle nor cortex and, for the infratentorial rule, took the label of the nearest voxel that was not lesion. Before the count, the program had to repeat the "
        "stored decision and number of marks of every scan with the labels of the study. The alignment was measured as the distance, in whole voxels, that the lateral ventricles and the cerebral cortex of the study's labels would have to be moved "
        "to overlap best with those drawn on the FLAIR image. Agreement does not show that the regions are right, because the three programs could share an error. The count was kept closed while the author read the marks of the region check.")
    m, v = r["marks"], {s: r["alignment"][s] for s in r["alignment"]}
    kap = lambda s: "; ".join(f"{NAME[q].lower()}, {k2(x['kappa'])}" + (f" ({k2(x['kappa_ci'][0])} to {k2(x['kappa_ci'][1])})" if x["kappa_ci"] else "") for q, x in m[s]["regions"].items())
    far = lambda s, part: f"{mm(v[s][part]['shift_mm']['median'])} mm (5th to 95th percentile, {mm(v[s][part]['shift_mm']['5%'])} to {mm(v[s][part]['shift_mm']['95%'])}; Dice {v[s][part]['dice']['median']:.2f})"
    out["LABELS: SUPPLEMENT"] = (
        f"Of the {m['SAMSEG']['marks']} FLAMeS marks of the 147 people, {m['WMH-SynthSeg']['same_answer']} ({pct(m['WMH-SynthSeg']['same_answer'], m['WMH-SynthSeg']['marks'])}) lay in the same regions with the labels of WMH-SynthSeg as with those of the study, and "
        f"{m['SAMSEG']['same_answer']} ({pct(m['SAMSEG']['same_answer'], m['SAMSEG']['marks'])}) with those of SAMSEG. Cohen's κ, with a 95% interval from resampling people, was, for WMH-SynthSeg: {kap('WMH-SynthSeg')}; and for SAMSEG: {kap('SAMSEG')}. "
        f"The pattern was met with the three sets of labels by {r['met_with_the_three'][0]} of {r['met_with_the_three'][1]} people. "
        + "The lateral ventricles of the study's labels would have to be moved by a median of " + listed([f"{far(s, 'ventricles')} at {s}" for s in v]) + " to overlap best with those that WMH-SynthSeg drew on the FLAIR image, and the cerebral cortex by "
        + listed([f"{far(s, 'cortex')} at {s}" for s in v]) + ".")
    return {k: in_the_supplement(v) if "SUPPLEMENT" in k else v for k, v in out.items()}


def table(r, number=29):
    f, rows = r["tools"]["FLAMeS"], ["| | Labels of the study (SynthSeg on T1-weighted, moved) | WMH-SynthSeg (on FLAIR, not moved) | SAMSEG (on both, moved) |", "|---|---|---|---|"]
    for title, key in (("**FLAMeS, people with the pattern: n/N (%; 95% CI)**", "planned"), ("**The same, each mark counted for one region only**", "each_mark_counted_once")):
        rows.append(f"| {title} |  |  |  |")
        rows.append("| Both sites | " + " | ".join(share(f[s][key]) for s in STUDY) + " |")
        for site in f["study"][key]["by_site"]:
            rows.append(f"| {site} | " + " | ".join("{}/{}".format(*f[s][key]["by_site"][site]) for s in STUDY) + " |")
        rows.append("| Lost / gained against the study | – | " + " | ".join(f"{f[s][key]['lost']} / {f[s][key]['gained']}" for s in OTHER) + " |")
    rows.append("| **Other tools and the Bonn controls, planned count** |  |  |  |")
    rows += [f"| {t} | " + " | ".join(share(d[s]["planned"]) for s in STUDY) + " |" for t, d in [*((t, d) for t, d in r["tools"].items() if t != "FLAMeS"), ("FLAMeS, Bonn controls", r["Bonn"])]]
    rows.append("| **FLAMeS marks in each region (also there with the labels of the study)** |  |  |  |")
    rows += [f"| {NAME[q]} | {r['marks']['SAMSEG']['regions'][q]['study']} | " + " | ".join(f"{r['marks'][s]['regions'][q]['other']} ({r['marks'][s]['regions'][q]['both']})" for s in OTHER) + " |" for q in NAME]
    failed = [f"{s}, {d[s]['failed']} ({t})" for t, d in [*r["tools"].items(), ("Bonn", r["Bonn"])] for s in OTHER if d[s]["failed"]]
    note = ("Regions assigned again to the marks of the study with the labels of two other programs (posthoc/REGION_LABELS_PLAN.md). Exact 95% CI. Lost: with the labels of the study and not with the others; gained: the reverse. A mark can count for two regions. "
            + (f"Scans without usable labels: {'; '.join(failed)}." if failed else "No scan lacked usable labels."))
    return in_the_supplement("\n".join([f"### Supplementary Table {number}. The pattern with the anatomical labels of two other programs", "", *rows, "", note]) + "\n")


if __name__ == "__main__":
    result, folder, number = json.load(open(sys.argv[1], encoding="utf-8")), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 29
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "region_labels_text.json").write_text(json.dumps(sentences(result, number), indent=1, ensure_ascii=False), encoding="utf-8")
    (folder / f"etable{number}.md").write_text(table(result, number), encoding="utf-8")
