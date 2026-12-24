"""Kernel that prepares the images of the region check (posthoc/REGION_CHECK_PLAN.md). Kaggle, processor only, December 24, 2026.

For each person it reads the FLAMeS map, the anatomical map and the alignment that the study stored, and the public FLAIR and T1-weighted images, each checked
against its checksum. It finds the marks of at least 3 mm with the code of the study, stops if their size or regions differ from those already published in
results/brightness_healthy.json, and writes one file per person, named with a random code, with: the FLAIR image and the T1-weighted image on the FLAIR grid (8 bits,
cut to the brain, right-left, back-front, and bottom-top) and the voxels of every mark. No region, site, or name goes into those files.
Four lines are put in front of this file when it is sent: LIST (scan, code, block, addresses, checksums), PRACTICE (six scans of people aged 50 or older),
STUDY (the published marks), and CODE (decide_person.py and regions.py, unchanged, as text).
"""
import glob, gzip, hashlib, json, os, random, re, shutil, sys, tarfile, time, traceback, urllib.request
from multiprocessing import Pool
from pathlib import Path
T0 = time.time(); OUT, W = Path("/kaggle/working"), Path("/tmp/w"); (W / "m").mkdir(parents=True, exist_ok=True); (W / "out").mkdir(exist_ok=True)
def log(*x): print(f"[{(time.time() - T0) / 60:6.1f} min]", *x, flush=True)
import nibabel as nib, numpy as np
from scipy import ndimage
(W / "code").mkdir(exist_ok=True)
for name, text in CODE.items(): (W / "code" / name).write_text(text)
sys.path.insert(0, str(W / "code"))
from decide_person import on_grid, same_grid
from regions import CEREBRAL_CORTEX, EPS, INFRATENTORIAL, LATERAL_VENTRICLES, MIN_EXTENT_MM, TOUCHING, extent_mm


def download(url, checksum, dst):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-research"}), timeout=180) as r, open(dst, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            break
        except Exception: time.sleep(8 * (i + 1))
    kind, value = checksum.split(":")
    assert hashlib.new(kind, open(dst, "rb").read()).hexdigest() == value, f"checksum {url}"
    return nib.load(str(dst))


def unpack(raw): return nib.Nifti1Image.from_bytes(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)


def voxel_to_voxel(text, flair_shape, t1_shape):
    """The matrix of mri_coreg from FLAIR voxels to T1w voxels; it stops if the file is of another kind or of other images."""
    assert re.search(r"type\s*=\s*0", text), "not a voxel-to-voxel file"
    volumes = [tuple(int(v) for v in m.split()) for m in re.findall(r"volume = ([\d ]+)", text)]
    assert volumes == [tuple(flair_shape), tuple(t1_shape)], (volumes, flair_shape, t1_shape)
    rows = text.split("1 4 4\n")[1].splitlines()[:4]
    return np.array([[float(v) for v in r.split()] for r in rows])


def marks_of(mask, anatomy, sides):
    """The marks of at least 3 mm, in the order of brightness_healthy.json, with the regions of the study (code/regions.py)."""
    near = {k: ndimage.binary_dilation(np.isin(anatomy, v), TOUCHING, 1) for k, v in (("PV", LATERAL_VENTRICLES), ("JC", CEREBRAL_CORTEX))}
    infra = np.isin(anatomy, INFRATENTORIAL); labelled, _ = ndimage.label(mask, TOUCHING); out = []
    for number, box in enumerate(ndimage.find_objects(labelled), start=1):
        inside = labelled[box] == number; voxels = np.argwhere(inside); size = extent_mm(voxels, sides)
        if size < MIN_EXTENT_MM - EPS: continue
        regions = ["IT"] if infra[box][inside].mean() >= 0.5 else [k for k in ("PV", "JC") if near[k][box][inside].any()]
        out.append({"extent_mm": round(float(size), 2), "volume_mm3": round(len(voxels) * float(np.prod(sides)), 1), "regions": regions, "voxels": voxels + [s.start for s in box]})
    return out


def to_8_bits(x, low, high): return np.round(np.clip((x - low) / (high - low), 0, 1) * 255).astype(np.uint8)


