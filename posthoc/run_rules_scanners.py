"""posthoc/SCANNER_PLAN.md: the zone rule and the 15-mm minimum lesion size, on masks kept on this computer.

Usage: python run_rules_scanners.py <masks folder> <code dir> <zones.py> <work dir> <scan list> <out folder>
  masks folder: <scan>.tgz, one per scan, with the masks of every tool and labels_on_flair.nii.gz
  writes zones_scanners.jsonl (zones.py, the frozen rule) and e1_scanners.jsonl (code/e_rows.py); scans already there are skipped
zones.py runs byte for byte: its SHA-256 is checked first, and its request for masks/<scan>.tgz, once sent to a bucket that is now
closed, is answered with the local file of the same name. No access token is asked for and nothing is sent anywhere.
"""
import hashlib, json, re, subprocess, sys, tarfile, types, urllib.request
from pathlib import Path

FROZEN = "18540b30b7004811f42104ad4b0be91c4b3f5d82118ed00cc10ccff5c5b63c3b"


def zone_rule(masks, code, zones, work, scan_list, out):
    source = Path(zones).read_bytes()
    assert hashlib.sha256(source).hexdigest() == FROZEN, "zones.py is not the frozen rule"

    def local_file(request, timeout=None):
        scan = re.fullmatch(r".*%2Fmasks%2F(.+)\.tgz\?alt=media", request.full_url).group(1)
        return open(Path(masks) / f"{scan}.tgz", "rb")

    present = Path(work) / "scans_with_masks.txt"                         # a scan without masks yet is left for another day, not a failure
    present.parent.mkdir(parents=True, exist_ok=True)
    present.write_text("".join(line for line in open(scan_list) if line.strip() and (Path(masks) / f"{line.split()[0]}.tgz").exists()))
    kept = urllib.request.urlopen, subprocess.run, sys.argv
    urllib.request.urlopen, subprocess.run = local_file, lambda *a, **k: types.SimpleNamespace(stdout="")     # zones.py only runs one command: the token
    sys.argv = ["zones.py", code, work, str(present), out, ""]
    try:
        exec(compile(source.decode(), "zones.py", "exec"), {"__name__": "__main__"})
    finally:
        urllib.request.urlopen, subprocess.run, sys.argv = kept


def size_cut(masks, code, work, scan_list, out):
    sys.path.insert(0, code)
    from e_rows import rows
    from guarantee import MASKS
    wanted = set(MASKS.values()) | {"labels_on_flair.nii.gz"}
    done = {json.loads(line)["scan"] for line in open(out) if line.strip()} if Path(out).exists() else set()
    for scan in [line.split()[0] for line in open(scan_list) if line.strip()]:
        if scan in done or not (Path(masks) / f"{scan}.tgz").exists():
            continue
        folder = Path(work) / scan
        folder.mkdir(parents=True, exist_ok=True)
        try:
            with tarfile.open(Path(masks) / f"{scan}.tgz") as t:
                for m in t.getmembers():
                    if m.isfile() and Path(m.name).name in wanted:
                        (folder / Path(m.name).name).write_bytes(t.extractfile(m).read())
            found = [dict(r, scan=scan) for r in rows(str(folder), scan)]
        except Exception as error:                                      # a failure, never a negative
            found = [{"scan": scan, "tool": "all", "status": "failed", "error": f"{type(error).__name__}: {error}"[:200]}]
        with open(out, "a") as f:
            f.writelines(json.dumps(r) + "\n" for r in found)
        for p in folder.iterdir():
            p.unlink()
        folder.rmdir()


if __name__ == "__main__":
    masks, code, zones, work, scan_list, out = sys.argv[1:7]
    zone_rule(masks, code, zones, work, scan_list, str(Path(out) / "zones_scanners.jsonl"))
    size_cut(masks, code, work, scan_list, str(Path(out) / "e1_scanners.jsonl"))
