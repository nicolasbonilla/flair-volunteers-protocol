"""Rows for the exploratory analyses E1 and E2 of PROTOCOL_v6 section 16, one scan at a time, from its saved masks.

Usage: python e_rows.py <scan folder> <scan id>   ->  JSON lines
  E1: one row per tool, {"tool", "by_lambda": {lambda: pattern}} (smallest largest extent counted, guarantee.LAMBDAS)
  E2: one row for FLAMeS, {"tool": "FLAMeS confirmed", "by_m": {m: pattern}} (components touched by m other tools)
The folder holds what cloud/vm_scans.sh saves in masks/<scan>.tgz: labels_on_flair.nii.gz (SynthSeg on T1w, already on the
FLAIR grid) and the five masks. A tool whose mask is missing or unreadable gets a failure row, never a negative (section 6).
Grids and labels as in decide_person.py; regions and extent as in regions.py.
"""
import json
import sys
from pathlib import Path

import nibabel as nib
import numpy as np

from decide_person import LESION_LABEL, on_grid, same_grid
from guarantee import CONFIRM_BY, LAMBDAS, MASKS, confirmed_pattern, patterns_by_lambda


def mask_on_labels_grid(path, tool, labels_img):
    image = nib.load(str(path))
    data = np.asanyarray(image.dataobj)
    if not np.isfinite(data).all():
        raise ValueError("the lesion mask has values that are not numbers")
    mask = data == LESION_LABEL[tool]
    if not same_grid(image, labels_img):                                  # WMH-SynthSeg writes its own 1 mm grid
        if tool != "WMH-SynthSeg":
            raise ValueError(f"{tool} should write its mask on the FLAIR grid")
        mask = on_grid(nib.Nifti1Image(mask.astype(np.uint8), image.affine), labels_img) == 1
    return mask


def rows(folder, scan):
    folder = Path(folder)
    labels_img = nib.load(str(folder / "labels_on_flair.nii.gz"))
    anatomy = np.asanyarray(labels_img.dataobj)
    sides = tuple(float(v) for v in np.sqrt((labels_img.affine[:3, :3] ** 2).sum(0)))
    masks, out = {}, []
    for tool, name in MASKS.items():
        row = {"scan": scan, "tool": tool}
        try:
            masks[tool] = mask_on_labels_grid(folder / name, tool, labels_img)
            row.update(status="ok", by_lambda={str(k): bool(v) for k, v in
                                               patterns_by_lambda(masks[tool], anatomy, sides).items()})
        except Exception as error:
            row.update(status="failed", error=f"{type(error).__name__}: {error}"[:300])
        out.append(row)
    row = {"scan": scan, "tool": "FLAMeS confirmed"}
    if "FLAMeS" in masks:
        others = [m for t, m in masks.items() if t != "FLAMeS"]
        row.update(status="ok", other_tools=len(others),
                   by_m={str(m): bool(confirmed_pattern(masks["FLAMeS"], others, anatomy, sides, m)) for m in CONFIRM_BY})
    else:
        row.update(status="failed", error="FLAMeS mask missing")
    out.append(row)
    return out


if __name__ == "__main__":
    for r in rows(sys.argv[1], sys.argv[2]):
        print(json.dumps(r))
