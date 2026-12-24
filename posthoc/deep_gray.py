"""How many FLAMeS marks counted as periventricular lie in deep gray matter, and the pattern without them. Post hoc (December 24, 2026).
The 2024 criteria count as periventricular the lesions that touch a lateral ventricle, "including lesions in the corpus callosum but excluding lesions in deep
grey matter structures" (Montalban et al. 2025). The study's regions do not make that exclusion. Marks, minimum size, and contact are those of the study
(code/regions.py). Deep gray matter: the labels of the thalamus, caudate, putamen, pallidum, and accumbens area. A mark is taken out of the periventricular
region when at least half of its voxels carry one of them (the share that the study asks for the infratentorial region), when at least a quarter do, and when any does.
Usage: python deep_gray.py <out.jsonl> <folder with <scan>.tgz>... [--only Leipzig,NIMH]        one scan at a time; scans already in <out.jsonl> are skipped
"""
import gzip, json, sys, tarfile
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

P = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(P / "code"))
from regions import CEREBRAL_CORTEX, INFRATENTORIAL, LATERAL_VENTRICLES, TOUCHING, extent_mm  # noqa: E402

DEEP_GRAY = (10, 11, 12, 13, 26, 49, 50, 51, 52, 58); SHARES = {"half": .5, "quarter": .25, "any": 1e-9}
met = lambda marks: int(len({r for m in marks for r in m}) >= 2)


def count(labels, lesions, sides):
    """The marks of one map: regions, largest extent, and share of voxels in deep gray matter; the pattern, as produced and without the marks in deep gray matter."""
    row = {"marks": []}
    if lesions.any():
        where = np.argwhere(lesions); low = np.maximum(where.min(0) - 3, 0); box = tuple(slice(a, b) for a, b in zip(low, where.max(0) + 4)); lesions, labels = lesions[box], labels[box]
        ventricle, cortex = (ndimage.binary_dilation(np.isin(labels, x), TOUCHING) for x in (LATERAL_VENTRICLES, CEREBRAL_CORTEX)); below, gray = np.isin(labels, INFRATENTORIAL), np.isin(labels, DEEP_GRAY)
        numbered, _ = ndimage.label(lesions, TOUCHING)
        for n, b in enumerate(ndimage.find_objects(numbered), 1):
            inside = numbered[b] == n; size = extent_mm(np.argwhere(inside), sides)
            if size < 3 - 1e-6: continue
            regions = ["IT"] if below[b][inside].mean() >= .5 else [r for r, near in (("PV", ventricle), ("JC", cortex)) if near[b][inside].any()]
            row["marks"].append({"regions": regions, "extent_mm": round(size, 2), "deep_gray_share": round(float(gray[b][inside].mean()), 4)})
    row["pattern"] = met([m["regions"] for m in row["marks"]])
    for name, share in SHARES.items(): row[f"pattern_without_{name}"] = met([[r for r in m["regions"] if not (r == "PV" and m["deep_gray_share"] >= share)] for m in row["marks"]])
    return row


def read(tar, name): return nib.Nifti1Image.from_bytes(gzip.decompress(tar.extractfile(name).read()))


if __name__ == "__main__":
    args = sys.argv[1:]; only = None
    if "--only" in args: i = args.index("--only"); only = tuple(args[i + 1].split(",")); del args[i:i + 2]
    out = Path(args[0]); done = {json.loads(x)["scan"] for x in open(out, encoding="utf-8")} if out.exists() else set()
    for f in sorted(f for d in args[1:] for f in Path(d).glob("*.tgz")):
        scan = f.name[:-4]
        if scan in done or (only and not scan.startswith(only)): continue
        with tarfile.open(f) as t:
            if not {"labels_on_flair.nii.gz", "flames.nii.gz"} <= set(t.getnames()): print(scan, "no maps"); continue
            labels, lesions = read(t, "labels_on_flair.nii.gz"), read(t, "flames.nii.gz")
        sides = tuple(float(v) for v in np.sqrt((labels.affine[:3, :3] ** 2).sum(0)))
        row = {"scan": scan, "tool": "FLAMeS", **count(np.rint(np.asanyarray(labels.dataobj)).astype(np.int16), np.asanyarray(lesions.dataobj) == 1, sides)}
        with open(out, "a", encoding="utf-8", newline="\n") as g: g.write(json.dumps(row) + "\n")
