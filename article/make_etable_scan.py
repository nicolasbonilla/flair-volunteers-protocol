"""Supplementary Tables 20, 24, and 25: the same people on several scanners. Written on 2026-12-23 and changed on 2026-12-24, at night for the counts of posthoc/PLANS_NOTE.md and in the
morning so that everything the plan and its notes promise has a place, always before any result of the plan was seen. Every number is read from the outputs of posthoc/scanners.py,
scanners_pairs.py, scanners_students.py, beside.py, and marks.py.
Usage: python make_etable_scan.py <folder> <out folder>
folder: as in scan_text.py, and pairs.json, random.json, and contrast_groups.json when they exist. Writes etable20.md and, when there is something to put in them, etable24.md and etable25.md."""
import sys
from pathlib import Path

from scipy.stats import spearmanr

from scan_text import FOUR, NAMES, files, listed

WAYS = {"FLAMeS": "FLAMeS, as produced", "LST-AI": "LST-AI, as produced", "MindGlide": "MindGlide, as produced", "WMH-SynthSeg": "WMH-SynthSeg, as produced", "SAMSEG": "SAMSEG, as produced",
        "FLAMeS, two different components required": "FLAMeS, each component in one region", "FLAMeS, zone rule": "FLAMeS, zone rule", "FLAMeS, 15-mm minimum size": "FLAMeS, 15-mm minimum lesion size"}
OTHER = ("LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")


def small(p): return "<0.001" if p < .001 else f"{p:.3f}" if p < .1 else f"{p:.2f}"
def count(d): return f"{d['k']}/{d['n']}, {d['pct']:.1f} ({d['ci95'][0]:.1f}–{d['ci95'][1]:.1f})" if d["n"] else "–"
def points(d): return "{} ({} to {})".format(*(f"{round(100 * d[k]) + 0}".replace("-", "−") for k in ("difference", "low", "high")))
def tested(t): return f"{t['Q']:.1f}; {small(t['P'])}" + ("" if t["read"] == "yes" else " (not read)")


