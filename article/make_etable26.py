"""eTables 26 and 27: the counts added after the reviews of December 24, 2026 (all post hoc). Every value is read from stored results.
eTable 26: FLAMeS by site (ways of counting the regions, deep gray matter, components per person, zones, removal at random, FLAIR signal). eTable 27: the five tools (two different components, volume, failed scans, NIMH without vascular risk).
Usage: python make_etable26.py <out folder>          the rows of the FLAIR signal wait for results/contrast_groups.json"""
import json, sys
from pathlib import Path

J = Path(__file__).resolve().parent; P = J.parent; OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else J
R, A, D = (json.load(open(P / "results" / f, encoding="utf-8")) for f in ("review_counts.json", "random_exact.json", "deep_gray.json")); D = D["result"]
f = P / "results/contrast_groups.json"; S = json.load(open(f, encoding="utf-8")) if f.exists() else None
TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"); SITES = ("Leipzig", "NIMH", "both", "Bonn"); GRAY = dict(zip(SITES, ("Leipzig", "NIMH", "Leipzig and NIMH, younger than 50", "Bonn")))
one = lambda v: f"{v:.1f}"; hundredth = lambda v: f"{int(100 * v + .5 + 1e-9) / 100:.2f}"; ci = lambda v: f"({one(v[0])}–{one(v[1])})"


def share(c, k="k", n="n"):
    """people / completed scans, % (exact 95% CI)"""
    return f"{c[k]}/{c[n]}, {int(1000 * c[k] / c[n] + .5) / 10:.1f} {ci(c['ci95'])}"


row = lambda name, cells: f"| {name} | " + " | ".join(cells) + " |"; head = lambda text, n: f"| **{text}** |" + "  |" * n
W, G = R["ways_of_counting"], lambda way: [share(D[GRAY[s]][way], "met", "of") for s in SITES]
assert all(W[s]["as_planned"]["k"] == D[GRAY[s]]["as_produced"]["met"] for s in SITES) and [W[s]["as_planned"]["n"] for s in SITES] == [74, 73, 147, 76]
young, at = A["healthy adults younger than 50"], lambda a: f"{one(a['at_random_pct_mean'])} ({one(a['at_random_pct_2.5_to_97.5'][0])}–{one(a['at_random_pct_2.5_to_97.5'][1])})"
RANDOM = [A["Leipzig"], A["NIMH"], young, A["Bonn controls"]]; assert [a["people"] for a in RANDOM] == [74, 73, 147, 76]
T = ["**eTable 26: Counts Added After the Reviews of December 24, FLAMeS by Site (Post Hoc)**", "| Count | Leipzig, younger than 50 (n = 74) | NIMH, younger than 50 (n = 73) | Both (n = 147) | Bonn controls (n = 76) |", "| --- | --- | --- | --- | --- |",
     head("People with the pattern, by the way of counting the regions", 4), row("As planned", [share(W[s]["as_planned"]) for s in SITES]), row("Two different components required", [share(W[s]["two_different_marks"]) for s in SITES]),
     row("Strict count: each component in one region only, periventricular if it touches both", [share(W[s]["strict_count"]) for s in SITES]), row("Periventricular region counted only from three components", [share(W[s]["three_or_more_periventricular_marks"]) for s in SITES]),
     row("Pattern resting on one component that touches both regions, people", [str(R["pattern_rests_on_one_mark"][s]) for s in SITES]),
     head("People with the pattern when components in deep gray matter are not periventricular", 4), row("At least half of the component there", G("without_marks_with_half_or_more")), row("At least a quarter of it", G("without_marks_with_a_quarter_or_more")), row("Any voxel of it", G("without_marks_with_any")),
     head("Components of at least 3 mm", 4), row("Per person, mean", [one(R["marks_per_person"][s]["all"]) for s in SITES]), row("Per person in the three regions, mean", [one(R["marks_per_person"][s]["in_the_regions_that_count"]) for s in SITES]),
     *(row(name, [f"{R[key][s]['k']}/{R[key][s]['n']}, {one(R[key][s]['pct'])} {ci(R[key][s]['ci95_people_resampled'])}" for s in SITES]) for name, key in (("In the two zones, %", "marks_in_the_two_zones"), ("In the two zones, of those that touch a lateral ventricle, %", "marks_that_touch_a_ventricle_and_lie_in_the_two_zones"))),
     head("People with the pattern after components are removed, %", 4), row("Zone rule", [one(a["zone_rule_pct"]) for a in RANDOM]), row("The same number per person removed at random, mean (2.5th–97.5th percentile)", [at(a) for a in RANDOM])]
