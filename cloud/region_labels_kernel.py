"""Kernel that assigns the regions of every mark with the labels of two other programs (posthoc/REGION_LABELS_PLAN.md). Kaggle, processor only, December 24, 2026.

It reads only what the study stored for each scan (the maps of the five tools and three sets of anatomical labels); no image is downloaded. It writes one line per scan and prints only
the number of scans and of errors: the regions stay in rows.jsonl, which is counted once, later (region_labels.py count).
Two lines are put in front of this file when it is sent: SCANS (the 147 people of the primary analysis and the 76 Bonn controls analyzed) and CODE (the programs, unchanged, as text).
"""
import glob, json, subprocess, sys, tarfile, time
from pathlib import Path
T0 = time.time(); OUT, W = Path("/kaggle/working"), Path("/tmp/w"); (W / "maps").mkdir(parents=True, exist_ok=True)
def log(*x): print(f"[{(time.time() - T0) / 60:6.1f} min]", *x, flush=True)
for name, text in CODE.items():
    (W / name).parent.mkdir(parents=True, exist_ok=True); (W / name).write_text(text, encoding="utf-8")
want = {f"{s}.tgz" for s in SCANS}
for t in sorted(glob.glob("/kaggle/input/**/mstool-archive-msr-0*.tar.bin", recursive=True)):
    with tarfile.open(t) as q:
        for m in q:
            n = m.name.lstrip("./")
            if n.startswith(("p1run/main-1/masks/", "p1run/confirm-v2h/masks/")) and Path(n).name in want:
                (W / "maps" / Path(n).name).write_bytes(q.extractfile(m).read()); want.discard(Path(n).name)
log("maps read", len(SCANS) - len(want), "missing", sorted(want))
assert not want
(W / "scans.txt").write_text("\n".join(SCANS))
subprocess.run([sys.executable, str(W / "posthoc/region_labels.py"), "rows", str(W / "maps"), str(W / "scans.txt"), str(OUT / "rows.jsonl")], check=True)
rows = [json.loads(line) for line in open(OUT / "rows.jsonl")]
log("END", len(rows), "scans; errors", sum("error" in r for r in rows))
for r in rows:
    if "error" in r: print(r["scan"], r["error"][-600:])
