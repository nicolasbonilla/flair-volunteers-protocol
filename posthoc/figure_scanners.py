"""Figures of the experiment in SCANNER_PLAN.md. Written before any of its images was downloaded (2026-12-23); every number is read
from the output of scanners.py.

Usage: python figure_scanners.py <out.json of scanners.py> <output stem>        python figure_scanners.py --invented <output stem>

Which person is shown in the figure with the images (decided here, before the data): among the people whose FLAMeS decision was not the
same on the four scanners, the one with the lowest code; if there is none, the person with the lowest code of all 20. Which slice: after the four images
are aligned, the axial slice with the most voxels marked by FLAMeS, the four maps added; if nothing is marked, the slice at the middle of the lateral ventricles.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

COLOUR = {"FLAMeS": "#0072B2", "LST-AI": "#D55E00", "MindGlide": "#E69F00", "WMH-SynthSeg": "#CC79A7", "SAMSEG": "#009E73"}
TOOLS, INK, MUTED, FAINT, WIDTH = tuple(COLOUR), "#111111", "#5f5f5f", "#9a9a9a", 7.09          # the style of the other figures of the study

FOUR = {"NOT1ACH": "Achieva", "NOT2ING": "Ingenia", "OXF1PRI": "Prisma A", "OXF2PRI": "Prisma B"}
EMPTY, BAND = "#cdcdcd", "#e6eff8"


def decisions(result, tool):
    """people x scanners: 1 met, 0 not met, nan failed."""
    d = result["decisions"][f"{tool}, as produced"]
    people = sorted({k.split("|")[0] for way in result["decisions"].values() for k in way})
    return people, np.array([[d.get(f"{p}|{s}|1", np.nan) for s in FOUR] for p in people], float)


def person_shown(result):
    people, x = decisions(result, "FLAMeS")
    changed = [p for p, row in zip(people, x) if len(set(row[~np.isnan(row)])) > 1]
    return (changed or people)[0]


def matrix(ax, x, colour, size, names):
    """One row per person, one column per scanner; a band marks the people whose decisions differ."""
    n = len(x)
    for i, row in enumerate(x):
        if len(set(row[~np.isnan(row)])) > 1:
            ax.add_patch(plt.Rectangle((-.5, n - 1 - i - .5), 4, 1, color=BAND, lw=0, zorder=0))
        for j, v in enumerate(row):
            if np.isnan(v):
                ax.plot(j, n - 1 - i, "x", ms=size * .7, color=FAINT, mew=.9)
            else:
                ax.plot(j, n - 1 - i, "o", ms=size, color=colour if v else EMPTY, mec="none")
    for j in range(4):
        got = x[:, j][~np.isnan(x[:, j])]
        ax.text(j, -1.15, f"{int(got.sum())}", ha="center", va="center", fontsize=7, fontweight="bold", color=INK)
        ax.text(j, -2.1, f"of {len(got)}", ha="center", va="center", fontsize=6, color=MUTED)
        ax.text(j, n - .15, names[j], ha="left", va="bottom", rotation=50, fontsize=6.3, color=MUTED, rotation_mode="anchor")
    ax.set_xlim(-.6, 3.6); ax.set_ylim(-2.6, n + 2.1); ax.axis("off")


def main_figure(result, stem, note=""):
    plt.rcParams.update({"font.family": "Arial", "font.size": 7, "pdf.fonttype": 42})
    people, first = decisions(result, "FLAMeS")
    order = sorted(range(len(people)), key=lambda i: (-np.nansum(first[i]), [-np.nan_to_num(v) for v in first[i]], people[i]))
    fig = plt.figure(figsize=(WIDTH, 4.15))
    widths = [1.25, .3, 1, 1, 1, 1]
    grid = fig.add_gridspec(1, 6, width_ratios=widths, left=.075, right=.995, top=.87, bottom=.055, wspace=.12)
    for place, tool in zip((0, 2, 3, 4, 5), TOOLS):
        ax = fig.add_subplot(grid[place]); _, x = decisions(result, tool)
        matrix(ax, x[order], COLOUR[tool], 5.6 if place == 0 else 4.6, list(FOUR.values()))
        w = result["ways"][f"{tool}, as produced"]["changed_on_the_four_scanners"]
        ax.text(-.5, len(people) + 3.55, tool, fontsize=8 if place == 0 else 7.2, fontweight="bold", color=COLOUR[tool], ha="left", va="bottom")
        ax.text(-.5, len(people) + 3.3, f"{w['k']} of {w['n']} people changed", fontsize=6.8 if place == 0 else 6.2, color=INK, ha="left", va="top")
        if place == 0:
            ax.text(-1.0, (len(people) - 1) / 2, "One row per healthy person", rotation=90, ha="center", va="center", fontsize=6.8, color=MUTED)
            ax.text(-.75, -1.15, "Met", ha="right", va="center", fontsize=6.3, color=MUTED)
    key = fig.add_axes([.075, 0, .92, .045]); key.set_xlim(-.5, 100); key.set_ylim(0, 1); key.axis("off")
    for x0, mark, words in ((.5, "met", "map met the pattern"), (21, "not", "did not"), (33.5, "failed", "scan failed"), (48.5, "band", "decision not the same on the four scanners")):
        if mark == "met": [key.plot(x0 + .9 * i, .5, "o", ms=4.6, color=COLOUR[t], mec="none") for i, t in enumerate(TOOLS)]
        elif mark == "not": key.plot(x0, .5, "o", ms=4.6, color=EMPTY, mec="none")
        elif mark == "failed": key.plot(x0, .5, "x", ms=3.4, color=FAINT, mew=.9)
        else: key.add_patch(plt.Rectangle((x0 - 1, .1), 3, .8, color=BAND, lw=0))
        key.text(x0 + (5 if mark == "met" else 2.8 if mark == "band" else 1.3), .47, words, fontsize=6.5, color=MUTED, va="center")
    if note:
        fig.text(.5, .985, note, ha="center", va="top", fontsize=8, color="#b00020", fontweight="bold")
    for kind in ("png", "pdf"):
        fig.savefig(f"{stem}.{kind}", dpi=600, bbox_inches="tight", pad_inches=.03)
    plt.close(fig)


def invented():
    """An invented study, to fix the layout before there are data."""
    rng = np.random.default_rng(1); people = [f"sub-{i:05d}" for i in range(1, 21)]; own = rng.normal(-.3, 1.4, 20); ways, dec = {}, {}
    for t, shift in zip(TOOLS, ((-1, .2, .9, .6), (-.6, 0, .4, .2), (.4, .9, 1.2, 1.1), (1.5, .2, 1.1, .7), (-1.6, -1.3, -.9, -1.1))):
        x = (rng.logistic(size=(20, 4)) + own[:, None] + np.array(shift) > 0).astype(float)
        if t == "MindGlide": x[7, 2] = np.nan
        dec[f"{t}, as produced"] = {f"{p}|{s}|1": int(x[i, j]) for i, p in enumerate(people) for j, s in enumerate(FOUR) if x[i, j] == x[i, j]}
        full = ~np.isnan(x).any(1); ways[f"{t}, as produced"] = {"changed_on_the_four_scanners": {"k": int(sum(len(set(r)) > 1 for r in x[full])), "n": int(full.sum())}}
    return {"ways": ways, "decisions": dec}


if __name__ == "__main__":
    fake = sys.argv[1] == "--invented"
    data = invented() if fake else json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    main_figure(data, sys.argv[2], "INVENTED DATA: LAYOUT TEST" if fake else "")
    print("person shown:", person_shown(data))
