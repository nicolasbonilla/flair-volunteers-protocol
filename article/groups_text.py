"""Turns the outputs of the programs of posthoc/GROUPS_PLAN.md and of its note (PLANS_NOTE.md) into the sentences and the supplementary tables 21 to 23 of the article. Written on
2026-12-23 and changed on 2026-12-24, at night after two critical readings of the draft and in the morning after a review of the whole text, always before any result of parts A, B, D,
and E and of the maps of part C was seen (the drawings of part C had been counted), so that the wording follows the plan and its note and not the result.
"Strict count": each mark counted for one region only (item 1 of the note), given wherever the planned count is.
Usage: python groups_text.py <folder with groups.json, beside_groups.json, random_groups.json, expert_normal.json, expert_marks.json, newer_tool.json, newer_tool_gate.json, newer_tool_ms.json, own_settings.json, review_aid.json> <out folder>
A part whose file is not there yet is left out of the text and of the tables."""
import json, sys
from pathlib import Path

from scan_text import FOUR, NAMES, ci, listed, pct, p_value

OTHER, C_TOOLS = ("LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"), ("FLAMeS", "MindGlide", "WMH-SynthSeg", "TimeLesSeg")


def of(d, who=""): return f"{d['k']} of {d['n']}{who} ({pct(d['pct'])}; {ci(d)})"
def short(d): return f"{pct(d['pct'])} ({d['ci95'][0]:.1f}–{d['ci95'][1]:.1f})"
def cell(d): return "–" if not d or not d.get("n") else f"{d['k']}/{d['n']}, {d['pct']:.1f} ({d['ci95'][0]:.1f}–{d['ci95'][1]:.1f})" + ("" if not d.get("failed") else f"; {d['failed']} failed" + (f", bounds {d['bounds_pct'][0]:.1f}–{d['bounds_pct'][1]:.1f}" if d.get("bounds_pct") else ""))
def points(d, key="points"): return f"{d[key]:.1f} ({d['ci95'][0]:.1f} to {d['ci95'][1]:.1f})".replace("-", "−")
def failed(d): return f"; {d['failed']} scan{'s' if d['failed'] > 1 else ''} failed the registration check" if d["failed"] else ""


def of_the_same_model(read):
    return "again" if "again higher" in read or "even higher than at NIMH" in read else "between" if "lay between" in read else "not" if "did not return" in read else "unclear"


