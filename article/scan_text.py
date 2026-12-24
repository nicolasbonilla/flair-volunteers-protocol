"""Turns the outputs of posthoc/scanners.py, beside.py, marks.py, scanners_students.py, and scanners_pairs.py into the sentences of the article. Written on
2026-12-23 and changed on 2026-12-24, at night after two critical readings of the draft (posthoc/PLANS_NOTE.md) and in the morning after a review of the whole text,
always before any result of the plan was seen, so that the wording follows the plan and its note and not the result.
Usage: python scan_text.py <folder> [folder for the filled sentences]
folder: scanners.json, or scanners_primary.json while only the primary set is counted, and those of these that exist: beside.json (or beside_primary.json),
students.json, places.json. The other counts are in Supplementary Tables 20, 24, and 25 (make_etable_scan.py).
"Strict count": each mark counted for one region only, periventricular if it touches both a ventricle and the cortex (item 1 of the note). It is given wherever the planned count is."""
import json, sys
from pathlib import Path

NAMES = {"NOT1ACH": "Philips Achieva", "NOT2ING": "Philips Ingenia", "OXF1PRI": "Siemens Prisma A", "OXF2PRI": "Siemens Prisma B", "OXF3TRI": "Siemens Trio",
         "NOT4GEP": "GE Signa Premier in Nottingham", "OXF4GEP": "GE Signa Premier in Oxford", "NOT3GEM": "GE Discovery MR750"}
