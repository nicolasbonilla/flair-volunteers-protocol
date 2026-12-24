"""The figure with images of the experiment in SCANNER_PLAN.md: one person on the four scanners, with what FLAMeS marked on each.

Usage: python image_scanners.py <out.json of scanners.py> <rows_scanners.jsonl> <masks folder> <images folder> <output stem>
  masks folder: <scan>.tgz with flames.nii.gz and labels_on_flair.nii.gz     images folder: <scan>.nii.gz, the FLAIR images as published
The person and the slice follow the rule written in figure_scanners.py before the images were downloaded. The images are aligned with a rigid
transform only for display; nothing is measured on them.
"""
import io, json, sys, tarfile, tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import SimpleITK as sitk  # noqa: E402

from figure_scanners import FOUR, INK, MUTED, WIDTH, person_shown  # noqa: E402

LESION, WHITE_MATTER, VENTRICLES = 1, (2, 41), (4, 43)
MARK, STEP = "#ffb000", .5                                                    # colour of the marks; display grid in millimetres


def align(moving, fixed):
    """Rigid transform that brings `moving` onto `fixed` (mutual information, fixed seed)."""
    r = sitk.ImageRegistrationMethod()
    r.SetMetricAsMattesMutualInformation(50); r.SetMetricSamplingStrategy(r.RANDOM); r.SetMetricSamplingPercentage(.1, 20261223)
    r.SetInterpolator(sitk.sitkLinear); r.SetOptimizerAsRegularStepGradientDescent(1.0, 1e-4, 200); r.SetOptimizerScalesFromPhysicalShift()
    r.SetShrinkFactorsPerLevel([4, 2, 1]); r.SetSmoothingSigmasPerLevel([2, 1, 0])
    r.SetInitialTransform(sitk.CenteredTransformInitializer(fixed, moving, sitk.Euler3DTransform(), sitk.CenteredTransformInitializerFilter.MOMENTS), inPlace=False)
    return r.Execute(fixed, moving)


def from_archive(path, name):
    with tarfile.open(path) as t, tempfile.TemporaryDirectory() as d:
        member = next(m for m in t.getmembers() if Path(m.name).name == name)
        (Path(d) / name).write_bytes(t.extractfile(member).read())
        return sitk.ReadImage(str(Path(d) / name))


def grid(labels):
    """A display grid with the axes of the head of the scanner and room for the whole brain, 0.5 mm in the plane and 1 mm between slices."""
    a = sitk.GetArrayFromImage(labels) > 0; z, y, x = np.nonzero(a)
    corners = np.array([labels.TransformIndexToPhysicalPoint([int(i), int(j), int(k)]) for i in (x.min(), x.max()) for j in (y.min(), y.max()) for k in (z.min(), z.max())])
    low, high = corners.min(0) - 8, corners.max(0) + 8
    return dict(size=[int((high[0] - low[0]) / STEP), int((high[1] - low[1]) / STEP), int(high[2] - low[2])], origin=low.tolist(), spacing=[STEP, STEP, 1.0])


def on_grid(image, transform, g, how):
    return sitk.GetArrayFromImage(sitk.Resample(image, g["size"], transform, how, g["origin"], g["spacing"], [1, 0, 0, 0, 1, 0, 0, 0, 1], 0.0, sitk.sitkFloat32))


