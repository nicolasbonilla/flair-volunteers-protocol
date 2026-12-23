"""app_equivalence.py, unchanged, in its "study" mode on a CONFIRMATION_PLAN_v2 run (FLAMeS components of the saved masks).
Usage: python run_app_equivalence_v2.py <run: conf2-m|conf2-h> <code dir> <backend dir> <work dir> <scan list> <out.jsonl>
Only where the masks are read changes (Amendment 2: the lent project's bucket and the run's folder); the withdrawn sets of
2026-12-04 (SibBMS, Ljubljana, MSLesSeg held out) are no longer used.
"""
import sys
from pathlib import Path

run, code, backend, work, scan_list, out_path = sys.argv[1:7]
assert run in ("conf2-m", "conf2-h"), run
text = (Path(__file__).parent / "app_equivalence.py").read_text(encoding="utf-8")
for old, new in (("b/mstool-research-data/o/", "b/mstool-p2-gemini-1206-batch/o/"), ("p1run/main-1/masks/", f"p1run/{run}/masks/")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
sys.argv = ["app_equivalence.py", code, backend, work, "study", scan_list, out_path]
exec(compile(text, "app_equivalence.py", "exec"), {"__name__": "__main__"})
