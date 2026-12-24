"""The regions of every mark, assigned again with the anatomical labels of two other programs (REGION_LABELS_PLAN.md).

rows   python region_labels.py rows <folder with <scan>.tgz> <scans.txt> <rows.jsonl>
       reads what the study stored for each scan (the maps of the five tools and three sets of anatomical labels) and writes one line per scan
count  python region_labels.py count <rows.jsonl> <results folder> <posthoc folder> <out.json>
       once, with every scan; it stops if the study's own labels do not give the stored decision of every scan

The rules are those of code/regions.py: marks of at least 3 mm; infratentorial if at least half lies in the brainstem or cerebellum; otherwise
periventricular or juxtacortical, or both, if any voxel is, or touches, a lateral ventricle or the cerebral cortex.
"""
import csv
import gzip
import json
import random
import sys
import tarfile
import traceback
from multiprocessing import Pool
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import fft, ndimage

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "code")]
from decide_person import LESION_LABEL, on_grid, same_grid
from region_check import MARGIN, REGIONS, SEED, exact, kappa, kappa_ci, pattern, pattern_once
from regions import CEREBRAL_CORTEX, EPS, INFRATENTORIAL, LATERAL_VENTRICLES, MIN_EXTENT_MM, TOUCHING, extent_mm
from scan_decide import MASKS

LABELS = {"study": "labels_on_flair.nii.gz",                 # SynthSeg on the T1-weighted image, moved to the FLAIR grid
          "WMH-SynthSeg": "wmhsynthseg.nii.gz",              # computed on the FLAIR image itself: nothing was aligned
          "SAMSEG": "samseg_on_flair.nii.gz"}                # another method, on the T1-weighted and the aligned FLAIR image; moved like those of the study
CHOROID_PLEXUS = (31, 63)                                    # SAMSEG labels it apart; it lies in the lateral ventricles
LESION = (77, 99)                                            # voxels that these programs label as lesion and not as anatomy
ROOM, REACH_MM = 10, 6.0


def grow(x):
    """Every voxel that is, or touches, the region (faces, edges, and corners), as in code/regions.py."""
    return ndimage.maximum_filter(x.astype(np.uint8), 3, mode="constant").astype(bool)


def with_neighbors(labels, sides):
    """Voxels labeled as lesion take the label of the nearest other voxel (used only for the infratentorial rule)."""
    lesion = np.isin(labels, LESION)
    if not lesion.any():
        return labels
    where = ndimage.distance_transform_edt(lesion, sampling=sides, return_distances=False, return_indices=True)
    return labels[tuple(where)]


def regions_of(mask, labels, sides):
    """The regions of each mark of at least 3 mm, in the order of code/regions.py. mask and labels on the same grid."""
    if not mask.any():
        return []
    where = np.argwhere(mask)
    box = tuple(slice(max(a - ROOM, 0), b + ROOM + 1) for a, b in zip(where.min(0), where.max(0)))
    mask, labels = mask[box], labels[box]
    near = {"PV": grow(np.isin(labels, (*LATERAL_VENTRICLES, *CHOROID_PLEXUS))), "JC": grow(np.isin(labels, CEREBRAL_CORTEX))}
    infratentorial = np.isin(with_neighbors(labels, sides), INFRATENTORIAL)
    numbered, _ = ndimage.label(mask, TOUCHING)
    out = []
    for number, part in enumerate(ndimage.find_objects(numbered), start=1):
        inside = numbered[part] == number
        if extent_mm(np.argwhere(inside), sides) < MIN_EXTENT_MM - EPS:
            continue
        out.append(["IT"] if infratentorial[part][inside].mean() >= 0.5 else [r for r in ("PV", "JC") if near[r][part][inside].any()])
    return out


def best_shift(a, b, sides):
    """How far b has to be moved (mm, in whole voxels, up to 6 mm along each axis) to overlap best with a; and the Dice coefficient as they are."""
    where = np.argwhere(a | b)
    box = tuple(slice(i, j + 1) for i, j in zip(where.min(0), where.max(0)))
    reach = [int(np.ceil(REACH_MM / s)) for s in sides]
    a, b = (x[box].astype(np.float64) for x in (a, b))
    shape = [fft.next_fast_len(n + r, real=True) for n, r in zip(a.shape, reach)]              # room so that nothing comes back in from the other side
    overlap = fft.irfftn(fft.rfftn(a, shape) * np.conj(fft.rfftn(b, shape)), shape)
    steps = np.stack(np.meshgrid(*(np.arange(-r, r + 1) for r in reach), indexing="ij"), -1).reshape(-1, 3)
    value, length = np.round(overlap[tuple(steps.T)]), np.sqrt(((steps * np.array(sides)) ** 2).sum(1))
    return float(length[value == value.max()].min()), float(2 * (a * b).sum() / (a.sum() + b.sum()))


