"""The two runs of the confirmation (posthoc/CONFIRMATION_PLAN_v2.md): the one that was cut short on December 6 and never read, and the one that was counted.
Reason and dates: posthoc/CONFIRMATION_v2_NOTE_2026-12-24.md. Nothing is estimated; the decisions and the whole rows of the same scans are compared.
Usage: python compare_runs.py <folder with rows_run1.jsonl> <folder with rows_conf2-h.jsonl and rows_conf2-m.jsonl> <out.json>"""
import json
import sys
from pathlib import Path

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
GROUPS = {"Bonn controls": "CH_Bonn", "other controls": "CH2_", "people with MS (Cornell)": "CM_Cornell"}


def rows(path):
    return {(r["scan"], r["tool"]): r for r in (json.loads(x) for x in open(path, encoding="utf-8") if x.strip())}


def main(first, second, out):
    one = rows(Path(first) / "rows_run1.jsonl"); two = {}
    for name in ("rows_conf2-h.jsonl", "rows_conf2-m.jsonl"): two.update(rows(Path(second) / name))
    result = {"scans_in_the_first_run": len({s for s, _ in one}), "scans_only_in_the_counted_run": sorted({s for s, _ in two} - {s for s, _ in one}), "tools": {}}
    for tool in TOOLS:
        t = {"scans": 0, "failed_in_both": 0, "status_differs": [], "completed_in_both": 0, "whole_row_the_same": 0, "decision_differs": [], "pattern": {}}
        for (scan, name), a in one.items():
            if name != tool: continue
            b = two[scan, tool]; t["scans"] += 1
            if a["status"] != b["status"]: t["status_differs"].append(scan); continue
            if a["status"] != "ok": t["failed_in_both"] += 1; continue
            t["completed_in_both"] += 1; t["whole_row_the_same"] += all(a.get(k) == b.get(k) for k in set(a) | set(b))
            if a["pattern"] != b["pattern"]: t["decision_differs"].append(scan)
        for group, start in GROUPS.items():
            same = [k for k in one if k[1] == tool and k[0].startswith(start) and one[k]["status"] == two[k]["status"] == "ok"]
            if same: t["pattern"][group] = {"first_run": sum(one[k]["pattern"] for k in same), "counted_run": sum(two[k]["pattern"] for k in same), "scans": len(same)}
        result["tools"][tool] = t
    Path(out).write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    for tool, t in result["tools"].items(): print(tool, t["completed_in_both"], "completed;", t["whole_row_the_same"], "rows the same;", len(t["decision_differs"]), "decisions differ;", t["pattern"])


if __name__ == "__main__":
    main(*sys.argv[1:4])
