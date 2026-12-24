"""Do the FLAMeS marks of one person lie in the same place on another scanner, and what does the zone rule add to removing marks at random?
Descriptive counts of posthoc/PLANS_NOTE.md (items 4 and 5). Nothing here is a test, and nothing changes a map or a decision.

Usage:
  python marks.py measure <folder with <scan>.tgz> <scan list> <out.jsonl> [tool]          one row per scan; scans already there are skipped
  python marks.py places  <scanners_people.csv> <marks.jsonl> <zones.jsonl> <rows.jsonl> <out.json>
  python marks.py random  <groups.csv: scan,group> <marks.jsonl> <zones.jsonl> <rows.jsonl> <out.json>

measure  For every component of the map (FLAMeS unless another tool is named): extent, volume, regions, zone (the definitions of regions.py and of the
         frozen zones.py) and its voxels in mm; the regions again when a region is touched within 1 mm along each axis of the image instead of
         one voxel ("regions_1mm"; the same thing where voxels measure 1 mm); and the center of every brain structure of the label map.
places   Two scans are aligned through the centers of their brain structures: rigidly for one person; with 12 parameters for two people. A mark of
         at least 3 mm is "marked again" in the other scan if any voxel marked there, in a component of any size, lies within 3 mm (5 mm next to it).
         An empty map marks nothing again. A failed scan leaves its pairs out and is counted.
random   As many components as the zone rule sets aside, removed at random in each person (400 repeats, seed 7), as in the study.
Before counting, both check that the marks give the decision and the number of marks per zone that zones.py stored; a difference stops them. A scan
that failed the registration check of the study (rows.jsonl) is a failed scan.
"""
import csv, io, json, sys, tarfile
from itertools import permutations
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from decide_person import LESION_LABEL, on_grid, same_grid  # noqa: E402  (the study's own functions)
from regions import CEREBRAL_CORTEX, INFRATENTORIAL, LATERAL_VENTRICLES, TOUCHING, extent_mm  # noqa: E402

FOUR = ("NOT1ACH", "NOT2ING", "OXF1PRI", "OXF2PRI"); SEED, DRAWS = 20261223, 10_000
OUTSIDE = 24                                                             # cerebrospinal fluid around the brain: its center depends on the skull, not on the brain
SMALLEST, NEAR, NEXT, WORST = 3.0, 3.0, 5.0, 2.0                         # mm: size of a mark, "the same place", the wider reading, median distance left by an alignment


# ---------------------------------------------------------------- measure
def reach(sides):
    """How many voxels make 1 mm along each axis, never fewer than one."""
    return tuple(max(1, int(round(1 / s))) for s in sides)


def grown(anatomy, labels, by=(1, 1, 1)):
    """The region and every voxel within `by` voxels of it along each axis; (1, 1, 1) is "is, or touches" of regions.py."""
    return ndimage.maximum_filter(np.isin(anatomy, labels).astype(np.uint8), size=[2 * r + 1 for r in by], mode="constant") > 0


