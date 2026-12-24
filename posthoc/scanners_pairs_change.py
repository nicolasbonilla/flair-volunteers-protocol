"""The counts of posthoc/SCANNER_NOTE_2.md after posthoc/PLANS_CHANGE.md: scanners_pairs.py, unchanged, when LST-AI, MindGlide, WMH-SynthSeg, and SAMSEG were run only on the primary set.
Item 1 (pairs of sessions with different decisions) with FLAMeS alone; item 2 (LST-AI on the four scanners of the primary set) as planned; item 3 (FLAIR contrast) next to FLAMeS on every scanner.
Usage: python scanners_pairs_change.py <scanners_people.csv> <folder with rows_scanners.jsonl and contrast_scanners.jsonl> <out.json>"""
import csv, json, sys
from pathlib import Path

import scanners_pairs as S

ALONE, PRIMARY = "FLAMeS", "LST-AI"


def analyse(people, rows, contrast):
    primary = {r["scan_id"] for r in people if r["primary_set"] == "1"}; ran = {r["scan"] for r in rows if r["tool"] == PRIMARY}; assert primary <= ran, "LST-AI is missing in the primary set"
    kept = [r for r in rows if r["tool"] == ALONE or (r["tool"] == PRIMARY and r["scan"] in primary)] + [{"scan": r["scan_id"], "tool": PRIMARY, "status": "not run"} for r in people if r["scan_id"] not in primary]
    tools, S.TOOLS = S.TOOLS, (ALONE, PRIMARY)
    try: out = S.analyse(people, kept, contrast)
    finally: S.TOOLS = tools
    for k in ("failed", "pairs"): del out[k][PRIMARY]
    for c in out["contrast"].values(): c["pattern"] = {ALONE: c["pattern"][ALONE]}
    return {**out, "tools_run_only_on_the_primary_set": [t for t in tools if t != ALONE]}


if __name__ == "__main__":
    read = lambda f: [json.loads(x) for x in Path(f).read_text(encoding="utf-8").splitlines() if x.strip()]; folder = Path(sys.argv[2])
    r = analyse(list(csv.DictReader(open(sys.argv[1], encoding="utf-8"))), read(folder / "rows_scanners.jsonl"), read(folder / "contrast_scanners.jsonl"))
    Path(sys.argv[3]).write_text(json.dumps(r, indent=1), encoding="utf-8"); print(json.dumps(r, indent=1))
