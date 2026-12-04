"""POST HOC companion of zones.py: the same zone rule on the 53 MSLesSeg people with MS (first visit), for the expert
segmentation ("expert") and the tools reproduced there (FLAMeS, LST-AI, SAMSEG), masks made exactly as in the gate.
Usage: python zones_ms.py <code dir> <work dir> <labels dir> <out.jsonl>   (appends; skips cases already in out)
"""
import json, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np

code, work, labels_dir, out_path = sys.argv[1:5]
sys.path.insert(0, code)
import nibabel as nib
from scipy import ndimage
from scipy.spatial import cKDTree
from decide_person import on_grid, same_grid
from gate_mslesseg import masks
from guarantee import pattern_at
from regions import TOUCHING, LATERAL_VENTRICLES, CEREBRAL_CORTEX, INFRATENTORIAL, extent_mm

LEFT, RIGHT = 4, 43
_tok = {"t": 0, "v": ""}


def token():
    if time.time() - _tok["t"] > 1800:
        _tok["v"] = subprocess.run("gcloud auth print-access-token", shell=True, capture_output=True, text=True).stdout.strip()
        _tok["t"] = time.time()
    return _tok["v"]


def fetch(obj, dest):
    u = "https://storage.googleapis.com/storage/v1/b/mstool-research-data/o/" + urllib.parse.quote(obj, safe="") + "?alt=media"
    try:
        dest.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + token()}), timeout=120).read())
    except Exception as error:
        print("missing", obj, error, file=sys.stderr)


def comps(lesions, near_ventricle, near_cortex, infratentorial, sides):
    labelled, _ = ndimage.label(lesions, TOUCHING)
    found = []
    for number, box in enumerate(ndimage.find_objects(labelled), start=1):
        inside = labelled[box] == number
        voxels = np.argwhere(inside)
        regions = set()
        if infratentorial[box][inside].mean() >= 0.5:
            regions.add("IT")
        else:
            if near_ventricle[box][inside].any():
                regions.add("PV")
            if near_cortex[box][inside].any():
                regions.add("JC")
        found.append({"extent_mm": extent_mm(voxels, sides), "regions": regions, "points": voxels + [s.start for s in box]})
    return found


def process(case):
    w = Path(work) / case
    w.mkdir(parents=True, exist_ok=True)
    for k in range(5):
        fetch(f"flames-ensemble/cohort/{case}_f{k}_prob.nii.gz", w / f"{case}_f{k}_prob.nii.gz")
    fetch(f"flames-ensemble/cohort/{case}_gt.nii.gz", w / f"{case}_gt.nii.gz")
    fetch(f"lstai/cohort/{case}_lstai_prob.nii.gz", w / f"{case}_lstai_prob.nii.gz")
    fetch(f"p1gate/samseg/{case}_samseg_seg.mgz", w / f"{case}_samseg_seg.mgz")
    truth_image = nib.load(str(w / f"{case}_gt.nii.gz"))
    labels_img = nib.load(str(Path(labels_dir) / f"{case}_labels_on_flair.nii.gz"))
    anatomy = np.asanyarray(labels_img.dataobj)
    if not same_grid(labels_img, truth_image):
        anatomy = on_grid(labels_img, truth_image)
    A = truth_image.affine
    sides = tuple(float(v) for v in np.sqrt((A[:3, :3] ** 2).sum(0)))
    world = lambda ijk: (A[:3, :3] @ ijk.T).T + A[:3, 3]
    expert, found_masks = masks(w, case)
    found_masks = {"expert": expert, **found_masks}
    near_ventricle = ndimage.binary_dilation(np.isin(anatomy, LATERAL_VENTRICLES), TOUCHING, 1)
    near_cortex = ndimage.binary_dilation(np.isin(anatomy, CEREBRAL_CORTEX), TOUCHING, 1)
    infratentorial = np.isin(anatomy, INFRATENTORIAL)
    vent = {}
    for lab in (LEFT, RIGHT):
        pts = world(np.argwhere(anatomy == lab).astype(float))
        if len(pts) >= 50:
            vent[lab] = (cKDTree(pts), np.percentile(pts[:, 1], 1), np.percentile(pts[:, 1], 99))
    rows = []
    for tool in ("expert", "FLAMeS", "LST-AI", "SAMSEG"):
        row = {"case": case, "tool": tool}
        if tool not in found_masks:
            row.update(status="failed", error="mask missing")
            rows.append(row)
            continue
        found = comps(np.asarray(found_masks[tool]) != 0, near_ventricle, near_cortex, infratentorial, sides)
        kinds = []
        for f in found:
            pts = world(f["points"].astype(float))
            c = pts.mean(0)
            best = None
            for lab, (tree, y_post, y_ant) in vent.items():
                d = float(tree.query(pts[:: max(1, len(pts) // 400)])[0].min())
                if best is None or d < best[0]:
                    best = (d, (c[1] - y_post) / (y_ant - y_post))
            d, tpos = best if best else (99.0, 0.5)
            kinds.append("cap" if tpos >= 0.85 and d <= 5 else "posterior" if tpos <= 0.30 and d <= 12 else "other")
        big = [(f, k) for f, k in zip(found, kinds) if f["extent_mm"] >= 3 - 1e-6]
        row.update(status="ok", pattern=bool(pattern_at(found, 3)),
                   without_cap=bool(pattern_at([f for f, k in big if k != "cap"], 3)),
                   without_posterior=bool(pattern_at([f for f, k in big if k != "posterior"], 3)),
                   without_both=bool(pattern_at([f for f, k in big if k == "other"], 3)),
                   n3mm={k: sum(1 for _, kk in big if kk == k) for k in ("cap", "posterior", "other")})
        rows.append(row)
    for f in w.iterdir():
        f.unlink()
    w.rmdir()
    return rows


done = set()
if Path(out_path).exists():
    done = {json.loads(l)["case"] for l in open(out_path) if l.strip()}
cases = sorted({p.name.replace("_labels_on_flair.nii.gz", "") for p in Path(labels_dir).glob("*_labels_on_flair.nii.gz")},
               key=lambda s: int(s.split("_P")[1].split("_")[0]))
for case in cases:
    if case in done:
        continue
    try:
        rows = process(case)
    except Exception as error:
        rows = [{"case": case, "tool": "all", "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]}]
    with open(out_path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + chr(10))
    print(case, flush=True)
