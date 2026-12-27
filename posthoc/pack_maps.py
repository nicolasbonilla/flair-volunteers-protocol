"""Packs the maps of the study in healthy people for publication: for each scan, the label map of every tool, the anatomical regions, and the alignment.

What it changes  every map is stored as 8-bit integers; the headers keep only the geometry; the labels of SAMSEG outside the brain (skull, other tissue, fluid in the eyes) become 0,
                 so that no file holds the outline of a head.
What it checks   every decision is taken again from the packed files with the frozen programs of the study (code/decide_person.py, code/regions.py) and compared, field by field, with the stored row.
Usage: python pack_maps.py <folder[,folder...] with one .tgz per scan> <stored decisions[,more]: decisions.csv or rows .jsonl> <plan.json: {"maps_Leipzig": [scan, ...], ...}> <out folder> [processes]
Writes one .tar per group, scans.csv (checksums of the two input images of each scan), decisions_again.csv, and SHA256SUMS."""
import csv, gzip, hashlib, io, json, sys, tarfile
from multiprocessing import Pool
from pathlib import Path

import nibabel as nib
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "code"))
from decide_person import person  # noqa: E402

TOOLS = {"flames.nii.gz": "FLAMeS", "lstai.nii.gz": "LST-AI", "mindglide.nii.gz": "MindGlide", "wmhsynthseg.nii.gz": "WMH-SynthSeg", "samseg_on_flair.nii.gz": "SAMSEG"}
REGIONS = "labels_on_flair.nii.gz"
OUTSIDE = (165, 258, 259)                                              # labels of SAMSEG that are not brain
GEOMETRY = ("pixdim", "xyzt_units", "qform_code", "sform_code", "quatern_b", "quatern_c", "quatern_d", "qoffset_x", "qoffset_y", "qoffset_z", "srow_x", "srow_y", "srow_z")
FIELDS = ("pattern", "pattern_volume_rule", "pattern_generous_size", "pattern_any_size", "pattern_separate", "pattern_one_voxel_gap", "PV", "JC", "IT", "components", "components_3mm")


def clean(raw, samseg=False):
    """The same labels on the same grid, without anything else. Any label that would be lost stops the program."""
    old = nib.Nifti1Image.from_bytes(gzip.decompress(raw)); data = np.asanyarray(old.dataobj)
    if data.ndim != 3 or not np.isfinite(data).all() or not (data == np.rint(data)).all() or data.min() < 0: raise ValueError("a 3D map of whole labels was expected")
    data = np.rint(data).astype(np.int32)
    if samseg: data[np.isin(data, OUTSIDE)] = 0
    if data.max() > 255: raise ValueError(f"label {data.max()} does not fit")
    h = nib.Nifti1Header(); h.set_data_shape(data.shape); h.set_data_dtype(np.uint8)
    for k in GEOMETRY: h[k] = old.header[k]
    h["magic"], h["vox_offset"], h["scl_slope"], h["scl_inter"] = b"n+1", 352, 1, 0
    plain = h.binaryblock + bytes(4) + data.astype(np.uint8).tobytes(order="F"); new = nib.Nifti1Image.from_bytes(plain)
    if not np.array_equal(new.affine, old.affine) or not np.array_equal(np.asanyarray(new.dataobj), data): raise ValueError("the packed map is not the same")
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", compresslevel=9, fileobj=out, mtime=0) as z: z.write(plain)
    return out.getvalue(), new


def one(job):
    """One scan: its packed files, its line of scans.csv, and one line of comparison per tool."""
    scan, archives, stored = job; parts = {}
    for a in archives:
        with tarfile.open(a) as t:
            for m in t.getmembers():
                n = Path(m.name).name
                if m.isfile() and n not in parts: parts[n] = t.extractfile(m).read()
    files, again, regions = {}, [], None
    if REGIONS in parts: files["regions.nii.gz"], regions = clean(parts[REGIONS])
    if "flair_to_t1.lta" in parts: files["flair_to_t1.lta"] = parts["flair_to_t1.lta"]
    for name, tool in TOOLS.items():
        if name not in parts: continue
        files[f"{tool}.nii.gz"], image = clean(parts[name], tool == "SAMSEG"); row = stored.get(tool)
        if row is None or regions is None: result = "no stored decision" if row is None else "no stored regions"
        elif row["status"] != "ok": result = "set aside by the study"
        else:
            mine = person(regions, regions, image, tool)
            wrong = [k for k in FIELDS if int(mine[k]) != int(row[k])] + (["volume_ml"] if abs(mine["volume_ml"] - float(row["volume_ml"])) > 6e-4 else [])
            result = "same" if not wrong else "different: " + " ".join(wrong)
        again.append((scan, tool, result))
    sums = [l.split()[0] for l in parts.get("inputs.sha256", b"").decode().splitlines() if l.strip()]
    return scan, files, sums, again


def rows(names):
    out = {}
    for n in names.split(","):
        if n.endswith(".csv"):
            for r in csv.DictReader(open(n, encoding="utf-8")): out.setdefault(f"{r['cohort']}_{r['person']}_v{r['visit']}", {})[r["tool"]] = r
        else:
            for r in map(json.loads, open(n, encoding="utf-8")): out.setdefault(r["scan"], {})[r["tool"]] = r
    return out


def main(folders, stored, plan, out, processes=4):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); stored = rows(stored); plan = json.loads(Path(plan).read_text(encoding="utf-8")); where = {}
    for f in folders.split(","):
        for a in sorted(Path(f).rglob("*.tgz")): where.setdefault(a.stem, []).append(str(a))
    lost = [s for v in plan.values() for s in v if s not in where]
    if lost: raise SystemExit(f"no maps for {lost[:10]} ({len(lost)})")
    inputs, again, sums = [], [], []
    for group, scans in plan.items():
        tar = out / f"{group}.tar"
        with Pool(processes) as pool, tarfile.open(tar, "w", format=tarfile.PAX_FORMAT) as t:
            for scan, files, two, lines in pool.imap(one, [(s, where[s], stored.get(s, {})) for s in sorted(scans)]):
                for n in sorted(files):
                    m = tarfile.TarInfo(f"{group}/{scan}/{n}"); m.size, m.mtime, m.mode = len(files[n]), 0, 0o644; t.addfile(m, io.BytesIO(files[n]))
                inputs.append((scan, group, *(two + ["", ""])[:2])); again += lines
        h = hashlib.sha256()
        with open(tar, "rb") as f:
            while b := f.read(1 << 22): h.update(b)
        sums.append(f"{h.hexdigest()} *{tar.name}\n"); print(group, len(scans), "scans,", round(tar.stat().st_size / 1e6), "MB", flush=True)
    for name, head, lines in (("scans.csv", ("scan", "group", "flair_sha256", "t1_sha256"), inputs), ("decisions_again.csv", ("scan", "tool", "decision_from_the_packed_map"), again)):
        with open(out / name, "w", encoding="utf-8", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(head); w.writerows(lines)
        sums.append(f"{hashlib.sha256((out / name).read_bytes()).hexdigest()} *{name}\n")
    (out / "SHA256SUMS").write_text("".join(sums), encoding="utf-8", newline="\n"); count = {}
    for _, tool, r in again: count[tool, r.split(":")[0]] = count.get((tool, r.split(":")[0]), 0) + 1
    print("decisions taken again:", {f"{a}, {b}": n for (a, b), n in sorted(count.items())}); return [x for x in again if x[2].startswith("different")]


if __name__ == "__main__":
    other = main(*sys.argv[1:5], *(int(x) for x in sys.argv[5:6])); print("different:", len(other)); [print(*x) for x in other[:40]]
