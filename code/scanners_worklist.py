"""Work list of posthoc/SCANNER_PLAN.md (written 2026-12-23, before any image of it was downloaded).

Usage: python scanners_worklist.py <info.json> <out folder>
  info.json: header and sidecar facts of every T1w and FLAIR of ds004712 (read by HTTP; no image downloaded)
Reads file names and annex keys of OpenNeuro ds004712 at version 2.0.1 with the functions of cohort.py and make_worklist.py, unchanged.
A session is eligible with exactly one 3D FLAIR (suffix T2w, or FLAIR on the GE MR750) and exactly one T1w.
Outputs: scanners.tsv (scan_id, flair_url, t1_url, flair_check, t1_check), the 80 scans of the primary set first; scanners_people.csv.
"""
import csv, json, re, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
for folder in (HERE, HERE.parent / "code"):
    sys.path.insert(0, str(folder))
from cohort import read_version          # noqa: E402  (frozen study code, reused unchanged)
from make_worklist import S3, annex_hashes  # noqa: E402

PRIMARY = ("NOT1ACH", "NOT2ING", "OXF1PRI", "OXF2PRI")
NAMES = {"NOT1ACH": "Philips Achieva, Nottingham", "NOT2ING": "Philips Ingenia, Nottingham", "NOT3GEM": "GE Discovery MR750, Nottingham", "NOT4GEP": "GE Signa Premier, Nottingham",
         "OXF1PRI": "Siemens Prisma 32 channels, Oxford", "OXF2PRI": "Siemens Prisma 64 channels, Oxford", "OXF3TRI": "Siemens Trio, Oxford", "OXF4GEP": "GE Signa Premier, Oxford"}


def sessions(info):
    """(person, scanner, session) -> {'t1': [...], 'flair': [...]}; a FLAIR counts only when it was acquired in 3D."""
    out = defaultdict(lambda: {"t1": [], "flair": []})
    for key, _, voxel, facts in info:
        person, scanner, session, name = re.search(r"(sub-\d+)/ses-([A-Z0-9]+?)(00\d)/anat/(\S+)$", key).groups()
        if name.endswith("_T1w.nii.gz"):
            out[(person, scanner, int(session))]["t1"].append(name)
        elif facts.get("MRAcquisitionType") == "3D" and "FLAIR" in facts.get("SeriesDescription", "").upper():
            out[(person, scanner, int(session))]["flair"].append((name, voxel, facts.get("EchoTime")))
    return out


def main(info_path, out):
    found = sessions(json.load(open(info_path)))
    eligible = {k: v for k, v in found.items() if len(v["t1"]) == 1 and len(v["flair"]) == 1}
    left_out = sorted(set(found) - set(eligible))
    order = lambda k: (not (k[1] in PRIMARY and k[2] == 1), k[2] != 1, k[0], k[1], k[2])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        commit, files, table = read_version("ds004712", "2.0.1", Path(tmp) / "names")
        rows, wanted = [], []
        for person, scanner, session in sorted(eligible, key=order):
            v = eligible[(person, scanner, session)]
            base = f"{person}/ses-{scanner}{session:03d}/anat/"
            rows.append((person, scanner, session, base + v["flair"][0][0], base + v["t1"][0], v["flair"][0][1], v["flair"][0][2]))
            wanted += [rows[-1][3], rows[-1][4]]
        if not set(wanted) <= set(files):
            raise SystemExit("a file of the list is not in version 2.0.1")
        check = annex_hashes("ds004712", "2.0.1", commit, wanted, Path(tmp) / "keys")
    ages = {r["participant_id"]: r for r in table}
    out = Path(out)
    with open(out / "scanners.tsv", "w", newline="\n") as f, open(out / "scanners_people.csv", "w", newline="", encoding="utf-8") as g:
        w = csv.writer(g, lineterminator="\n")
        w.writerow("scan_id person scanner scanner_name session primary_set processed_before age sex voxel_mm echo_time_ms flair t1 flair_check t1_check commit".split())
        for person, scanner, session, flair, t1, voxel, echo in rows:
            scan = f"SC_{scanner}_{person}_s{session}"
            f.write("\t".join((scan, f"{S3}/ds004712/{flair}", f"{S3}/ds004712/{t1}", check[flair], check[t1])) + "\n")
            w.writerow((scan, person, scanner, NAMES[scanner], session, int(scanner in PRIMARY and session == 1), int(scanner == "NOT3GEM"), ages[person]["age"], ages[person]["sex"],
                        "x".join(str(x) for x in voxel), round(1000 * echo, 1), flair, t1, check[flair], check[t1], commit))
    print(len(rows), "scans;", sum(r[1] in PRIMARY and r[2] == 1 for r in rows), "in the primary set; left out:", left_out)
    print(Counter(r[1] for r in rows))


if __name__ == "__main__":
    main(*sys.argv[1:3])