FOUR, OTHERS = list(NAMES)[:4], ("LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
WORDS = ("none", "one", "two", "three", "all four")
SMALL = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
READINGS = ("differ", "differ, not strict", "not shown", "not shown, but strict", "few changes", "too few people")


def pct(x): return f"{x:.1f}%"
def ci(d): return f"95% CI {d['ci95'][0]:.1f}–{d['ci95'][1]:.1f}"
def p_value(p): return "p < 0.001" if p < .001 else f"p = {p:.3f}" if p < .1 else f"p = {p:.2f}"
def listed(x): return x[0] if len(x) == 1 else ", ".join(x[:-1]) + (", and " if len(x) > 2 else " and ") + x[-1]
def in_turn(d):
    """{name: count} in words; the number of people is said once when it is the same for all."""
    (a, x), *rest = d.items(); alike = len({v["n"] for v in d.values()}) == 1
    return listed([f"{x['k']} of {x['n']} people {a}"] + [f"{v['k']}{'' if alike else ' of ' + str(v['n'])} {b}" for b, v in rest])
def signed(x): return f"{x:.0f}".replace("-", "−") if round(x) else "0"


def reading(test):
    """Which of the fixed readings of the plan applies: 'differ', 'not shown', 'few changes', or 'too few people'."""
    if "too few people without" in test["read"]: return "too few people"
    if "too few people changed" in test["read"]: return "few changes"
    return "differ" if test["P"] < .05 else "not shown"


def sentences(r, beside=None, students=None, places=None):
    main, out = r["ways"]["FLAMeS, as produced"], {}
    planned = change, test = main["changed_on_the_four_scanners"], main["exchange_test"]; share = {s: main["by_scanner"][s] for s in FOUR}; kind, strict, by_strict = reading(test), None, None; total, start = change["of"], ""
    if beside:
        a = beside["as_planned"]; assert a["changed"] == change and a["exchange_test"] == test and all(a["by_scanner_first_sessions"][s]["k"] == share[s]["k"] for s in FOUR), "the two programs do not agree"
        again = beside["with_the_scans_set_aside"]; rescued = beside["read_in"] != "as_planned"; strict = beside["each_mark_once_with_the_scans_set_aside" if rescued else "each_mark_once"]
        if rescued:                                                           # item 2 of the note: too few people in the planned count, enough once the scans whose outlines lie on the brain are counted
            start = (f"Of the {total} people, {change['n']} had four usable scans, too few for the planned test. The scans set aside by the registration check whose outlines lay on the brain were therefore counted, as fixed before the results, "
                     f"which left {again['changed']['n']} people. ")
            change, test = again["changed"], again["exchange_test"]; share = {s: again["by_scanner_first_sessions"][s] for s in FOUR}; kind = reading(test)
        by_strict = reading(strict["exchange_test"])
        if kind == "differ" and by_strict != "differ": kind = "differ, not strict"
        if kind == "not shown" and by_strict == "differ": kind = "not shown, but strict"
    k, n = change["k"], change["n"]; by = change["people_by_number_of_scanners_with_the_pattern"]; same = n - k
    low, high = min(share.values(), key=lambda d: d["pct"]), max(share.values(), key=lambda d: d["pct"]); run = f"{low['pct']:.0f}% to {high['pct']:.0f}%"
    each = in_turn({f"on the {NAMES[s]}": d for s, d in share.items()}); q = f"Cochran's Q = {test['Q']:.1f}, {p_value(test['P'])}"
    k1, same1 = (strict["changed"]["k"], strict["changed"]["n"] - strict["changed"]["k"]) if strict else (None, None)

    # Results
    text = [start or (f"All {total} people had four usable scans. " if n == total else f"Of the {total} people, {n} had four usable scans. ")]
    text[0] += (f"FLAMeS did not give the same decision on the four scanners in {k} of {n} people ({pct(change['pct'])}; {ci(change)}): the maps met the pattern on "
                + listed([f"{WORDS[i]} of the scanners in {by[i]}" if i == 0 else f"{WORDS[i]} in {by[i]}" for i in range(5)]) + " (Fig. 2).")
    if n < total: text.append(f"Counting the failed scans either way, the number lies between {change['bounds'][0]} and {change['bounds'][1]} of {total}.")
    if k: text.append(f"In {f'each of these {k} people' if k > 1 else 'this person'}, at least one of the four decisions was wrong, unless the brain had changed between the visits.")
    differ = f"The proportion of healthy people placed in the pattern differed between scanners, each with its own protocol, in the same people: {each}; {q}."
    none = f"No systematic difference between these four scanners was shown: {each}; {q}."
    text.append({"differ": differ, "differ, not strict": differ, "not shown": none, "not shown, but strict": none,
                 "few changes": f"The decision was the same on the four scanners in {same} of {n} people ({by[4]} met the pattern, {by[0]} did not); with so few changes, the test could not show a difference ({each}; {q}).",
                 "too few people": f"With fewer than 15 people without a failed scan, the test between scanners is not read ({each}; {q})."}[kind])
    if strict:
        c, t = strict["changed"], strict["exchange_test"]; also = "also " if kind == "differ" else ""
        text.append(f"With the strict count, the decision changed in {c['k']} of {c['n']} people"
                    + {"differ": f", and the proportion {also}differed ({p_value(t['P'])}).", "not shown": f", and a difference between scanners was not shown ({p_value(t['P'])}).",
                       "few changes": ", too few to read the test." if c["k"] else "." , "too few people": "."}[by_strict])
    either = [test[w]["P"] < .05 for w in ("failed_scans_counted_as_met", "failed_scans_counted_as_not_met") if w in test]
    if kind not in ("few changes", "too few people") and any(x != (test["P"] < .05) for x in either):                              # only when the failed scans could turn the reading; otherwise they are in Supplementary Table 20
        text.append(f"With the failed scans counted as met, {p_value(test['failed_scans_counted_as_met']['P'])}; as not met, {p_value(test['failed_scans_counted_as_not_met']['P'])}.")
    if beside and not rescued and again["changed"]["n"] > n:
        text.append(f"With the scans that failed the registration check although their outlines lay on the brain, the decision changed in {again['changed']['k']} of {again['changed']['n']} people ({p_value(again['exchange_test']['P'])}).")
    empty, maps = sum(r["empty_maps_first_sessions"]["FLAMeS"][s] for s in FOUR), sum(main["by_scanner"][s]["n"] for s in FOUR)
    text.append(f"Of the {maps} FLAMeS maps, {'none was' if not empty else f'{empty} was' if empty == 1 else f'{empty} were'} empty.")
    more, same_place = [], None
    rep = beside["scanner_against_repeat"]["decision"] if beside else {"people": 0}
    if rep["people"]:
        who = SMALL[rep["people"]] if rep["people"] < 10 else rep["people"]
        more.append(f"In the {who} people with six sessions on one scanner, "
                    + ("a change of scanner changed the decision more than a repeat on the same scanner" if rep["P"] < .05 else "it was not shown that a change of scanner changes the decision more than a repeat on the same scanner")
                    + f": two sessions gave different decisions in {100 * rep['two_scanners']:.0f}% of the pairs from two scanners and in {100 * rep['one_scanner']:.0f}% of those from one "
                    f"(difference, {signed(100 * rep['difference'])} points; 95% CI {signed(100 * rep['ci95'][0])} to {signed(100 * rep['ci95'][1])}; one-sided {p_value(rep['P'])}).")
    if places:
        two, one, other = (places[w]["over_people"] for w in ("same_person_two_scanners", "same_person_same_scanner", "other_people_two_scanners")); same_place = two["mean_pct"] >= 50
        more.append(("Most marks lay in the same place on another scanner" if same_place else "Most marks were not marked again on another scanner")
                    + f": {two['mean_pct']:.0f}% ({ci(two)}) were marked again within 3 mm, against {one['mean_pct']:.0f}% in another session on the same scanner and {other['mean_pct']:.0f}% in the map of another person.")
    ways = [(t, r["ways"][f"{t}, as produced"]) for t in OTHERS if f"{t}, as produced" in r["ways"]]                                    # empty while only the main tool has been run on the primary set
    if ways:
        clear = [t for t, w in ways if w["exchange_test"]["P_holm_four_other_tools"] < .05 and reading(w["exchange_test"]) in ("differ", "not shown")]
        more.append("The decision also changed in " + in_turn({f"with {t}": w["changed_on_the_four_scanners"] for t, w in ways})
                    + f"; after Holm adjustment, a difference between scanners was shown with {'none of them' if not clear else 'each of them' if len(clear) == len(ways) else listed(clear)} (Supplementary Tables 20, 24, and 25).")
    else: text[-1] = text[-1][:-1] + f" (Supplementary Table{'s 20 and 24' if beside else ' 20'})."
    out["RESULTS"] = "\n\n".join(" ".join(x) for x in (text, more) if x)

    # Abstract: the hole after the results and the hole in the conclusions
    who4 = f"In {n} healthy people {'imaged on four scanners' if n == total else 'with four usable scans'}"; paren = f" (strict count, {k1})" if strict else ""
    out["ABSTRACT"] = {
        "differ": f"{who4}, the decision changed in {k}{paren}, and the proportion differed between scanners ({run}){' with both counts' if strict else ''}.",
        "differ, not strict": f"{who4}, the decision changed in {k}{paren}; the proportion differed between scanners ({run}), but this was not shown with the strict count.",
        "not shown": f"{who4}, the decision changed in {k}{paren}; {'neither count' if strict else 'the test'} showed a systematic difference between scanners ({run}).",
        "not shown, but strict": f"{who4}, the decision changed in {k}{paren}; scanners differed only with the strict count, not the planned one ({run}).",
        "few changes": f"{who4}, the decision was the same in {same}{f' (strict count, {same1})' if strict else ''}; {run} met the pattern on each scanner" + ("; only the strict count differed between scanners" if by_strict == "differ" else "") + ".",
        "too few people": f"{who4}, the decision changed in {k}{paren}, too few people for the planned comparison between scanners."}[kind]
    out["ABSTRACT CONCLUSION"] = {"differ": "The scanner and its protocol matter.", "differ, not strict": "", "not shown": "Two scans of one person could disagree.", "not shown, but strict": "Two scans could disagree.",
                                  "few changes": "", "too few people": "Whether the scanner matters could not be settled."}[kind]

    # Discussion
    one = f"In {n} people imaged on four scanners" if n == total else f"In the {n} people with a usable scan on each of four scanners"; paren = f" ({k1} with the strict count)" if strict else ""
    out["DISCUSSION OPENING"] = {
        "differ": f"{one}, the decision changed in {k}{paren}, and the proportion differed between scanners{' with both counts' if strict else ''}.",
        "differ, not strict": f"{one}, the decision changed in {k}{paren}; the proportion differed between scanners, but this was not shown with the strict count.",
        "not shown": f"{one}, the decision changed in {k}{paren}, but no systematic difference between the scanners was shown{' with either count' if strict else ''}.",
        "not shown, but strict": f"{one}, the decision changed in {k}{paren}, but no systematic difference between the scanners was shown, except with the strict count.",
        "few changes": f"On four other scanners, by contrast, {same} of {n} people received the same decision each time{f' ({same1} with the strict count)' if strict else ''}.", "too few people": ""}[kind]
    not_proof = "This does not prove that they explain the difference between Leipzig and NIMH, whose scanners were not among the four."
    part = f"The same people answer part of what two sites could not. The decision about one brain changed with the scan in {k} of {n} people, so a single automated map is a weak basis for a criterion; but "
    size = f" With {n} people, a difference as large as that one would almost always have been seen; a smaller one could have been missed."
    out["DISCUSSION SCANNER"] = {
        "differ": f"The same people show what two sites could not: with the brain nearly unchanged, the scanner and its protocol were enough to change how many met the pattern. {not_proof} The providers had aligned the protocols of the four [@warrington2025]; those of routine care are not aligned.",
        "differ, not strict": f"The same people show part of what two sites could not: with the brain nearly unchanged, the scanner and its protocol changed how many met the pattern, but this was not shown with the strict count. {not_proof}",
        "not shown": f"{part}no systematic difference between the four scanners was shown, and the one between Leipzig and NIMH stays unexplained.{size}",
        "not shown, but strict": f"{part}a systematic difference between the four scanners was shown only with the strict count, and the one between Leipzig and NIMH stays unexplained.{size}",
        "few changes": "The same people did not reproduce the difference between the two sites. It therefore stays unexplained; it may lie in the scanners and protocols of Leipzig and NIMH, which were not among the four, or in the people.",
        "too few people": "The analysis of the same people on several scanners had too many failed scans to be read."}[kind]
    if rep["people"] and kind in ("differ", "differ, not strict") and rep["P"] >= .05: out["DISCUSSION SCANNER"] += f" In one person, however, a change of scanner was not shown to change the decision more than a repeat; only {who} people allowed that comparison."
    if rep["people"] and kind in ("not shown", "not shown, but strict", "few changes") and rep["P"] < .05: out["DISCUSSION SCANNER"] += f" In the {who} people who allowed the comparison, a change of scanner still changed the decision more than a repeat."
    if same_place is not None and kind != "too few people":
        out["DISCUSSION SCANNER"] += (" Most marks lay in the same place on another scanner, so they seem to follow something in that brain that one image shows more than another." if same_place else " Most marks were not marked again on another scanner, so many seem to follow the image more than the brain.")
    out["LIMITS"] = f"The comparison between scanners rests on {n} people and four scanners, none of the models used at Leipzig and NIMH; it cannot separate a scanner from its protocol, and the visits of one person were months apart."
    out["STRENGTH"] = "" if kind == "too few people" else "Between scanners, each person was their own control."
    out["CONCLUSION"] = {"differ": "In the same people, the proportion still changed with the scanner and its protocol.", "differ, not strict": "In the same people, the proportion also changed with the scanner and its protocol, although this was not shown with the strict count.",
                         "not shown": "One person could receive different decisions from one scan to another.", "not shown, but strict": "One person could receive different decisions from one scan to another.",
                         "few changes": "On four other scanners, most people received the same decision each time.", "too few people": "Whether the scanner changes the decision in the same people could not be settled."}[kind]

    # Figure, tables, and letter
    out["FIGURE 2 LEGEND"] = (
        f"The same healthy people on four scanners. **a** FLAMeS decision for each of the {total} people (rows) on each scanner (columns): filled, the unreviewed map met the brain dissemination-in-space (DIS) pattern; "
        f"open, it did not{'; cross, failed scan' if planned[0]['n'] < total else ''}. People are ordered by the number of scanners with the pattern. "
        f"**b** {'One person whose decision changed' if planned[0]['k'] else 'One person'}, chosen by a rule fixed before the images were downloaded: the same axial level on the four scanners, with FLAMeS marks outlined."
        + (" Unless this brain changed between the visits, at least one of the four decisions is wrong about it" if planned[0]["k"] else " No decision changed in this person"))
    out["TABLE 1"] = {s: main["by_scanner"][s]["n"] for s in FOUR}
    out["TABLE 3"] = f"; in the same people, {run} on four scanners" if kind == "differ" else ""                          # the plan: without a difference shown, the changes are not attributed to the scanner
    paren = f" ({k1} with each mark counted for one region only)" if strict else ""; one = one.replace(f"{n} people", f"{n} healthy people")
    out["LETTER"] = {
        "differ": f"{one}, the decision changed in {k}{paren}, and the proportion differed between scanners ({run}).",
        "differ, not strict": f"{one}, the decision changed in {k}{paren}; the proportion differed between scanners ({run}), although this was not shown with the stricter count.",
        "not shown": f"{one}, the decision changed in {k}{paren}; no systematic difference between the scanners was shown ({run}).",
        "not shown, but strict": f"{one}, the decision changed in {k}{paren}; no systematic difference between the scanners was shown ({run}), except with the stricter count.",
        "few changes": f"{one}, the decision was the same in {same}{f' ({same1} with each mark counted for one region only)' if strict else ''}.",
        "too few people": f"{one}, the decision changed in {k}{paren}, too few people for the planned comparison between scanners."}[kind]
    if students:
        a, b = students["OXF2PRI"], students["with_the_three_sites"]
        out["STUDENTS"] = (f"On the scanner model and head coil used for the students, those of {a['k']} of {a['n']} other participants of these ages met it"
                           + (f" ({len(a['failed'])} failed)" if a["failed"] else "") + f", {b['k']} of {b['n']} in all ({pct(b['pct'])}; {ci(b)}).")
    assert kind in READINGS; out["READING"] = kind
    return out


def files(folder, names):
    """The outputs that exist, by short name; the complete count is preferred to that of the primary set."""
    d = Path(folder); full = (d / "scanners.json").exists(); at = {n: d / f"{n}{'' if full or n not in ('scanners', 'beside') else '_primary'}.json" for n in names}
    return {n: json.loads(f.read_text(encoding="utf-8")) for n, f in at.items() if f.exists()}


if __name__ == "__main__":
    f = files(sys.argv[1], ("scanners", "beside", "students", "places")); s = sentences(f.pop("scanners"), **f)
    for name, text in s.items():
        print(f"[{name}] {len(str(text).split())} words\n{text}\n")
    if len(sys.argv) > 2:
        Path(sys.argv[2], "scan_text.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