def table(r, pairs=None, students=None):
    ways = {short: r["ways"][name] for short, name in WAYS.items() if name in r["ways"]}; assert "FLAMeS" in ways
    L = ["**eTable 20: The Same People on Several Scanners, by Tool and Way of Deciding**", "| | " + " | ".join(ways) + " |", "|" + " --- |" * (len(ways) + 1)]
    line = lambda name, cell: L.append(f"| {name} | " + " | ".join(cell(t, w) for t, w in ways.items()) + " |")
    head = lambda name: L.append(f"| **{name}** |" + "  |" * len(ways))
    seen = [s for s in NAMES if s in ways["FLAMeS"]["by_scanner"]]
    head("People with the pattern, k/n, % (95% CI)")
    for s in seen: line(NAMES[s] + ("" if s in FOUR else " (secondary)"), lambda t, w: count(w["by_scanner"][s]) + (f"; {w['by_scanner'][s]['failed']} failed" if w["by_scanner"][s]["failed"] else ""))
    head("The four scanners that imaged all 20 people")
    line("People whose decision changed", lambda t, w: count(w["changed_on_the_four_scanners"]) + (f"; bounds {'–'.join(map(str, w['changed_on_the_four_scanners']['bounds']))} of {w['changed_on_the_four_scanners']['of']}" if w["changed_on_the_four_scanners"]["people_with_a_failed_scan"] else ""))
    line("Cochran’s Q; p", lambda t, w: tested(w["exchange_test"]))
    if any("failed_scans_counted_as_met" in w["exchange_test"] for w in ways.values()):
        line("p, failed scans counted as met; as not met", lambda t, w: "; ".join(small(w["exchange_test"][k]["P"]) for k in ("failed_scans_counted_as_met", "failed_scans_counted_as_not_met")) if "failed_scans_counted_as_met" in w["exchange_test"] else "–")
    line("p, Holm adjustment over the four other tools", lambda t, w: small(w["exchange_test"]["P_holm_four_other_tools"]) if t in OTHER else "–")
    if ways["FLAMeS"]["repeats"]["people_compared"]:
        head(f"The {ways['FLAMeS']['repeats']['people_compared']} people with six sessions on one scanner: decisions not all the same, %")
        line("Four sessions on that scanner, drawn at random", lambda t, w: f"{w['repeats']['four_sessions_on_one_scanner_pct']:.1f}"); line("The four scanners", lambda t, w: f"{w['repeats']['the_four_scanners_pct']:.1f}")
    if any(d["people"] for d in ways["FLAMeS"]["GE_minus_Siemens"].values()):
        head("GE minus Siemens in the same people, points (95% CI)")
        for pair in ways["FLAMeS"]["GE_minus_Siemens"]:
            a, b = pair.split(" - "); line(f"{NAMES[a].replace('GE Signa Premier in ', 'Premier, ')} – {NAMES[b].replace('Siemens ', '')} ({ways['FLAMeS']['GE_minus_Siemens'][pair]['people']} people)", lambda t, w: points(w["GE_minus_Siemens"][pair]))
    if pairs:
        P = pairs["pairs"]; get = lambda t, g, k: P[t][g][k] if t in P else None; show = lambda d: "–" if d is None or not d["people"] else f"{d['mean_pct']:.1f} ({d['ci95'][0]:.1f}–{d['ci95'][1]:.1f})"
        head("Pairs of sessions of one person with different decisions, mean over the people, % (95% CI)")
        for group, name in (("eight_scanners", "eight scanners"), ("without_the_GE_MR750", "without the GE Discovery MR750")):
            line(f"From two scanners, {name}", lambda t, w: show(get(t, group, "two_scanners")))
        line("From one scanner", lambda t, w: show(get(t, "eight_scanners", "one_scanner")))
    missing = f" Not run on these machines: {'; '.join(r['tools_not_run'])}." if r.get("tools_not_run") else ""
    varies = ""
    for key, what in (("spread_of_log_1_plus_components_of_at_least_3_mm", "log(1 + number of FLAMeS components of at least 3 mm)"), ("spread_of_log_1_plus_volume_microliters", "log(1 + FLAMeS volume in microliters)")):
        v = r.get(key, {})
        if "people" in v: varies += (f" Variance of {what} in {v['people_used']} people on the four scanners: between people {v['people']:.2f}, between scanners {v['scanners']:.2f}, the rest {v['rest']:.2f}"
                                     + (f"; between sessions on one scanner {v['sessions_on_one_scanner']:.2f}." if v.get("sessions_on_one_scanner") is not None else "."))
    trained = ""
    if "LST-AI" in ways:
        d = ways["LST-AI"]["by_scanner"]; trained = " LST-AI was trained only with images of a Philips Achieva [Wiltgen et al., Neuroimage Clin 2024;42:103611], with another FLAIR sequence: its maps met the pattern in " + f"{d['NOT1ACH']['k']} of {d['NOT1ACH']['n']} people on the Achieva of this set, against " + listed([f"{d[s]['k']} of {d[s]['n']} on the {NAMES[s]}" for s in FOUR[1:]]) + "."
    ages = ""
    if students:
        x = lambda d: f"{d['k']} of {d['n']}" + (f" ({len(d['failed'])} failed)" if d.get("failed") else ""); z = students["with_the_three_sites"]
        ages = f" Participants aged 19 to 30 years, FLAMeS as produced: {x(students['OXF2PRI'])} on the Siemens Prisma B (64-channel coil, as for the students of the Discussion; with the three Siemens sites, {z['k']} of {z['n']}, {z['pct']:.1f}%; {z['ci95'][0]:.1f}–{z['ci95'][1]:.1f}) and, the same people, {x(students['OXF1PRI'])} on the Siemens Prisma A (32 channels)."
    L.append("Sessions 1 only, except where sessions are named; exact 95% CIs; paired differences, Bonett-Price intervals. Two different components required: the pattern is met only if two regions hold different components; the plan calls this rule “each component counted in one region only”; "
             "eTable 24 gives the strict count. Only the p value of FLAMeS as produced answers a question of the plan; those of the other tools are adjusted together; every other row is descriptive, "
             "and no p value of a rule was to be read. Fig. 2 shows the decisions of every person on the four scanners; those on the other four are in the study repository. The decisions of the GE Discovery MR750 were known before the plan. SAMSEG did not repeat one of two stored decisions on the machines used (Supplementary Methods, part 2)." + trained + ages + varies + missing)
    return L


