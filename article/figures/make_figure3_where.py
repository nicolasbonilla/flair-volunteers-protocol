"""Figure 3 (post hoc): where the lesion components of at least 3 mm lie relative to the lateral ventricles. Two rows, two columns:
A, B  one person each, 3D renders (make_figure3_3d.py): a healthy NIMH participant (FLAMeS) and a person with MS (expert segmentation).
C, D  everyone, each component as a point: position along its nearest lateral ventricle (0 posterior tip, 1 anterior tip) against its
      distance to it, in healthy adults younger than 50 (Leipzig, triangles; NIMH, circles) and in the 53 MSLesSeg people with MS.
eFigure 1: the healthy participant of panel A, axial FLAIR with components outlined by zone, and two enlargements (10-mm scale bars).
Usage: python make_figure3_where.py <young_pos.jsonl> <ms_pos.jsonl>  ->  figure3.png, efigure1.png (image download on first use)
"""
import gzip, io, json, subprocess, sys, tarfile, urllib.request
from pathlib import Path
import numpy as np
from matplotlib import patheffects
from matplotlib.patches import Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
import figstyle as S

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "code"))
young_path, ms_path = sys.argv[1:3]
SCAN = "NIMH_sub-ON05530_v1"
CACHE = HERE / "fig2_image_cache.npz"


def comps(path, keep):
    out = []
    for l in open(path, encoding="utf-8"):
        r = json.loads(l)
        if "components" in r and keep(r):
            out += r["components"]
    return out


