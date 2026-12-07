"""CONFIRMATION_PLAN_v2 runner: applies the frozen zones.py, byte for byte, to the masks of a v2 run.
Usage: python run_zones_v2.py <run: conf2-m|conf2-h> <code dir> <work dir> <scan list> <out.jsonl>
The only change is where the masks are read from (Amendment 2: the lent project's bucket instead of the closed research
bucket); the SHA-256 of zones.py is checked against the value frozen in CONFIRMATION_PLAN_v2.md before anything runs.
The access token comes from the gcloud configuration in CLOUDSDK_CONFIG (never printed).
"""
import hashlib, subprocess, sys
from pathlib import Path

FROZEN = "18540b30b7004811f42104ad4b0be91c4b3f5d82118ed00cc10ccff5c5b63c3b"
OLD = "b/mstool-research-data/o/p1run%2Fmain-1%2Fmasks%2F"
NEW = "b/mstool-p2-gemini-1206-batch/o/p1run%2F{run}%2Fmasks%2F"

run, code, work, scan_list, out_path = sys.argv[1:6]
assert run in ("conf2-m", "conf2-h"), run
source = (Path(__file__).parent / "zones.py").read_bytes()
assert hashlib.sha256(source).hexdigest() == FROZEN, "zones.py is not the frozen rule"
text = source.decode()
assert text.count(OLD) == 1
token = subprocess.run("gcloud auth print-access-token", shell=True, capture_output=True, text=True).stdout.strip()
sys.argv = ["zones.py", code, work, scan_list, out_path, token]
exec(compile(text.replace(OLD, NEW.format(run=run)), "zones.py", "exec"), {"__name__": "__main__"})
