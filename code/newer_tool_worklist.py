"""Lists of posthoc/GROUPS_PLAN.md, parts D and E, taken from the frozen lists of the study (written 2026-12-23). Nothing is downloaded.

Usage: python newer_tool_worklist.py [out folder, default ../worklists]
  newer_tool.csv, newer_tool.tsv  the 154 people of the primary population: healthy adults younger than 50 of Leipzig and NIMH, the 7 whose scan failed the
                                  registration check included; first visit; addresses and checksums as in main.tsv
  mirroring.tsv                   15 of the analyzed people of each site, drawn at random (seed 20261223)
"""
import csv, sys
from pathlib import Path

import numpy as np

HERE, SEED, PER_SITE = Path(__file__).resolve().parent, 20261223, 15


def main(out):
    address = {x.split("\t")[0]: x.rstrip("\r\n") for x in open(HERE.parent / "worklists/main.tsv", encoding="utf-8") if x.strip()}
    ok = {f"{r['cohort']}_{r['person']}_v{r['visit']}": r["status"] for r in csv.DictReader(open(HERE.parent / "results/decisions.csv", encoding="utf-8")) if r["tool"] == "FLAMeS"}
    rows = [dict(scan_id=f"{r['cohort']}_{r['person']}_v1", site=r["cohort"], person=r["person"], analyzed=int(ok[f"{r['cohort']}_{r['person']}_v1"] == "ok"))
            for r in csv.DictReader(open(HERE / "cohort_list.csv", encoding="utf-8")) if r["cohort"] in ("Leipzig", "NIMH") and r["development"] == "0" and r["visit"] == "1" and r["age_group"] == "<50"]
    rows.sort(key=lambda r: r["scan_id"]); count = {s: (sum(r["site"] == s for r in rows), sum(r["site"] == s and r["analyzed"] for r in rows)) for s in ("Leipzig", "NIMH")}
    assert count == {"Leipzig": (81, 74), "NIMH": (73, 73)}, count          # the primary population of the study: 154 people, 147 analyzed
    draw = np.random.default_rng(SEED); chosen = []
    for site in ("Leipzig", "NIMH"):
        mine = [r["scan_id"] for r in rows if r["site"] == site and r["analyzed"]]; chosen += sorted(mine[i] for i in draw.choice(len(mine), PER_SITE, replace=False))
    out = Path(out); lines = lambda scans: "".join(address[s] + "\n" for s in scans)
    with open(out / "newer_tool.csv", "w", newline="\n", encoding="utf-8") as f: w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    (out / "newer_tool.tsv").write_text(lines(r["scan_id"] for r in rows), encoding="utf-8", newline="\n"); (out / "mirroring.tsv").write_text(lines(chosen), encoding="utf-8", newline="\n"); print(count, chosen)


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "worklists")
