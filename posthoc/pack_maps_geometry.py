"""Second look at the decisions that pack_maps.py did not repeat exactly: they are taken again with the geometry of the FLAIR image itself.

WMH-SynthSeg draws on its own 1-mm grid, and the study brings its lesions to the grid of the image with nearest neighbour. Where the centre of a voxel of the image falls exactly
between two voxels of that grid, the last decimals of the stored geometry decide which one is taken. pack_maps.py uses the geometry of regions.nii.gz; the study used that of the image.
Only the first 4 KB of each image are read (its header), from the address in worklists/.
Usage: python pack_maps_geometry.py <packed folder with decisions_again.csv> <stored decisions[,more]: the same as in pack_maps.py> [processes]
Rewrites in decisions_again.csv the lines that began with "different", with the two values of each field that depends on the geometry, and updates SHA256SUMS."""
import csv, gzip, hashlib, io, sys, tarfile, urllib.request, zlib
from multiprocessing import Pool
from pathlib import Path

import nibabel as nib
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "code")]
from decide_person import person  # noqa: E402
from pack_maps import FIELDS, rows  # noqa: E402

NOTE = "same with the geometry of the FLAIR image; with that of regions.nii.gz, "


def geometry(url):
    """An empty image with the grid and the position of the FLAIR image."""
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-4095"}), timeout=60).read()
    h = nib.Nifti1Header.from_fileobj(io.BytesIO(zlib.decompressobj(31).decompress(raw)[:348]), check=False)
    return nib.Nifti1Image(np.zeros(h.get_data_shape()[:3], np.uint8), h.get_best_affine())


def one(job):
    scan, tool, tar, url, row = job; like = geometry(url)
    with tarfile.open(tar) as t: regions, lesions = (nib.Nifti1Image.from_bytes(gzip.decompress(t.extractfile(f"{Path(tar).stem}/{scan}/{n}.nii.gz").read())) for n in ("regions", tool))
    def other(m): return [k for k in FIELDS if int(m[k]) != int(row[k])] + (["volume_ml"] if abs(m["volume_ml"] - float(row["volume_ml"])) > 6e-4 else [])
    here = person(regions, regions, lesions, tool); note = ", ".join(f"{k} {here[k]:.3f} and not {float(row[k]):.3f}" if k == "volume_ml" else f"{k} {int(here[k])} and not {int(row[k])}" for k in other(here))
    return scan, tool, other(person(like, regions, lesions, tool)), note, float(np.abs(like.affine - regions.affine).max())


def main(folder, stored, processes=3):
    folder, stored, url = Path(folder), rows(stored), {}
    for f in sorted((HERE.parent / "worklists").glob("*.tsv")):
        for c in (l.rstrip("\n").split("\t") for l in open(f, encoding="utf-8") if not l.startswith("#")): url.setdefault(c[0], c[1])
    group = {r["scan"]: r["group"] for r in csv.DictReader(open(folder / "scans.csv", encoding="utf-8"))}; lines = list(csv.DictReader(open(folder / "decisions_again.csv", encoding="utf-8")))
    jobs = [(r["scan"], r["tool"], str(folder / f"{group[r['scan']]}.tar"), url[r["scan"]], stored[r["scan"]][r["tool"]]) for r in lines if r["decision_from_the_packed_map"].startswith("different")]
    with Pool(processes) as pool: again = {(s, t): (wrong, note, gap) for s, t, wrong, note, gap in pool.imap_unordered(one, jobs)}
    print(len(again), "decisions taken again;", sum(not v[0] for v in again.values()), "the same; the two geometries differ by at most %.0e mm" % max([v[2] for v in again.values()], default=0)); [print("STILL DIFFERENT", *k, *v[0]) for k, v in again.items() if v[0]]
    for r in lines:
        k = r["scan"], r["tool"]
        if k in again and not again[k][0]: r["decision_from_the_packed_map"] = NOTE + again[k][1]
    with open(folder / "decisions_again.csv", "w", encoding="utf-8", newline="") as f: w = csv.DictWriter(f, list(lines[0]), lineterminator="\n"); w.writeheader(); w.writerows(lines)
    sums = [l for l in (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines(True) if not l.endswith("*decisions_again.csv\n")]
    (folder / "SHA256SUMS").write_text("".join(sums) + f"{hashlib.sha256((folder / 'decisions_again.csv').read_bytes()).hexdigest()} *decisions_again.csv\n", encoding="utf-8", newline="\n")


if __name__ == "__main__": main(*sys.argv[1:3], *(int(x) for x in sys.argv[3:4]))
