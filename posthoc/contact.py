"""The pattern when a mark touches a region within 1 mm instead of one voxel (post hoc, written 2026-12-24 after a critical reading of the draft).

Why: "touched" means one voxel of the FLAIR image, which measures 0.49 mm in plane at Leipzig and 1 mm at NIMH, so the same rule was stricter at Leipzig.
Usage: python contact.py <folder with <scan>.tgz> <scan list> <out.jsonl>
One row per scan and tool, components of at least 3 mm: the decision as in the study (it must equal the stored one) and within 1 mm along each axis of the
image; and both when each mark counts for one region only (periventricular if it touches a ventricle and the cortex). Only the regions change:
the marks, their size, and the infratentorial rule are those of the study.
"""
import gzip, json, sys, tarfile
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "code")]
from decide_person import LESION_LABEL, same_grid  # noqa: E402
from marks import met, met_once, grown, reach  # noqa: E402
from regions import CEREBRAL_CORTEX, INFRATENTORIAL, LATERAL_VENTRICLES, TOUCHING, extent_mm  # noqa: E402

FILES = {"FLAMeS": "flames.nii.gz", "LST-AI": "lstai.nii.gz", "MindGlide": "mindglide.nii.gz", "WMH-SynthSeg": "wmhsynthseg.nii.gz", "SAMSEG": "samseg_on_flair.nii.gz"}


def nearest(image, affine, shape, slab=16):
    """on_grid of decide_person.py (nearest neighbour, 0 outside), a few slices at a time to save memory."""
    move = np.linalg.inv(image.affine) @ affine; data = np.asanyarray(image.dataobj); out = np.zeros(shape, bool)
    for z in range(0, shape[2], slab):
        n = min(slab, shape[2] - z); grid = np.indices((shape[0], shape[1], n), dtype=np.float32).reshape(3, -1); grid[2] += z
        out[:, :, z:z + n] = (ndimage.map_coordinates(data, move[:3, :3] @ grid + move[:3, 3:], order=0, mode="constant", cval=0) == 1).reshape(shape[0], shape[1], n)
    return out


def rows(archive, scan):
    with tarfile.open(archive) as t: got = {Path(m.name).name: t.extractfile(m).read() for m in t.getmembers() if m.isfile() and Path(m.name).name.endswith(".nii.gz")}
    read = lambda name: nib.Nifti1Image.from_bytes(gzip.decompress(got[name])); lab = read("labels_on_flair.nii.gz"); full = np.rint(np.asanyarray(lab.dataobj)).astype(np.int16)
    brain = np.argwhere(full > 0); low = np.maximum(brain.min(0) - 6, 0); crop = tuple(slice(a, b) for a, b in zip(low, brain.max(0) + 7)); anatomy = np.ascontiguousarray(full[crop]); shift = np.eye(4); shift[:3, 3] = low; del full
    sides = tuple(float(v) for v in np.sqrt((lab.affine[:3, :3] ** 2).sum(0))); infra = np.isin(anatomy, INFRATENTORIAL)
    near = {name: (grown(anatomy, LATERAL_VENTRICLES, by), grown(anatomy, CEREBRAL_CORTEX, by)) for name, by in (("regions", (1, 1, 1)), ("regions_1mm", reach(sides)))}
    for tool, file in FILES.items():
        try:
            seg = read(file); mask = np.asanyarray(seg.dataobj) == LESION_LABEL[tool]
            mask = mask[crop] if same_grid(seg, lab) else nearest(nib.Nifti1Image(mask.astype(np.uint8), seg.affine), lab.affine @ shift, anatomy.shape)
            labelled, _ = ndimage.label(mask, TOUCHING); marks = []
            for number, box in enumerate(ndimage.find_objects(labelled), start=1):
                inside = labelled[box] == number; vox = np.argwhere(inside)
                if extent_mm(vox, sides) < 3 - 1e-6: continue
                it = infra[box][inside].mean() >= 0.5
                marks.append({name: ["IT"] if it else [r for r, n in zip(("PV", "JC"), two) if n[box][inside].any()] for name, two in near.items()})
            swap = [{"regions": m["regions_1mm"]} for m in marks]
            yield {"scan": scan, "tool": tool, "status": "ok", "voxels_in_1_mm": list(reach(sides)), "marks": len(marks), "pattern": int(met(marks)), "pattern_1mm": int(met(swap)), "each_mark_once": int(met_once(marks)), "each_mark_once_1mm": int(met_once(swap)),
                   "any_region": int(any(m["regions"] for m in marks)), "any_region_1mm": int(any(m["regions_1mm"] for m in marks))}
        except Exception as error: yield {"scan": scan, "tool": tool, "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]}


if __name__ == "__main__":
    folder, scan_list, out = sys.argv[1:4]; done = {json.loads(x)["scan"] for x in open(out, encoding="utf-8")} if Path(out).exists() else set()
    for scan in [x.split()[0] for x in open(scan_list, encoding="utf-8") if x.strip()]:
        if scan in done: continue
        found = list(rows(Path(folder) / f"{scan}.tgz", scan))
        with open(out, "a", encoding="utf-8") as f: f.writelines(json.dumps(r) + "\n" for r in found)
        print(scan, [r["status"] for r in found], flush=True)