def sentences(g=None, normal=None, marks=None, new=None, own=None, gate=None, aid=None, beside=None, ms=None):
    out, res, rest = {}, [], []
    if g:
        a, b = g["Stockholm"]["tools"]["FLAMeS"], g["Bonn epilepsy"]; planned = same = g["Stockholm"]["same_scanner_model"]["read"]; w, every = b["without_the_drawn_lesion"], b["tools"]["FLAMeS"]; kind = of_the_same_model(same); more = strict_a = strict_b = ""
        if beside:                                                             # items 1, 6, and 8 of the note
            s, e = beside["Stockholm"], beside["Bonn epilepsy"]; assert s["as_planned"]["k"] == a["k"] and s["as_planned"]["n"] == a["n"] and e["as_planned"]["k"] == every["k"], "the two programs do not agree"
            same = s["same_scanner_model"]["as_planned_with_28_of_32_at_NIMH"]["read"]; mm, reads = s["contact_within_1_mm"], s["same_scanner_model"]["contact_within_1_mm"]["read"]; kind = of_the_same_model(same)
            strict_a, strict_b = f", or {s['each_mark_once']['k']} ({pct(s['each_mark_once']['pct'])}) with the strict count", f"; with the strict count, {e['each_mark_once']['k']}"
            if same != planned: more += f" Against 24 of 28 at NIMH, as planned: {planned[0].lower() + planned[1:]}"
            if reads != same: more += f" With contact within 1 mm at every site, they met it in {mm['k']} ({pct(mm['pct'])}), and the reading was another one: {reads[0].lower() + reads[1:]}"
            if of_the_same_model(reads) != kind: kind = "changes"
        res.append(f"In Stockholm, FLAMeS maps met the pattern in {of(a, ' healthy adults')}{strict_a}{failed(a)}. {same}{more}")
        res.append(f"In the people with epilepsy, without the marks on their own lesion, they met it in {of(w)}, {w['reading']} (as produced, {every['k']}{strict_b}){failed(every)}.")
        out["DISCUSSION SAME MODEL"] = {
            "again": "The result at NIMH was not a peculiarity of one data set: the same scanner model in another hospital again gave a high proportion, although the people, the coil, and the FLAIR settings differed. Yet the model alone does not tell what to expect: with other settings, in Nottingham, it gave 0 of 9.",
            "between": "The same scanner model gave a proportion between those of the two kinds of sites in another hospital and, with other FLAIR settings, 0 of 9 in Nottingham, so not even the model tells what to expect.",
            "not": "The scanner model alone does not explain the result at NIMH: the same model did not repeat it in another hospital or, with other FLAIR settings, in Nottingham (0 of 9).",
            "unclear": f"The same scanner model in another hospital, with {a['n']} people, did not settle whether the model explains the result at NIMH; with other FLAIR settings, in Nottingham, it gave 0 of 9.",
            "changes": "The same scanner model in another hospital did not settle whether the model explains the result at NIMH, because the answer depended on how contact was counted; with other FLAIR settings, in Nottingham, it gave 0 of 9."}[kind]
        out["LIMITS PEOPLE"] = {"above the margin": "Participants were volunteers screened by the providers and people examined for epilepsy, in whom the excess was also found, not people referred with suspected MS;",
                                "below the margin": "Participants were volunteers screened by the providers, not people referred with suspected MS; in people examined for epilepsy, the proportion was below the margin;",
                                "inconclusive": "Participants were volunteers screened by the providers and people examined for epilepsy, in whom the result was inconclusive, not people referred with suspected MS;"}[w["reading"]]
    if normal:
        z = normal["summary"]["regions"]; n, l = z["normal"], z["lesion"]
        text = f"Of the regions that experts had drawn as normal in 100 people with MS, {pct(n['pct'])} ({ci(n)}) lay in the two zones, against {short(l)} of those drawn as lesion"
        if marks and "FLAMeS" in marks["summary"]:
            m = marks["summary"]["FLAMeS"]["half"]; text += f"; FLAMeS marked {short(m['normal'])} of the normal regions and {short(m['lesion'])} of the lesions"
        rest.append(text + ".")
    if new:
        h, s, f = new["healthy_adults_younger_than_50"], new["by_site"], new["same_people_on_four_scanners"]["changed"]; x = ms and ms["of_them_met_with_TimeLesSeg"]
        rest.append(f"TimeLesSeg maps met the pattern in {of(h, ' healthy adults younger than 50 years')}, {h['reading']}"
                    + (f", and in {x['k']} of the {x['n']} people with MS whose expert map met it ({pct(x['pct'])}; {x['ci95'][0]:.1f}–{x['ci95'][1]:.1f}; FLAMeS maps, {ms['of_them_met_with_FLAMeS']['k']})" if x else "")
                    + f"; in the healthy adults, the proportion was {pct(s['Leipzig']['pct'])} at Leipzig and {pct(s['NIMH']['pct'])} at NIMH. Between the four scanners, its decision changed in {f['k']} of {f['n']} people.")
        few = bool(x) and not ms["kept_75_percent"]; one = "One newer tool, released in 2026 and designed to work whatever the scanner,"; in_ms = f"its maps met the pattern in {'only ' if few else ''}{x['k']} of {x['n']} people with MS" if x else ""
        out["DISCUSSION NEWER TOOL"] = {"above the margin": "Nor is it only a matter of older programs: a tool released in 2026 and designed to work whatever the scanner also exceeded the margin.",
                                        "below the margin": f"{one} stayed below the margin" + (f", {'but' if few else 'and'} {in_ms}." if x else "."), "inconclusive": f"{one} gave an inconclusive result" + (f", and {in_ms}." if few else ".")}[h["reading"]]
        out["ABSTRACT TOOL"] = {"above the margin": "", "below the margin": "; a newer sixth tool did not" + (f" (MS, {x['k']} of {x['n']})" if few else ""), "inconclusive": "; a newer sixth tool was inconclusive"}[h["reading"]]
    if own:
        c, l, r = own["FLAMeS_with_its_default_mirroring"]["changed"], own["LST_AI_with_its_own_regions"], own["LST_AI_from_one_run_to_the_next"]["changed"]
        out["SETTINGS"] = (f"With its default test-time mirroring, FLAMeS changed its decision in {c['k']} of {c['n']} scans ({c['from_met_to_not']} no longer met the pattern and {c['from_not_to_met']} newly met it; {ci(c)}). "
                           f"Read with the region labels that LST-AI writes, its maps met the pattern in {of(l)}, {l['reading']}; {l['same_map_with_the_regions_of_the_study']['changed']['k']} decisions differed from the same maps read with the regions of the study, and {r['k']} from one run to the next.")
        rest.append(f"With its default mirroring, FLAMeS changed {c['k']} of {c['n']} decisions; read with its own region labels, LST-AI maps met the pattern in {l['k']} of {l['n']} healthy adults ({pct(l['pct'])}), {l['reading']}.")
    if gate: out["INSTALLATION"] = f"it was {gate['median']:.2f}"
    if aid: out["REVIEW AID"] = f"it was the same in {'all ' if not aid['zone_differs'] else ''}{aid['components'] - aid['zone_differs']:,}{'' if not aid['zone_differs'] else ' of ' + format(aid['components'], ',')} components of {aid['scans']} scans"
    have = [t for t, x in ((21, g), (22, normal), (23, new)) if x]
    if res or rest: out["RESULTS"] = "\n\n".join(" ".join(x) for x in (res, rest) if x)[:-1] + (f" (Supplementary Table{'s' if len(have) > 1 else ''} {listed([str(t) for t in have])})." if have else " (Supplementary Methods).")
    return out


