"""Rows for the "price in people with MS" of E1 and E2 (PROTOCOL_v6 section 16): MSLesSeg, first visit, one case at a time.

Usage: python mslesseg_rows.py <case folder> <case>   ->  JSON lines
The folder holds the gate's files (section 5, same names as code/gate_mslesseg.py reads: <case>_gt, <case>_f0..f4_prob,
<case>_lstai_prob, <case>_samseg_seg.mgz) and labels_on_flair.nii.gz (SynthSeg 2.0 on the case's T1w, moved to the FLAIR grid by
its header: MSLesSeg distributes T1w and FLAIR co-registered). Masks are made exactly as in the gate (gate_mslesseg.masks).
  E1: one row per tool reproduced there (FLAMeS, LST-AI, SAMSEG), {"by_lambda": {lambda: pattern}}
  E2: {"tool": "FLAMeS confirmed", "by_m": {1, 2}} with LST-AI and SAMSEG as the other tools.
Every person of MSLesSeg has MS: these rows never enter an estimate about healthy people.
"""
import json
import sys
from pathlib import Path

import nibabel as nib
import numpy as np

from decide_person import on_grid, same_grid
from gate_mslesseg import masks
from guarantee import confirmed_pattern, patterns_by_lambda

REPRODUCED = ("FLAMeS", "LST-AI", "SAMSEG")


def rows(folder, case):
    folder = Path(folder)
    truth_image = nib.load(str(folder / f"{case}_gt.nii.gz"))
    labels_img = nib.load(str(folder / "labels_on_flair.nii.gz"))
    anatomy = np.asanyarray(labels_img.dataobj)
    if not same_grid(labels_img, truth_image):
        anatomy = on_grid(labels_img, truth_image)
    sides = tuple(float(v) for v in np.sqrt((truth_image.affine[:3, :3] ** 2).sum(0)))
    _, found = masks(folder, case)
    out = []
    for tool in REPRODUCED:
        row = {"case": case, "tool": tool}
        if tool in found:
            row.update(status="ok", lesion_voxels=int(found[tool].sum()),
                       by_lambda={str(k): bool(v) for k, v in patterns_by_lambda(found[tool], anatomy, sides).items()})
        else:
            row.update(status="failed", error="mask missing")
        out.append(row)
    row = {"case": case, "tool": "FLAMeS confirmed"}
    if all(t in found for t in REPRODUCED):
        others = [found["LST-AI"], found["SAMSEG"]]
        row.update(status="ok", other_tools=2,
                   by_m={str(m): bool(confirmed_pattern(found["FLAMeS"], others, anatomy, sides, m)) for m in (1, 2)})
    else:
        row.update(status="failed", error="a mask is missing")
    out.append(row)
    return out


if __name__ == "__main__":
    for r in rows(sys.argv[1], sys.argv[2]):
        print(json.dumps(r))
