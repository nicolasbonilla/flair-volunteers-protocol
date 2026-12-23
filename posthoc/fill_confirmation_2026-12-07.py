"""Fills every ⟦...⟧ placeholder of the manuscript, the Figure 4 legend and the cover letter from numbers.json (confirmation v2).

Written on 2026-12-07, BEFORE any count of the Bonn healthy controls (C-H) or the four-scanner controls (C-H2) existed, and timestamped
then (OpenTimestamps), so that the wording of both outcomes was fixed before the result was known. The branch is chosen only by the
criteria of posthoc/CONFIRMATION_PLAN_v2.md as computed by posthoc/confirm_v2.py:
  primary   C-H confirmed  <=> exact McNemar one-sided P < .05 (results["C-H"]["confirmed_P_below_.05"])
  secondary upper 95% limit with the rule < 12% (overall, and in people whose age band ends at 45 or less)
Nothing is typed by hand: every number comes from numbers.json and posthoc/app_equivalence/*.jsonl.
Stops (without writing) on a decision-row vs zone-row mismatch, which needs a person to look.

Usage: python fill_confirmation.py [--doi 10.5281/zenodo.NNNN] [--check]
  --check  print the filled sentences and write nothing
Files are rewritten in place; the version with placeholders is kept as <name>.placeholders.md the first time.
"""
import json, re, shutil, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
N = json.load(open(HERE / "numbers.json", encoding="utf-8"))
C = N["confirmation"]
R = C["results"]
CH, CH2, CM = R["C-H"], R["C-H2"], R["C-M"]
args = sys.argv[1:]
DOI = args[args.index("--doi") + 1] if "--doi" in args else ""
CHECK = "--check" in args

for name, block in (("C-H", CH), ("C-H2", CH2), ("C-M", CM)):
    if block["decision_vs_zone_mismatch"]:
        sys.exit(f"STOP: {name} decision rows and zone rows disagree on {block['decision_vs_zone_mismatch']}: a person must look first")


def pc(d):                       # 12.9 -> "12.9%"
    return f"{d['pct']:.1f}%"


def ci(d):                       # confirm_v2 exact block
    lo, hi = d["ci95"]
    return f"95% CI {lo:.1f}–{hi:.1f}"


def pval(p):                     # Neurology style, no leading zero
    if p < 0.001:
        return "P < .001"
    s = f"{p:.3f}" if p < 0.01 else f"{p:.2f}"
    return "P = " + s.lstrip("0")


def failed_text(block, what):
    f, n = block["failed"], block["listed"]
    if not f:
        return f"every one of the {n} {what} was processed"
    k = block["FLAMeS_with_rule"]["k"]
    return (f"{f} of the {n} {what} could not be processed and {'is' if f == 1 else 'are'} not counted, as prespecified (with the rule, "
            f"{100 * k / n:.1f}% to {100 * (k + f) / n:.1f}% if {'it were' if f == 1 else 'they were'} counted as negative or positive)")


a, r = CH["FLAMeS_as_produced"], CH["FLAMeS_with_rule"]
mc = CH["mcnemar_exact_one_sided"]
y = CH["band_ends_at_45_or_less"]
a2, r2 = CH2["FLAMeS_as_produced"], CH2["FLAMeS_with_rule"]
n = a["n"]
confirmed = bool(CH["confirmed_P_below_.05"])
secondary = bool(CH["secondary_upper_limit_with_rule_below_12"])
secondary45 = bool(y["upper_limit_with_rule_below_12"])
h15 = C["CH"].get("pattern_15mm")
cm15 = C["CM"]["pattern_15mm"]
assert C["CH"]["pattern"]["k"] == a["k"] and C["CH"]["without_both"]["k"] == r["k"], "numbers.json and confirm_v2 disagree"
assert (CM["FLAMeS_as_produced"]["k"], CM["kept_with_rule_among_met"]["k"]) == (20, 16), "C-M changed after it was stamped"