def groups_table(g, beside=None, random=None):
    A, B = g["Stockholm"], g["Bonn epilepsy"]; ran = [t for t in ("FLAMeS", *OTHER) if t in A["tools"] and t in B["tools"]]; x, y = (beside["Stockholm"], beside["Bonn epilepsy"]) if beside else (None, None)
    L = ["**eTable 21: Two More Groups**", "| Tool, way of deciding | Stockholm, healthy adults aged 20 to 30 y (n = 45) | Bonn, people with epilepsy (n = 58) |", "| --- | --- | --- |"]
    for t in ran: L.append(f"| {t}, as produced | {cell(A['tools'][t])} | {cell(B['tools'][t])} |")
    for k, name in (("one_region_per_mark", "two different components required"), ("zone_rule", "zone rule"), ("size_15_mm", "15-mm minimum size")): L.append(f"| FLAMeS, {name} | {cell(A[k])} | {cell(B[k])} |")
    if beside:
        L.append(f"| FLAMeS, strict count† | {cell(x['each_mark_once'])} | {cell(y['each_mark_once'])} |"); L.append(f"| FLAMeS, contact within 1 mm† | {cell(x['contact_within_1_mm'])} | Voxels of 1 mm: as produced |")
        if x["set_aside"] or y["set_aside"]: L.append(f"| FLAMeS, with the scans set aside whose outlines lay on the brain†: of {len(x['set_aside'])}, {len(x['of_them_with_the_outlines_on_the_brain'])}; of {len(y['set_aside'])}, {len(y['of_them_with_the_outlines_on_the_brain'])} | {cell(x['with_the_scans_set_aside'])} | {cell(y['with_the_scans_set_aside'])} |")
    if random:
        r = lambda z: f"{z['at_random_mean_pct']:.1f} ({z['at_random_p2.5_p97.5'][0]:.1f}–{z['at_random_p2.5_p97.5'][1]:.1f})"; L.append(f"| FLAMeS, as many components removed at random as the zone rule removes†, % (2.5th to 97.5th percentile of 400 repeats) | {r(random['Stockholm'])} | {r(random['Bonn epilepsy'])} |")
    m = lambda x: f"{x['mean_per_person']}; {x['median_volume_ml']:.2f}; {x['empty_maps']}"; L.append(f"| FLAMeS: mean components of at least 3 mm per person; median volume, mL; empty maps | {m(A['marks'])} | {m(B['marks'])} |")
    L.append("| **Without the components that touch the drawn lesion, FLAMeS** |  |  |"); L.append(f"| All 58 (main count) | – | {cell(B['without_the_drawn_lesion'])} |")
    for k, name in (("protocol_of_the_controls", "FLAIR protocol of the controls"), ("other_protocol", "Earlier FLAIR protocol"), ("clinical_reading_without_pathology", "MRI read clinically as without pathological change")):
        L.append(f"| {name}: without; as produced | – | {cell(B[k]['without_the_drawn_lesion'])}; {cell(B[k]['every_mark'])} |")
    s = A["same_scanner_model"]; L.append("| **Differences with FLAMeS as produced, points (95% CI)** |  |  |")
    L.append(f"| From the three Siemens sites at 19 to 30 y (33/121); p, Holm | {points(s['minus_siemens_sites'])}; {small(s['p_holm_against_siemens_sites'])} | – |"); L.append(f"| From NIMH at 19 to 30 y, as planned (24/28); p, Holm | {points(s['minus_nimh'])}; {small(s['p_holm_against_nimh'])} | – |")
    if beside:
        z, mm = x["same_scanner_model"]["as_planned_with_28_of_32_at_NIMH"], x["same_scanner_model"]["contact_within_1_mm"]; k, n = mm["against"]["three_siemens_sites"]
        L.append(f"| From NIMH at 19 to 30 y, corrected† (28/32); p, Holm | {points(z['minus_nimh'])}; {small(z['p_holm_against_nimh'])} | – |")
        L.append(f"| Contact within 1 mm†: from the three Siemens sites ({k}/{n}); p, Holm | {points(mm['minus_siemens_sites'])}; {small(mm['p_holm_against_siemens_sites'])} | – |"); L.append(f"| Contact within 1 mm†: from NIMH (28/32); p, Holm | {points(mm['minus_nimh'])}; {small(mm['p_holm_against_nimh'])} | – |")
    L.append(f"| Same FLAIR protocol, without the lesion, from the Bonn controls (37/76) | – | {points(B['protocol_of_the_controls']['minus_the_controls'])} |")
    t = B["marks_on_the_drawn_lesion"]; no = f" Not run on these machines: {'; '.join(g['not_run'])}." if g["not_run"] else ""
    L.append(f"People / completed scans, % (exact 95% CI); bounds, the failed scans counted as not met and as met. Differences: Newcombe intervals; p, Fisher’s exact test. FLAMeS marked the drawn lesion in {t['people']} people ({t['marks']} components). Main counts and their readings were fixed before the images were downloaded; every other row is descriptive. "
             + ("†Added in a dated note before any result was seen (posthoc/PLANS_NOTE.md). Strict count: each component counted for one region only, periventricular if it touches both a ventricle and the cortex. The plan counted NIMH at these ages without its four people aged 30. " if beside else "")
             + "Ages of the people with epilepsy, 21 to 65 y. SAMSEG did not repeat one of two stored decisions on the machines used (Supplementary Methods, part 2)." + no)
    return L


