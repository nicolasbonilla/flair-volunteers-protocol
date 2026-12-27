"""Completes the sentences on the four scanners once the five tools have been counted (December 27, 2026).
scan_text.py was sealed before any result was seen, and its sentences speak of FLAMeS, the primary result of the plan. After the count of the four other tools, "most people received the same
decision each time" is true with FLAMeS but not with MindGlide or SAMSEG; the sentences now name the tool and add those two, and the paragraph of the Results is shortened. The reading fixed in
the plan does not change, nor do the sealed program and its output. Every number comes from the stored counts; a sealed sentence that is not the expected one stops the program.
Usage: python scan_text_five_tools.py <folder of the article, with scan_text.json> <scanners_five.json>"""
import json, re, sys
from pathlib import Path


def change(t, key, pattern, new):
    """Changes a sentence exactly once."""
    n = len(re.findall(pattern, t[key])); assert n == 1, f"{key}: found {n} times: {pattern[:70]}"; t[key] = re.sub(pattern, new, t[key])


def complete(t, five):
    ways = five["ways"]; w = {x: ways[f"{x}, as produced"] for x in ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")}; c = {x: v["changed_on_the_four_scanners"] for x, v in w.items()}; n = c["FLAMeS"]["n"]
    most = [x for x in c if c[x]["k"] > c[x]["n"] / 2]; shown = [x for x in c if x != "FLAMeS" and w[x]["exchange_test"]["P_holm_four_other_tools"] < .05]
    assert most == shown == ["MindGlide", "SAMSEG"] and all(v["n"] == n for v in c.values()), (most, shown)
    mg, sa = c["MindGlide"]["k"], c["SAMSEG"]["k"]; at = lambda x, s: "{k} of {n}".format(**w[x]["by_scanner"][s])
    low = {x: min(w[x]["by_scanner"], key=lambda s: w[x]["by_scanner"][s]["pct"]) for x in most}; top = {x: max(w[x]["by_scanner"], key=lambda s: w[x]["by_scanner"][s]["pct"]) for x in most}
    assert (low["MindGlide"], low["SAMSEG"], top["MindGlide"], top["SAMSEG"]) == ("OXF1PRI", "OXF2PRI", "NOT2ING", "NOT2ING")
    change(t, "ABSTRACT", r"^In (\d+) healthy people with four usable scans, the decision was the same in (\d+) \(strict count, (\d+)\); \d+% to \d+% met the pattern on each scanner\.$",
           rf"Across four scanners, the FLAMeS decision was the same in \2 of \1 healthy people (strict count, \3); with MindGlide and SAMSEG, it changed in {mg} and {sa}.")
    change(t, "CONCLUSION", r"^On four other scanners, most people received the same decision each time\.$", "On four other scanners, most people received the same decision each time with FLAMeS, but not with MindGlide or SAMSEG.")
    change(t, "DISCUSSION OPENING", r"people received the same decision each time", "people received the same FLAMeS decision each time")
    change(t, "LETTER", r"the decision was the same in (\d+) \(([^)]*)\)\.$", rf"the FLAMeS decision was the same in \1 (\2), but with MindGlide and SAMSEG it changed in {mg} and {sa}.")
    change(t, "RESULTS", r"FLAMeS did not give the same decision on the four scanners in (\d+) of \d+ people \(([^)]*)\): the maps met the pattern on none of the scanners in \d+, one in \d+, two in \d+, three in \d+, and all four in \d+ \(Fig\. 2\)\. "
           r"Counting the failed scans either way, the number lies between (\d+) and (\d+) of (\d+)\. In each of these \d+ people, at least one of the four decisions was wrong, unless the brain had changed between the visits\. "
           r"The decision was the same on the four scanners in (\d+) of \d+ people \((\d+) met the pattern, (\d+) did not\); with so few changes, the test could not show a difference \(",
           r"The FLAMeS decision changed between the four scanners in \1 of them (\2; between \3 and \4 of \5 when the failed scans are counted either way). Of the other \6, \7 met the pattern on every scanner and \8 on none (Fig. 2). "
           r"With so few changes, the test could not show a difference between the scanners (")
    change(t, "RESULTS", r"With the strict count, the decision changed in (\d+ of \d+) people, too few to read the test\. With the scans that failed the registration check although their outlines lay on the brain, the decision changed in (\d+ of \d+) people \((p = [\d.]+)\)\.",
           r"The decision changed in \1 people with the strict count, and in \2 (\3) when the scans that failed the registration check although their outlines lay on the brain were added.")
    change(t, "RESULTS", r"; after Holm adjustment, a difference between scanners was shown with MindGlide and SAMSEG \(Supplementary Tables 20, 24, and 25\)\.",
           f". After Holm adjustment, a difference between scanners was shown with the two that changed most: MindGlide maps met the pattern in {at('MindGlide', 'OXF1PRI')} people on one Siemens Prisma and in {at('MindGlide', 'NOT2ING')} on the Philips Ingenia, "
           f"and SAMSEG maps in {at('SAMSEG', 'OXF2PRI')} on the other Prisma and in {at('SAMSEG', 'NOT2ING')} on the Ingenia (Supplementary Tables 20, 24, and 25).")
    change(t, "RESULTS", r"that a change of scanner changes the decision more than", "that a change of scanner changes the FLAMeS decision more than"); change(t, "RESULTS", r"Most marks lay in the same place", "Most FLAMeS marks lay in the same place")
    assert t["TABLE 3"] == ""; t["TABLE 3"] = "; with MindGlide and SAMSEG, the decision changed between four scanners in most of the same people"          # the plan attributes changes to the scanner only when a difference was shown
    t.pop("STUDENTS")          # its share, 27.5%, is said in half a sentence of the discussion; the whole count is in the supplement
    return t


if __name__ == "__main__":
    d = Path(sys.argv[1]); f = d / "scan_text.json"; t = json.loads(f.read_text(encoding="utf-8")); (d / "scan_text_sealed.json").write_text(f.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    f.write_text(json.dumps(complete(t, json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))), indent=1, ensure_ascii=False), encoding="utf-8", newline="\n"); print("the sentences on the four scanners name the tool and add MindGlide and SAMSEG")
