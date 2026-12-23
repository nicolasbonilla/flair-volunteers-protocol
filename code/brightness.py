"""How bright on FLAIR the marked components are, and the pattern when each component counts in one region only, for every tool
(descriptive, post hoc; added December 23, 2026, after all results).
Reads results/brightness_healthy.json (FLAMeS components of at least 3 mm in the 147 healthy adults younger than 50) and
results/brightness_ms.json (expert-marked lesions of at least 3 mm in the 53 people of MSLesSeg), both written by
cloud/brightness_kernel.py. Brightness of a component: its median intensity, as a ratio to the median of the white matter
within 10 mm that no component touches (2 mm margin), and as a percentile of all such white matter of the scan; both are
relative to the same scan, so scanners can be compared.
Usage: python code/brightness.py <out.json>
"""
import json, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from statistics_p1 import exact_interval

TOOLS = ["FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"]


def share(x, n):
    return {"x": x, "n": n, "pct": round(100 * x / n, 1), "ci95": [round(100 * v, 1) for v in exact_interval(x, n)]}


def describe(components):
    ratio = [c["ratio"] for c in components if c["ratio"] is not None]
    percentile = np.array([c["percentile"] for c in components])
    three = lambda v: [round(float(x), 2) for x in np.percentile(v, (50, 25, 75))]
    return {"components": len(components), "without_nearby_white_matter": len(components) - len(ratio), "ratio": three(ratio), "percentile": three(percentile),
            "above_percentile_95": int((percentile > 95).sum()), "above_percentile_99": int((percentile > 99).sum())}


def main(out):
    healthy, ms = (json.load(open(ROOT / f"results/brightness_{n}.json", encoding="utf-8")) for n in ("healthy", "ms"))
    assert (len(healthy), len(ms)) == (147, 53)
    # the components must be those of the stored rows of Figure 3 (same size, regions, and zone), scan by scan
    stored = {}
    for file, tool in (("young_pos.jsonl", "FLAMeS"), ("ms_pos.jsonl", "expert")):
        for line in open(ROOT / "posthoc" / file, encoding="utf-8"):
            r = json.loads(line)
            if r["tool"] == tool:
                stored["_".join(r["case"].split("_")[:2])] = r["components"]
    same = lambda rows: sorted((round(c["extent_mm"], 1), round(c["volume_mm3"]), tuple(sorted(c["regions"])), c["zone"]) for c in rows)
    for r in healthy + ms:
        assert same(r["components"]) == same(stored["_".join(r["scan"].split("_")[:2])]), r["scan"]
    groups = {"Leipzig": [r for r in healthy if r["group"] == "Leipzig"], "NIMH": [r for r in healthy if r["group"] == "NIMH"], "both": healthy, "MS_expert": ms}
    result = {"brightness": {}, "one_region": {}}
    for name, rows in groups.items():
        parts = [c for r in rows for c in r["components"]]
        result["brightness"][name] = {"people": len(rows), "all": describe(parts), "two_zones": describe([c for c in parts if c["zone"] != "other"]),
                                      "elsewhere": describe([c for c in parts if c["zone"] == "other"])}
    assert [result["brightness"][k]["all"]["components"] for k in ("Leipzig", "NIMH", "MS_expert")] == [146, 643, 1443]
    for tool in TOOLS:
        for name in ("Leipzig", "NIMH", "both"):
            done = [r["one_region"][tool] for r in groups[name]]
            result["one_region"].setdefault(tool, {})[name] = {k: share(sum(d[k] for d in done), len(done)) for k in ("as_produced", "periventricular_only", "juxtacortical_only")}
    assert [result["one_region"]["FLAMeS"]["both"][k]["x"] for k in ("as_produced", "periventricular_only")] == [85, 57]
    json.dump(result, open(out, "w", encoding="utf-8"), indent=1)
    return result


if __name__ == "__main__":
    for part, value in main(sys.argv[1]).items():
        for name, v in value.items():
            print(part, name, json.dumps(v))
