"""Kernel that wrote results/brightness_healthy.json and results/brightness_ms.json (Kaggle, processor only, December 23, 2026,
after all results). Two descriptive questions: (1) how bright on FLAIR each FLAMeS component of a healthy adult younger than 50 and
each expert-marked lesion of MSLesSeg is, against the white matter of the same scan that no component touches; (2) the pattern when
each component counts in one region only, for the five tools. Nothing is segmented again: it reads the maps that the study stored,
the public FLAIR images, and the public MSLesSeg archive, each checked against its checksum.
Three lines are put in front of this file when it is sent: SANOS (the 147 scans with address and checksum, from the work lists),
EM (the 53 people of MSLesSeg), and CODIGO (decide_person.py and regions.py, unchanged, as text). The file is the one that ran, so
its names are in Spanish: bajar, download; abrir, open; describir, describe; una_region, one region; sano, healthy; em, MS; caso,
case; grupo, group; comp, components; limpio, unmarked white matter; cerca, nearby; tal_cual, as produced; una_pv and una_jc,
periventricular or juxtacortical only; dobles, components in both regions; percentil, percentile. In the two result files these
names are in English.
"""
import glob, gzip, hashlib, io, json, os, re, shutil, sys, tarfile, time, traceback, urllib.request, zipfile
from multiprocessing import Pool
from pathlib import Path
T0 = time.time(); OUT, W = Path("/kaggle/working"), Path("/tmp/w"); W.mkdir(parents=True, exist_ok=True)
def log(*x): print(f"[{(time.time() - T0) / 60:6.1f} min]", *x, flush=True)
import numpy as np, nibabel as nib
from scipy import ndimage
from scipy.spatial import cKDTree
C = W / "code"; C.mkdir(exist_ok=True)
for n, t in CODIGO.items(): (C / n).write_text(t)
sys.path.insert(0, str(C))
from decide_person import LESION_LABEL, on_grid, same_grid
from regions import TOUCHING, LATERAL_VENTRICLES, CEREBRAL_CORTEX, INFRATENTORIAL, components, extent_mm
def bajar(url, dst):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-research"}), timeout=180) as r, open(dst, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            return dst
        except Exception as e: time.sleep(8 * (i + 1))
    raise IOError(url)
