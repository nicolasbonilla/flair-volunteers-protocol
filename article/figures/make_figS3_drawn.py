"""Supplementary Fig. 3: FLAIR slices of healthy adults drawn at random, without and with the outlines of the FLAMeS marks.
Asked for by a critical reading of the draft (2026-12-24): without a reader, the article must at least let its readers see what was marked.

Who: 4 of the 20 Leipzig and 4 of the 65 NIMH participants younger than 50 whose map met the pattern, drawn with a fixed seed.
Which slice: the axial slice that crosses the most counted marks (at least 3 mm); if tied, the one with the most marked voxels. Nobody chooses.
Usage: python make_figS3_drawn.py <folder with <scan>.tgz of the stored maps> <folder for the public FLAIR images>  ->  FigS3.png, FigS3.pdf, figS3_people.json"""
import csv, gzip, hashlib, json, random, sys, tarfile, urllib.request
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent; P1 = HERE.parents[1]; sys.path[:0] = [str(P1 / "posthoc"), str(P1 / "code"), str(HERE)]
from regions import CEREBRAL_CORTEX, INFRATENTORIAL, LATERAL_VENTRICLES, TOUCHING, extent_mm  # noqa: E402
from marks import grown  # noqa: E402
from style_jn import S  # noqa: E402
from matplotlib import patheffects  # noqa: E402

MAPS, FLAIR = Path(sys.argv[1]), Path(sys.argv[2]); FLAIR.mkdir(parents=True, exist_ok=True); SEED, EACH, MARK = 20261224, 4, "#ff2fb3"
table = lambda p: list(csv.DictReader(open(P1 / p, encoding="utf-8"))); listed = {(r["cohort"], r["person"]): r for r in table("code/cohort_list.csv") if r["visit"] == "1"}
met = {c: sorted(r["person"] for r in table("results/decisions.csv") if r["cohort"] == c and r["visit"] == "1" and r["tool"] == "FLAMeS" and r["status"] == "ok" and r["pattern"] == "1" and listed[c, r["person"]]["age_group"] == "<50") for c in ("Leipzig", "NIMH")}
assert {c: len(v) for c, v in met.items()} == {"Leipzig": 20, "NIMH": 65}
draw = random.Random(SEED); people = [(c, p) for c in ("Leipzig", "NIMH") for p in sorted(draw.sample(met[c], EACH))]


def picture(cohort, person):
    row = listed[cohort, person]; file = FLAIR / f"{cohort}_{person}.nii.gz"
    if not file.exists():
        ask = urllib.request.Request(f"https://s3.amazonaws.com/openneuro.org/{row['dataset']}/{row['flair']}", headers={"User-Agent": "python-research"}); file.write_bytes(urllib.request.urlopen(ask, timeout=300).read())
    with tarfile.open(MAPS / f"{cohort}_{person}_v1.tgz") as t: got = {Path(m.name).name: t.extractfile(m).read() for m in t.getmembers() if m.isfile() and Path(m.name).name in ("flames.nii.gz", "labels_on_flair.nii.gz")}
    read = lambda n: nib.as_closest_canonical(nib.Nifti1Image.from_bytes(gzip.decompress(got[n]))); image, seg, lab = nib.as_closest_canonical(nib.load(file)), read("flames.nii.gz"), read("labels_on_flair.nii.gz")
    assert image.shape[:3] == seg.shape == lab.shape and np.allclose(image.affine, seg.affine, atol=.01), "the map is not on the grid of the public image"
    labels = np.rint(np.asanyarray(lab.dataobj)).astype(np.int16); mask = np.asanyarray(seg.dataobj) == 1; sides = tuple(float(v) for v in np.sqrt((lab.affine[:3, :3] ** 2).sum(0)))
    numbered, _ = ndimage.label(mask, TOUCHING); infra = np.isin(labels, INFRATENTORIAL); near = (grown(labels, LATERAL_VENTRICLES), grown(labels, CEREBRAL_CORTEX)); counted, regions = np.zeros(mask.shape, np.int32), []
    for k, box in enumerate(ndimage.find_objects(numbered), start=1):
        inside = numbered[box] == k
        if extent_mm(np.argwhere(inside), sides) < 3 - 1e-6: continue
        regions.append(["IT"] if infra[box][inside].mean() >= .5 else [r for r, n in zip(("PV", "JC"), near) if n[box][inside].any()]); counted[box][inside] = len(regions)
    assert len({r for q in regions for r in q}) >= 2, "the marks do not give the stored decision"
    crossing = [(len(np.unique(counted[:, :, z])) - 1, int((counted[:, :, z] > 0).sum())) for z in range(counted.shape[2])]; z = max(range(len(crossing)), key=crossing.__getitem__)
    grey = np.asarray(image.dataobj[..., z], float); brain = np.asarray(image.dataobj, float)[labels > 0]; low, high = np.percentile(brain, [.5, 99.9]); head = np.argwhere(labels[:, :, z] > 0); a, b = head.min(0), head.max(0) + 1
    pad = [int(round(4 / s)) for s in sides[:2]]; a, b = np.maximum(a - pad, 0), np.minimum(b + pad, grey.shape); cut = tuple(slice(i, j) for i, j in zip(a, b))
    view = lambda x: np.asarray(x)[cut][::-1].T[::-1]                                # radiological view: the right of the person on the left, the front on top
    return {"cohort": cohort, "person": person, "slice": z, "marks": len(regions), "marks_on_slice": crossing[z][0], "regions": sorted({r for q in regions for r in q}), "flair_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
            "grey": np.clip((view(grey) - low) / (high - low), 0, 1), "mask": view(counted[:, :, z] > 0), "mm": [(j - i) * s for i, j, s in zip(a, b, sides)]}