def small(p): return "<0.001" if p < .001 else f"{p:.3f}" if p < .1 else f"{p:.2f}"


def drawings_table(normal, marks=None):
    z = normal["summary"]; L = ["**eTable 22: What Experts Drew as Normal and as Lesion in 100 People With MS**", "| Measure | Drawn as normal | Drawn as MS lesion | Difference, points |", "| --- | --- | --- | --- |"]
    c = lambda d, unit="": f"{d['in_zones']:,.0f}/{d['all']:,.0f}, {d['pct']:.1f} ({d['ci95'][0]:.1f}–{d['ci95'][1]:.1f})" if not unit else f"{d['pct']:.1f} ({d['ci95'][0]:.1f}–{d['ci95'][1]:.1f})"
    L.append("| **Share in the two periventricular zones** |  |  |  |"); L.append(f"| Regions of at least 3 mm | {c(z['regions']['normal'])} | {c(z['regions']['lesion'])} | {points(z['regions']['difference_points'], 'value')} |"); L.append(f"| Volume | {c(z['mm3']['normal'], 1)} | {c(z['mm3']['lesion'], 1)} | {points(z['mm3']['difference_points'], 'value')} |")
    if marks:
        for t in [t for t in C_TOOLS if t in marks["summary"]]:
            m = marks["summary"][t]; L.append(f"| **{t}** |  |  |  |")
            for how, name in (("half", "Regions of which it marked at least half"), ("any", "Regions with at least one voxel marked"), ("voxels", "Volume marked")):
                d = m[how]; f = (lambda x: f"{x['k']:,}/{x['n']:,}, {x['pct']:.1f} ({x['ci95'][0]:.1f}–{x['ci95'][1]:.1f})") if how != "voxels" else (lambda x: f"{x['pct']:.1f} ({x['ci95'][0]:.1f}–{x['ci95'][1]:.1f})")
                L.append(f"| {name} | {f(d['normal'])} | {f(d['lesion'])} | {points(d['lesion_minus_normal_points'], 'value')} |")
            k = m["marks"]; L.append(f"| Its own marks: touching only a normal region; touching a lesion; touching neither | {k['normal']['pct']:.1f} | {k['lesion']['pct']:.1f} | neither: {k['neither']['pct']:.1f} |")
    L.append("MS3SEG [Bawil et al., Sci Data 2026;13:867], axial 2D FLAIR at 1.5 T, slices of 5 to 7 mm: k/n, % (95% interval from 10,000 draws of people). Difference: normal minus lesion in the upper block, lesion minus normal for the tools. The experts called normal, among others, the thin rims at the horns of the ventricles. "
             "These counts say nothing about healthy people or about 3D images.")
    return L