def added(r, b, random=None, pairs=None, groups=None):
    """The counts of the note, scanner by scanner, and the FLAIR signal of each scanner (second note, item 3). groups: the same signal in the healthy groups of the study,
    {name: {"cortex_to_white_matter", "ventricles_to_white_matter", "pattern": {"k", "n", "pct"}}}."""
    seen = [s for s in NAMES if s in b["as_planned"]["by_scanner_first_sessions"]]; four = all(s in FOUR for s in seen); m = len(b["of_them_with_the_outlines_on_the_brain"]); a = len(b["scans_set_aside_by_the_registration_check"])
    L = ["**eTable 24: The Same People on Several Scanners: FLAMeS Counts Added Before the Results Were Seen**", "| Way of counting | " + " | ".join(NAMES[s] for s in seen) + " | Decision changed on the four scanners | Cochran’s Q; p |", "|" + " --- |" * (len(seen) + 3)]
    way = lambda name, d: L.append(f"| {name} | " + " | ".join(count(d["by_scanner_first_sessions"][s]) for s in seen) + f" | {count(d['changed'])} | {tested(d['exchange_test'])} |")
    way("As planned", b["as_planned"]); way("Strict count", b["each_mark_once"])
    if m: way("As planned, with the scans set aside whose outlines lay on the brain", b["with_the_scans_set_aside"]); way("Strict count, with those scans", b["each_mark_once_with_the_scans_set_aside"])
    if random:
        zone = r["ways"]["FLAMeS, zone rule"]; L.append("| Zone rule | " + " | ".join(count(zone["by_scanner"][s]) for s in seen) + f" | {count(zone['changed_on_the_four_scanners'])} | – |")
        L.append("| As many components removed at random as the zone rule removes, mean of 400 repeats, % (2.5th to 97.5th percentile) | " + " | ".join(f"{random[s]['at_random_mean_pct']:.1f} ({random[s]['at_random_p2.5_p97.5'][0]:.1f}–{random[s]['at_random_p2.5_p97.5'][1]:.1f})" for s in seen) + " | – | – |")
        L.append("| Components in the two zones, % | " + " | ".join("–" if random[s]["marks_in_the_two_zones_pct"] is None else f"{random[s]['marks_in_the_two_zones_pct']:.1f}" for s in seen) + " | – | – |")
    L.append("| Empty maps | " + " | ".join(str(r["empty_maps_first_sessions"]["FLAMeS"][s]) for s in seen) + " | – | – |")
    signal = ""
    if pairs:
        C = pairs["contrast"]; f = lambda v: "–" if v is None else f"{v:.2f}"
        for key, name in (("cortex_to_white_matter", "cerebral cortex"), ("ventricles_to_white_matter", "lateral ventricles")): L.append(f"| Median FLAIR signal of the {name} divided by that of the white matter | " + " | ".join(f(C[s][key]) for s in seen) + " | – | – |")
        points_ = [(C[s]["cortex_to_white_matter"], C[s]["ventricles_to_white_matter"], C[s]["pattern"]["FLAMeS"].get("pct")) for s in seen]
        signal = " FLAIR signal: median over the completed scans of session 1."
        if groups:
            points_ += [(g["cortex_to_white_matter"], g["ventricles_to_white_matter"], g["pattern"]["pct"]) for g in groups.values()]
            signal += " In the healthy groups of the study, cortex and ventricles, with the FLAMeS proportion: " + "; ".join(f"{n}, {f(g['cortex_to_white_matter'])} and {f(g['ventricles_to_white_matter'])}, {g['pattern']['pct']:.1f}%" for n, g in groups.items()) + "."
        points_ = [p for p in points_ if None not in p]
        if len(points_) >= 5:
            rho = [spearmanr([p[i] for p in points_], [p[2] for p in points_])[0] for i in (0, 1)]
            signal += f" Rank correlation with the FLAMeS proportion over these {len(points_)} scanners{' and groups' if groups else ''} (Spearman; a description, not a test): cortex, {rho[0]:.2f}; ventricles, {rho[1]:.2f}".replace("-", "−") + ("; neither relation was strong." if max(map(abs, rho)) < .5 else ".")
    aside = "No scan was set aside by the registration check." if not a else f"The registration check set aside {a} {'scan' if a == 1 else 'scans'} of the {'80' if four else '164'}; the AI system viewed the outlines of the regions on the image, before the decision was known, and found them on the brain in {m}."
    L.append("People with the pattern/completed scans of session 1, % (exact 95% CI). The added counts were fixed in a dated note (posthoc/PLANS_NOTE.md) before any result of the plan was seen; they replace none of the planned ones. "
             "Strict count: each component counted for one region only, periventricular if it touches both a ventricle and the cortex (in the note, “each mark counted once”). " + aside + signal)
    return L