def describe(mask, anatomy, affine):
    sides = tuple(float(v) for v in np.sqrt((affine[:3, :3] ** 2).sum(0))); world = lambda ijk: ijk @ affine[:3, :3].T + affine[:3, 3]
    near = [(grown(anatomy, LATERAL_VENTRICLES, by), grown(anatomy, CEREBRAL_CORTEX, by)) for by in ((1, 1, 1), reach(sides))]; infra, along = np.isin(anatomy, INFRATENTORIAL), []
    for lab in (4, 43):
        pts = world(np.argwhere(anatomy == lab).astype(float))
        if len(pts) >= 50: along.append((cKDTree(pts), np.percentile(pts[:, 1], 1), np.percentile(pts[:, 1], 99)))
    labelled, _ = ndimage.label(mask, TOUCHING); marks = []
    for number, box in enumerate(ndimage.find_objects(labelled), start=1):
        inside = labelled[box] == number; vox = np.argwhere(inside); pts = world((vox + [s.start for s in box]).astype(float))
        regions, regions_1mm = (["IT"] if infra[box][inside].mean() >= 0.5 else [n for n, r in zip(("PV", "JC"), two) if r[box][inside].any()] for two in near)
        d, t = 99.0, 0.5
        for tree, back, front in along:                                  # the nearest lateral ventricle, as in zones.py
            here = float(tree.query(pts[:: max(1, len(pts) // 400)])[0].min())
            if here < d: d, t = here, (pts[:, 1].mean() - back) / (front - back)
        zone = "cap" if t >= 0.85 and d <= 5 else "posterior" if t <= 0.30 and d <= 12 else "other"
        marks.append({"extent_mm": round(float(extent_mm(vox, sides)), 3), "volume_mm3": round(len(vox) * float(np.prod(sides)), 2), "regions": regions, "regions_1mm": regions_1mm, "zone": zone, "points": pts.round(1).tolist()})
    vox = np.argwhere(anatomy > 0); lab = anatomy[anatomy > 0]; n = np.bincount(lab); center = np.stack([np.bincount(lab, vox[:, i]) / np.maximum(n, 1) for i in range(3)], 1)
    return {"structures": {str(k): [round(float(v), 2) for v in world(center[k])] for k in np.flatnonzero(n >= 100) if k != OUTSIDE}, "marks": marks}


def measure(folder, scan_list, out, tool="FLAMeS"):
    import nibabel as nib
    file = {"FLAMeS": "flames", "LST-AI": "lstai", "MindGlide": "mindglide", "WMH-SynthSeg": "wmhsynthseg", "SAMSEG": "samseg_on_flair"}[tool] + ".nii.gz"
    done = {json.loads(line)["scan"] for line in open(out, encoding="utf-8") if line.strip()} if Path(out).exists() else set()
    for scan in [line.split()[0] for line in open(scan_list, encoding="utf-8") if line.strip()]:
        if scan in done or not (Path(folder) / f"{scan}.tgz").exists(): continue
        try:
            with tarfile.open(Path(folder) / f"{scan}.tgz") as t:
                got = {Path(m.name).name: t.extractfile(m).read() for m in t.getmembers() if m.isfile() and Path(m.name).name in (file, "labels_on_flair.nii.gz")}
            read = lambda name: nib.Nifti1Image.from_bytes(__import__("gzip").decompress(got[name])); lab, seg = read("labels_on_flair.nii.gz"), read(file)
            anatomy = np.rint(np.asanyarray(lab.dataobj)).astype(np.int16); mask = np.asanyarray(seg.dataobj) == LESION_LABEL[tool]; brain = np.argwhere(anatomy > 0)
            if not same_grid(seg, lab):                                  # as decide_person.py
                assert tool == "WMH-SynthSeg", f"{tool} should be on the FLAIR grid"; mask = on_grid(nib.Nifti1Image(mask.astype(np.uint8), seg.affine), lab) == 1
            low = np.maximum(brain.min(0) - 6, 0); crop = tuple(slice(a, b) for a, b in zip(low, brain.max(0) + 7))        # as zones.py: only the labelled brain and 6 voxels around it
            shift = np.eye(4); shift[:3, 3] = low
            row = {"scan": scan, "tool": tool, "status": "ok", "marked_voxels_outside": int(mask.sum() - mask[crop].sum()), **describe(np.ascontiguousarray(mask[crop]), np.ascontiguousarray(anatomy[crop]), lab.affine @ shift)}
        except Exception as error:                                       # a failure, never an empty map
            row = {"scan": scan, "tool": tool, "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]}
        with open(out, "a", encoding="utf-8") as f: f.write(json.dumps(row) + "\n")
        print(scan, row["status"], flush=True)


# ---------------------------------------------------------------- count
def met(marks, regions="regions"): return len(set().union(*(m[regions] for m in marks))) >= 2 if marks else False


def met_once(marks):
    """Each mark counts for one region only; one that touches both a ventricle and the cortex counts as periventricular (as in the study, 57 of 147)."""
    return len({"PV" if {"PV", "JC"} <= set(m["regions"]) else m["regions"][0] for m in marks if m["regions"]}) >= 2


def big(marks): return [m for m in marks if m["extent_mm"] >= SMALLEST - 1e-6]


def checked(marks_path, zones_path, wanted, rows_path=None):
    """The marks of the scans asked for, after checking them against the rows of the frozen zone rule. With rows_path, only the scans that passed the registration check."""
    read = lambda p: [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]; marks = {}
    zones = {r["scan"]: r for r in read(zones_path) if r["tool"] == "FLAMeS" and r["scan"] in wanted}
    for r in read(marks_path):
        if r["scan"] in wanted: assert r["scan"] not in marks, f"{r['scan']} is repeated"; marks[r["scan"]] = r
    assert set(marks) == set(zones) == set(wanted), f"missing: {sorted(set(wanted) - set(marks))[:3]} {sorted(set(wanted) - set(zones))[:3]}"
    for scan, r in marks.items():
        z = zones[scan]; assert (r["status"] == "ok") == (z["status"] == "ok"), f"{scan}: failed in only one of the two files"
        if r["status"] != "ok": continue
        kept = big(r["marks"]); mine = {k: sum(m["zone"] == k for m in kept) for k in ("cap", "posterior", "other")}
        assert (met(kept), met([m for m in kept if m["zone"] == "other"]), mine) == (z["pattern"], z["without_both"], z["n3mm"]), f"{scan}: the marks do not give the stored decision"
    if rows_path:
        decided = {r["scan"]: r["status"] == "ok" for r in read(rows_path) if r["tool"] == "FLAMeS" and r["scan"] in wanted}; assert set(decided) == set(wanted), "a scan has no decision"
        assert all(marks[s]["status"] == "ok" for s, ok in decided.items() if ok), "a scan with a decision has no marks"; marks = {s: r for s, r in marks.items() if decided[s]}
    return {s: r for s, r in marks.items() if r["status"] == "ok"}


def alignment(a, b, one_person=True):
    """The move that takes scan a to scan b, and the median distance between the same structures after it."""
    names = sorted(set(a["structures"]) & set(b["structures"]), key=int); x, y = (np.array([s["structures"][n] for n in names]) for s in (a, b))
    assert len(names) >= 12, "too few structures in common"
    if one_person:
        u, _, vt = np.linalg.svd((x - x.mean(0)).T @ (y - y.mean(0))); turn = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
        move = lambda p: (np.asarray(p) - x.mean(0)) @ turn + y.mean(0)
    else:
        fit = np.linalg.lstsq(np.c_[x, np.ones(len(x))], y, rcond=None)[0]; move = lambda p: np.c_[np.asarray(p), np.ones(len(p))] @ fit
    return move, float(np.median(np.linalg.norm(move(x) - y, axis=1)))


def pair(a, b, one_person=True):
    """For every mark of at least 3 mm of scan a: its zone, its extent, and the distance in mm to the nearest marked voxel of scan b."""
    move, left = alignment(a, b, one_person); voxels = [p for m in b["marks"] for p in m["points"]]; tree = cKDTree(np.array(voxels)) if voxels else None
    return left, [(m["zone"], m["extent_mm"], float(tree.query(move(m["points"]))[0].min()) if tree else np.inf) for m in big(a["marks"])]


def over_people(values):
    if not values: return {"people": 0}
    v = np.array([k / n for k, n in values]); draw = np.random.default_rng(SEED).integers(0, len(v), (DRAWS, len(v))); low, high = np.percentile(v[draw].mean(axis=1), [2.5, 97.5])
    return {"people": len(v), "mean_pct": round(100 * float(v.mean()), 1), "ci95": [round(100 * float(low), 1), round(100 * float(high), 1)]}


def summary(found, listed, left_out):
    """found: {person: [(left, [(zone, extent, distance)])]}"""
    marks = {p: [m for _, ms in x for m in ms] for p, x in found.items()}; every = [m for ms in marks.values() for m in ms]; left = [d for x in found.values() for d, _ in x]
    near = lambda ms, mm=NEAR: sum(d <= mm + 1e-6 for _, _, d in ms); part = lambda ms: {"marks": len(ms), "marked_again": near(ms), "pct": round(100 * near(ms) / len(ms), 1) if ms else None}
    return {"pairs_listed": listed, "pairs_with_a_failed_scan": left_out["failed"], "pairs_poorly_aligned": left_out["poor"], "median_distance_left_mm": round(float(np.median(left)), 2) if left else None, "largest_distance_left_mm": round(max(left), 2) if left else None,
            "over_people": over_people([(near(ms), len(ms)) for ms in marks.values() if ms]), "over_people_5_mm": over_people([(near(ms, NEXT), len(ms)) for ms in marks.values() if ms]), "people_without_marks": sum(not ms for ms in marks.values()), "all_marks": part(every),
            "by_zone": {z: part([m for m in every if m[0] == z]) for z in ("cap", "posterior", "other")},
            "by_size": {"under_15_mm": part([m for m in every if m[1] < 15 - 1e-6]), "15_mm_or_more": part([m for m in every if m[1] >= 15 - 1e-6])}}


def places(people, marks):
    where = {(r["person"], r["scanner"], int(r["session"])): r["scan_id"] for r in people}; persons = sorted({r["person"] for r in people})
    def run(pairs, one_person=True):
        found, out, n = {}, {"failed": 0, "poor": 0}, 0
        for person, a, b in pairs:
            n += 1
            if a not in marks or b not in marks: out["failed"] += 1; continue
            left, ms = pair(marks[a], marks[b], one_person)
            if one_person and left > WORST: out["poor"] += 1; continue
            found.setdefault(person, []).append((left, ms))
        return summary(found, n, out)
    first = lambda p, s: where.get((p, s, 1), f"absent {p} {s}")
    two = [(p, first(p, s), first(p, t)) for p in persons for s, t in permutations(FOUR, 2)]
    own = [(p, where[(p, s, i)], where[(q, t, j)]) for (p, s, i), (q, t, j) in permutations(sorted(where), 2) if (p, s) == (q, t)]
    other = [(p, first(p, s), first(q, t)) for p in persons for q in persons if p != q for s, t in permutations(FOUR, 2)]
    return {"note": "PLANS_NOTE.md, item 4", "same_person_two_scanners": run(two), "same_person_same_scanner": run(own), "other_people_two_scanners": run(other, False)}


def at_random(groups, marks):
    """groups: {name: [scan]}. The proportion as produced, with the zone rule, and with as many marks removed at random."""
    out, rng = {}, np.random.default_rng(7)
    for name, scans in groups.items():
        kept = [big(marks[s]["marks"]) for s in scans if s in marks]; n = len(kept); every = [m for ms in kept for m in ms]; inside = sum(m["zone"] != "other" for m in every)
        if not n: out[name] = {"people": 0}; continue
        v = []
        for _ in range(400): v.append(100 * sum(met([ms[i] for i in rng.permutation(len(ms))[sum(m["zone"] != "other" for m in ms):]]) for ms in kept) / n)
        out[name] = {"people": n, "failed": len(scans) - n, "marks": len(every), "marks_in_the_two_zones_pct": round(100 * inside / len(every), 1) if every else None, "as_produced": sum(map(met, kept)), "as_produced_pct": round(100 * sum(map(met, kept)) / n, 1),
                     "zone_rule": sum(met([m for m in ms if m["zone"] == "other"]) for ms in kept), "zone_rule_pct": round(100 * sum(met([m for m in ms if m["zone"] == "other"]) for ms in kept) / n, 1), "at_random_mean_pct": round(float(np.mean(v)), 1), "at_random_p2.5_p97.5": [round(float(q), 1) for q in np.percentile(v, [2.5, 97.5])]}
    return out


if __name__ == "__main__":
    what, *rest = sys.argv[1:]; table = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
    if what == "measure": measure(*rest)
    elif what == "places": people = table(rest[0]); result = places(people, checked(rest[1], rest[2], {r["scan_id"] for r in people}, rest[3]))
    elif what == "random":
        groups = {}
        for r in table(rest[0]): groups.setdefault(r["group"], []).append(r["scan"])
        result = at_random(groups, checked(rest[1], rest[2], {s for x in groups.values() for s in x}, rest[3]))
    else: sys.exit(__doc__)
    if what != "measure": Path(rest[4]).write_text(json.dumps(result, indent=1), encoding="utf-8"); print(json.dumps(result, indent=1))