def one(a):
    scan, (code, block, flair_url, t1_url, flair_sum, t1_sum) = a
    try:
        fl, t1 = download(flair_url, flair_sum, W / f"{code}_f.nii.gz"), download(t1_url, t1_sum, W / f"{code}_t.nii.gz")
        with tarfile.open(W / "m" / f"{scan}.tgz") as q: d = {Path(x.name).name: q.extractfile(x).read() for x in q.getmembers() if x.isfile()}
        x = np.squeeze(np.asanyarray(fl.dataobj)).astype(np.float32); y = np.squeeze(np.asanyarray(t1.dataobj)).astype(np.float32)
        lab = unpack(d["labels_on_flair.nii.gz"]); L = np.asanyarray(lab.dataobj) if same_grid(lab, fl) else on_grid(lab, fl)
        mask = np.asanyarray(unpack(d["flames.nii.gz"]).dataobj) == 1; sides = tuple(float(v) for v in np.sqrt((fl.affine[:3, :3] ** 2).sum(0)))
        marks = marks_of(mask, L, sides)
        if scan in STUDY:
            now = [[m["extent_mm"], m["volume_mm3"], sorted(m["regions"])] for m in marks]
            assert now == [[a, b, sorted(c)] for a, b, c in STUDY[scan]], f"other marks: {now} {STUDY[scan]}"
        # both images on the FLAIR grid, turned to right-left, back-front, bottom-top, and cut to the brain with 8 mm around it
        turn = nib.io_orientation(fl.affine); X, G = nib.apply_orientation(x, turn), nib.apply_orientation(L, turn); side = [sides[int(np.where(turn[:, 0] == k)[0][0])] for k in range(3)]
        box = np.argwhere(G > 0); margin = np.ceil(8 / np.array(side)).astype(int); a0, a1 = np.maximum(box.min(0) - margin, 0), np.minimum(box.max(0) + margin + 1, G.shape)
        cut = tuple(slice(i, j) for i, j in zip(a0, a1)); X, G = X[cut], G[cut]
        back = nib.orientations.inv_ornt_aff(turn, x.shape); M = voxel_to_voxel(d["flair_to_t1.lta"].decode(), x.shape, y.shape) @ back
        Y = np.empty(X.shape, np.float32); ij = np.indices(X.shape[:2]).reshape(2, -1) + a0[:2, None]
        for k in range(X.shape[2]):
            p = M[:3, :2] @ ij + M[:3, 2:3] * (k + a0[2]) + M[:3, 3:]; Y[:, :, k] = ndimage.map_coordinates(y, p, order=1, mode="constant", cval=0).reshape(X.shape[:2])
        level = {n: [float(np.median(v[np.isin(G, w)])) for w in ((4, 43), CEREBRAL_CORTEX, (2, 41))] for n, v in (("flair", X), ("t1", Y))}          # ventricle, cortex, white matter
        fmin, fmax = min(0.0, float(np.percentile(X, 0.1))), max(2.4 * level["flair"][2], float(np.percentile(X[G > 0], 99.9))); tmin, tmax = float(np.percentile(Y, 0.1)), float(np.percentile(Y[G > 0], 99.9)) * 1.05
        forward = np.linalg.inv(back); vox = [np.c_[np.full(len(m["voxels"]), i), np.round(m["voxels"] @ forward[:3, :3].T + forward[:3, 3]).astype(int) - a0] for i, m in enumerate(marks)]
        vox = np.concatenate(vox).astype(np.int16); assert (vox[:, 1:] >= 0).all() and (vox[:, 1:] < X.shape).all(), "a mark outside the cut"
        original = np.sort(x[tuple(np.concatenate([m["voxels"] for m in marks]).T)]); assert np.array_equal(original, np.sort(X[tuple(vox[:, 1:].T)])), "turned the wrong way"
        f = W / "out" / f"{code}.npz"
        np.savez_compressed(f, flair=to_8_bits(X, fmin, fmax), t1=to_8_bits(Y, tmin, tmax), marks=vox, sides=np.array(side, np.float32),
                            flair_levels=np.round((np.array(level["flair"]) - fmin) / (fmax - fmin) * 255).astype(np.int16), t1_levels=np.round((np.array(level["t1"]) - tmin) / (tmax - tmin) * 255).astype(np.int16))
        for e in ("f", "t"): os.remove(W / f"{code}_{e}.nii.gz")
        return {"scan": scan, "code": code, "block": block, "marks": len(marks), "regions": [m["regions"] for m in marks], "shape": list(X.shape), "sides": [round(s, 3) for s in side],
                "flair_ventricle_to_white_matter": round(level["flair"][0] / level["flair"][2], 3), "t1_ventricle_to_white_matter": round(level["t1"][0] / level["t1"][2], 3),
                "t1_cortex_to_white_matter": round(level["t1"][1] / level["t1"][2], 3), "bytes": f.stat().st_size, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    except Exception: return {"scan": scan, "code": code, "block": block, "error": traceback.format_exc()[-900:]}


want = {f"{s}.tgz" for s in (*LIST, *PRACTICE)}
for t in sorted(glob.glob("/kaggle/input/**/mstool-archive-msr-0*.tar.bin", recursive=True)):
    with tarfile.open(t) as q:
        for m in q:
            n = m.name.lstrip("./")
            if n.startswith("p1run/main-1/masks/") and Path(n).name in want: (W / "m" / Path(n).name).write_bytes(q.extractfile(m).read()); want.discard(Path(n).name)
log("maps read; missing", sorted(want))
if __name__ == "__main__":
    rows = []
    with Pool(4) as pool, open(OUT / "rows.jsonl", "w") as f:
        for r in pool.imap_unordered(one, [*PRACTICE.items(), *sorted(LIST.items(), key=lambda v: v[1][1])]):
            rows.append(r); f.write(json.dumps(r) + "\n"); f.flush()
            if "error" in r: log(r)
            if len(rows) % 15 == 0: log(len(rows), "done; errors", sum("error" in q for q in rows), "MB", round(sum(q.get("bytes", 0) for q in rows) / 1e6))
    rng = random.Random(20261224); pool_, practice = [(r["code"], i, r["regions"][i]) for r in sorted((r for r in rows if r["block"] == 0 and "error" not in r), key=lambda r: r["scan"]) for i in range(r["marks"])], []
    for kind in (["PV"], ["JC"], [], ["PV", "JC"], ["IT"], ["PV"]):          # one mark of each kind, if there is one, so that every key is tried
        left = [p for p in pool_ if p not in practice]; same = [p for p in left if sorted(p[2]) == sorted(kind)] or left; practice.append(rng.choice(same))
    rng.shuffle(practice); json.dump([{"code": c, "mark": i} for c, i, _ in practice], open(OUT / "practice.json", "w"))
    for b in range(9):
        use = {c for c, _, _ in practice} if b == 0 else {r["code"] for r in rows if r["block"] == b and "error" not in r}
        with tarfile.open(OUT / f"block{b}.tar", "w") as t:
            for c in sorted(use): t.add(W / "out" / f"{c}.npz", arcname=f"{c}.npz")
    log("END", len(rows), "errors", sum("error" in r for r in rows))
