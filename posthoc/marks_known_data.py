"""Two counts with marks.py on data whose results were already known (post hoc, 2026-12-24).

1. Removal at random against the zone rule in the independent controls, as positions.py had done in the study data (400 repeats, seed 7), and each mark counted once.
2. A trial of the "same place" measure in the 29 PAN people with two visits: the share of marks of one visit marked again at the other, and in the map of another person.
Usage: python marks_known_data.py <marks_confirm.jsonl.gz> <marks_pan.jsonl.gz> <folder posthoc/> <out.json>
"""
import gzip, json, re, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marks as M  # noqa: E402

read = lambda p: [json.loads(x) for x in (gzip.open if str(p).endswith(".gz") else open)(p, "rt", encoding="utf-8") if x.strip()]


def independent(confirm, folder):
    passed = {r["scan"] for r in read(folder / "conf2/rows_conf2-h.jsonl") if r["tool"] == "FLAMeS" and r["status"] == "ok"}; have = {r["scan"]: r for r in read(confirm) if r["status"] == "ok"}
    study = {r["case"]: {"marks": r["components"]} for r in read(folder / "young_pos.jsonl")}; every = {**have, **study}
    groups = {"Bonn": sorted(s for s in passed if "_Bonn_" in s), "Leipzig, younger than 50": sorted(s for s in study if s.startswith("Leipzig")), "NIMH, younger than 50": sorted(s for s in study if s.startswith("NIMH")), "Leipzig and NIMH, younger than 50": sorted(study)}
    assert all(s in every for g in groups.values() for s in g), "a map is missing"
    out = M.at_random(groups, every)
    for name, scans in groups.items(): out[name]["each_mark_once"] = sum(M.met_once(M.big(every[s]["marks"])) for s in scans)
    return out


def two_visits(pan):
    per = defaultdict(dict)
    for r in read(pan): person, visit = re.match(r"PAN_(sub-\w+)_v(\d)", r["scan"]).groups(); per[person][visit] = r
    pairs = {p: [M.pair(v[a], v[b]) for a, b in (("1", "2"), ("2", "1"))] for p, v in per.items()}; people = sorted(per)
    other = {p: [M.pair(per[p]["1"], per[people[(i + j) % len(people)]]["2"], False) for j in range(1, 6)] for i, p in enumerate(people)}
    return {"one_person_two_visits": M.summary(pairs, 2 * len(people), {"failed": 0, "poor": 0}), "another_person": M.summary(other, 5 * len(people), {"failed": 0, "poor": 0})}


if __name__ == "__main__":
    confirm, pan, folder, out = sys.argv[1:5]
    result = {"note": "post hoc, computed on 2026-12-24 with marks.py", "at_random": independent(confirm, Path(folder)), "same_place_pan": two_visits(pan)}
    Path(out).write_text(json.dumps(result, indent=1), encoding="utf-8"); print(json.dumps(result, indent=1))
