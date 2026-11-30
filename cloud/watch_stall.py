"""Read the log of supervise.py and exit with one line when a shard has had no new scan for too long, or when the run ends.

Usage: python watch_stall.py <supervise log> [minutes without progress, default 150]
Operation only: reads the log, never touches the cloud (run main-1, 2026-11-28: two machines sat idle 5 h unnoticed).
"""
import ast
import re
import sys
import time

log, limit = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 150
last_left, since = {}, {}
while True:
    text = open(log, encoding="utf-8", errors="replace").read()
    end = re.search(r"STEP 1 COMPLETE|STOP[^\n]*|stopping[^\n]*", text)
    if end:
        print("RUN ENDED:", end.group(0)); sys.exit(0)
    lines = re.findall(r"^(\d\d:\d\d) done (\d+)/(\d+) left by shard (\{[^}]*\})", text, re.M)
    if lines:
        clock, done, total, left = lines[-1]
        left = ast.literal_eval(left)
        now = time.time()
        for shard, n in left.items():
            if last_left.get(shard) != n:
                last_left[shard], since[shard] = n, now
            elif n and now - since[shard] > limit * 60:
                print(f"STALL: machine {shard} without a new scan for {limit:.0f} min ({clock}, done {done}/{total}, left {left})")
                sys.exit(1)
    time.sleep(300)
