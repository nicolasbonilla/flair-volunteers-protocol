"""Per-component positions for Figure 2 (post hoc, same geometry as zones.py): for each component of at least 3 mm, its position t
along the nearest lateral ventricle (0 posterior tip, 1 anterior tip), its distance d to that ventricle (mm), its extent, regions
and zone. Read-only use of the frozen rule's constants; nothing here changes a decision.
Usage:
  python positions.py <code dir> <work dir> study <scan list> <out.jsonl>          FLAMeS, study scans (masks/<scan>.tgz of run main-1)
  python positions.py <code dir> <work dir> mslesseg <labels dir> <out.jsonl>       expert and FLAMeS, MSLesSeg first visits
"""
import io, json, subprocess, sys, tarfile, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np

code, work, mode, src, out_path = sys.argv[1:6]
sys.path.insert(0, code)
import nibabel as nib
from scipy import ndimage
from scipy.spatial import cKDTree
from decide_person import LESION_LABEL, on_grid, same_grid
from regions import TOUCHING, LATERAL_VENTRICLES, CEREBRAL_CORTEX, INFRATENTORIAL, extent_mm

_tok = {"t": 0, "v": ""}


def token():
    if time.time() - _tok["t"] > 1800:
        _tok["v"] = subprocess.run("gcloud auth print-access-token", shell=True, capture_output=True, text=True).stdout.strip()
        _tok["t"] = time.time()
    return _tok["v"]


def get(obj):
    u = "https://storage.googleapis.com/storage/v1/b/mstool-research-data/o/" + urllib.parse.quote(obj, safe="") + "?alt=media"
    for i in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + token()}), timeout=120).read()
        except Exception:
            time.sleep(3 + 4 * i)
    raise IOError(obj)


def describe(mask, anatomy, affine):
    sides = tuple(float(v) for v in np.sqrt((affine[:3, :3] ** 2).sum(0)))
    world = lambda ijk: (affine[:3, :3] @ ijk.T).T + affine[:3, 3]
    near_v = ndimage.binary_dilation(np.isin(anatomy, LATERAL_VENTRICLES), TOUCHING, 1)
    near_c = ndimage.binary_dilation(np.isin(anatomy, CEREBRAL_CORTEX), TOUCHING, 1)
    infra = np.isin(anatomy, INFRATENTORIAL)
    vent = {}
    for lab in (4, 43):
        pts = world(np.argwhere(anatomy == lab).astype(float))
        if len(pts) >= 50:
            vent[lab] = (cKDTree(pts), np.percentile(pts[:, 1], 1), np.percentile(pts[:, 1], 99))
    labelled, _ = ndimage.label(mask, TOUCHING)
    out = []
    for number, box in enumerate(ndimage.find_objects(labelled), start=1):
        inside = labelled[box] == number
        vox = np.argwhere(inside)
        ext = extent_mm(vox, sides)
        if ext < 3 - 1e-6:
            continue
        regions = []
        if infra[box][inside].mean() >= 0.5:
            regions.append("IT")
        else:
            if near_v[box][inside].any():
                regions.append("PV")
            if near_c[box][inside].any():
                regions.append("JC")
        pts = world((vox + [s.start for s in box]).astype(float))
        c = pts.mean(0)
        best = None
        for lab, (tree, y_post, y_ant) in vent.items():
            d = float(tree.query(pts[:: max(1, len(pts) // 400)])[0].min())
            if best is None or d < best[0]:
                best = (d, (c[1] - y_post) / (y_ant - y_post))
        d, t = best if best else (99.0, 0.5)
        zone = "cap" if t >= 0.85 and d <= 5 else "posterior" if t <= 0.30 and d <= 12 else "other"
        out.append({"t": round(float(t), 4), "d": round(d, 2), "extent_mm": round(float(ext), 2),
                    "volume_mm3": round(len(vox) * float(np.prod(sides)), 1), "regions": regions, "zone": zone,
                    "centre_vox": [int(x) for x in (vox.mean(0) + [s.start for s in box]).round()]})
    return out


done = set()
if Path(out_path).exists():
    done = {json.loads(l)["case"] for l in open(out_path) if l.strip()}
if mode == "study":
    cases = [l.split()[0] for l in open(src) if l.strip()]
else:
    cases = sorted({p.name.replace("_labels_on_flair.nii.gz", "") for p in Path(src).glob("*_labels_on_flair.nii.gz")},
                   key=lambda s: int(s.split("_P")[1].split("_")[0]))
w = Path(work); w.mkdir(parents=True, exist_ok=True)
for case in cases:
    if case in done:
        continue
    rows = []
    try:
        if mode == "study":
            files = {}
            with tarfile.open(fileobj=io.BytesIO(get(f"p1run/main-1/masks/{case}.tgz"))) as t:
                for m in t.getmembers():
                    if m.isfile() and Path(m.name).name in ("labels_on_flair.nii.gz", "flames.nii.gz"):
                        (w / Path(m.name).name).write_bytes(t.extractfile(m).read())
            lab = nib.load(str(w / "labels_on_flair.nii.gz"))
            fl = nib.load(str(w / "flames.nii.gz"))
            mask = np.asanyarray(fl.dataobj) == LESION_LABEL["FLAMeS"]
            rows.append({"case": case, "tool": "FLAMeS", "components": describe(mask, np.asanyarray(lab.dataobj), lab.affine)})
        else:
            from gate_mslesseg import masks
            cw = w / case; cw.mkdir(exist_ok=True)
            for k in range(5):
                (cw / f"{case}_f{k}_prob.nii.gz").write_bytes(get(f"flames-ensemble/cohort/{case}_f{k}_prob.nii.gz"))
            (cw / f"{case}_gt.nii.gz").write_bytes(get(f"flames-ensemble/cohort/{case}_gt.nii.gz"))
            truth = nib.load(str(cw / f"{case}_gt.nii.gz"))
            lab = nib.load(str(Path(src) / f"{case}_labels_on_flair.nii.gz"))
            anatomy = np.asanyarray(lab.dataobj) if same_grid(lab, truth) else on_grid(lab, truth)
            expert, found = masks(cw, case)
            rows.append({"case": case, "tool": "expert", "components": describe(np.asarray(expert), anatomy, truth.affine)})
            rows.append({"case": case, "tool": "FLAMeS", "components": describe(np.asarray(found["FLAMeS"]), anatomy, truth.affine)})
            for f in cw.iterdir():
                f.unlink()
            cw.rmdir()
    except Exception as error:
        rows = [{"case": case, "tool": "all", "error": f"{type(error).__name__}: {error}"[:200]}]
    with open(out_path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + chr(10))
    print(case, flush=True)