# research software vs study code (eTable 9 sets)
EQ = HERE.parent / "posthoc" / "app_equivalence"
recheck = {q["case"]: q for q in (json.loads(l) for l in open(EQ / "recheck.jsonl") if l.strip())}
eq_rows = [json.loads(l) for k in ("study", "ms", "conf2-h", "conf2-m") for l in open(EQ / f"{k}.jsonl") if l.strip()]
eq_comp = sum(q["components"] for q in eq_rows)
eq_diff = sum(recheck[q["case"]]["differ"] if q["case"] in recheck else q["differ"] for q in eq_rows)

S = {}
S["KF_CONFIRM"] = "**Confirmed**" if confirmed else "**Not confirmed**"
S["KF_CONFIRM_TAIL"] = (f"lowered the FLAMeS proportion in {n} healthy controls from {a['pct']:.0f}% to {r['pct']:.0f}%" if confirmed else
                        f"did not lower the FLAMeS proportion in {n} healthy controls as prespecified ({a['pct']:.0f}% as produced, "
                        f"{r['pct']:.0f}% with the rule)")
S["AB_CH"] = (f"lowered the proportion from {pc(a)} to {pc(r)} ({ci(r)}; n = {n}; {pval(mc['P'])})" if confirmed else
              f"changed the proportion from {pc(a)} to {pc(r)} (n = {n}; {pval(mc['P'])}), short of the prespecified criterion")
S["AB_DISC"] = ("checking two periventricular zones first is a candidate safeguard for prospective evaluation." if confirmed else
                "a post hoc rule that sets two periventricular zones aside was not confirmed in independent controls.")

res = (f"In the Bonn controls, {failed_text(CH, 'scans')}. FLAMeS met the brain DIS pattern in {a['k']} of {n} as produced "
       f"({pc(a)}; {ci(a)}) and in {r['k']} with the zone rule ({pc(r)}; {ci(r)}). The rule removed the pattern in {mc['lost']} "
       f"{'person' if mc['lost'] == 1 else 'people'} and added it in {mc['gained'] or 'none'} (exact McNemar test, one-sided {pval(mc['P'])}), so the prespecified primary outcome was "
       f"{'met' if confirmed else 'not met'}. With the rule, the upper 95% limit was {r['ci95'][1]:.1f}%, "
       f"{'below' if secondary else 'not below'} the 12% margin; in the {y['FLAMeS_with_rule']['n']} controls whose age band ended at "
       f"45 years or less, the proportion was {pc(y['FLAMeS_as_produced'])} as produced and {pc(y['FLAMeS_with_rule'])} with the rule "
       f"(upper limit {y['FLAMeS_with_rule']['ci95'][1]:.1f}%).")
if h15:
    res += f" With a 15-mm minimum lesion size, FLAMeS met the pattern in {h15['k']} of {h15['n']} ({h15['pct']:.1f}%)."
res += (f" In the {a2['n']} controls imaged on four other scanners (descriptive), the proportion was {pc(a2)} as produced and "
        f"{pc(r2)} with the rule; every tool's proportion as produced is given in eTable 8.")
S["RES_CH"] = res
S["CM15"] = f"{cm15['k']} of {cm15['n']} ({cm15['pct']:.0f}%)"
S["EQ_N"] = f"{eq_comp:,}"
S["EQ_SCANS"] = f"{len(eq_rows):,}"
if confirmed:
    S["DISC_1"] = (f"A rule that sets these two zones aside, derived after the study data were seen, lowered the proportion from {a['pct']:.0f}% "
                   f"to {r['pct']:.0f}% in independent healthy controls, tested under a plan timestamped before their images were downloaded, "
                   f"while FLAMeS kept the pattern in 16 of 20 people with MS.")
    S["DISC_3"] = (f"In independent controls the rule lowered the proportion to {r['pct']:.0f}%, with an upper 95% limit below the 12% margin."
                   if secondary else
                   f"In independent controls the rule lowered the proportion to {r['pct']:.0f}%, but the upper 95% limit "
                   f"({r['ci95'][1]:.0f}%) did not fall below the 12% margin, so the rule reduces the problem without resolving it.")
    S["DISC_END"] = ("Checking the two periventricular zones first, or labeling lesions there for review, is a candidate safeguard that now "
                     "needs prospective evaluation in people referred with suspected MS.")
    S["LETTER_CH"] = f"in {n} healthy controls it lowered the FLAMeS proportion from {a['pct']:.0f}% to {r['pct']:.0f}%"
    S["FIG4_CH"] = f"{a['k']} → {r['k']} of {n}"
