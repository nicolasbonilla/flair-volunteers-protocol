"""Turns the count of the region check (posthoc/region_check.py) into the sentences and the supplementary table of the article. Written on 2026-12-24, before any mark was shown to the author,
so that the wording follows posthoc/REGION_CHECK_PLAN.md ("What the article will say") and not the result.
Usage: python region_text.py <region_check.json> <out folder> [number of the supplementary table, 28]"""
import json
import re
import sys
from pathlib import Path

NAME = {"PV": "periventricular", "JC": "juxtacortical", "IT": "infratentorial"}


def pct(p): return f"{100 * p:.1f}%"
def ci(c): return f"{100 * c[0]:.1f}–{100 * c[1]:.1f}"
def k2(v): return "not defined" if v is None else f"{v:.2f}".replace("-", "−")
def people(n): return "1 person" if n == 1 else f"{n} people"
def in_the_supplement(t): return re.sub(r"\b([Mm])ark(s?)\b", lambda m: ("C" if m[1] == "M" else "c") + "omponent" + m[2], t)          # its word for a mark
def against(above): return "above the margin" if above else "not shown to exceed the margin"


def sentences(r, number=28):
    main, strict, above, read = r["planned"], r["each_mark_counted_once"], r["above_the_margin"], r["people"]
    e, s, twice = main["estimate"], strict["estimate"], r["shown_twice"]
    whole, usable, changed = e["everybody_read"], r["consistent"], main["lost"] + main["gained"]
    unusable = f"The reader gave the same answer to only {twice['same_answer']} of the {twice['marks']} marks shown twice, fewer than the 24 that the plan required, so this check supports no conclusion."
    out = {}
    who = f"all {read} people who had any" if whole else f"{read} people drawn at random"
    out["REGION: METHODS"] = (f"To test the regions given by the software, the author, who is not a physician and knew the results, assigned them again to the marks of {who}, without seeing what the software had answered "
                              "(region check, under a plan published before any mark was shown; Supplementary Methods).†")
    if whole:
        lead = f"With the regions assigned by the author, {e['met']} of 147 met the pattern ({pct(e['proportion'])}; 95% CI {ci(e['ci'])})"
    else:
        lead = (f"Among the {read} people of the region check, {main['author']} met the pattern with the regions assigned by the author and {main['software']} with those of the software, "
                f"which gives an estimated {pct(e['proportion'])} of the 147 (95% CI {ci(e['ci'])})")
    out["REGION: RESULTS"] = (lead + (f", {against(above['planned'])}" if usable else "") + f": {people(main['lost'])} lost it and {main['gained']} gained it. "
                              f"With the strict count, the proportion was {pct(s['proportion'])} ({ci(s['ci'])})" + (f", {against(above['each_mark_counted_once'])}" if usable else "") + f" (Supplementary Table {number}).†"
                              + ("" if usable else " " + unusable))
    out["REGION: LIMITS"] = ("Regions were assigned by software; the author, who is not a physician and knew the results, checked them, but no neuroradiologist did." if usable else
                             "Regions were assigned by software; a check by the author, who is not a physician, was not consistent enough to support them.")
    out["REGION: ABSTRACT"] = (f"With regions assigned by the author instead of software, {'' if whole else 'an estimated '}{pct(e['proportion'])} met the pattern (95% CI {ci(e['ci'])}"
                               + ("" if above["planned"] and usable else "; not shown to exceed the margin" if usable else "; reading not consistent enough") + ").")
    out["REGION: CONCLUSION"] = " ".join(x for x in (
        "" if above["planned"] or not usable else "With regions assigned by the author, the proportion was not shown to exceed the margin.",
        f"The regions given by software are a source of error of their own: those of a reader changed the decision in {changed} of {people(read)}." if r["one_decision_in_ten_changed"] and usable else "") if x)
    out["REGION: SUPPLEMENT METHODS"] = (
        "In the study, software assigned the region of every mark, and no person had compared those regions with the images. On December 24, 2026, after the results were known, a plan was timestamped and published "
        "(posthoc/REGION_CHECK_PLAN.md) in which the author assigns them again. The author is a physicist, not a physician, knew the results, and develops MSTool-AI: this is a check of anatomy, not the reading of an expert, "
        "and it covers only FLAMeS at Leipzig and NIMH. The 131 healthy adults younger than 50 years with at least one FLAMeS mark of 3 mm or more were put in random order: block 1 held 20 people per site (239 marks), and "
        "blocks 2 to 8 the other 91 (550 marks). The author could stop after block 1 and saw no count before stopping; only complete blocks were counted. A window showed one mark at a time, the marks of a block in random "
        "order: the FLAIR image in three planes with the outline of that mark and, on request, the T1-weighted image. It did not show the regions given by the software, the person, the site, or the other marks, although the "
        "images of the two sites look different. The question was where the mark lay: touching a lateral ventricle, touching the cerebral cortex, both, at least half of it in the brainstem or cerebellum, or none of these. "
        "Touching meant contact in at least one slice, in any plane, with nothing in between. The answer was given on the FLAIR image, on which the mark had been drawn; the T1-weighted image, aligned with the same calculation "
        "as the regions of the software, only helped to recognize the anatomy. Thirty marks of block 1 were shown twice, and the reading began with six practice marks of other people. In a simulation, the lower limit in block 1 "
        "stayed above the margin in 99% of the draws even if the reader rejected half of the contacts of the software: a proportion above the margin therefore does not show that those regions are right, and the number of "
        "decisions that changed is the more telling count. The answers, with their times, and the programs are in the study repository.")
    q, none, alone = r["regions"], r["no_region_for_the_software"], r["block_1_alone"]["estimate"]
    a, b = r["doubtful_marks_as_the_software_says"]["planned"], r["doubtful_marks_in_no_region"]["planned"]
    kap = lambda x: f"{NAME[x]}, {k2(q[x]['kappa'])}" + (f" ({k2(q[x]['kappa_ci'][0])} to {k2(q[x]['kappa_ci'][1])})" if q[x]["kappa_ci"] else "")
    done = "all eight blocks" if whole else "block 1" if r["blocks"] == [1] else f"{len(r['blocks'])} of the eight blocks"
    out["REGION: SUPPLEMENT"] = (
        f"The author completed {done}: {r['marks']} marks in {people(read)}, with a median of {r['median_seconds_per_mark']:.0f} seconds per mark. "
        f"The author and the software gave the same answer for {r['same_answer']} marks ({pct(r['same_answer'] / r['marks'])}). Cohen's κ, with a 95% interval from resampling people: {kap('PV')}; {kap('JC')}; {kap('IT')}. "
        f"Of the {none['marks']} marks that the software placed in no region, the author placed {none['author_gives_one']} in one. The author flagged {r['in_doubt']} answers as doubtful; with the regions of the software for these marks, "
        f"{a['author']} of the {people(read)} met the pattern, and with these marks in no region, {b['author']} did ({pct(b['estimate']['proportion'])} of the 147; 95% CI {ci(b['estimate']['ci'])}), against {main['author']} in the main count. "
        + ("" if r["blocks"] == [1] else f"Block 1 alone gave {pct(alone['proportion'])} of the 147 ({ci(alone['ci'])}). ")
        + f"Of the {twice['marks']} marks shown twice, {twice['same_answer']} received the same answer." + ("" if usable else " " + unusable))
    return {k: in_the_supplement(v) if "SUPPLEMENT" in k else v for k, v in out.items()}


