"""Rows for the exploratory analysis E3 of PROTOCOL_v6 section 16: new marks between two visits of one PAN person.

Usage:
  python e3_rows.py prepare <second-visit folder>              writes v2mask_<tool>.nii.gz (binary, on that visit's FLAIR grid)
  (cloud/vm_extra.sh then registers the second FLAIR rigidly to the first with mri_coreg and moves each v2mask with
   mri_vol2vol --nearest onto the first visit's labels grid: v2on1_<tool>.nii.gz)
  python e3_rows.py count <first-visit folder> <folder with v2on1_*> <person>   ->  JSON lines, one per tool
A folder holds what cloud/vm_scans.sh saves in masks/<scan>.tgz. A tool missing at either visit gets a failure row, never a zero.
New mark = guarantee.new_marks (second-visit component of at least 3 mm with no voxel within one voxel of the first-visit mask).
"""
import json
import sys
from pathlib import Path

import nibabel as nib
import numpy as np

from e_rows import mask_on_labels_grid
from decide_person import same_grid
from guarantee import MASKS, new_marks


def prepare(folder):
    folder = Path(folder)
    labels_img = nib.load(str(folder / "labels_on_flair.nii.gz"))
    for tool, name in MASKS.items():
        try:
            mask = mask_on_labels_grid(folder / name, tool, labels_img)
        except Exception as error:                                          # no file: count() writes the failure row
            print(f"{tool}: no second-visit mask ({type(error).__name__}: {error})", file=sys.stderr)
            continue
        nib.save(nib.Nifti1Image(mask.astype(np.uint8), labels_img.affine), str(folder / f"v2mask_{tool}.nii.gz"))


def count(first, moved, person):
    first, moved = Path(first), Path(moved)
    labels_img = nib.load(str(first / "labels_on_flair.nii.gz"))
    sides = tuple(float(v) for v in np.sqrt((labels_img.affine[:3, :3] ** 2).sum(0)))
    out = []
    for tool, name in MASKS.items():
        row = {"person": person, "tool": tool}
        try:
            mask1 = mask_on_labels_grid(first / name, tool, labels_img)
            image2 = nib.load(str(moved / f"v2on1_{tool}.nii.gz"))
            if not same_grid(image2, labels_img):
                raise ValueError("the moved second-visit mask is not on the first visit's grid")
            mask2 = np.asanyarray(image2.dataobj) == 1
            row.update(status="ok", new_marks=int(new_marks(mask1, mask2, sides, lam=3)),
                       first_voxels=int(mask1.sum()), second_voxels=int(mask2.sum()))
        except Exception as error:
            row.update(status="failed", error=f"{type(error).__name__}: {error}"[:300])
        out.append(row)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(sys.argv[2])
    elif sys.argv[1] == "count":
        for r in count(sys.argv[2], sys.argv[3], sys.argv[4]):
            print(json.dumps(r))
    else:
        raise SystemExit(__doc__)