else:
    low = a["pct"] <= 25
    S["DISC_1"] = (f"A rule that sets these two zones aside, derived after the study data were seen, was not confirmed in independent healthy "
                   f"controls tested under a plan timestamped before their images were downloaded ({a['pct']:.0f}% as produced, "
                   f"{r['pct']:.0f}% with the rule).")
    S["DISC_3"] = (f"In independent controls, however, the rule did not lower the proportion as prespecified"
                   + (f", partly because FLAMeS met the pattern in only {a['pct']:.0f}% of them as produced" if low else "")
                   + ", so the two zones explain the pattern in the study data but cannot be assumed to explain it elsewhere.")
    S["DISC_END"] = "The post hoc zone rule was not confirmed in independent controls and should not be used as a safeguard."
    S["LETTER_CH"] = f"in {n} healthy controls it did not lower the FLAMeS proportion as prespecified ({a['pct']:.0f}% to {r['pct']:.0f}%)"
    S["FIG4_CH"] = f"{a['k']} → {r['k']} of {n}"
S["DOI"] = f"; DOI {DOI}" if DOI else ""

# sentences that change with the outcome, outside the placeholders
EXTRA = {}
if eq_diff:
    EXTRA["manuscript.md"] = [(re.compile(r"The research software assigned the same zone as the study's code to every one of ⟦EQ_N⟧ lesion "
                                          r"components from ⟦EQ_SCANS⟧ scans of the study, MSLesSeg, and confirmation data \(eTable 9\)\."),
                               f"The research software and the study's code differed in zone or value for {eq_diff} of {eq_comp:,} lesion "
                               f"components from {len(eq_rows):,} scans (eTable 9).")]
if not confirmed:
    EXTRA.setdefault("manuscript.md", []).append(
        (re.compile(r"it is therefore a candidate for prospective evaluation in people referred with suspected MS, not a clinical rule"),
         "it is not a clinical rule, and it was not confirmed in independent controls"))
    EXTRA["stard_and_letter.md"] = [(re.compile(r"and a simple safeguard for prospective evaluation\."),
                                     "and why a simple post hoc safeguard did not hold in independent data.")]

if CHECK:
    print(f"confirmed={confirmed} secondary={secondary} secondary45={secondary45} eq_diff={eq_diff}")
    for k, v in S.items():
        print(f"\n[{k}] {v}")
    sys.exit(0)

left = []
for fname in ("manuscript.md", "figure4_legend.md", "stard_and_letter.md"):
    p = HERE / fname
    text = p.read_text(encoding="utf-8")
    keep = p.with_suffix(".placeholders.md")
    if not keep.exists():
        shutil.copy(p, keep)
    for pattern, new in EXTRA.get(fname, []):
        text, k = pattern.subn(new, text)
        assert k == 1, (fname, pattern.pattern)
    text = re.sub(r"⟦([A-Z0-9_]+)⟧", lambda m: S[m.group(1)], text)
    left += [f"{fname}: {m}" for m in re.findall(r"⟦[^⟧]*⟧", text)]
    p.write_text(text, encoding="utf-8")
print("filled; confirmed =", confirmed, "| secondary =", secondary, "| left:", left or "none")