MASKS = {"FLAMeS": "flames.nii.gz", "LST-AI": "lstai.nii.gz", "MindGlide": "mindglide.nii.gz", "WMH-SynthSeg": "wmhsynthseg.nii.gz", "SAMSEG": "samseg_on_flair.nii.gz"}
def abrir(b): return nib.Nifti1Image.from_bytes(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
def describir(mask, anatomy, affine, x):
    """La misma geometria de positions.py (region y zona) y, ademas, el brillo de cada componente de 3 mm o mas."""
    sides = tuple(float(v) for v in np.sqrt((affine[:3, :3] ** 2).sum(0))); world = lambda ijk: (affine[:3, :3] @ ijk.T).T + affine[:3, 3]
    near_v = ndimage.binary_dilation(np.isin(anatomy, LATERAL_VENTRICLES), TOUCHING, 1); near_c = ndimage.binary_dilation(np.isin(anatomy, CEREBRAL_CORTEX), TOUCHING, 1); infra = np.isin(anatomy, INFRATENTORIAL)
    vent = {}
    for lab in (4, 43):
        pts = world(np.argwhere(anatomy == lab).astype(float))
        if len(pts) >= 50: vent[lab] = (cKDTree(pts), np.percentile(pts[:, 1], 1), np.percentile(pts[:, 1], 99))
    limpio = np.isin(anatomy, (2, 41)) & (x > 0) & ~(ndimage.distance_transform_edt(~mask, sampling=sides) <= 2 if mask.any() else np.zeros(mask.shape, bool))
    glob_ = np.sort(x[limpio]); labelled, _ = ndimage.label(mask, TOUCHING); out = []; g = np.ceil(11 / np.array(sides)).astype(int)
    for number, box in enumerate(ndimage.find_objects(labelled), start=1):
        inside = labelled[box] == number; vox = np.argwhere(inside); ext = extent_mm(vox, sides)
        if ext < 3 - 1e-6: continue
        regions = []
        if infra[box][inside].mean() >= 0.5: regions.append("IT")
        else:
            if near_v[box][inside].any(): regions.append("PV")
            if near_c[box][inside].any(): regions.append("JC")
        pts = world((vox + [s.start for s in box]).astype(float)); c = pts.mean(0); best = None
        for lab, (tree, y_post, y_ant) in vent.items():
            d = float(tree.query(pts[:: max(1, len(pts) // 400)])[0].min())
            if best is None or d < best[0]: best = (d, (c[1] - y_post) / (y_ant - y_post))
        d, t = best if best else (99.0, 0.5); zone = "cap" if t >= 0.85 and d <= 5 else "posterior" if t <= 0.30 and d <= 12 else "other"
        b2 = tuple(slice(max(s.start - k, 0), s.stop + k) for s, k in zip(box, g)); yo = labelled[b2] == number
        cerca = limpio[b2] & (ndimage.distance_transform_edt(~yo, sampling=sides) <= 10); m = float(np.median(x[box][inside])); r = x[b2][cerca]
        f = {"extent_mm": round(float(ext), 2), "volume_mm3": round(len(vox) * float(np.prod(sides)), 1), "regions": regions, "zone": zone, "n_ref": int(r.size)}
        if r.size >= 50:
            q = float(np.median(r)); s = 1.4826 * float(np.median(np.abs(r - q))); f.update(ratio=round(m / q, 4), z=round((m - q) / s, 2) if s > 0 else None)
        f["percentil"] = round(100 * float(np.searchsorted(glob_, m)) / max(1, glob_.size), 2); out.append(f)
    return out
def una_region(im, lab, fl, tool):
    data = np.asanyarray(im.dataobj); mask = data == LESION_LABEL[tool]
    if tool == "SAMSEG" or not same_grid(im, fl): mask = on_grid(nib.Nifti1Image(mask.astype(np.uint8), im.affine), fl) == 1
    sides = tuple(float(v) for v in np.sqrt((fl.affine[:3, :3] ** 2).sum(0))); k = [c for c in components(mask, lab, sides) if c["extent_mm"] >= 3 - 1e-6]
    pv = [("PV" if "PV" in c["regions"] else next(iter(c["regions"]))) for c in k if c["regions"]]; jc = [("JC" if "JC" in c["regions"] else next(iter(c["regions"]))) for c in k if c["regions"]]
    return {"tal_cual": int(len(set().union(*[c["regions"] for c in k])) >= 2) if k else 0, "una_pv": int(len(set(pv)) >= 2), "una_jc": int(len(set(jc)) >= 2), "dobles": sum({"PV", "JC"} <= c["regions"] for c in k), "n": len(k)}
def sano(a):
    caso, url, ck = a
    try:
        f = bajar(url, W / f"{caso}.nii.gz"); k, val = ck.split(":"); assert hashlib.new(k, open(f, "rb").read()).hexdigest() == val, "suma"
        d = {}
        with tarfile.open(W / "m" / f"{caso}.tgz") as q:
            for x in q.getmembers():
                n = Path(x.name).name
                if n in MASKS.values() or n == "labels_on_flair.nii.gz": d[n] = q.extractfile(x).read()
        fl = nib.load(str(f)); lab = abrir(d["labels_on_flair.nii.gz"]); L = np.asanyarray(lab.dataobj); L = L if same_grid(lab, fl) else on_grid(lab, fl)
        x = np.asanyarray(fl.dataobj).astype(np.float32); fm = np.asanyarray(abrir(d["flames.nii.gz"]).dataobj) == 1
        r = {"caso": caso, "grupo": caso.split("_")[0], "comp": describir(fm, L, fl.affine, x), "una": {t: una_region(abrir(d[n]), L, fl, t) for t, n in MASKS.items()}}
        os.remove(f); return r
    except Exception: return {"caso": caso, "error": traceback.format_exc()[-600:]}
def em(p):
    try:
        z = zipfile.ZipFile(W / "ms.zip"); d = {}
        for kind in ("FLAIR", "MASK"):
            h = [n for n in z.namelist() if re.search(rf"(^|/){p}_T1_{kind}\.nii(\.gz)?$", n)]; assert len(h) == 1, (p, kind, h); d[kind] = abrir(z.read(h[0]))
        fl, gt = d["FLAIR"], d["MASK"]; lab = abrir((W / "m" / f"{p}.lab").read_bytes()); L = np.asanyarray(lab.dataobj); L = L if same_grid(lab, fl) else on_grid(lab, fl)
        x = np.squeeze(np.asanyarray(fl.dataobj)).astype(np.float32); m = np.squeeze(np.asanyarray(gt.dataobj)) > 0
        return {"caso": p, "grupo": "EM_experto", "comp": describir(m, L, fl.affine, x)}
    except Exception: return {"caso": p, "error": traceback.format_exc()[-600:]}
(W / "m").mkdir(exist_ok=True); quiero = {f"p1run/main-1/masks/{c}.tgz": f"{c}.tgz" for c in SANOS} | {f"p1run/extra-1/out/mslesseg/mslesseg_{p}_T1_labels_on_flair.nii.gz": f"{p}.lab" for p in EM}
with tarfile.open(next(iter(glob.glob("/kaggle/input/**/mstool-archive-msr-01.tar.bin", recursive=True)))) as t:
    for m in t:
        n = m.name.lstrip("./")
        if n in quiero: (W / "m" / quiero.pop(n)).write_bytes(t.extractfile(m).read())
log("mapas listos; faltan", sorted(quiero)[:4], len(quiero))
bajar("https://ndownloader.figshare.com/files/52771814", W / "ms.zip"); assert hashlib.md5(open(W / "ms.zip", "rb").read()).hexdigest() == "cb30cfb13b0981443c300a5e51dd91cd"
if __name__ == "__main__":
    res = []
    with Pool(4) as p:
        for r in p.imap_unordered(em, EM): res.append(r)
        log("EM", len(res), "errores", sum("error" in r for r in res)); json.dump(res, open(OUT / "brillo_em.json", "w"))
        res = []
        for r in p.imap_unordered(sano, [(c, *v) for c, v in SANOS.items()]):
            res.append(r)
            if len(res) % 15 == 0: log(len(res), "sanos; errores", sum("error" in q for q in res)); json.dump(res, open(OUT / "brillo_sanos.json", "w"))
        json.dump(res, open(OUT / "brillo_sanos.json", "w"))
    for r in res:
        if "error" in r: log(r)
    log("FIN", len(res))
