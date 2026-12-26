"""Fig. 1 of the article.
A  healthy people placed in the brain DIS pattern: published human readings, unreviewed FLAMeS maps at 19 to 30 years on three Siemens scanners, and in the nine groups of healthy adults of the study (Stockholm: posthoc/GROUPS_PLAN.md), on one scale
B  the five tools at the two sites of the primary analysis 
Numbers: numbers.json (B), posthoc/site_prediction.py, posthoc/groups/groups.json, posthoc/groups/site_prediction_nine.json, and results/practical_questions.txt (A); the two readings are typed from their articles. The referrals of students that an
earlier version showed were taken out on 2026-12-24: they are not a count of the pattern.
Usage: python make_fig1_readers.py -> Fig1.png, Fig1.pdf"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; P1 = HERE.parents[1]
sys.path[:0] = [str(P1 / "code"), str(P1 / "posthoc")]
from style_jn import S
import site_prediction as SP
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from statistics_p1 import exact_interval

N = json.load(open(P1 / "article/numbers.json", encoding="utf-8")); R, BC = N["registered"], N["by_cohort_tool"]
NEW = json.load(open(P1 / "posthoc/groups/site_prediction_nine.json", encoding="utf-8"))["result"]["FLAMeS"]["nine"]; LATER = json.load(open(P1 / "posthoc/groups/groups.json", encoding="utf-8"))["Stockholm"]["tools"]["FLAMeS"]
READERS = [("Hagens 2018, 3D FLAIR, consensus", 0, 26, ""), ("Gabelic 2014, 2D FLAIR, blinded", 4, 82, "≤")]
LABEL = {"NIMH <50": "NIMH, GE MR750", "Bonn": "Bonn, Siemens Trio", "Cornell controls": "New York, Siemens Prisma Fit", "Leipzig <50": "Leipzig, Siemens Verio", "ds004958": "Boston, Siemens Prisma Fit", "ds004332": "Copenhagen, Siemens Prisma",
         "GRAND <50": "GRAND, brain-only images", "ds004712": "Nottingham, GE MR750", "Stockholm": "Stockholm, GE MR750"}
EMPTY = {"ds004712": 7}          # completed scans on which FLAMeS marked nothing (posthoc/conf2/rows_conf2-h.jsonl)
groups = sorted([*zip(SP.GROUPS, SP.MET["FLAMeS"], SP.N), ("Stockholm", LATER["k"], LATER["n"])], key=lambda v: -v[1] / v[2])
assert {g for g, *_ in groups} == set(LABEL) and (R["tools_under_50"]["FLAMeS"]["x"], R["tools_under_50"]["FLAMeS"]["n"]) == (85, 147)

same = re.search(r"three Siemens sites\s+FLAMeS\s+(\d+)/(\d+),", (P1 / "results/practical_questions.txt").read_text(encoding="utf-8")); same = tuple(int(v) for v in same.groups()); assert same == (33, 121)
S.setup(); BLUE, GREY = S.COLOUR["FLAMeS"], "#555555"
fig, (ax, bx) = S.plt.subplots(1, 2, figsize=(S.WIDTH, 4.0), gridspec_kw={"wspace": .60, "width_ratios": [1.18, 1], "left": .235, "right": .985, "top": .93, "bottom": .12})


def row(a, y, k, n, colour, marker="o", less="", ms=4.6, bold=False, hollow=False, extra=""):
    lo, hi = (100 * v for v in exact_interval(k, n)); p = 100 * k / n
    a.plot([lo, hi], [y, y], color=colour, lw=1.2, solid_capstyle="butt", zorder=2); a.plot(p, y, marker, ms=ms, color=colour, mfc="white" if hollow else colour, mec=colour, zorder=3, clip_on=False)
    digits = 1 if 0 < p < 1 else 0
    text = f"{less}{p:.{digits}f}%  ({less}{k:,} of {n:,}{extra})"; right = hi < 84
    a.text(hi + 2 if right else lo - 2, y, text, ha="left" if right else "right", va="center", fontsize=6.3, color=S.INK, fontweight="bold" if bold else "normal", zorder=4,
           bbox=dict(facecolor="white" if y > -4 else "none", edgecolor="none", pad=.6))


y, ticks = 0, []
for name, k, n, less in READERS:
    y -= 1; row(ax, y, k, n, GREY, less=less); ticks.append((y, name, S.INK))
y -= 1.7; head = y + .75
y -= 1; row(ax, y, *same, BLUE); ticks.append((y, "Ages 19–30, three Siemens sites†", S.INK)); y -= .35
for g, k, n in groups:
    y -= 1; row(ax, y, k, n, BLUE, extra=f"; {EMPTY[g]} maps empty" if g in EMPTY else ""); ticks.append((y, LABEL[g], S.INK))
y -= 1.35; ax.axhspan(y - .45, y + .45, color=S.SHADE_BLUE, lw=0, zorder=0); row(ax, y, 85, 147, BLUE, "D", ms=4.4, bold=True); ticks.append((y, "Primary analysis: Leipzig + NIMH", S.INK))
y -= 1.05; row(ax, y, 57, 147, BLUE, "D", ms=4.2, hollow=True); ticks.append((y, "The same, strict count†", S.INK))
y -= 1.05; low, high = NEW["prediction95_new_site"]; ax.barh(y, high - low, left=low, height=.5, color="white", edgecolor=BLUE, lw=.9, hatch="////", zorder=2)
ax.text(50, y, " 0.7% to 97% ", ha="center", va="center", fontsize=6.3, color=S.INK, zorder=4, bbox=dict(facecolor="white", edgecolor="none", pad=.8)); ticks.append((y, "Range to expect at a new site", S.INK)); assert (low, high) == (.7, 96.8) and NEW["sites"] == 9
ax.set_ylim(y - .8, .15); ax.set_yticks([t[0] for t in ticks], [t[1] for t in ticks]); ax.tick_params(axis="y", labelsize=6.6)
for yy, text, colour in ((-.12, "Human readers", GREY), (head - .62, "FLAMeS maps, unreviewed", BLUE)):
    ax.text(-.02, yy, text, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7, fontweight="bold", color=colour)
pos = {t: len(S.TOOLS) - 1 - i for i, t in enumerate(S.TOOLS)}; shr = lambda d: (d["pct"], d["lo"], d["hi"]); reg = lambda v: (100 * v["p"], 100 * v["low"], 100 * v["high"])
for t in S.TOOLS:
    c = S.COLOUR[t]
    for v, off, m, hollow, bold in ((shr(BC["Leipzig <50"][t]), .27, "o", True, False), (shr(BC["NIMH <50"][t]), 0, "o", False, False), (reg(R["tools_under_50"][t]), -.27, "D", False, t == "FLAMeS")):
        p, lo, hi = v; yy = pos[t] + off; bx.plot([lo, hi], [yy, yy], color=c, lw=1.2, solid_capstyle="butt", zorder=2)
        bx.plot(p, yy, m, ms=4.4, color=c, mfc="white" if hollow else c, mec=c, mew=1, zorder=3, clip_on=False); right = hi + 2 <= 88
        bx.text(hi + 2 if right else lo - 2, yy, f"{p:.0f}%", ha="left" if right else "right", va="center", fontsize=6.3, color=S.INK, fontweight="bold" if bold else "normal")
for i in range(1, len(S.TOOLS)): bx.axhline(i - .5, color=S.GRID, lw=.5, zorder=0)
bx.set_ylim(-.5, len(S.TOOLS) - .5); bx.set_yticks([pos[t] for t in S.TOOLS], S.TOOLS)
for lab in bx.get_yticklabels(): lab.set_color(S.COLOUR[lab.get_text()]); lab.set_fontweight("bold")
for a, letter, title, x in ((ax, "A", "The brain DIS pattern in healthy people", -.83), (bx, "B", "Five tools, healthy adults younger than 50", -.33)):
    a.axvspan(0, 12, color=S.SHADE, lw=0, zorder=0); a.axvline(12, color=S.MUTED, lw=.7, ls=(0, (2.5, 1.8)), zorder=1)
    for v in (25, 50, 75): a.axvline(v, color=S.GRID, lw=.5, zorder=0)
    a.set_xlim(0, 100); a.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"]); S.panel_letter(a, letter, x=x, y=1.03)
    a.text(x + .03, 1.035, title, transform=a.transAxes, fontsize=7.5, fontweight="bold", color=S.INK, va="bottom")
G = S.MUTED
fig.legend(handles=[Line2D([], [], color=G, marker="o", mfc="white", mew=1, ms=4.2, lw=1.1, label="Leipzig"), Line2D([], [], color=G, marker="o", ms=4.2, lw=1.1, label="NIMH"),
                    Line2D([], [], color=G, marker="D", ms=3.9, lw=1.1, label="Both"), Patch(facecolor=S.SHADE, edgecolor=S.MUTED, ls=(0, (2.5, 1.8)), lw=.7, label="Below the 12% margin")],
           loc="lower right", bbox_to_anchor=(.99, -.01), ncol=4, frameon=False, handlelength=1.9, columnspacing=1.3, handletextpad=.5, fontsize=6.6)
S.save(fig, str(HERE / "Fig1"))
