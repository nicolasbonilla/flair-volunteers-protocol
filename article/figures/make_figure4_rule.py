"""Figure 4, panels C and D (post hoc rule and its confirmation): for each data set, FLAMeS as produced, with a 15-mm minimum lesion
size and with the zone rule. C: healthy adults with the pattern (lower is better). D: people with MS keeping it (higher is better).
Numbers from numbers.json. Usage: python make_figure4_rule.py  ->  figure4_base.png (panels A and B are added by make_fig24_dots.py)
"""
import json
from pathlib import Path
from matplotlib.lines import Line2D
import figstyle as S

HERE = Path(__file__).resolve().parent
N = json.load(open(HERE.parent / "numbers.json", encoding="utf-8"))
E, PS, C = N["exploratory"], N["posthoc_study"], N["confirmation"]


def sh(d):
    return d["pct"], d["lo"], d["hi"]


def ex(c):
    import sys
    sys.path.insert(0, str(HERE.parents[1] / "code"))
    from statistics_p1 import exact_interval
    lo, hi = exact_interval(c["positives"], c["n"])
    return 100 * c["positives"] / c["n"], 100 * lo, 100 * hi


healthy = [("Study: Leipzig and NIMH, <50 y", "n = 147", False,
            {"as": sh(PS["young"][""]["FLAMeS"]["pattern"]), "mm15": ex(E["E1"]["FLAMeS"]["curve"]["under 50"]["15"]),
             "zone": sh(PS["young"][""]["FLAMeS"]["without_both"])}),
           ("Confirmation: Bonn controls (primary)", f"n = {C['CH']['pattern']['n']}", True,
            {"as": sh(C["CH"]["pattern"]), "mm15": sh(C["CH"]["pattern_15mm"]), "zone": sh(C["CH"]["without_both"])}),
           ("Confirmation: four other data sets", f"n = {C['CH2']['pattern']['n']}", True,
            {"as": sh(C["CH2"]["pattern"]), "mm15": sh(C["CH2"]["pattern_15mm"]), "zone": sh(C["CH2"]["without_both"])})]
LATER = HERE.parents[1] / "posthoc/groups/groups.json"          # one of the nine groups of healthy adults, counted later under posthoc/GROUPS_PLAN.md; there the rule and the size were descriptive
if LATER.exists():
    G = json.load(open(LATER, encoding="utf-8"))["Stockholm"]; iv = lambda d: (d["pct"], *d["ci95"])
    healthy.append(("Later plan: Stockholm", f"n = {G['tools']['FLAMeS']['n']}", True, {"as": iv(G["tools"]["FLAMeS"]), "mm15": iv(G["size_15_mm"]), "zone": iv(G["zone_rule"])}))
ms = [("Study: MSLesSeg", "n = 53", False,
       {"as": sh(PS["mslesseg"]["FLAMeS"]["pattern"]), "mm15": ex(E["MSLesSeg"]["FLAMeS"]["curve"]["15"]),
        "zone": sh(PS["mslesseg"]["FLAMeS"]["without_both"])}),
      ("Confirmation: Cornell", f"n = {C['CM']['pattern']['n']}", True,
       {"as": sh(C["CM"]["pattern"]), "mm15": sh(C["CM"]["pattern_15mm"]), "zone": sh(C["CM"]["without_both"])})]
STYLE = {"as": dict(marker="o", color=S.MUTED, mfc=S.MUTED, label="As produced"),
         "mm15": dict(marker="s", color=S.FAINT, mfc="white", label="15-mm minimum lesion size"),
         "zone": dict(marker="D", color=S.COLOUR["FLAMeS"], mfc=S.COLOUR["FLAMeS"], label="Zone rule")}

S.setup()
HIGH = .621 + 2.079 * len(healthy) / 3          # inches: the margins stay, each data set has the same room
fig, axes = S.plt.subplots(1, 2, figsize=(S.WIDTH, HIGH), gridspec_kw={"wspace": 0.12, "top": 1 - .324 / HIGH, "bottom": .297 / HIGH})
OFFSET = {"as": 0.16, "mm15": -0.06, "zone": -0.28}
for ax, rows, title, sub, target in ((axes[0], healthy, "Healthy adults", "with the brain DIS pattern · lower is better", 12),
                                     (axes[1], ms, "People with MS", "with the brain DIS pattern · higher is better", None)):
    for i, (name, n, conf, v) in enumerate(rows):
        y = len(rows) - 1 - i
        if conf:
            ax.axhspan(y - 0.47, y + 0.47, color=S.SHADE_BLUE, lw=0, zorder=0)
        ax.text(1.5, y + 0.36, name, fontsize=6.8, fontweight="bold", color=S.INK, va="center", zorder=4,
                bbox=dict(boxstyle="square,pad=0.15", fc=S.SHADE_BLUE if conf else "white", ec="none"))
        ax.text(98.5, y + 0.36, n, fontsize=6.4, color=S.MUTED, va="center", ha="right", zorder=4)
        for key in ("as", "mm15", "zone"):
            p, lo, hi = v[key]
            yy = y + OFFSET[key]
            st = STYLE[key]
            ax.plot([lo, hi], [yy, yy], color=st["color"], lw=1.1, zorder=2, solid_capstyle="butt")
            ax.plot(p, yy, st["marker"], ms=4.4 if key != "zone" else 4.0, color=st["color"], mfc=st["mfc"], mew=1.0, zorder=3, clip_on=False)
            right = hi + 2 < 90
            ax.text(hi + 2 if right else lo - 2, yy, f"{p:.0f}%", va="center", ha="left" if right else "right", zorder=4,
                    fontsize=6.6, color=S.COLOUR["FLAMeS"] if key == "zone" else S.INK, fontweight="bold" if key == "zone" else "normal",
                    bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none", alpha=0.85))
    if target:
        ax.axvspan(0, target, color=S.SHADE, lw=0, zorder=0, alpha=0.9)
        ax.axvline(target, color=S.MUTED, lw=0.7, ls=(0, (2.5, 1.8)), zorder=1)
        ax.text(target + 0.8, -0.62, "12% margin", fontsize=6.2, color=S.MUTED, va="bottom")
    for x in (25, 50, 75):
        ax.axvline(x, color=S.GRID, lw=0.5, zorder=0)
    ax.set_xlim(0, 100); ax.set_ylim(-0.66, len(rows) - 0.47)
    ax.set_yticks([]); ax.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
    ax.set_title(title, loc="left", fontweight="bold", pad=11)
    ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=6.4, color=S.MUTED, va="bottom")
    S.panel_letter(ax, "C" if target else "D", x=-0.02, y=1.055)
fig.legend(handles=[Line2D([], [], ls="", marker=STYLE[k]["marker"], color=STYLE[k]["color"], mfc=STYLE[k]["mfc"], ms=4.5,
                           label=STYLE[k]["label"]) for k in ("as", "mm15", "zone")]
           + [Line2D([], [], color=S.INK, lw=1.1, label="Exact 95% CI")],
           loc="upper left", bbox_to_anchor=(0.12, 1 + .27 / HIGH), ncol=4, frameon=False, handletextpad=0.3, columnspacing=1.8)
fig.text(0.125, -.081 / HIGH, "Shaded rows: data not used to make the rule, analyzed under a plan timestamped before their images were downloaded.",
         fontsize=6.2, color=S.MUTED)
S.save(fig, str(HERE / "figure4_base"))
print("ok figure4_base")