def pairs_of_scans(b, places=None):
    """Another scanner against a repeat, for the decision, the number of components, and their place."""
    x = b["scanner_against_repeat"]; d, c = x["decision"], x["log_1_plus_marks"]; f = lambda v: f"{v:.2f}".replace("-", "−")
    L = ["**eTable 25: Another Scanner Against a Repeat on the Same Scanner (FLAMeS)**", "| Measure | Two scanners | One scanner | Difference (95% CI) | p, one-sided |", "| --- | --- | --- | --- | --- |"]
    pc = lambda v: f"{100 * v:.1f}".replace("-", "−")
    L.append(f"| Pairs of sessions with different decisions, % ({d['people']} people) | {pc(d['two_scanners'])} | {pc(d['one_scanner'])} | {pc(d['difference'])} ({pc(d['ci95'][0])} to {pc(d['ci95'][1])}) | {small(d['P'])} |")
    L.append(f"| Mean difference in log(1 + number of components of at least 3 mm) ({c['people']} people) | {f(c['two_scanners'])} | {f(c['one_scanner'])} | {f(c['difference'])} ({f(c['ci95'][0])} to {f(c['ci95'][1])}) | {small(c['P'])} |")
    tail = ""
    if places:
        two, one, other = (places[k] for k in ("same_person_two_scanners", "same_person_same_scanner", "other_people_two_scanners")); L[1] = L[1].replace("| p, one-sided |", "| p, one-sided | Two people, two scanners |"); L[2] += " --- |"; L[3:] = [y + " – |" for y in L[3:]]
        show = lambda z: "–" if not z["people"] else f"{z['mean_pct']:.1f} ({z['ci95'][0]:.1f}–{z['ci95'][1]:.1f})"; part = lambda z: "–" if not z["marks"] else f"{z['marked_again']:,}/{z['marks']:,}, {z['pct']:.1f}"
        L.append("| **Components marked again, %** |  |  |  |  |  |"); row = lambda name, get, how: L.append(f"| {name} | {how(get(two))} | {how(get(one))} | – | – | {how(get(other))} |")
        row("Within 3 mm, mean over the people (95% CI)", lambda z: z["over_people"], show); row("Within 5 mm, mean over the people (95% CI)", lambda z: z["over_people_5_mm"], show)
        for k, name in (("cap", "Frontal horn caps"), ("posterior", "Posterior periventricular zone"), ("other", "Elsewhere")): row(f"{name}, within 3 mm, components", lambda z: z["by_zone"][k], part)
        for k, name in (("under_15_mm", "Under 15 mm"), ("15_mm_or_more", "15 mm or more")): row(f"{name}, within 3 mm, components", lambda z: z["by_size"][k], part)
        row("Pairs of scans, listed; with a failed scan; poorly aligned", lambda z: z, lambda z: f"{z['pairs_listed']:,}; {z['pairs_with_a_failed_scan']:,}; {z['pairs_poorly_aligned']:,}"); row("Median distance left between the same structures, mm", lambda z: z, lambda z: "–" if z["median_distance_left_mm"] is None else f"{z['median_distance_left_mm']:.2f}")
        tail = (" Marked again: a voxel marked in the other scan, in a component of any size, lies within that distance after the two scans are aligned through the centers of their brain structures (rigid body within one person, 12 parameters between people). In 29 people of the study with two visits on one scanner (post hoc), 92.8% "
                "(95% CI 90.1–95.2) were marked again within 3 mm, mean over the people, and 38.1% (30.4–46.5) in the map of another person.")
    L.append("The decision and the number of components: people with six sessions on one scanner; pairs of a session on that scanner and one on another, against pairs of sessions on that scanner, mean over the people; the GE Discovery MR750, already counted, is left out. Interval from people drawn with replacement; p from drawing at random which sessions "
             "are called “that scanner” (posthoc/beside.py, marks.py)." + tail + " Fixed in the dated note before any result was seen.")
    return L


if __name__ == "__main__":
    f, out = files(sys.argv[1], ("scanners", "beside", "pairs", "places", "random", "students", "contrast_groups")), Path(sys.argv[2]); r, b = f["scanners"], f.get("beside"); T = {20: table(r, f.get("pairs"), f.get("students"))}
    if b: T[24] = added(r, b, f.get("random"), f.get("pairs"), f.get("contrast_groups"))
    if b and b["scanner_against_repeat"]["decision"]["people"]: T[25] = pairs_of_scans(b, f.get("places"))
    for i, L in T.items(): (out / f"etable{i}.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n"); print("\n".join(L), "\n")
