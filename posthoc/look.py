"""Look at one scan: FLAMeS marks on its FLAIR, plus simple image measures. Investigation of the Leipzig/NIMH difference.
Usage: python -I look.py <code dir> <work dir> <out dir> <cohort> <person> <dataset> <flair path> <token>
Prints one JSON line; writes <out>/<cohort>_<person>.png
"""
import io, json, sys, tarfile, urllib.request
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

code, work, outdir, cohort, person, dataset, flair_rel, tok = sys.argv[1:9]
sys.path.insert(0, code)
import nibabel as nib
from scipy import ndimage
from e_rows import mask_on_labels_grid
from decide_person import same_grid, on_grid

work = Path(work) / f"{cohort}_{person}"; work.mkdir(parents=True, exist_ok=True)
scan = f"{cohort}_{person}_v1"
def get(url, headers=None):
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=120).read()
tgz = get(f"https://storage.googleapis.com/storage/v1/b/mstool-research-data/o/p1run%2Fmain-1%2Fmasks%2F{scan}.tgz?alt=media",
          {"Authorization": "Bearer " + tok})
with tarfile.open(fileobj=io.BytesIO(tgz)) as t:
    for m in t.getmembers():
        if m.isfile() and Path(m.name).name in ("labels_on_flair.nii.gz", "flames.nii.gz", "wmhsynthseg.nii.gz"):
            (work / Path(m.name).name).write_bytes(t.extractfile(m).read())
(work / "flair.nii.gz").write_bytes(get(f"https://s3.amazonaws.com/openneuro.org/{dataset}/{flair_rel}"))

labels_img = nib.load(str(work / "labels_on_flair.nii.gz"))
lab = np.asanyarray(labels_img.dataobj).astype(int)
fl_img = nib.load(str(work / "flair.nii.gz"))
fl = np.asanyarray(fl_img.dataobj).astype(np.float32)
if not same_grid(fl_img, labels_img):
    fl = on_grid(fl_img, labels_img, order=1) if "order" in on_grid.__code__.co_varnames else on_grid(fl_img, labels_img)
    fl = np.asarray(fl, dtype=np.float32)
flames = mask_on_labels_grid(work / "flames.nii.gz", "FLAMeS", labels_img)
wmh = mask_on_labels_grid(work / "wmhsynthseg.nii.gz", "WMH-SynthSeg", labels_img)

wm = np.isin(lab, (2, 41)) & ~flames & ~wmh
wm = ndimage.binary_erosion(wm, iterations=1)
gm = np.isin(lab, (3, 42))
csf = np.isin(lab, (4, 43))
wm_med = float(np.median(fl[wm]))
# noise: robust spread of WM after removing smooth bias (difference with 3x3x3 median)
pair = wm[1:] & wm[:-1]                                                # neighbours along the first axis, both in WM
d = (fl[1:] - fl[:-1])[pair]
noise = float(1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2))
r = {"cohort": cohort, "person": person, "wm_median": wm_med,
     "gm_over_wm": float(np.median(fl[gm]) / wm_med), "csf_over_wm": float(np.median(fl[csf]) / wm_med),
     "noise_over_wm": noise / wm_med, "wm_p99_over_med": float(np.percentile(fl[wm], 99) / wm_med),
     "flames_voxels": int(flames.sum())}
if flames.any():
    r["flames_over_wm"] = float(np.median(fl[flames]) / wm_med)
    comp, n = ndimage.label(flames)
    sizes = ndimage.sum(flames, comp, range(1, n + 1))
    big = int(np.argmax(sizes)) + 1
    r["largest_over_wm"] = float(np.median(fl[comp == big]) / wm_med)
    zc = int(round(ndimage.center_of_mass(comp == big)[2]))
else:
    zc = lab.shape[2] // 2

fig, ax = plt.subplots(1, 3, figsize=(12, 4.4), facecolor="black")
for a, dz in zip(ax, (-6, 0, 6)):
    z = min(max(zc + dz, 0), lab.shape[2] - 1)
    img = np.rot90(fl[:, :, z]); m = np.rot90(flames[:, :, z])
    hi = np.percentile(fl[lab > 0], 99.5)
    a.imshow(img, cmap="gray", vmin=0, vmax=hi)
    a.contour(m, levels=[0.5], colors="#ff3b30", linewidths=0.8)
    a.set_title(f"z={z}", color="white", fontsize=8); a.axis("off")
fig.suptitle(f"{cohort} {person}  FLAMeS voxels={r['flames_voxels']}  lesion/WM={r.get('largest_over_wm', 0):.2f}  GM/WM={r['gm_over_wm']:.2f}",
             color="white", fontsize=9)
Path(outdir).mkdir(parents=True, exist_ok=True)
fig.savefig(str(Path(outdir) / f"{cohort}_{person}.png"), dpi=110, facecolor="black", bbox_inches="tight")
for f in work.iterdir(): f.unlink()
work.rmdir()
print(json.dumps(r))