def image():
    if CACHE.exists():
        z = np.load(CACHE)
        return z["flair"], z["zones"], z["anat"], float(z["vox"])
    import nibabel as nib
    from scipy import ndimage
    from scipy.spatial import cKDTree
    from decide_person import LESION_LABEL
    from regions import TOUCHING
    import csv
    row = next(r for r in csv.DictReader(open(ROOT / "code/cohort_list.csv", encoding="utf-8"))
               if f"{r['cohort']}_{r['person']}_v{r['visit']}" == SCAN)
    raise SystemExit("needs the FLAIR image of this person (OpenNeuro) and its FLAMeS map and regions, which are in the archives of maps/")
        for m in t.getmembers():
            if m.isfile() and Path(m.name).name in ("labels_on_flair.nii.gz", "flames.nii.gz"):
                files[Path(m.name).name] = t.extractfile(m).read()
    load = lambda b: nib.Nifti1Image.from_bytes(gzip.decompress(b))
    lab_img = load(files["labels_on_flair.nii.gz"]); anat = np.asanyarray(lab_img.dataobj)
    mask = np.asanyarray(load(files["flames.nii.gz"]).dataobj) == LESION_LABEL["FLAMeS"]
    fl = np.asanyarray(load(urllib.request.urlopen(f"https://s3.amazonaws.com/openneuro.org/{row['dataset']}/{row['flair']}",
                                                   timeout=120).read()).dataobj).astype(np.float32)
    A = lab_img.affine
    world = lambda ijk: (A[:3, :3] @ ijk.T).T + A[:3, 3]
    vent = {}
    for lab in (4, 43):
        pts = world(np.argwhere(anat == lab).astype(float))
        vent[lab] = (cKDTree(pts), np.percentile(pts[:, 1], 1), np.percentile(pts[:, 1], 99))
    labelled, _ = ndimage.label(mask, TOUCHING)
    zones = np.zeros(mask.shape, np.uint8)
    for number, box in enumerate(ndimage.find_objects(labelled), start=1):
        vox = np.argwhere(labelled[box] == number) + [s.start for s in box]
        pts = world(vox.astype(float)); c = pts.mean(0); best = None
        for lab, (tree, y_post, y_ant) in vent.items():
            d = float(tree.query(pts[:: max(1, len(pts) // 400)])[0].min())
            if best is None or d < best[0]:
                best = (d, (c[1] - y_post) / (y_ant - y_post))
        d, t = best
        zones[tuple(vox.T)] = 1 if t >= 0.85 and d <= 5 else 2 if t <= 0.30 and d <= 12 else 3
    vox = float(np.sqrt((A[:3, :3] ** 2).sum(0))[0])
    np.savez_compressed(CACHE, flair=fl, zones=zones, anat=(anat > 0).astype(np.uint8), vox=vox)
    return fl, zones, (anat > 0).astype(np.uint8), vox



def crop_white(img, pad=12):
    m = (img[..., :3] < 0.985).any(-1)
    r, c = np.where(m)
    return img[max(r.min() - pad, 0):r.max() + pad, max(c.min() - pad, 0):c.max() + pad]


def zone_counts(path, case, tool):
    for l in open(path, encoding="utf-8"):
        r = json.loads(l)
        if r.get("case") == case and r.get("tool") == tool:
            z = [c["zone"] for c in r["components"]]
            return {k: z.count(k) for k in ("cap", "posterior", "other")}
    return None


S.setup()
fig = S.plt.figure(figsize=(S.WIDTH, 6.0))
outer = fig.add_gridspec(2, 1, height_ratios=[1.08, 1], hspace=0.2, left=0.075, right=0.99, top=0.9, bottom=0.07)

# ---- A, B: 3D renders, one person each
g1 = outer[0].subgridspec(1, 2, wspace=0.12)
for i, (png, title, sub, counts) in enumerate((
        ("render_healthy.png", "Healthy adult, NIMH, 29 y", "FLAMeS output", zone_counts(young_path, SCAN, "FLAMeS")),
        ("render_ms.png", "Person with MS, MSLesSeg", "Expert segmentation", zone_counts(ms_path, "mslesseg_P40_T1", "expert")))):
    ax = fig.add_subplot(g1[0, i])
    ax.imshow(crop_white(S.plt.imread(str(HERE / png))), interpolation="lanczos")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(title, loc="left", fontweight="bold", pad=11)
    ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=6.4, color=S.MUTED, va="bottom")
    if counts:
        txt = [("frontal horn cap", counts["cap"], S.ZONE["cap"]), ("posterior zone", counts["posterior"], S.ZONE["posterior"]),
               ("elsewhere", counts["other"], S.ZONE["other"])]
        y = 0.04
        for label, n, col in txt[::-1]:
            ax.text(0.98, y, f"{n} {label}", transform=ax.transAxes, ha="right", va="bottom", fontsize=6.5, color=col, fontweight="bold")
            y += 0.065
        ax.text(0.98, y, "components ≥ 3 mm", transform=ax.transAxes, ha="right", va="bottom", fontsize=6.2, color=S.MUTED)
    S.panel_letter(ax, "AB"[i], x=-0.015, y=1.04)

# ---- C, D: everyone, every component, position against distance
g2 = outer[1].subgridspec(1, 2, wspace=0.12)
leipzig = comps(young_path, lambda r: r["case"].startswith("Leipzig"))
nimh = comps(young_path, lambda r: r["case"].startswith("NIMH"))
ms_all = comps(ms_path, lambda r: r["tool"] == "expert")
from scipy.stats import gaussian_kde


def cloud(ax, groups, size, alpha):
    every = [c for g, _ in groups for c in g]
    ax.add_patch(Rectangle((0.85, -1), 0.75, 6, fc=S.ZONE["cap"], alpha=0.14, ec="none", zorder=0))
    ax.add_patch(Rectangle((-0.6, -1), 0.9, 13, fc=S.ZONE["posterior"], alpha=0.10, ec="none", zorder=0))
    t = np.array([c["t"] for c in every], float); d = np.array([c["d"] for c in every], float)
    xs, ys = np.meshgrid(np.linspace(-0.6, 1.6, 160), np.linspace(-1, 40, 160))
    zz = gaussian_kde(np.vstack([np.clip(t, -0.6, 1.6), np.clip(d, 0, 40)]), bw_method=0.32)(np.vstack([xs.ravel(), ys.ravel()])).reshape(xs.shape)
    ax.contour(xs, ys, zz / zz.max(), levels=[0.12, 0.3, 0.55, 0.8], colors=S.INK, linewidths=0.5, alpha=0.6, zorder=3)
    rng = np.random.default_rng(7)
    for g, marker in groups:
        t = np.array([c["t"] for c in g], float); d = np.array([c["d"] for c in g], float); z = [c["zone"] for c in g]
        d = d + rng.uniform(-0.45, 0.45, len(d)) * (d < 1.5)
        for zone in ("other", "posterior", "cap"):
            m = np.array([q == zone for q in z], dtype=bool)
            ax.scatter(np.clip(t[m], -0.58, 1.58), np.clip(d[m], -0.9, 39.5), s=size * (1.9 if marker == "^" else 1), marker=marker, lw=0,
                       alpha=alpha, color=S.ZONE[zone], zorder=4 if marker == "^" else 2)
    ax.set_xlim(-0.6, 1.6); ax.set_ylim(-1, 40)
    ax.set_xticks([0, 0.5, 1], ["posterior tip", "", "anterior tip"])
    ax.set_yticks([0, 10, 20, 30, 40]); ax.tick_params(axis="y", width=0.6, length=2.5)
    ax.spines["left"].set_visible(True); ax.spines["left"].set_linewidth(0.6)


def shares(ax, zone, x, y, lines):
    ax.text(x, y, "\n".join(lines), ha="center", va="bottom", fontsize=6.8, fontweight="bold", linespacing=1.25, zorder=5,
            color="#8a5f00" if zone == "cap" else "#b34f00", bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))


share = lambda g, zone: 100 * sum(c["zone"] == zone for c in g) / len(g)
axc, axd = fig.add_subplot(g2[0, 0]), fig.add_subplot(g2[0, 1])
cloud(axc, ((nimh, "o"), (leipzig, "^")), 3.6, 0.75)
cloud(axd, ((ms_all, "o"),), 2.2, 0.6)
for zone, x, y in (("cap", 1.23, 5.6), ("posterior", -0.15, 12.6)):
    shares(axc, zone, x, y, [f"Leipzig {share(leipzig, zone):.0f}%", f"NIMH {share(nimh, zone):.0f}%"])
    shares(axd, zone, x, y, [f"{share(ms_all, zone):.0f}%"])
axc.set_ylabel("Distance to the lateral ventricle, mm"); axd.set_yticklabels([])
for ax, letter, x, title, sub in (
        (axc, "C", -0.1, "Healthy adults younger than 50 years", f"FLAMeS · 74 people at Leipzig, {len(leipzig)} components · 73 at NIMH, {len(nimh)}"),
        (axd, "D", -0.015, "People with MS, MSLesSeg", f"Expert segmentation · 53 people, {len(ms_all):,} components")):
    ax.set_title(title, loc="left", fontweight="bold", pad=11)
    ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=6.4, color=S.MUTED, va="bottom")
    S.panel_letter(ax, letter, x=x, y=1.045)
axc.legend(handles=[Line2D([], [], ls="", marker="^", ms=4, color=S.MUTED, label="Leipzig"), Line2D([], [], ls="", marker="o", ms=3.4, color=S.MUTED, label="NIMH")],
           loc="upper left", bbox_to_anchor=(0.0, 1.0), frameon=False, fontsize=6.4, handletextpad=0.1, labelspacing=0.3)
fig.text(0.53, 0.012, "Position of the component center along its nearest lateral ventricle", ha="center", fontsize=7)
KEY = [Line2D([], [], ls="", marker="o", ms=5, color=S.ZONE["cap"], label="Frontal horn cap"),
       Line2D([], [], ls="", marker="o", ms=5, color=S.ZONE["posterior"], label="Posterior periventricular zone"),
       Line2D([], [], ls="", marker="o", ms=5, color=S.ZONE["other"], label="Elsewhere")]
fig.legend(handles=KEY + [Line2D([], [], ls="", marker="s", ms=5.5, color="#8fa7c0", label="Lateral ventricles")],
           loc="upper left", bbox_to_anchor=(0.07, 1.0), ncol=4, frameon=False, handletextpad=0.2, columnspacing=1.8)
S.save(fig, str(HERE / "figure3"))

# ---- eFigure 1: the images of the participant in panel A
fig = S.plt.figure(figsize=(S.WIDTH, 2.95))
g3 = fig.add_gridspec(1, 3, wspace=0.06, width_ratios=[0.81, 1, 1], left=0.03, right=0.99, top=0.84, bottom=0.01)
fl, zones, brain, vox = image()
score = [(zones[:, :, k] == 1).sum() * 3 + (zones[:, :, k] == 2).sum() for k in range(zones.shape[2])]
k = int(np.argmax(score))
img, zm, br = (np.rot90(x[:, :, k])[:, ::-1] for x in (fl, zones, brain))          # radiological view: the right of the person on the left
rr, cc = np.where(br)
hi = np.percentile(img[br > 0], 99.6)


def show(ax, r0, r1, c0, c1, lw):
    ax.imshow(img[r0:r1, c0:c1], cmap="gray", vmin=0, vmax=hi, interpolation="lanczos")
    for code, zone in ((1, "cap"), (2, "posterior"), (3, "other")):
        m = zm[r0:r1, c0:c1] == code
        if m.any():
            ax.contour(m, levels=[0.5], colors=S.ZONE[zone], linewidths=lw)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def scalebar(ax, w, h, n_px):
    x1 = w - 0.05 * w; x0 = x1 - n_px; y = h - 0.06 * h
    ax.plot([x0, x1], [y, y], color="white", lw=2.0, solid_capstyle="butt")
    short = n_px < 0.15 * w; ax.text(x1 if short else (x0 + x1) / 2, y - 0.025 * h, "10 mm", color="white", ha="right" if short else "center", va="bottom", fontsize=6.0, path_effects=[patheffects.withStroke(linewidth=1.3, foreground="#14181d")])


pad = 3
R0, R1, C0, C1 = max(rr.min() - pad, 0), rr.max() + pad, max(cc.min() - pad, 0), cc.max() + pad
axf = fig.add_subplot(g3[0, 0]); show(axf, R0, R1, C0, C1, 0.9)
axf.set_title("Axial FLAIR, healthy adult, 29 y", loc="left", fontweight="bold", pad=11)
axf.text(0, 1.015, "FLAMeS components outlined by zone", transform=axf.transAxes, fontsize=6.4, color=S.MUTED, va="bottom")
scalebar(axf, C1 - C0, R1 - R0, 10 / vox)
S.panel_letter(axf, "A", x=-0.03, y=1.05)
for x, side in ((0.03, "R"), (0.97, "L")):
    axf.text(x, 0.975, side, transform=axf.transAxes, color="white", fontsize=7.5, fontweight="bold", va="top", ha="left" if side == "R" else "right")


TAG = dict(boxstyle="square,pad=0.2", fc="#14191d", ec="none")            # the panel numbers must read on gray matter too


def zoom(ax, code, letter, title, sub):
    ys, xs = np.where(zm == code)
    sel = xs < np.median(xs) if code == 2 else np.ones_like(xs, bool)          # the same component as before the picture was turned
    cy, cx = int(ys[sel].mean()), int(xs[sel].mean())
    h = int(round(26 / vox))
    cy = min(max(cy, h), zm.shape[0] - h); cx = min(max(cx, h), zm.shape[1] - h)
    r0, r1, c0, c1 = cy - h, cy + h, cx - h, cx + h
    show(ax, r0, r1, c0, c1, 1.5)
    yy, xx = np.where(zm[r0:r1, c0:c1] == code)
    near = np.argmin((yy - h) ** 2 + (xx - h) ** 2)
    ty, tx = yy[near], xx[near]
    while zm[r0 + ty, c0 + tx] == code: ty, tx = ty - 1, tx + 1          # the arrowhead ends just outside the outline
    ax.annotate("", xy=(tx + 1, ty - 1), xytext=(tx + 11.5, ty - 11.5),
                arrowprops=dict(arrowstyle="-|>", color="white", lw=1.3, mutation_scale=8))
    ax.set_title(title, loc="left", fontweight="bold", pad=11)
    ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=6.4, color=S.MUTED, va="bottom")
    scalebar(ax, c1 - c0, r1 - r0, 10 / vox)
    ax.text(0.035, 0.965, letter, transform=ax.transAxes, color="white", fontsize=8.5, fontweight="bold", va="top", bbox=TAG)
    return r0, r1, c0, c1


for code, letter, title in ((1, "1", "Frontal horn cap"), (2, "2", "Posterior periventricular zone")):
    axz = fig.add_subplot(g3[0, "12".index(letter) + 1])
    r0, r1, c0, c1 = zoom(axz, code, letter, title, "Set aside by the zone rule")
    S.panel_letter(axz, "BC"["12".index(letter)], x=-0.015, y=1.05)
    rb = min(r1, R1 - 1) - r0
    axf.add_patch(Rectangle((c0 - C0, r0 - R0), c1 - c0, rb, fill=False, ec="white", lw=0.7, ls=(0, (2, 1.5))))
    axf.text(c0 - C0 + 3, r0 - R0 + 3, letter, color="white", fontsize=6.5, fontweight="bold", va="top", bbox=TAG)

fig.legend(handles=KEY, loc="upper left", bbox_to_anchor=(0.02, 1.02), ncol=3, frameon=False, handletextpad=0.2, columnspacing=1.8)
S.save(fig, str(HERE / "efigure1"))
print("ok figure3 and efigure1, slice", k)