def newer_table(n, ms=None):
    h, s, f = n["healthy_adults_younger_than_50"], n["by_site"], n["same_people_on_four_scanners"]
    L = ["**eTable 23: TimeLesSeg, a Tool Released in May 2026**", "| Group | People with the pattern |", "| --- | --- |", "| **Primary population of the study** |  |", f"| Healthy adults younger than 50 | {cell(h)} |"]
    L += [f"| {x} | {cell(s[x])} |" for x in ("Leipzig", "NIMH")]; L.append(f"| NIMH minus Leipzig, points (95% CI) | {points(n['NIMH_minus_Leipzig'])} |"); L.append("| **The same people on several scanners, session 1** |  |")
    L += [f"| {NAMES[x]}{'' if x in FOUR else ' (secondary)'} | {cell(d)} |" for x, d in f["by_scanner_first_sessions"].items() if d.get("n")]; t = f["exchange_test_outside_the_family_of_the_plan"]
    L.append(f"| People whose decision changed on the four scanners | {cell(f['changed'])} |"); L.append(f"| Cochran’s Q; p (outside the family of the plan) | {t['Q']:.1f}; {small(t['P'])}{'' if t['read'] == 'yes' else ' (not read)'} |"); L.append("| **Further groups** |  |")
    L += [f"| {name} | {cell(n['new_groups'][k])} |" for k, name in (("Stockholm", "Stockholm, healthy adults aged 20 to 30 y"), ("Bonn epilepsy", "Bonn, people with epilepsy, every component"))]; m = n["marks"]
    if ms: L.append("| **People with MS whose expert map met the pattern** |  |"); L.append(f"| TimeLesSeg | {cell(ms['of_them_met_with_TimeLesSeg'])} |"); L.append(f"| FLAMeS, same people | {cell(ms['of_them_met_with_FLAMeS'])} |")
    L.append(f"People / completed scans, % (exact 95% CI). Added after the results of the five tools were known. Code of commit ad4333cea93b, weights 1.0.0; two models averaged, no test-time mirroring; decision with the regions and the 3-mm minimum of the study. "
             f"In the primary population: mean of {m['mean_per_person']} components of at least 3 mm per person, median volume {m['median_volume_ml']:.2f} mL, {m['empty_maps']} empty maps.")
    return L


if __name__ == "__main__":
    d, out = Path(sys.argv[1]), Path(sys.argv[2]); get = lambda f: json.loads((d / f).read_text(encoding="utf-8")) if (d / f).exists() else None
    g, normal, marks, new, own, gate, aid, beside, ms, random = map(get, ("groups.json", "expert_normal.json", "expert_marks.json", "newer_tool.json", "own_settings.json", "newer_tool_gate.json", "review_aid.json", "beside_groups.json", "newer_tool_ms.json", "random_groups.json")); s = sentences(g, normal, marks, new, own, gate, aid, beside, ms)
    for k, v in s.items(): print(f"[{k}] {len(v.split())} words\n{v}\n")
    (out / "groups_text.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    for i, T in ((21, g and groups_table(g, beside, random)), (22, normal and drawings_table(normal, marks)), (23, new and newer_table(new, ms))):
        if T: (out / f"etable{i}.md").write_text("\n".join(T) + "\n", encoding="utf-8", newline="\n"); print("\n".join(T), "\n")
