"""posthoc/GROUPS_PLAN.md, part C: how much of what experts drew as normal, and as MS lesion, does each tool mark?

Usage: python expert_marks.py <folder of the masks> <folder of the maps> <out.json>
  masks: as in expert_normal.py     maps: <tool>/<person>.nii.gz, one binary map per person, on the grid of the drawings or on another one in the same space
  region   as in expert_normal.py: voxels of one class that touch, with a largest extent within one slice of at least 3 mm
  marked   at least half of the voxels of the region are in the map of the tool; given too: any voxel, and the share of the volume
  marks    the tool's own marks of at least 3 mm (same rule), by what they touch: a drawn lesion; else something drawn as normal; else neither
Shares over all regions, with 95% intervals from people drawn with replacement (10,000 draws, seed 20261223). A person without a map is left out of that
tool and counted. Written and tested with artificial data on 2026-12-23, before the images were downloaded for this purpose.
"""
import json, sys
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "code"), str(Path(__file__).resolve().parent)]
from decide_person import on_grid, same_grid                                                              # noqa: E402  (frozen study code)
from expert_normal import CLASSES, DRAWS, SEED, TOUCHING, everybody, extent_in_slice, read_person         # noqa: E402


def regions(binary, sides, axis):
    """Voxel indices of every region of at least 3 mm within a slice."""
    labelled, _ = ndimage.label(binary, TOUCHING); out = []
    for i, box in enumerate(ndimage.find_objects(labelled), start=1):
        ijk = np.argwhere(labelled[box] == i) + [s.start for s in box]
        if extent_in_slice(ijk, sides, axis) >= 3 - 1e-6: out.append(ijk)
    return out


def person(mask, affine, marked):
    """What one tool marked in one person. mask: 0 to 3 (expert_normal.py); marked: the map of the tool on the same grid."""
    marked = np.asarray(marked) != 0; assert marked.shape == mask.shape
    sides = np.sqrt((affine[:3, :3] ** 2).sum(0)); axis = int(np.argmax(sides)); out = {}
    for name, value in CLASSES.items():
        inside = [float(marked[tuple(ijk.T)].mean()) for ijk in regions(mask == value, sides, axis)]; here = mask == value
        out[name] = {"half": [sum(s >= .5 for s in inside), len(inside)], "any": [sum(s > 0 for s in inside), len(inside)], "voxels": [int((marked & here).sum()), int(here.sum())]}
    near = {name: ndimage.binary_dilation(mask == value, TOUCHING, 1) for name, value in CLASSES.items()}; kinds = {"lesion": 0, "normal": 0, "neither": 0}
    for ijk in regions(marked, sides, axis):
        at = tuple(ijk.T); kinds["lesion" if near["lesion"][at].any() else "normal" if near["normal"][at].any() else "neither"] += 1
    return {**out, "marks": kinds}


def ratio(top, bottom, draw):
    """Share over everybody and its interval; people are drawn, not regions."""
    top, bottom = np.asarray(top, float), np.asarray(bottom, float)
    if bottom.sum() == 0: return {"k": 0, "n": 0}, None
    with np.errstate(invalid="ignore"): drawn = top[draw].sum(1) / bottom[draw].sum(1)
    low, high = np.nanpercentile(drawn, [2.5, 97.5]); return {"k": int(top.sum()), "n": int(bottom.sum()), "pct": round(100 * float(top.sum() / bottom.sum()), 1), "ci95": [round(100 * float(low), 1), round(100 * float(high), 1)]}, drawn


def summary(tool, people, listed):
    """people: {name: person(...)} of one tool; listed: how many people the data set has."""
    p = list(people.values()); draw = np.random.default_rng(SEED).integers(0, len(p), (DRAWS, len(p))); out = {"people": len(p), "people_without_a_map": listed - len(p)}
    for how in ("half", "any", "voxels"):
        shares = {c: ratio([x[c][how][0] for x in p], [x[c][how][1] for x in p], draw) for c in CLASSES}; out[how] = {c: s for c, (s, _) in shares.items()}
        if all(d is not None for _, d in shares.values()):
            low, high = np.nanpercentile(shares["lesion"][1] - shares["normal"][1], [2.5, 97.5]); out[how]["lesion_minus_normal_points"] = {"value": round(out[how]["lesion"]["pct"] - out[how]["normal"]["pct"], 1), "ci95": [round(100 * float(low), 1), round(100 * float(high), 1)]}
    total = [sum(x["marks"].values()) for x in p]; out["marks"] = {k: ratio([x["marks"][k] for x in p], total, draw)[0] for k in ("lesion", "normal", "neither")}
    out["people_with_a_normal_region_marked"] = {"k": sum(x["normal"]["half"][0] > 0 for x in p), "of_people_with_a_normal_region": sum(x["normal"]["half"][1] > 0 for x in p)}
    n, m = out["half"]["normal"], out["half"]["lesion"]
    if n["n"] and m["n"]: out["read"] = f"{tool} marked {n['pct']}% (95% CI {n['ci95'][0]} to {n['ci95'][1]}) of the regions that the experts had drawn as normal and {m['pct']}% ({m['ci95'][0]} to {m['ci95'][1]}) of those they had drawn as MS lesion."
    return out


def main(masks, maps, out):
    names, result, detail = everybody(masks), {}, {}
    drawings = {who: read_person(masks, who) for who in names}
    for tool in sorted(p.name for p in Path(maps).iterdir() if p.is_dir()):
        got = {}
        for who, (mask, affine, _) in drawings.items():
            f = Path(maps, tool, f"{who}.nii.gz")
            if not f.exists(): continue
            grid = nib.Nifti1Image(mask, affine); image = nib.as_closest_canonical(nib.load(str(f))); image = nib.Nifti1Image((np.asanyarray(image.dataobj) > 0).astype(np.uint8), image.affine)
            got[who] = person(mask, affine, np.asanyarray(image.dataobj) if same_grid(image, grid) else on_grid(image, grid))
        result[tool] = summary(tool, got, len(names)); detail[tool] = got
    Path(out).write_text(json.dumps({"summary": result, "per_person": detail}, indent=1), encoding="utf-8"); return result


if __name__ == "__main__": print(json.dumps(main(*sys.argv[1:4]), indent=1))
