"""Fig. 2 of the journal version: the same healthy people on four scanners. a FLAMeS decision of every person on every scanner; b one person, the same level on the four scanners.
Usage: python make_fig2_scanners.py <out.json of scanners.py> <rows_scanners.jsonl> <masks folder> <images folder> [--invented <out stem>]
The person, the slice, the alignment, and the colours come from the published programs (posthoc/figure_scanners.py and image_scanners.py), used without changes; only the page is new.
Every number drawn is read from the results. The other four tools are in the supplement (figure_scanners.py)."""
import json, sys, tempfile
from pathlib import Path

import style_jn  # noqa: F401  (must come before figstyle)
import figstyle as S
import matplotlib
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1] / "posthoc"))
import figure_scanners as F  # noqa: E402
import image_scanners as I  # noqa: E402

NAMES = {"NOT1ACH": "Achieva", "NOT2ING": "Ingenia", "OXF1PRI": "Prisma A", "OXF2PRI": "Prisma B"}; assert NAMES == F.FOUR
result_file, rows_file, masks, images = sys.argv[1:5]; stem = sys.argv[6] if "--invented" in sys.argv else "Fig2"
result = json.loads(Path(result_file).read_text(encoding="utf-8")); rows = {(r["scan"], r["tool"]): r for r in map(json.loads, open(rows_file, encoding="utf-8"))}
with tempfile.TemporaryDirectory() as d: person, z, shown = I.main(result_file, rows_file, masks, images, str(Path(d) / "own")); plt.close("all")

S.setup(); people, x = F.decisions(result, "FLAMeS"); n = len(people)
order = sorted(range(n), key=lambda i: (-np.nansum(x[i]), [-np.nan_to_num(v) for v in x[i]], people[i])); x = x[order]; row = [people[i] for i in order].index(person)
brain = np.any([lab[z] > 0 for _, _, lab in shown.values()], axis=0); yy, xx = np.nonzero(brain); box = slice(max(0, yy.min() - 8), yy.max() + 9), slice(max(0, xx.min() - 8), xx.max() + 9)
tall = (box[0].stop - box[0].start) / (box[1].stop - box[1].start); W = style_jn.DRAWN; left, gap, side = 1.62, .02, None; side = (W - left - 3 * gap) / 4; H = 2 * side * tall + gap + .62
fig = plt.figure(figsize=(W, H)); inch = lambda x0, y0, w, h: fig.add_axes([x0 / W, y0 / H, w / W, h / H])

a = inch(0, 0, left - .22, H); a.set_xlim(0, left - .22); a.set_ylim(0, H); a.axis("off"); top, low = H - .62, .40; step = (top - low) / (n - 1); X = [.42 + .27 * j for j in range(4)]
for i, line in enumerate(x):
    y = top - i * step; seen = line[~np.isnan(line)]
    if len(set(seen)) > 1: a.add_patch(plt.Rectangle((X[0] - .135, y - step / 2), .27 * 4, step, color=F.BAND, lw=0, zorder=0))
    for j, v in enumerate(line):
        if np.isnan(v): a.plot(X[j], y, "x", ms=3.6, color=S.FAINT, mew=.9)
        else: a.plot(X[j], y, "o", ms=4.8, color=S.COLOUR["FLAMeS"] if v else "white", mec=S.COLOUR["FLAMeS"] if v else S.FAINT, mew=.7)
a.annotate("", (X[3] + .15, top - row * step), (X[3] + .30, top - row * step), arrowprops=dict(arrowstyle="-|>", color=S.INK, lw=.8, mutation_scale=7, shrinkA=0, shrinkB=0))
for j, s in enumerate(NAMES):
    got = x[:, j][~np.isnan(x[:, j])]
    a.text(X[j] - .02, top + .12, NAMES[s], rotation=50, rotation_mode="anchor", ha="left", va="bottom", fontsize=7, color=S.INK)
    a.text(X[j], .185, f"{int(got.sum())}", ha="center", va="center", fontsize=7.2, fontweight="bold", color=S.INK); a.text(X[j], .06, f"of {len(got)}", ha="center", va="center", fontsize=6.2, color=S.MUTED)
a.text(.14, (top + low) / 2, "One row per person", rotation=90, ha="center", va="center", fontsize=7, color=S.MUTED); a.text(X[0] - .16, .185, "Met", ha="right", va="center", fontsize=6.6, color=S.MUTED)
a.text(0, H - .02, "a", fontsize=9, fontweight="bold", color=S.INK, ha="left", va="top")

base = .36
for j, s in enumerate(NAMES):
    image, mark, _ = shown[s]; r = rows[(f"SC_{s}_{person}_s1", "FLAMeS")]; x0 = left + j * (side + gap)
    for i in (0, 1):
        b = inch(x0, base + (1 - i) * (side * tall + gap), side, side * tall); b.axis("off"); b.imshow(image[z][box], cmap="gray", vmin=0, vmax=2.1, interpolation="nearest", aspect="auto")
        if i and mark[z][box].any():
            m = mark[z][box]; b.imshow(np.dstack([np.broadcast_to(np.array(matplotlib.colors.to_rgb(I.MARK)), (*m.shape, 3)), .55 * m]), interpolation="nearest", aspect="auto"); b.contour(m, [.5], colors=[I.MARK], linewidths=.7)
    mid = (x0 + side / 2) / W; fig.text(mid, (base + 2 * side * tall + gap + .05) / H, NAMES[s], ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=S.INK)
    fig.text(mid, .24 / H, "scan failed" if r["status"] != "ok" else "Pattern met" if r["pattern"] else "Pattern not met", ha="center", va="center", fontsize=7.2, fontweight="bold", color=S.INK)
    if r["status"] == "ok":
        k = r["components_3mm"]; places = ", ".join(w for w, key in (("PV", "PV"), ("JC", "JC"), ("IT", "IT")) if r[key]) or "no region"; fig.text(mid, .08 / H, f"{k} mark{'s' * (k != 1)}; {places}", ha="center", va="center", fontsize=6.4, color=S.MUTED)
fig.text((left - .02) / W, 1 - .02 / H, "b", fontsize=9, fontweight="bold", color=S.INK, ha="right", va="top")
if "--invented" in sys.argv: fig.text(.6, 1 - .02 / H, "INVENTED DATA: LAYOUT TEST", ha="center", va="top", fontsize=7, color="#b00020", fontweight="bold")
if "--invented" in sys.argv: [fig.savefig(f"{stem}.{k}", dpi=300, bbox_inches="tight", pad_inches=.03) for k in ("png", "pdf")]
else: S.save(fig, stem)
plt.close(fig); print("person", person, "| slice", z, "| size", [round(v * style_jn.PRINTED / W * 25.4) for v in (W, H)], "mm")