if S:
    names = ("Leipzig, younger than 50", "NIMH, younger than 50", None, "Bonn"); cell = lambda q: [hundredth(S[n][q]) if n else "—" for n in names]
    T += [head("FLAIR signal relative to cerebral white matter, median of people", 4), row("Cerebral cortex", cell("cortex_to_white_matter")), row("Lateral ventricles", cell("ventricles_to_white_matter"))]
M, X = R["MSLesSeg"], lambda who: R["MSLesSeg"][who]["scale_of_the_person_mean"]; few = M["people_with_16_or_fewer_expert_marked_lesions"]
rest = [k for k in (S or {}) if k not in ("Leipzig, younger than 50", "NIMH, younger than 50", "Bonn")]
T.append("Completed scans; people with the pattern / people, % (exact 95% CI). Components: 95% CIs from resampling people. Deep gray matter: SynthSeg labels of the thalamus, caudate, putamen, pallidum, and accumbens area. At random: exact probability for each person. "
         f"MSLesSeg (n = 53), with sizes returned to the scale of each person: FLAMeS maps met the pattern in {X('FLAMeS')['pattern']} as produced and in {X('FLAMeS')['at_least_15_mm']['met']} with the 15-mm size, and expert segmentations in {X('expert')['pattern']} and {X('expert')['at_least_15_mm']['met']}; {one(X('expert')['marks_under_15_mm_pct'])}% of the expert-marked lesions were under 15 mm. "
         f"The strict count kept the pattern in all {M['FLAMeS']['in_the_template_as_analyzed']['strict_count']['met']} and all {M['expert']['in_the_template_as_analyzed']['strict_count']['met']} people who had it, among them the {few['FLAMeS']['pattern']} and {few['expert']['pattern']} of the {few['people']} people with 16 or fewer expert-marked lesions."
         + ("" if not S else " FLAIR signal (posthoc/contrast_groups.py): median of the region divided by the median of cerebral white matter; cortex and ventricles in the smaller groups: " + "; ".join(f"{k} (n = {S[k]['measured']}), {hundredth(S[k]['cortex_to_white_matter'])} and {hundredth(S[k]['ventricles_to_white_matter'])}" for k in rest) + ". The label maps of 4 people of these groups were not stored.")
         + " Programs: posthoc/review_counts.py, random_exact.py, and deep_gray.py.")
two, vol, bad, risk = R["two_different_marks_by_site_every_tool"], R["volume_rule_by_site_every_tool"], R["failed_scans"], R["NIMH_vascular_risk"]["pattern_in_those_with_none"]
assert all(bad["younger_than_50"][t]["failed"] == 7 and bad["50_or_older"][t]["failed"] == 11 for t in TOOLS) and all(risk[t]["n"] == 54 for t in TOOLS)
U = ["", "**eTable 27: Counts Added After the Reviews of December 24, by Tool (Post Hoc)**", "| Count | " + " | ".join(TOOLS) + " |", "| --- |" + " --- |" * 5, head("Two different components required (prespecified; both sites together in eTable 2)", 5),
     *(row(f"{s}, younger than 50 (n = {n})", [share(two[t][s]) for t in TOOLS]) for s, n in (("Leipzig", 74), ("NIMH", 73))), head("Lesion volume of at least 14.1 mm³ instead of 3-mm extent (prespecified; both sites together in eTable 2)", 5),
     *(row(f"{s}, younger than 50 (n = {n})", [share(vol[t][s]) for t in TOOLS]) for s, n in (("Leipzig", 74), ("NIMH", 73))), head("Failed scans counted as negative and as positive, % with the pattern", 5),
     *(row(name, [f"{one(bad[g][t]['failed_counted_as_negative_pct'])} to {one(bad[g][t]['failed_counted_as_positive_pct'])}" for t in TOOLS]) for name, g in (("Younger than 50 (7 of 154 failed)", "younger_than_50"), ("50 or older (11 of 340 failed)", "50_or_older"))),
     head("NIMH, younger than 50, without the vascular risk factors named in eMethods", 5), row("People (n = 54)", [share(risk[t]) for t in TOOLS]),
     "People with the pattern / completed scans, % (exact 95% CI). Program: posthoc/review_counts.py."]
if __name__ == "__main__":
    (OUT / "etable26.md").write_text("\n".join(T) + "\n", encoding="utf-8", newline="\n"); (OUT / "etable27.md").write_text("\n".join(U[1:]) + "\n", encoding="utf-8", newline="\n"); print("\n".join(T + U))
