"""Equivalence of the APPLICATION's implementation (backend/app/services/periventricular_zones.py, RC-139) with the study's
frozen zone geometry (posthoc/positions.py, same rule as zones.py), component by component, on the study's own data.
For every case: the study code's components (26-connected, extent >= 3 mm) are given to the app function, and the zone,
position and distance it returns are compared with the study's row. Output: one JSON line per case with the counts of
components and of disagreements.
Usage: python app_equivalence.py <code dir> <backend dir> <work dir> study <scan list> <out.jsonl>
       python app_equivalence.py <code dir> <backend dir> <work dir> mslesseg <labels dir> <out.jsonl>
       python app_equivalence.py <code dir> <backend dir> <work dir> confirm <set H1|M1|M2> <out.jsonl>
"""
import io, json, subprocess, sys, tarfile, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np

code, backend, work, mode, src, out_path = sys.argv[1:7]
sys.path.insert(0, code)
sys.path.insert(0, backend)
import nibabel as nib
from scipy import ndimage
from scipy.spatial import cKDTree
from decide_person import LESION_LABEL, on_grid, same_grid
from regions import TOUCHING, extent_mm
from app.services import periventricular_zones as APP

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


def study_zone(pts_world, vent_study):
    """The study's geometry, verbatim from positions.py / zones.py."""
    c = pts_world.mean(0); best = None
    for lab, (tree, y_post, y_ant) in vent_study.items():
        d = float(tree.query(pts_world[:: max(1, len(pts_world) // 400)])[0].min())
        if best is None or d < best[0]:
            best = (d, (c[1] - y_post) / (y_ant - y_post))
    d, t = best
    return ("frontal_horn_cap" if t >= 0.85 and d <= 5 else "posterior_periventricular" if t <= 0.30 and d <= 12 else None), t, d


def compare(mask, anatomy, affine):
    sides = tuple(float(v) for v in np.sqrt((affine[:3, :3] ** 2).sum(0)))
    world = lambda ijk: (affine[:3, :3] @ ijk.T).T + affine[:3, 3]
    vent_study = {}
    for lab in (4, 43):
        pts = world(np.argwhere(anatomy == lab).astype(float))
        if len(pts) >= 50:
            vent_study[lab] = (cKDTree(pts), np.percentile(pts[:, 1], 1), np.percentile(pts[:, 1], 99))
    vent_app = APP.ventricles_from_labels(anatomy, affine)
    labelled, _ = ndimage.label(mask, TOUCHING)
    n = differ = rounding = 0
    for number, box in enumerate(ndimage.find_objects(labelled), start=1):
        vox_local = np.argwhere(labelled[box] == number)
        if extent_mm(vox_local, sides) < 3 - 1e-6:
            continue
        vox = vox_local + [s.start for s in box]
        z_s, t_s, d_s = study_zone(world(vox.astype(float)), vent_study)
        a = APP.zone_of_points(vox, affine, vent_app)
        n += 1
        # The zone must be identical. The app reports position to 4 and distance to 2 decimals, so its values must lie
        # within half a last digit of the study's UNROUNDED values; a display value that differs from round(study value)
        # only because an exact half rounds the other way (float vs numpy rounding) is counted apart, as `rounding`.
        if a["zone"] != z_s or abs(a["position"] - t_s) > 0.5e-4 + 1e-9 or abs(a["distance_mm"] - d_s) > 0.5e-2 + 1e-9:
            differ += 1
        elif abs(a["position"] - round(t_s, 4)) > 1e-9 or abs(a["distance_mm"] - round(d_s, 2)) > 1e-9:
            rounding += 1
    return n, differ, rounding


done = set()
if Path(out_path).exists():
    done = {json.loads(l)["case"] for l in open(out_path) if l.strip()}
w = Path(work); w.mkdir(parents=True, exist_ok=True)
if mode == "study":
    cases = [l.split()[0] for l in open(src) if l.strip()]
elif mode == "mslesseg":
    cases = sorted({p.name.replace("_labels_on_flair.nii.gz", "") for p in Path(src).glob("*_labels_on_flair.nii.gz")})
else:
    cases = {"H1": [f"sub-{i:03d}" for i in range(1, 101)], "M1": [f"openms_patient{i:02d}" for i in range(1, 31)],
             "M2": [f"mslesseg_P{i}" for i in range(54, 76)]}[src]
for case in cases:
    if case in done:
        continue
    row = {"case": case}
    try:
        if mode == "study":
            files = {}
            with tarfile.open(fileobj=io.BytesIO(get(f"p1run/main-1/masks/{case}.tgz"))) as t:
                for m in t.getmembers():
                    if m.isfile() and Path(m.name).name in ("labels_on_flair.nii.gz", "flames.nii.gz"):
                        (w / Path(m.name).name).write_bytes(t.extractfile(m).read())
            lab = nib.load(str(w / "labels_on_flair.nii.gz"))
            mask = np.asanyarray(nib.load(str(w / "flames.nii.gz")).dataobj) == LESION_LABEL["FLAMeS"]
            n, differ, rounding = compare(mask, np.asanyarray(lab.dataobj), lab.affine)
        else:
            from gate_mslesseg import masks
            cw = w / case; cw.mkdir(exist_ok=True)
            for k in range(5):
                (cw / f"{case}_f{k}_prob.nii.gz").write_bytes(get(f"flames-ensemble/cohort/{case}_f{k}_prob.nii.gz"))
            (cw / f"{case}_gt.nii.gz").write_bytes(get(f"flames-ensemble/cohort/{case}_gt.nii.gz"))
            truth = nib.load(str(cw / f"{case}_gt.nii.gz"))
            if mode == "mslesseg":
                lab = nib.load(str(Path(src) / f"{case}_labels_on_flair.nii.gz"))
            else:
                anat_name = f"sibbms_{case}" if src == "H1" else case
                (cw / "anat.nii.gz").write_bytes(get(f"mimics/anat/synthseg/{anat_name}_synthseg.nii.gz"))
                lab = nib.load(str(cw / "anat.nii.gz"))
            anatomy = np.asanyarray(lab.dataobj) if same_grid(lab, truth) else on_grid(lab, truth)
            expert, found = masks(cw, case)
            n, differ, rounding = compare(np.asarray(found["FLAMeS"]) != 0, anatomy, truth.affine)
            if mode != "confirm" or src != "H1":
                n2, d2, r2 = compare(np.asarray(expert) != 0, anatomy, truth.affine)
                n, differ, rounding = n + n2, differ + d2, rounding + r2
            for f in cw.iterdir():
                f.unlink()
            cw.rmdir()
        row.update(components=n, differ=differ, rounding_only=rounding)
    except Exception as error:
        row.update(error=f"{type(error).__name__}: {error}"[:200])
    with open(out_path, "a") as f:
        f.write(json.dumps(row) + chr(10))
    print(case, row.get("components"), row.get("differ"), row.get("rounding_only"), flush=True)
