"""POST HOC (written 2026-12-04 after seeing NIMH images): do the components that make the pattern sit where normal FLAIR
hyperintensities sit (frontal horn caps, posterior periventricular "terminal zones")?
Usage: python zones.py <code dir> <work dir> <scan list> <out.jsonl> <token>  (appends; skips scans already in out)
Per component (regions.py, unchanged): centroid position t along its nearest lateral ventricle (0 = posterior tip, 1 = anterior
tip, world y) and the shortest distance to that ventricle. cap: t >= 0.85 and distance <= 5 mm. posterior: t <= 0.30 and
distance <= 12 mm. Pattern recomputed at 3 mm without cap components, without posterior ones, and without both.
"""
import io, json, sys, tarfile, urllib.request
from pathlib import Path
import numpy as np

code, work, scan_list, out_path, tok = sys.argv[1:6]
sys.path.insert(0, code)
import nibabel as nib
from scipy import ndimage
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from guarantee import MASKS, pattern_at
from regions import TOUCHING, LATERAL_VENTRICLES, CEREBRAL_CORTEX, INFRATENTORIAL, extent_mm
from decide_person import LESION_LABEL
from decide_person import same_grid

LEFT, RIGHT = 4, 43


def nn_on_grid(image, like, slab=16):
    """Nearest-neighbour copy of image on like's grid, in slabs (memory-light version of decide_person.on_grid)."""
    to_voxel = np.linalg.inv(image.affine) @ like.affine
    data = np.asanyarray(image.dataobj)
    out = np.zeros(like.shape[:3], dtype=data.dtype)
    for z0 in range(0, like.shape[2], slab):
        z1 = min(z0 + slab, like.shape[2])
        grid = np.indices((like.shape[0], like.shape[1], z1 - z0)).reshape(3, -1).astype(np.float32)
        grid[2] += z0
        where = to_voxel[:3, :3] @ grid + to_voxel[:3, 3:]
        out[:, :, z0:z1] = map_coordinates(data, where, order=0, mode="constant", cval=0).reshape(like.shape[0], like.shape[1], z1 - z0)
    return out


_tok = {"t": 0, "v": ""}
def token():
    import subprocess, time
    if time.time() - _tok["t"] > 1800:
        _tok["v"] = subprocess.run("gcloud auth print-access-token", shell=True, capture_output=True, text=True).stdout.strip()
        _tok["t"] = time.time()
    return _tok["v"]


def comps(lesions, near_ventricle, near_cortex, infratentorial, sides):
    """regions.components with the region maps computed once per scan (same rules, same order)."""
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
        found.append({"extent_mm": extent_mm(voxels, sides), "regions": regions,
                      "points": voxels + [sl.start for sl in box]})
    return found


def process(scan):
    w = Path(work) / scan
    w.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(f"https://storage.googleapis.com/storage/v1/b/mstool-research-data/o/p1run%2Fmain-1%2Fmasks%2F{scan}.tgz?alt=media",
                                 headers={"Authorization": "Bearer " + token()})
    with tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(req, timeout=120).read())) as t:
        for m in t.getmembers():
            if m.isfile() and Path(m.name).name in set(MASKS.values()) | {"labels_on_flair.nii.gz"}:
                (w / Path(m.name).name).write_bytes(t.extractfile(m).read())

    labels_img = nib.load(str(w / "labels_on_flair.nii.gz"))
    anatomy_full = np.asanyarray(labels_img.dataobj)
    nz = np.argwhere(anatomy_full > 0)                                   # crop to the labelled brain + 6 voxels (speed only;
    lo = np.maximum(nz.min(0) - 6, 0); hi = np.minimum(nz.max(0) + 7, anatomy_full.shape)   # checked: pattern == registered)
    crop = tuple(slice(a, b) for a, b in zip(lo, hi))
    anatomy = np.ascontiguousarray(anatomy_full[crop])
    shift = np.eye(4); shift[:3, 3] = lo
    A = labels_img.affine @ shift
    like = nib.Nifti1Image(anatomy.astype(np.int16), A)
    sides = tuple(float(v) for v in np.sqrt((A[:3, :3] ** 2).sum(0)))
    world = lambda ijk: (A[:3, :3] @ ijk.T).T + A[:3, 3]
    near_ventricle = ndimage.binary_dilation(np.isin(anatomy, LATERAL_VENTRICLES), TOUCHING, 1)
    near_cortex = ndimage.binary_dilation(np.isin(anatomy, CEREBRAL_CORTEX), TOUCHING, 1)
    infratentorial = np.isin(anatomy, INFRATENTORIAL)
    rows = []
    vent = {}
    for lab in (LEFT, RIGHT):
        pts = world(np.argwhere(anatomy == lab).astype(float))
        if len(pts) < 50:
            continue
        y = pts[:, 1]
        vent[lab] = (cKDTree(pts), np.percentile(y, 1), np.percentile(y, 99))

    for tool, name in MASKS.items():
        row = {"scan": scan, "tool": tool}
        try:
            img = nib.load(str(w / name))
            data = np.asanyarray(img.dataobj)
            mask = data == LESION_LABEL[tool]
            if not same_grid(img, labels_img):
                mask = nn_on_grid(nib.Nifti1Image(mask.astype(np.uint8), img.affine), like) == 1
            else:
                mask = np.ascontiguousarray(mask[crop])
            found = comps(mask, near_ventricle, near_cortex, infratentorial, sides)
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
        except Exception as error:
            row.update(status="failed", error=f"{type(error).__name__}: {error}"[:200])
        rows.append(row)
    for f in w.iterdir():
        f.unlink()
    w.rmdir()
    return rows


done = set()
if Path(out_path).exists():
    done = {json.loads(l)["scan"] for l in open(out_path) if l.strip()}
for scan in [l.split()[0] for l in open(scan_list) if l.strip()]:
    if scan in done:
        continue
    try:
        rows = process(scan)
    except Exception as error:
        rows = [{"scan": scan, "tool": "all", "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]}]
    with open(out_path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + chr(10))
    print(scan, flush=True)