def one_scan(files, tools):
    """files: the content of <scan>.tgz by name, as images. One dictionary."""
    grid = files[MASKS["FLAMeS"]]
    sides = tuple(float(v) for v in np.sqrt((grid.affine[:3, :3] ** 2).sum(0)))
    fit = lambda image: np.asanyarray(image.dataobj) if same_grid(image, grid) else on_grid(image, grid)
    labels, out = {}, {"sides": [round(s, 3) for s in sides], "regions": {}, "failed": {}}
    for source, name in LABELS.items():
        x = np.round(fit(files[name])).astype(np.int16)
        if np.isin(x, (4, 43)).sum() < 100 or np.isin(x, CEREBRAL_CORTEX).sum() < 1000:
            out["failed"][source] = "no lateral ventricles or no cerebral cortex"
        else:
            labels[source] = x
    for tool in tools:
        image = files[MASKS[tool]]
        lesions = nib.Nifti1Image((np.asanyarray(image.dataobj) == LESION_LABEL[tool]).astype(np.uint8), image.affine)
        mask = fit(lesions) == 1
        out["regions"][tool] = {source: regions_of(mask, x, sides) for source, x in labels.items()}
    if {"study", "WMH-SynthSeg"} <= set(labels):
        out["against_the_labels_on_flair"] = {part: dict(zip(("shift_mm", "dice"), best_shift(*(np.isin(labels[s], w) for s in ("WMH-SynthSeg", "study")), sides)))
                                              for part, w in (("ventricles", (4, 43)), ("cortex", CEREBRAL_CORTEX))}
    return out


def read(job):
    path, tools = job
    try:
        with tarfile.open(path) as t:
            raw = {Path(m.name).name: t.extractfile(m).read() for m in t.getmembers() if m.isfile() and m.name.endswith(".nii.gz")}
        images = {n: nib.Nifti1Image.from_bytes(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b) for n, b in raw.items()}
        return {"scan": Path(path).stem, **one_scan(images, tools)}
    except Exception:
        return {"scan": Path(path).stem, "error": traceback.format_exc()[-800:]}


def tools_for(scan):
    return tuple(MASKS) if scan.startswith(("Leipzig", "NIMH")) else ("FLAMeS",)


def summary(rows, tool, stored, sites):
    """The decisions of one tool with each set of labels, against those of the study."""
    out = {}
    met = {"planned": pattern, "each_mark_counted_once": pattern_once}
    sets = lambda r, source: [frozenset(m) for m in r["regions"][tool][source]]
    for r in rows:                                                             # the study's labels must give what the study stored
        if tool in stored[r["scan"]]:
            got = sets(r, "study")
            assert (pattern(got), len(got)) == stored[r["scan"]][tool], (r["scan"], tool, "the stored decision was not repeated")
    for source in LABELS:
        good = [r for r in rows if tool in stored[r["scan"]] and source in r["regions"][tool]]
        out[source] = {"failed": sum(tool in stored[r["scan"]] for r in rows) - len(good)}
        for name, rule in met.items():
            pairs = [(r, rule(sets(r, "study")), rule(sets(r, source))) for r in good]
            k, n = sum(b for _, _, b in pairs), len(pairs)
            out[source][name] = {"met": k, "of": n, "ci": exact(k, n), "above_the_margin": exact(k, n)[0] > MARGIN,
                                 "lost": sum(a and not b for _, a, b in pairs), "gained": sum(b and not a for _, a, b in pairs),
                                 "by_site": {s: [sum(b for r, _, b in pairs if r["site"] == s), sum(r["site"] == s for r, _, _ in pairs)] for s in sites}}
    return out


def middle(values):
    v = np.array(values)
    return {"median": float(np.median(v)), "5%": float(np.percentile(v, 5)), "95%": float(np.percentile(v, 95)), "lowest": float(v.min()), "highest": float(v.max())}


