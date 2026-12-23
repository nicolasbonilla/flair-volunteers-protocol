"""posthoc/GROUPS_PLAN.md, part B: the FLAMeS decision without the marks that touch the lesion drawn by the providers.

Usage: python without_lesion.py <masks folder> <lesion folder> <groups_people.csv> <out.jsonl>
  masks folder: <scan>.tgz with flames.nii.gz and labels_on_flair.nii.gz; lesion folder: <scan>.nii.gz, the drawn lesion on the grid of the same FLAIR
A mark is left out when one of its voxels is, or touches (by a face, an edge, or a corner), a voxel of the drawn lesion. The marks that stay are
measured and placed with regions.py and guarantee.py, unchanged. Written and tested with artificial data on 2026-12-23.
"""
import csv, io, json, sys, tarfile
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from decide_person import LESION_LABEL, same_grid  # noqa: E402  (frozen study code)
from guarantee import MASKS, pattern_at            # noqa: E402
from regions import TOUCHING, components           # noqa: E402


def without_lesion(marks, lesion, anatomy, sides):
    """(decision with every mark, decision without the marks on the lesion, marks left out)."""
    marks, near = np.asarray(marks) != 0, ndimage.binary_dilation(np.asarray(lesion) != 0, TOUCHING, 1)
    labelled, number = ndimage.label(marks, TOUCHING); out = np.unique(labelled[near & marks]); kept = marks & ~np.isin(labelled, out)
    return bool(pattern_at(components(marks, anatomy, sides), 3)), bool(pattern_at(components(kept, anatomy, sides), 3)), int(len(out))


def one(tgz, lesion_file):
    with tarfile.open(tgz) as t: files = {Path(m.name).name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
    load = lambda b: nib.Nifti1Image.from_bytes(__import__("gzip").decompress(b)); marks, labels, lesion = load(files[MASKS["FLAMeS"]]), load(files["labels_on_flair.nii.gz"]), nib.load(str(lesion_file))
    if not same_grid(marks, labels) or not same_grid(lesion, labels): raise ValueError("the drawn lesion, the map, and the regions are not on one grid")
    drawn = np.asanyarray(lesion.dataobj) != 0
    if not drawn.any(): raise ValueError("the drawn lesion is empty")
    sides = tuple(float(v) for v in np.sqrt((labels.affine[:3, :3] ** 2).sum(0)))
    every, without, removed = without_lesion(np.asanyarray(marks.dataobj) == LESION_LABEL["FLAMeS"], drawn, np.asanyarray(labels.dataobj), sides)
    return {"status": "ok", "pattern": every, "pattern_without": without, "marks_removed": removed}


def main(masks, lesions, people, out):
    rows = []
    for r in csv.DictReader(open(people, encoding="utf-8")):
        if not r["lesion"]: continue
        try: rows.append({"scan": r["scan_id"], **one(Path(masks, r["scan_id"] + ".tgz"), Path(lesions, r["scan_id"] + ".nii.gz"))})
        except Exception as error: rows.append({"scan": r["scan_id"], "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]})          # a failure, never a negative
    Path(out).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"); print(len(rows), "scans;", sum(r["status"] != "ok" for r in rows), "failed")


if __name__ == "__main__":
    main(*sys.argv[1:5])
