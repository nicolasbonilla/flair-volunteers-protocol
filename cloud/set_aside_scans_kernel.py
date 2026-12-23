"""Kernel that wrote results/set_aside_rows.json and results/ventricle_volumes.json (Kaggle, processor only, December 23, 2026, after all results).
The 18 scans that the registration check set aside: the study's decision as if they had not been set aside, the volume of their ventricles, and
a montage with the region outlines. Nothing is segmented again: it reads the maps that the study stored and the public FLAIR images.
Two lines are put in front of this file when it is sent: LISTA (the 18 scans with address and checksum, from the work lists) and CODIGO
(decide_person.py and regions.py, unchanged, as text). The file is the one that ran, so its names are in Spanish: bajar, download; abrir, open;
filas, rows; guard, kept maps; caso, scan; dec, decisions; razon, ratio; ventriculos, ventricles; cerebro, brain; tiras, strips; cortes, slices.
In the two result files the keys were renamed to scan, ratio, ventricles_ml, and brain_ml."""
import csv, glob, gzip, hashlib, io, json, os, shutil, sys, tarfile, time, traceback, urllib.request
from pathlib import Path
T0 = time.time(); OUT, W = Path("/kaggle/working"), Path("/tmp/w"); W.mkdir(parents=True, exist_ok=True)
def log(*x): print(f"[{(time.time() - T0) / 60:6.1f} min]", *x, flush=True)
import numpy as np, nibabel as nib, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
C = W / "code"; C.mkdir(exist_ok=True)
for n, t in CODIGO.items(): (C / n).write_text(t)
sys.path.insert(0, str(C)); import decide_person as dp
def bajar(url, dst):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-research"}), timeout=180) as r, open(dst, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            return dst
        except Exception as e: log("reintento", url[-60:], e); time.sleep(8 * (i + 1))
    raise IOError(url)
MASKS = {"FLAMeS": "flames.nii.gz", "LST-AI": "lstai.nii.gz", "MindGlide": "mindglide.nii.gz", "WMH-SynthSeg": "wmhsynthseg.nii.gz", "SAMSEG": "samseg_on_flair.nii.gz"}
def abrir(b): return nib.Nifti1Image.from_bytes(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
filas, guard = [], {}
print(glob.glob("/kaggle/input/**/*", recursive=True)[:12])
for tar in sorted(glob.glob("/kaggle/input/**/mstool-archive-msr-0*.tar.bin", recursive=True)):
    with tarfile.open(tar) as t:
        for m in t:
            n = m.name.lstrip("./")
            if not (n.startswith(("p1run/main-1/masks/", "p1run/pan-1/masks/")) and n.endswith(".tgz")): continue
            caso = Path(n).stem
            try:
                with tarfile.open(fileobj=io.BytesIO(t.extractfile(m).read())) as q:
                    d = {Path(x.name).name: q.extractfile(x).read() for x in q.getmembers() if x.isfile() and (caso in LISTA or Path(x.name).name == "labels_on_flair.nii.gz")}
                im = abrir(d["labels_on_flair.nii.gz"]); a = np.asanyarray(im.dataobj); v = float(np.prod(im.header.get_zooms()[:3])) / 1000
                filas.append({"caso": caso, "ventriculos_ml": round(float(np.isin(a, (4, 43)).sum()) * v, 2), "cerebro_ml": round(float((a > 0).sum()) * v, 1)})
                if caso in LISTA: guard[caso] = d
            except Exception as e: log("fallo", caso, e)
    log(tar, len(filas))
json.dump(filas, open(OUT / "ventriculos.json", "w")); log("leidos", len(filas), "guardados", len(guard), "faltan", sorted(set(LISTA) - set(guard)))
dec, tiras = [], []
for caso, (url, ck) in LISTA.items():
    if caso not in guard: continue
    f = bajar(url, W / f"{caso}.nii.gz"); k, val = ck.split(":"); assert hashlib.new(k, open(f, "rb").read()).hexdigest() == val, caso
    fl = nib.load(str(f)); lab = abrir(guard[caso]["labels_on_flair.nii.gz"]); x = np.asanyarray(fl.dataobj).astype(np.float32); l = np.asanyarray(lab.dataobj)
    wm, ve = x[np.isin(l, (2, 41))], x[np.isin(l, (4, 43))]; r = float(np.median(ve) / np.median(wm))
    for t, n in MASKS.items():
        try: y = {q: (int(z) if isinstance(z, (bool, np.bool_)) else z) for q, z in dp.person(fl, lab, abrir(guard[caso][n]), t).items()}
        except Exception as e: y = {"error": str(e)[:200]}
        dec.append({"caso": caso, "tool": t, "razon": round(r, 3), "ventriculos_ml": round(ve.size * float(np.prod(fl.header.get_zooms()[:3])) / 1000, 2), **y})
    c = nib.as_closest_canonical(fl); L = nib.as_closest_canonical(nib.Nifti1Image(l.astype(np.int16), fl.affine)); X, l2 = np.asanyarray(c.dataobj).astype(np.float32), np.asanyarray(L.dataobj)
    z = c.header.get_zooms()[:3]; bx = np.argwhere(l2 > 0); a0, a1 = np.maximum(bx.min(0) - 5, 0), bx.max(0) + 6
    ar = np.isin(l2, (4, 43)).sum((0, 1)); k0 = int(ar.argmax()); g = int(round(9 / z[2]))
    tiras.append((caso, r, [(X[a0[0]:a1[0], a0[1]:a1[1], k], l2[a0[0]:a1[0], a0[1]:a1[1], k]) for k in (k0 - g, k0, k0 + g)], z, np.percentile(X[l2 > 0], (1, 99.5))))
json.dump(dec, open(OUT / "decisiones_apartadas.json", "w"), indent=0); log("decisiones", len(dec))
for h in range(0, len(tiras), 6):
    p = tiras[h:h + 6]; fig, ax = plt.subplots(len(p), 6, figsize=(15, 3.1 * len(p)), facecolor="black", squeeze=False)
    for i, (caso, r, cortes, z, (lo, hi)) in enumerate(p):
        for j, (im, la) in enumerate(cortes):
            for q in (0, 1):
                A = ax[i, 2 * j + q]; A.imshow(im.T, cmap="gray", vmin=lo, vmax=hi, origin="lower", aspect=z[1] / z[0]); A.axis("off")
                if q:
                    for et, co in (((4, 43), "#4FA3FF"), ((3, 42), "#37C978")):
                        b = np.isin(la, et).T.astype(float)
                        if b.any(): A.contour(b, [.5], colors=co, linewidths=.7)
        ax[i, 0].set_title(f"{caso}  razon {r:.2f}", color="white", fontsize=9, loc="left")
    fig.subplots_adjust(0, 0, 1, .97, .01, .08); fig.savefig(OUT / f"apartadas_{h // 6}.png", dpi=72, facecolor="black"); plt.close(fig)
log("FIN")
