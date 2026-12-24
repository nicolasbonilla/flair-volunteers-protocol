"""Puts what cloud/region_check_kernel.py returned where the window reads it (REGION_CHECK_PLAN.md): one image file per person, named with a random code, and the list of
marks in the order drawn. The list holds the block, the position, the code, and the number of the mark: no person, no site, no region.

Usage: python region_check_unpack.py <folder with rows.jsonl, practice.json, and block0..8.tar> <region_check_order.csv> <folder of images>
"""
import csv
import hashlib
import json
import sys
import tarfile
from pathlib import Path


def unpack(source, order_file, target):
    source, target = Path(source), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    rows = {}
    for line in open(source / "rows.jsonl", encoding="utf-8"):
        r = json.loads(line)
        assert "error" not in r, (r["code"], r["error"][-300:])
        rows[r["code"]] = r
    order = list(csv.DictReader(open(order_file, encoding="utf-8")))
    assert all(rows[r["code"]]["scan"] == r["scan"] for r in order)
    for block in range(9):
        with tarfile.open(source / f"block{block}.tar") as tar:
            for m in tar:
                code = Path(m.name).stem
                assert m.isfile() and m.name == f"{code}.npz" and code in rows, m.name
                raw = tar.extractfile(m).read()
                assert hashlib.sha256(raw).hexdigest() == rows[code]["sha256"], code
                (target / m.name).write_bytes(raw)
    practice = json.load(open(source / "practice.json", encoding="utf-8"))
    listed = [{"block": 0, "position": i, "code": p["code"], "mark": p["mark"]} for i, p in enumerate(practice, start=1)]
    listed += [{"block": int(r["block"]), "position": int(r["position"]), "code": r["code"], "mark": int(r["mark"])} for r in order]
    assert all((target / f"{m['code']}.npz").exists() and m["mark"] < rows[m["code"]]["marks"] for m in listed)
    with open(target / "list.json", "w", encoding="utf-8") as f:
        json.dump(listed, f)
    return rows, practice, listed


if __name__ == "__main__":
    rows, practice, listed = unpack(*sys.argv[1:4])
    print("people", len(rows), "practice marks", len(practice), "marks in the order", len(listed) - len(practice), "MB", round(sum(f.stat().st_size for f in Path(sys.argv[3]).glob("*.npz")) / 1e6))
    # with a T1-weighted image in the wrong place, its ventricles would not come out dark
    print("ventricle to white matter, highest: T1", max(r["t1_ventricle_to_white_matter"] for r in rows.values()), "FLAIR", max(r["flair_ventricle_to_white_matter"] for r in rows.values()))
