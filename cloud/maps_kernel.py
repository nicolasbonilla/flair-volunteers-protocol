"""Kernel that packs the maps of the study in healthy people for publication (posthoc/pack_maps.py). Kaggle, processor only, December 24, 2026.

It reads what the study stored for each scan, writes one .tar per group, and takes every decision again from the packed files. No image is downloaded and nothing new is computed.
Four lines are put in front of this file when it is sent: PLAN (the scans of each .tar), FOLDERS (where the archive keeps them), CODE (the programs, unchanged, as text), and ROWS (the stored decisions, compressed).
"""
import base64, glob, gzip, json, subprocess, sys, tarfile, time
from pathlib import Path
T0 = time.time(); OUT, W = Path("/kaggle/working"), Path("/tmp/w"); (W / "maps").mkdir(parents=True, exist_ok=True)
def log(*x): print(f"[{(time.time() - T0) / 60:6.1f} min]", *x, flush=True)
for name, text in CODE.items():
    (W / name).parent.mkdir(parents=True, exist_ok=True); (W / name).write_text(text, encoding="utf-8")
for name, packed in ROWS.items(): (W / name).write_bytes(gzip.decompress(base64.b64decode(packed)))
(W / "plan.json").write_text(json.dumps(PLAN)); want = {f"{s}.tgz" for v in PLAN.values() for s in v}; total = len(want)
for t in sorted(glob.glob("/kaggle/input/**/mstool-archive-msr-0*.tar.bin", recursive=True)):
    with tarfile.open(t) as q:
        for m in q:
            n = m.name.lstrip("./")
            if n.startswith(tuple(FOLDERS)) and Path(n).name in want:
                (W / "maps" / Path(n).name).write_bytes(q.extractfile(m).read()); want.discard(Path(n).name)
    log(Path(t).name, "read; scans found", total - len(want))
assert not want, sorted(want)[:20]
subprocess.run([sys.executable, str(W / "posthoc/pack_maps.py"), str(W / "maps"), ",".join(str(W / n) for n in ROWS), str(W / "plan.json"), str(OUT), "4"], check=True)
(OUT / "done.jsonl").write_text(json.dumps({"scans": total}) + "\n"); log("END")
