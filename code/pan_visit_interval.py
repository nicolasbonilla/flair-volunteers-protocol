"""Interval between the two visits of the 29 PAN people with two visits (descriptive; added December 23, 2026, after all results).
Reads the public acquisition times of OpenNeuro ds007522 (the provider shifts them by a constant 1-15 days per person, so the
difference between two visits of one person is kept) and writes the median, the quartiles, and the range in days.
Usage: python code/pan_visit_interval.py <out.json>
"""
import csv, datetime, io, json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
people = {}
for line in open(ROOT / "worklists/pan_lst3.tsv", encoding="utf-8"):
    if line.strip() and not line.startswith("#"):
        scan, flair = line.split("\t")[:2]
        people.setdefault(scan[4:-3], {})[scan[-2:]] = flair


def when(url):
    folder, name = url.rsplit("/anat/", 1)
    session = "_".join(name.split("_")[:2])
    text = urllib.request.urlopen(f"{folder}/{session}_scans.tsv", timeout=60).read().decode("utf-8")
    rows = [r for r in csv.DictReader(io.StringIO(text), delimiter="\t") if "FLAIR" in r["filename"]]
    return datetime.datetime.fromisoformat(rows[0]["acq_time"][:19])


def one(item):
    person, v = item
    return person, (when(v["v2"]) - when(v["v1"])).days


with ThreadPoolExecutor(8) as pool:
    days = dict(pool.map(one, sorted(people.items())))
d = np.array(list(days.values()))
q = np.percentile(d, [25, 50, 75])
out = {"people": len(d), "median_days": float(q[1]), "quartiles_days": [float(q[0]), float(q[2])], "range_days": [int(d.min()), int(d.max())],
       "median_years": round(float(q[1]) / 365.25, 2), "range_years": [round(int(d.min()) / 365.25, 2), round(int(d.max()) / 365.25, 2)]}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=1)
print(out)