def table(r, number=28):
    rows = ["| | Regions of the software | Regions of the author | Lost | Gained |", "|---|---|---|---|---|"]
    for title, key in (("**People with the pattern**", "planned"), ("**The same, each mark counted for one region only**", "each_mark_counted_once")):
        d = r[key]
        rows.append(f"| {title} |  |  |  |  |")
        rows.append(f"| People read | {d['software']}/{d['people_read']} | {d['author']}/{d['people_read']} | {d['lost']} | {d['gained']} |")
        rows += [f"| {s} | {v['software']}/{v['people_read']} | {v['author']}/{v['people_read']} | {v['lost']} | {v['gained']} |" for s, v in d["by_site"].items()]
        e = d["estimate"]
        rows.append(f"| Of the 147, % (95% CI) | {100 * d['software_of_the_147'] / 147:.1f} | {100 * e['proportion']:.1f} ({ci(e['ci'])}) |  |  |")
    rows.append("| **Marks in each region** |  |  |  |  |")
    for x, v in r["regions"].items():
        rows.append(f"| {NAME[x].capitalize()} | {v['software']} | {v['author']} | {v['software'] - v['both']} | {v['author'] - v['both']} |")
    whole = r["planned"]["estimate"]["everybody_read"]
    note = (f"Region check (posthoc/REGION_CHECK_PLAN.md): {r['marks']} FLAMeS marks of at least 3 mm in {people(r['people'])}. Lost: with the software and not with the author; gained: the reverse. "
            + ("Exact 95% CI." if whole else "The proportion of the 147 is the one of the study plus the mean change in the people drawn, weighted by site; its 95% CI is the exact one for the number of people that would give the same variance as "
               "the 147 people and the draw together.")
            + " A mark can count for two regions. The author is not a physician.")
    return in_the_supplement("\n".join([f"### Supplementary Table {number}. Regions assigned by the author and by the software", "", *rows, "", note]) + "\n")


if __name__ == "__main__":
    result, folder, number = json.load(open(sys.argv[1], encoding="utf-8")), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 28
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "region_text.json").write_text(json.dumps(sentences(result, number), indent=1, ensure_ascii=False), encoding="utf-8")
    (folder / f"etable{number}.md").write_text(table(result, number), encoding="utf-8")
