"""CONFIRMATION_PLAN_v2, descriptive item 3: the 15 mm size cut of PROTOCOL_v6 section 16 E1, per tool, on a v2 run's saved masks.
Usage: python run_e1_v2.py <run: conf2-m|conf2-h> <code dir> <work dir> <scan list> <out.jsonl>   (appends; skips scans in out)
Each masks/<scan>.tgz of the lent project's bucket (Amendment 2) is copied, only the files e_rows.py reads are extracted (by base
name, nothing else), code/e_rows.py runs unchanged, and the folder is emptied. A scan whose masks are not there yet is skipped.
"""
import json, subprocess, sys, tarfile
from pathlib import Path

run, code, work, scan_list, out_path = sys.argv[1:6]
assert run in ("conf2-m", "conf2-h"), run
sys.path.insert(0, code)
from e_rows import rows
from guarantee import MASKS

WANTED = set(MASKS.values()) | {"labels_on_flair.nii.gz"}
BUCKET = f"gs://mstool-p2-gemini-1206-batch/p1run/{run}/masks"
present = {Path(l.strip()).name[:-4] for l in subprocess.run(f"gcloud storage ls {BUCKET}/", shell=True, capture_output=True,
                                                                 text=True).stdout.splitlines() if l.strip().endswith(".tgz")}
done = {json.loads(l)["scan"] for l in open(out_path) if l.strip()} if Path(out_path).exists() else set()
for scan in [l.split()[0] for l in open(scan_list) if l.strip()]:
    if scan in done or scan not in present:
        continue
    w = Path(work) / scan
    w.mkdir(parents=True, exist_ok=True)
    tgz = w / "masks.tgz"
    subprocess.run(f'gcloud storage cp "{BUCKET}/{scan}.tgz" "{tgz}" --quiet', shell=True, capture_output=True)
    try:
        with tarfile.open(tgz) as t:
            for m in t.getmembers():
                if m.isfile() and Path(m.name).name in WANTED:
                    (w / Path(m.name).name).write_bytes(t.extractfile(m).read())
        out = [dict(r, scan=scan) for r in rows(str(w), scan)]
    except Exception as error:
        out = [{"scan": scan, "tool": "all", "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]}]
    with open(out_path, "a") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    for p in w.iterdir():
        p.unlink()
    w.rmdir()
    print(scan, flush=True)