def count(rows, stored, site):
    """rows: one per scan; stored: {scan: {tool: (pattern, marks)}} of the scans analyzed; site: {scan: site}."""
    bad = [r["scan"] for r in rows if "error" in r]
    assert not bad and {r["scan"] for r in rows} == set(stored), ("scans missing or stopped", bad[:3], len(rows), len(stored))
    rows = [{**r, "site": site[r["scan"]]} for r in sorted(rows, key=lambda r: r["scan"])]
    young, bonn = [r for r in rows if r["site"] != "Bonn"], [r for r in rows if r["site"] == "Bonn"]
    sites = sorted({r["site"] for r in young})
    out = {"people": {s: sum(r["site"] == s for r in rows) for s in (*sites, "Bonn")}, "tools": {t: summary(young, t, stored, sites) for t in MASKS}, "Bonn": summary(bonn, "FLAMeS", stored, ("Bonn",))}
    whole = [r for r in young if len(r["regions"]["FLAMeS"]) == 3]
    decisions = [{pattern([frozenset(m) for m in r["regions"]["FLAMeS"][s]]) for s in LABELS} for r in whole]
    out["same_decision_with_the_three"] = [sum(len(d) == 1 for d in decisions), len(whole)]
    out["met_with_the_three"] = [sum(d == {True} for d in decisions), len(whole)]
    rng, out["marks"] = random.Random(SEED), {}
    for source in ("WMH-SynthSeg", "SAMSEG"):
        pairs = {r["scan"]: list(zip(r["regions"]["FLAMeS"]["study"], r["regions"]["FLAMeS"][source])) for r in young if source in r["regions"]["FLAMeS"] and r["regions"]["FLAMeS"]["study"]}
        every = [p for v in pairs.values() for p in v]
        out["marks"][source] = {"marks": len(every), "same_answer": sum(set(a) == set(b) for a, b in every), "regions": {}}
        for q in REGIONS:
            yes = {s: [(q in a, q in b) for a, b in v] for s, v in pairs.items()}
            both = [p for v in yes.values() for p in v]
            out["marks"][source]["regions"][q] = {"study": sum(a for a, _ in both), "other": sum(b for _, b in both), "both": sum(a and b for a, b in both), "kappa": kappa(both), "kappa_ci": kappa_ci(yes, rng)}
    out["alignment"] = {s: {part: {k: middle([r["against_the_labels_on_flair"][part][k] for r in rows if r["site"] == s and "against_the_labels_on_flair" in r]) for k in ("shift_mm", "dice")}
                            for part in ("ventricles", "cortex")} for s in (*sites, "Bonn")}
    main = {s: out["tools"]["FLAMeS"][s] for s in ("WMH-SynthSeg", "SAMSEG")}
    out["above_the_margin_with_both"] = {k: all(m[k]["above_the_margin"] for m in main.values()) for k in ("planned", "each_mark_counted_once")}
    out["one_decision_in_ten_changed"] = {s: 10 * (m["planned"]["lost"] + m["planned"]["gained"]) >= m["planned"]["of"] for s, m in main.items()}
    return out


def study_decisions(results, posthoc):
    """The stored decisions of the scans that entered the estimates: the 147 people of the primary analysis (five tools) and the Bonn controls (FLAMeS)."""
    young = {p["scan"]: p["group"] for p in json.load(open(Path(results) / "brightness_healthy.json", encoding="utf-8"))}
    stored, site = {s: {} for s in young}, dict(young)
    for r in csv.DictReader(open(Path(results) / "decisions.csv", encoding="utf-8")):
        scan = f"{r['cohort']}_{r['person']}_v{r['visit']}"
        if scan in young and r["status"] == "ok":
            stored[scan][r["tool"]] = (r["pattern"] == "1", int(r["components_3mm"]))
    for line in open(Path(posthoc) / "conf2/rows_conf2-h.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r["scan"].startswith("CH_") and r["tool"] == "FLAMeS" and r["status"] == "ok":
            stored[r["scan"]], site[r["scan"]] = {"FLAMeS": (bool(r["pattern"]), r["components_3mm"])}, "Bonn"
    return stored, site


if __name__ == "__main__":
    if sys.argv[1] == "rows":
        scans = Path(sys.argv[3]).read_text(encoding="utf-8").split()
        with Pool(4) as pool, open(sys.argv[4], "w", encoding="utf-8", newline="\n") as f:
            for r in pool.imap_unordered(read, [(str(Path(sys.argv[2]) / f"{s}.tgz"), tools_for(s)) for s in scans]):
                f.write(json.dumps(r) + "\n")
                f.flush()
    else:
        result = count([json.loads(line) for line in open(sys.argv[2], encoding="utf-8")], *study_decisions(sys.argv[3], sys.argv[4]))
        with open(sys.argv[5], "w", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=1)
        print(json.dumps(result, indent=1))