shown = [picture(*p) for p in people]; wide, tall = max(s["mm"][0] for s in shown), max(s["mm"][1] for s in shown)
S.setup(); edge = [patheffects.withStroke(linewidth=1.6, foreground="black")]; cell = S.WIDTH / 4.12; fig = S.plt.figure(figsize=(S.WIDTH, 4 * cell * tall / wide + .62)); W, H = fig.get_size_inches(); high_cell = cell * tall / wide; top = H - .2
NAME = {"PV": "periventricular", "JC": "juxtacortical", "IT": "infratentorial"}
for i, s in enumerate(shown):
    r, col = divmod(i, 2); y = top - (r + 1) * high_cell - r * .13 - (.17 if r >= 2 else 0)
    for v in (0, 1):
        ax = fig.add_axes([(col * (2 * cell + .12) + v * cell) / W, y / H, cell / W * .985, high_cell / H]); ax.set_facecolor("black"); half = [m / 2 for m in s["mm"]]; box = [-half[0], half[0], -half[1], half[1]]
        ax.imshow(s["grey"], cmap="gray", vmin=0, vmax=1, extent=box, interpolation="bilinear", aspect="equal")
        if v:
            n, m = s["mask"].shape; xs = np.linspace(-half[0], half[0], 2 * m + 1)[1::2]; ys = np.linspace(half[1], -half[1], 2 * n + 1)[1::2]; ax.contour(xs, ys, s["mask"].astype(float), [.5], colors=MARK, linewidths=.7)
        ax.set_xlim(-wide / 2, wide / 2); ax.set_ylim(-tall / 2, tall / 2); ax.set_xticks([]); ax.set_yticks([]); [p.set_visible(False) for p in ax.spines.values()]
        if not v:
            ax.text(.03, .5, "R", transform=ax.transAxes, color="white", fontsize=6, va="center", path_effects=edge); ax.text(.97, .5, "L", transform=ax.transAxes, color="white", fontsize=6, va="center", ha="right", path_effects=edge)
            ax.text(.02, .985, f"{s['marks']} mark{'s' * (s['marks'] > 1)}", transform=ax.transAxes, color="white", fontsize=6.2, va="top", path_effects=edge)
    if i in (0, 4): fig.text(0, (y + high_cell + .045) / H, ("a", "b")[i // 4], fontsize=9, fontweight="bold", color=S.INK, va="bottom"); fig.text(.022, (y + high_cell + .05) / H, {"Leipzig": "Leipzig", "NIMH": "NIMH"}[s["cohort"]], fontsize=7.5, fontweight="bold", color=S.INK, va="bottom")
S.save(fig, str(HERE / "FigS3")); keep = [{k: v for k, v in s.items() if k not in ("grey", "mask")} for s in shown]; (HERE / "figS3_people.json").write_text(json.dumps({"seed": SEED, "people": keep}, indent=1), encoding="utf-8"); print(json.dumps(keep))