def main(result, rows, masks, images, stem, note=""):
    result = json.loads(Path(result).read_text(encoding="utf-8")); person = person_shown(result)
    rows = {(r["scan"], r["tool"]): r for r in map(json.loads, open(rows, encoding="utf-8"))}
    scans = {s: f"SC_{s}_{person}_s1" for s in FOUR}
    flair = {s: sitk.Cast(sitk.ReadImage(str(Path(images) / f"{n}.nii.gz")), sitk.sitkFloat32) for s, n in scans.items()}
    labels = {s: from_archive(Path(masks) / f"{n}.tgz", "labels_on_flair.nii.gz") for s, n in scans.items()}
    marks = {s: sitk.Cast(from_archive(Path(masks) / f"{n}.tgz", "flames.nii.gz") == LESION, sitk.sitkFloat32) for s, n in scans.items()}
    first = next(iter(FOUR)); g = grid(labels[first]); shown = {}
    for s in FOUR:
        for image in (labels[s], marks[s]): image.CopyInformation(flair[s])                  # the maps were written on the grid of the FLAIR
        t = sitk.Euler3DTransform() if s == first else align(flair[s], flair[first])
        a = sitk.GetArrayFromImage(flair[s]); white = np.isin(sitk.GetArrayFromImage(labels[s]), WHITE_MATTER)
        shown[s] = (on_grid(flair[s], t, g, sitk.sitkBSpline) / np.median(a[white]), on_grid(marks[s], t, g, sitk.sitkNearestNeighbor) > .5,
                    on_grid(sitk.Cast(labels[s], sitk.sitkFloat32), t, g, sitk.sitkNearestNeighbor))
    added = sum(m.sum((1, 2)) for _, m, _ in shown.values())
    if added.sum() == 0:
        added = np.isin(shown[first][2], VENTRICLES).sum((1, 2)); z = int(round((added * np.arange(len(added))).sum() / added.sum()))
    else:
        z = int(np.argmax(added))
    brain = np.any([lab[z] > 0 for _, _, lab in shown.values()], axis=0); y, x = np.nonzero(brain); box = slice(max(0, y.min() - 8), y.max() + 9), slice(max(0, x.min() - 8), x.max() + 9)
    plt.rcParams.update({"font.family": "Arial", "font.size": 7, "pdf.fonttype": 42})
    tall = (box[0].stop - box[0].start) / (box[1].stop - box[1].start); fig, ax = plt.subplots(2, 4, figsize=(WIDTH, WIDTH / 4 * tall * 2 + .62))
    fig.subplots_adjust(left=0, right=1, bottom=.075, top=.925, wspace=.02, hspace=.02)
    for j, (s, name) in enumerate(FOUR.items()):
        image, mark, _ = shown[s]; r = rows[(scans[s], "FLAMeS")]
        for i in (0, 1):
            ax[i, j].imshow(image[z][box], cmap="gray", vmin=0, vmax=2.1, interpolation="nearest"); ax[i, j].axis("off")
        m = mark[z][box]
        if m.any():
            ax[1, j].imshow(np.dstack([np.broadcast_to(np.array(matplotlib.colors.to_rgb(MARK)), (*m.shape, 3)), .55 * m]), interpolation="nearest"); ax[1, j].contour(m, [.5], colors=[MARK], linewidths=.7)
        ax[0, j].set_title(name, fontsize=8, fontweight="bold", color=INK, pad=4)
        what = ("scan failed" if r["status"] != "ok" else ("Pattern met: " + " + ".join(w for w, k in (("periventricular", "PV"), ("juxtacortical", "JC"), ("infratentorial", "IT")) if r[k])) if r["pattern"] else "Pattern not met")
        n = r.get("components_3mm", 0)
        ax[1, j].text(.5, -.03, what, transform=ax[1, j].transAxes, ha="center", va="top", fontsize=6.6, fontweight="bold", color=INK)
        ax[1, j].text(.5, -.095, f"{n} component{'s' * (n != 1)} of at least 3 mm; {r.get('volume_ml', 0):.2f} mL", transform=ax[1, j].transAxes, ha="center", va="top", fontsize=6.3, color=MUTED)
    if note: fig.text(.5, .995, note, ha="center", va="top", fontsize=8, color="#b00020", fontweight="bold")
    for kind in ("png", "pdf"): fig.savefig(f"{stem}.{kind}", dpi=600, bbox_inches="tight", pad_inches=.03)
    plt.close(fig); print("person", person, "| slice", z, "of", len(added)); return person, z, shown


if __name__ == "__main__":
    main(*sys.argv[1:6])
