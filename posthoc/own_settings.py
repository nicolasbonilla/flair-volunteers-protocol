"""posthoc/GROUPS_PLAN.md, part E: do two choices of the study change its result?

Usage: python own_settings.py regions <annotated.nii.gz> <scan id>                                        prints one row; run where LST-AI writes its regions
       python own_settings.py count <decisions.csv> <mirroring.tsv> <rows_mirroring.jsonl> <newer_tool.csv> <rows_lst.jsonl> <rows_lst_regions.jsonl> <out.json>
  mirroring   FLAMeS with test-time mirroring, its default, in 30 scans drawn at random (15 per site); the study ran it without
  regions     LST-AI run again as its users run it, so that it also writes its own region labels (its atlas; 1 periventricular, 2 juxtacortical, 3 subcortical,
              4 infratentorial; one region for each lesion). The map of that run is read twice: with those labels (rows_lst_regions.jsonl) and with the regions
              of the study (rows_lst.jsonl, code/scan_decide.py). The decisions stored by the study give the changes from one run to the next
Written and tested with artificial data on 2026-12-23, before either was run on a scan of the study.
"""
import csv, json, sys
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "code"), str(Path(__file__).resolve().parent)]
from regions import EPS, MIN_EXTENT_MM, TOUCHING, components          # noqa: E402  (frozen study code)

OWN = {1: "PV", 2: "JC", 4: "IT"}                                     # 3 is subcortical and is not one of the three brain regions of the criteria


def own_regions(annotated, sides):
    """At least two of the three regions among the components of at least 3 mm, each with the one label that LST-AI gave it."""
    annotated = np.rint(np.asarray(annotated)).astype(int)
    if not set(np.unique(annotated).tolist()) <= {0, 1, 2, 3, 4}: raise ValueError("labels 0 to 4 were expected")
    found = components(annotated != 0, np.zeros(annotated.shape, np.int16), sides); labelled, _ = ndimage.label(annotated != 0, TOUCHING); kept, every, mixed = set(), set(), 0
    for number, (c, box) in enumerate(zip(found, ndimage.find_objects(labelled)), start=1):
        labels = set(annotated[box][labelled[box] == number].tolist()); mixed += len(labels) > 1; mine = {OWN[v] for v in labels if v in OWN}; every |= mine
        if c["extent_mm"] >= MIN_EXTENT_MM - EPS: kept |= mine
    return {"pattern": len(kept) >= 2, "pattern_any_size": len(every) >= 2, **{r: r in kept for r in OWN.values()}, "components": len(found), "components_with_more_than_one_label": mixed}


def row(annotated_file, scan):
    try:
        image = nib.load(str(annotated_file)); sides = tuple(float(v) for v in np.sqrt((image.affine[:3, :3] ** 2).sum(0)))
        return {"scan": scan, "tool": "LST-AI own regions", "status": "ok", **{k: int(v) if isinstance(v, (bool, np.bool_)) else v for k, v in own_regions(np.asanyarray(image.dataobj), sides).items()}}
    except Exception as error: return {"scan": scan, "tool": "LST-AI own regions", "status": "failed", "error": f"{type(error).__name__}: {error}"[:300]}


def compare(stored, now):
    """Decisions of the same scans, stored and now; a scan that failed in either is left out and counted."""
    from groups import share
    both = [(stored[s], now[s]) for s in now if stored[s] is not None and now[s] is not None]
    return {"scans": len(now), "failed": len(now) - len(both), "stored": share(sum(a for a, _ in both), len(both)), "now": share(sum(b for _, b in both), len(both)),
            "changed": {**share(sum(a != b for a, b in both), len(both)), "from_met_to_not": sum(a > b for a, b in both), "from_not_to_met": sum(a < b for a, b in both)}}


def count(decisions, mirror_scans, mirror_rows, study, lst_rows, region_rows):
    from groups import estimate
    def stored(tool): return {f"{r['cohort']}_{r['person']}_v{r['visit']}": int(r["pattern"]) if r["status"] == "ok" else None for r in decisions if r["tool"] == tool}
    def table(rows, wanted):
        seen = {r["scan"]: r for r in rows}; assert len(seen) == len(rows) and set(seen) == set(wanted), (len(rows), len(wanted)); return {s: int(seen[s]["pattern"]) if seen[s]["status"] == "ok" else None for s in wanted}
    before = stored("LST-AI"); usable = [r["scan_id"] for r in study if r["analyzed"] == "1"]; again, own_labels = table([r for r in lst_rows if r["tool"] == "LST-AI"], usable), table(region_rows, usable)
    return {"FLAMeS_with_its_default_mirroring": compare(stored("FLAMeS"), table(mirror_rows, mirror_scans)),
            "LST_AI_with_its_own_regions": {**estimate(own_labels), "same_map_with_the_regions_of_the_study": compare(again, own_labels)},
            "LST_AI_from_one_run_to_the_next": compare(before, again)}


if __name__ == "__main__":
    a = sys.argv[1:]; load = lambda f: [json.loads(x) for x in open(f, encoding="utf-8") if x.strip()]; read = lambda f: list(csv.DictReader(open(f, encoding="utf-8")))
    if a[0] == "regions": print(json.dumps(row(a[1], a[2])))
    else:
        r = count(read(a[1]), [x.split("\t")[0] for x in open(a[2], encoding="utf-8") if x.strip()], load(a[3]), read(a[4]), load(a[5]), load(a[6])); Path(a[7]).write_text(json.dumps(r, indent=1), encoding="utf-8"); print(json.dumps(r, indent=1))
