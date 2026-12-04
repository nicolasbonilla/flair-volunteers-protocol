"""Counts of CONFIRMATION_PLAN.md (zone rule of zones.py / zones_ms.py, unchanged constants and classification).
Usage: python confirm.py <code dir> <work dir> <set: H1|M1|M2|B> <out.jsonl>   (appends; skips cases already in out)
Masks as in code/gate_mslesseg.masks (FLAMeS = mean of 5 folds >= 0.5; reference = expert/consensus file > 0).
Anatomy: SynthSeg 2.0 --robust on the FLAIR (mimics/anat/synthseg), on the FLAMeS grid (nearest-neighbour copy if not).
"""
import json, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np

code, work, which, out_path = sys.argv[1:5]
sys.path.insert(0, code)
import nibabel as nib
from scipy import ndimage
from scipy.spatial import cKDTree
from decide_person import on_grid, same_grid
from gate_mslesseg import masks
from guarantee import pattern_at
from regions import TOUCHING, LATERAL_VENTRICLES, CEREBRAL_CORTEX, INFRATENTORIAL, extent_mm

LEFT, RIGHT = 4, 43
SETS = {"H1": ([f"sub-{i:03d}" for i in range(1, 101)], lambda c: f"sibbms_{c}"),
        "M1": ([f"openms_patient{i:02d}" for i in range(1, 31)], lambda c: c),
        "M2": ([f"mslesseg_P{i}" for i in range(54, 76)], lambda c: c),
        "B": ([f"mslesseg_P{i}_T1" for i in range(1, 54)], lambda c: c)}
_tok = {"t": 0, "v": ""}


def token():
    if time.time() - _tok["t"] > 1800:
        _tok["v"] = subprocess.run("gcloud auth print-access-token", shell=True, capture_output=True, text=True).stdout.strip()
        _tok["t"] = time.time()
    return _tok["v"]


def fetch(obj, dest):
    u = "https://storage.googleapis.com/storage/v1/b/mstool-research-data/o/" + urllib.parse.quote(obj, safe="") + "?alt=media"
    for i in range(4):
        try:
            dest.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + token()}), timeout=120).read())
            return True
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return False
            time.sleep(3 + 5 * i)
        except Exception:
            time.sleep(3 + 5 * i)
    return False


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


def process(case, anat_name):
    w = Path(work) / case
    w.mkdir(parents=True, exist_ok=True)
    for k in range(5):
        fetch(f"flames-ensemble/cohort/{case}_f{k}_prob.nii.gz", w / f"{case}_f{k}_prob.nii.gz")
    fetch(f"flames-ensemble/cohort/{case}_gt.nii.gz", w / f"{case}_gt.nii.gz")
    if not fetch(f"mimics/anat/synthseg/{anat_name}_synthseg.nii.gz", w / "anat.nii.gz"):
        raise FileNotFoundError("anatomy missing")
    truth_image = nib.load(str(w / f"{case}_gt.nii.gz"))
    labels_img = nib.load(str(w / "anat.nii.gz"))
    anatomy = np.asanyarray(labels_img.dataobj)
    regrid = not same_grid(labels_img, truth_image)
    if regrid:
        anatomy = on_grid(labels_img, truth_image)
    A = truth_image.affine
    sides = tuple(float(v) for v in np.sqrt((A[:3, :3] ** 2).sum(0)))
    world = lambda ijk: (A[:3, :3] @ ijk.T).T + A[:3, 3]
    reference, found_masks = masks(w, case)
    tools = {"reference": reference}
    if "FLAMeS" in found_masks:
        tools["FLAMeS"] = found_masks["FLAMeS"]
    near_ventricle = ndimage.binary_dilation(np.isin(anatomy, LATERAL_VENTRICLES), TOUCHING, 1)
    near_cortex = ndimage.binary_dilation(np.isin(anatomy, CEREBRAL_CORTEX), TOUCHING, 1)
    infratentorial = np.isin(anatomy, INFRATENTORIAL)
    vent = {}
    for lab in (LEFT, RIGHT):
        pts = world(np.argwhere(anatomy == lab).astype(float))
        if len(pts) >= 50:
            vent[lab] = (cKDTree(pts), np.percentile(pts[:, 1], 1), np.percentile(pts[:, 1], 99))
    rows = []
    for tool in ("reference", "FLAMeS"):
        row = {"case": case, "tool": tool, "anatomy_regridded": bool(regrid)}
        if tool not in tools:
            row.update(status="failed", error="mask missing")
            rows.append(row)
            continue
        found = comps(np.asarray(tools[tool]) != 0, near_ventricle, near_cortex, infratentorial, sides)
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
        row.update(status="ok", lesion_voxels=int(np.asarray(tools[tool]).sum()), pattern=bool(pattern_at(found, 3)),
                   pattern_15mm=bool(pattern_at(found, 15)),
                   without_cap=bool(pattern_at([f for f, k in big if k != "cap"], 3)),
                   without_posterior=bool(pattern_at([f for f, k in big if k != "posterior"], 3)),
                   without_both=bool(pattern_at([f for f, k in big if k == "other"], 3)),
                   n3mm={k: sum(1 for _, kk in big if kk == k) for k in ("cap", "posterior", "other")})
        rows.append(row)
    for f in w.iterdir():
        f.unlink()
    w.rmdir()
    return rows


cases, anat = SETS[which]
done = set()
if Path(out_path).exists():
    done = {json.loads(l)["case"] for l in open(out_path) if l.strip()}
for case in cases:
    if case in done:
        continue
    try:
        rows = process(case, anat(case))
    except Exception as error:
        rows = [{"case": case, "tool": "all", "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]}]
    with open(out_path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + chr(10))
    print(case, flush=True)
