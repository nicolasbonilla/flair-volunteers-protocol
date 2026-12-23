"""posthoc/GROUPS_PLAN.md, part C: do the two zones hold what experts drew as normal, and how much of what they drew as MS lesion?

Usage: python expert_normal.py <folder of the masks> <out.json>
Masks of MS3SEG, drawn on axial 2D FLAIR of 5 to 7 mm: three files per person, Vent_Masks (1 ventricles), nWMH_Masks (2 normal hyperintensity), and
abWMH_Masks (3 MS lesion). No image is used. A voxel drawn in two files takes the higher number and is counted.
  region       group of voxels of one class that touch by a face, an edge, or a corner; counted when its largest extent within one slice reaches 3 mm
               (largest distance between two voxel centres plus half a voxel side), because the slices are thicker than the minimum size
  zones        the limits of zones.py, unchanged: position t of the centroid along the nearest ventricle (0 back, 1 front; percentiles 1 and 99 of its
               voxels) and shortest distance to it; frontal cap t >= 0.85 and 5 mm; posterior t <= 0.30 and 12 mm
  sides        the drawn ventricles are divided into left and right at the median of their voxels, because the masks do not name them
  orientation  in every person the ventricles must lie farther from that midline in the back 30% than in the front 15% (the occipital horns and the
               atria diverge); a mask that does not is left out and counted
Main number: share of the normal regions, and of the lesions, whose centre lies in the zones, and their difference, with 95% intervals from people
drawn with replacement (10,000 draws, seed 20261223). Also the same shares of the volume, voxel by voxel. Written and tested with artificial data on
2026-12-23, before the masks were downloaded for this purpose.
"""
import json, sys
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist

SEED, DRAWS, TOUCHING = 20261223, 10_000, np.ones((3, 3, 3), bool); CLASSES = {"normal": 2, "lesion": 3}


def zone(t, d): return "cap" if t >= .85 and d <= 5 else "posterior" if t <= .30 and d <= 12 else "other"


def extent_in_slice(ijk, sides, axis):
    """Largest extent of a region within one slice; axis is the one across the slices."""
    plane = [a for a in range(3) if a != axis]; half, best = float(np.sqrt(sides[plane[0]] * sides[plane[1]])) / 2, 0.0
    for z in np.unique(ijk[:, axis]):
        p = ijk[ijk[:, axis] == z][:, plane] * np.asarray(sides)[plane]; best = max(best, float(pdist(p).max()) if len(p) > 1 else 0.0)
    return best + half


def person(mask, affine):
    """Counts and volumes of one mask, or the reason why it is left out."""
    world = lambda ijk: (affine[:3, :3] @ np.asarray(ijk, float).T).T + affine[:3, 3]
    ventricles = world(np.argwhere(mask == 1))
    if len(ventricles) < 50: return {"left_out": "fewer than 50 voxels of ventricle"}
    middle = float(np.median(ventricles[:, 0])); halves = {}
    for side, keep in (("left", ventricles[:, 0] < middle), ("right", ventricles[:, 0] >= middle)):
        p = ventricles[keep]; halves[side] = (cKDTree(p), float(np.percentile(p[:, 1], 1)), float(np.percentile(p[:, 1], 99)))
    if min(b - a for _, a, b in halves.values()) <= 0: return {"left_out": "a ventricle without length"}
    back, front = (np.abs(ventricles[keep, 0] - middle) for keep in (ventricles[:, 1] <= np.percentile(ventricles[:, 1], 30), ventricles[:, 1] >= np.percentile(ventricles[:, 1], 85)))
    if back.mean() <= front.mean(): return {"left_out": "orientation"}
    sides = np.sqrt((affine[:3, :3] ** 2).sum(0)); axis, voxel = int(np.argmax(sides)), float(np.prod(sides)); out = {}
    def place(points, centre):
        d, a, b = min((float(tree.query(points)[0].min()), a, b) for tree, a, b in halves.values()); return zone((centre[1] - a) / (b - a), d)
    for name, value in CLASSES.items():
        labelled, number = ndimage.label(mask == value, TOUCHING); counts = {"cap": 0, "posterior": 0, "other": 0}; volume = dict(counts)
        for i, box in enumerate(ndimage.find_objects(labelled), start=1):
            ijk = np.argwhere(labelled[box] == i) + [s.start for s in box]
            if extent_in_slice(ijk, sides, axis) >= 3 - 1e-6: p = world(ijk); counts[place(p, p.mean(0))] += 1
        p = world(np.argwhere(mask == value))
        if len(p):
            found = [(tree.query(p)[0], (p[:, 1] - a) / (b - a)) for tree, a, b in halves.values()]; nearer = found[0][0] <= found[1][0]
            d, t = (np.where(nearer, found[0][k], found[1][k]) for k in (0, 1)); cap = (t >= .85) & (d <= 5); posterior = ~cap & (t <= .30) & (d <= 12)
            volume = {"cap": float(cap.sum() * voxel), "posterior": float(posterior.sum() * voxel), "other": float((~cap & ~posterior).sum() * voxel)}
        out[name] = {"regions": counts, "mm3": volume}
    return out


def summary(people):
    """people: {name: person(...)}; the shares over everybody, their intervals, and the fixed reading."""
    kept = {k: v for k, v in people.items() if "left_out" not in v}; out = {"people": len(people), "used": len(kept), "left_out": {k: v["left_out"] for k, v in people.items() if "left_out" in v}}
    draw = np.random.default_rng(SEED).integers(0, len(kept), (DRAWS, len(kept)))
    for what in ("regions", "mm3"):
        table = {c: np.array([[v[c][what]["cap"] + v[c][what]["posterior"], sum(v[c][what].values())] for v in kept.values()], float) for c in CLASSES}; res, shares = {}, {}
        for c, x in table.items():
            with np.errstate(invalid="ignore"): shares[c] = x[draw, 0].sum(1) / x[draw, 1].sum(1)
            res[c] = {"in_zones": round(float(x[:, 0].sum()), 1), "all": round(float(x[:, 1].sum()), 1), "pct": round(100 * float(x[:, 0].sum() / x[:, 1].sum()), 1), "ci95": [round(100 * float(v), 1) for v in np.nanpercentile(shares[c], [2.5, 97.5])],
                      "people_with_any": int((x[:, 1] > 0).sum())}
        d = shares["normal"] - shares["lesion"]; low, high = (round(100 * float(v), 1) for v in np.nanpercentile(d, [2.5, 97.5]))
        res["difference_points"] = {"value": round(res["normal"]["pct"] - res["lesion"]["pct"], 1), "ci95": [low, high]}
        res["read"] = ("The two zones held a larger share of what the experts drew as normal than of what they drew as lesion." if low > 0 else
                       "The two zones held a smaller share of what the experts drew as normal than of what they drew as lesion." if high < 0 else "No difference between the two shares was shown.")
        out[what] = res
    return out


KINDS = {1: "Vent", 2: "nWMH", 3: "abWMH"}


def read_person(folder, who):
    """(one mask with the values 0 to 3, affine, voxels drawn in more than one file)."""
    mask, affine, twice = None, None, 0
    for value, kind in KINDS.items():
        found = [p for p in Path(folder).rglob(f"{who}_{kind}_Mask.nii*")]
        if len(found) != 1: raise ValueError(f"{who}: {len(found)} files of {kind}")
        image = nib.as_closest_canonical(nib.load(str(found[0]))); data = np.asanyarray(image.dataobj)
        if data.ndim == 4 and data.shape[3] == 1: data = data[..., 0]
        if data.ndim != 3 or len(np.unique(data)) > 2 or not (data == 0).any(): raise ValueError(f"{found[0].name}: not a mask of one class")
        if mask is None: mask, affine = np.zeros(data.shape, np.int16), image.affine
        if data.shape != mask.shape or not np.allclose(image.affine, affine, atol=1e-3): raise ValueError(f"{who}: the three files are not on one grid")
        twice += int(((data != 0) & (mask != 0)).sum()); mask[data != 0] = value
    return mask, affine, twice


def everybody(folder):
    """The people of the data set, from the names of the files of the ventricles."""
    return sorted({p.name.split("_")[0] for p in Path(folder).rglob("*_Vent_Mask.nii*")})


if __name__ == "__main__":
    people, twice = {}, 0
    for who in everybody(sys.argv[1]):
        mask, affine, n = read_person(sys.argv[1], who); people[who] = person(mask, affine); twice += n
    r = {"summary": {**summary(people), "voxels_drawn_in_two_files": twice}, "per_person": people}
    Path(sys.argv[2]).write_text(json.dumps(r, indent=1), encoding="utf-8"); print(json.dumps(r["summary"], indent=1))
