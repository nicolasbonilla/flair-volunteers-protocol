"""Work lists of posthoc/CONFIRMATION_PLAN_v2.md (written 2026-12-05, before any image of these sets was downloaded).

Usage: python confirm_v2_worklist.py [out folder, default ../worklists]
Reads file names, participants tables and annex keys of each OpenNeuro set at one fixed version (as cohort.py and make_worklist.py,
whose functions are reused unchanged), and the central directory and two small tables of the Muslim zip on Mendeley Data by HTTP
range requests (about 0.2 MB; no image is downloaded). First visit only.

Sets and choices (each one written before any image was read):
  C-H   Bonn ds004199 1.0.6: group "hc" (85); 3D FLAIR acq-T2sel (flair_32ch_iso_1.0_T2sel, Siemens TrioTim, 1 mm) in all 85;
        T1w acq-iso08, else acq-sag111. Age: 5-year band codes of participants.json (5 = 21-25 ... 13 = 61-65).
  C-H2  ds004712 2.0.1 (ON-Harmony, healthy): the only session with a FLAIR (GE MR750, ses-NOT3GEM001), T1w of the same session.
        ds004332 1.3.0 (Copenhagen, healthy): the still runs only, prospective motion correction off, without reacquisition:
        acq-flairpmcoff_rec-wore_run-01 FLAIR ("moco_off_still") and acq-mpragepmcoff_rec-wore_run-01 T1w ("moco_off_still");
        files are uncompressed .nii (vm_scans.sh gzips them after the checksum, without changing their content).
        ds004958 1.0.0 (FreeSurfer Maintenance, controls): FLAIR acq-t2flair_T2w (3D, 1.05 mm); T1w acq-mprageVnav_T1wRMS (the RMS of
        the 4-echo MPRAGE), else echo 1 magnitude.
        ds007908 1.1.0 (Cornell) group "control" (8).
  C-M   ds007908 1.1.0 group "patient" (20). C-H2 and C-M of Cornell: 3D FLAIR SPACE FS 0.8 mm in 26 of 28; sub-1985 (patient) 0.98 mm
        SPACE FS; sub-9005 (control) "SAG T2FLAIR 1x1x1" (3D, TR 7.6 s, TI 2.45 s). All kept: the plan's sets are whole sets.
  C-M2  Muslim, Mendeley 8bctsm8jz7 v1 (one zip, SHA-256 published by Mendeley and pinned below): Patient-N/N-Flair.nii and N-T1.nii.
        Separate list: these NIfTI files carry no geometry (qform and sform codes 0, voxel 1 x 1 x 1 mm, no units; 18-25 slices);
        the real slice spacing (4.9-8.5 mm, table 2 of the data set) and the in-plane pixel size (not given) are not in the files.
Outputs (in the out folder):
  confirm_v2_healthy.tsv (C-H + C-H2, all five tools), confirm_v2_ms.tsv (C-M, FLAMeS + anatomy + registration check),
  confirm_v2_muslim.tsv (C-M2, same tools as C-M), confirm_v2.tsv (the three, in this order),
  confirm_v2_people.csv (one row per scan: set, source, versions, commit, group, age, band, files, checks), confirm_v2_counts.json.
Columns of the .tsv lists as make_worklist.py: scan_id, flair_url, t1_url, flair_check, t1_check. A Muslim url is
"zip+<archive url>#<member>" and its check is the SHA-256 of the archive; vm_scans.sh reads the member with its CRC-32.
"""
import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from cohort import read_version, visits          # noqa: E402  (frozen study code, reused unchanged)
from make_worklist import S3, annex_hashes       # noqa: E402

GZ = r"\.nii\.gz$"
# set, source, data set, version, FLAIR pattern, T1w patterns in order of preference, group column, groups kept, age column, list
SETS = [
    ("CH", "Bonn", "ds004199", "1.0.6", r"_acq-T2sel_FLAIR" + GZ, [r"_acq-iso08_T1w" + GZ, r"_acq-sag111_T1w" + GZ],
     "group", ("hc",), "age_scan", "healthy"),
    ("CH2", "ONHarmony", "ds004712", "2.0.1", r"_FLAIR" + GZ, [r"_T1w" + GZ], None, None, "age", "healthy"),
    ("CH2", "Copenhagen", "ds004332", "1.3.0", r"_acq-flairpmcoff_rec-wore_run-01_FLAIR\.nii$",
     [r"_acq-mpragepmcoff_rec-wore_run-01_T1w\.nii$"], "group", ("subject",), "age", "healthy"),
    ("CH2", "FSM", "ds004958", "1.0.0", r"_acq-t2flair_T2w" + GZ,
     [r"_acq-mprageVnav_T1wRMS" + GZ, r"_acq-mprageVnav_echo-1_part-mag_T1w" + GZ], "group", ("control",), "age", "healthy"),
    ("CH2", "Cornell", "ds007908", "1.1.0", r"_FLAIR" + GZ, [r"_T1w" + GZ], "group", ("control",), "age", "healthy"),
    ("CM", "Cornell", "ds007908", "1.1.0", r"_FLAIR" + GZ, [r"_T1w" + GZ], "group", ("patient",), "age", "ms"),
]
PLAN = {("CH", "ds004199"): 85, ("CH2", "ds004712"): 9, ("CH2", "ds004332"): 10, ("CH2", "ds004958"): 7,
        ("CH2", "ds007908"): 8, ("CM", "ds007908"): 20, ("CM2", "8bctsm8jz7"): 60}
MUSLIM_URL = ("https://data.mendeley.com/public-files/datasets/8bctsm8jz7/files/9356efeb-dcd8-4213-a2d4-8febe9f1a5db/"
              "file_downloaded")
MUSLIM_SHA256 = "c90f0f47c9e1a5e0fafc87b77dfcbcb09ac0cf9ffdaa333aaec1b9c63d31a7b3"     # Mendeley public API, read 2026-12-05
MUSLIM_SIZE = 745030828
MUSLIM_API = "https://data.mendeley.com/public-api/datasets/8bctsm8jz7/files?folder_id=root&version=1"


def bonn_band(code):
    """Bonn age_scan code k -> '5k-4 to 5k' years (participants.json: 5 = 21-25 years ... 13 = 61-65 years)."""
    k = int(code)
    return f"{5 * k - 4}-{5 * k}"


def age_group(age):
    """Lower end of the age or band, as cohort.age_group: <50 or >=50."""
    found = re.match(r"\s*(\d+)", age or "")
    return "" if not found else ("<50" if int(found.group(1)) < 50 else ">=50")


class Ranged(io.RawIOBase):
    """Read-only file over HTTP range requests (the zip's central directory and two small tables only)."""

    def __init__(self, url):
        self.pos, self.fetched = 0, 0
        head = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": "research-client"}),
                                      timeout=60)
        self.url = head.geturl()                              # Mendeley redirects to its file store, which serves ranges
        self.size = int(head.headers["Content-Range"].split("/")[1])

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        return self.pos

    def readinto(self, buffer):
        n = min(len(buffer), self.size - self.pos)
        if n <= 0:
            return 0
        request = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"})
        data = urllib.request.urlopen(request, timeout=60).read()
        buffer[:len(data)] = data
        self.pos += len(data)
        self.fetched += len(data)
        return len(data)


def muslim():
    """Rows of C-M2 from the zip's central directory; ages from its table 1."""
    listed = json.load(urllib.request.urlopen(urllib.request.Request(MUSLIM_API, headers={"User-Agent": "research-client"}),
                                              timeout=60))
    content = listed[0]["content_details"]
    if (content["sha256_hash"], content["size"]) != (MUSLIM_SHA256, MUSLIM_SIZE) or len(listed) != 1:
        raise SystemExit("Muslim: the Mendeley file differs from the pinned one")
    source = Ranged(MUSLIM_URL)
    archive = zipfile.ZipFile(io.BufferedReader(source, 65536))
    names = set(archive.namelist())
    import openpyxl                                           # only here: the table of ages is an Excel file
    sheet = openpyxl.load_workbook(io.BytesIO(archive.read("Supplementary Table 1 for patient info .xlsx")), data_only=True).active
    rows = list(sheet.iter_rows(values_only=True))
    header = next(i for i, r in enumerate(rows) if r and r[0] == "ID")
    age = {int(r[0]): str(r[2]) for r in rows[header + 1:] if r and isinstance(r[0], (int, float))}
    people, missing = [], []
    for n in range(1, 61):
        flair, t1 = f"Patient-{n}/{n}-Flair.nii", f"Patient-{n}/{n}-T1.nii"
        if flair in names and t1 in names:
            people.append((f"Patient-{n}", flair, t1, age.get(n, "")))
        else:
            missing.append({"person": f"Patient-{n}", "why": "no FLAIR" if flair not in names else "no T1w"})
    print(f"Muslim: {source.fetched} bytes read by range requests", file=sys.stderr)
    return people, missing


def main(out):
    out = Path(out)
    people_rows, lists, counts = [], {"healthy": [], "ms": [], "muslim": []}, {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        cache = {}
        for set_name, source, dataset, version, flair, t1, gcol, keep, acol, run in SETS:
            if dataset not in cache:
                cache[dataset] = read_version(dataset, version, Path(folder) / "names")
            commit, names, table = cache[dataset]
            found = visits(names, flair, t1)
            group = {("sub-" + r["participant_id"]).replace("sub-sub-", "sub-"): (r[gcol] if gcol else "healthy") for r in table}
            age = {("sub-" + r["participant_id"]).replace("sub-sub-", "sub-"): r[acol] for r in table}
            wanted = sorted(p for p, g in group.items() if keep is None or g in keep)
            chosen = [p for p in wanted if p in found]
            missing = [{"person": p, "why": "no FLAIR of the plan with a T1w in the same visit"} for p in wanted if p not in found]
            paths = sorted({f for p in chosen for f in found[p][0][1:]})
            hashes = annex_hashes(dataset, version, commit, paths, Path(folder) / f"keys-{set_name}") if paths else {}
            for p in chosen:
                session, flair_file, t1_file = found[p][0]
                band = bonn_band(age[p]) if dataset == "ds004199" else age[p]
                scan = f"{set_name}_{source}_{p}_v1"
                row = {"scan_id": scan, "set": set_name, "source": source, "dataset": dataset, "version": version,
                       "commit": commit, "person": p, "session": session, "group": "MS" if group[p] == "patient" else "control",
                       "age": age[p], "age_years": band, "age_group": age_group(band),
                       "band_ends_at_45_or_less": int(int(band.split("-")[-1]) <= 45) if dataset == "ds004199" else "",
                       "flair": flair_file, "t1": t1_file, "flair_check": hashes[flair_file], "t1_check": hashes[t1_file],
                       "list": run}
                people_rows.append(row)
                lists[run].append((scan, f"{S3}/{dataset}/{flair_file}", f"{S3}/{dataset}/{t1_file}", row["flair_check"],
                                   row["t1_check"]))
            counts[f"{set_name} {source} {dataset}"] = {
                "version": version, "commit": commit, "in_plan": PLAN[(set_name, dataset)], "listed": len(chosen),
                "group_without_this_flair": len(missing),      # people of the group never scanned with it (not in the plan)
                "missing": missing if len(chosen) < PLAN[(set_name, dataset)] else [], "age_group": dict(Counter(age_group(bonn_band(age[p]) if dataset == "ds004199" else age[p])
                                                              for p in chosen)),
                "t1_kind": dict(Counter(re.sub(r"sub-[^_]+_(ses-[^_]+_)?", "", found[p][0][2]) for p in chosen))}
        if "CH Bonn ds004199" in counts:
            counts["CH Bonn ds004199"]["band_ends_at_45_or_less"] = sum(
                r["band_ends_at_45_or_less"] == 1 for r in people_rows if r["dataset"] == "ds004199")
    chosen, missing = muslim()
    for person, flair_file, t1_file, age in chosen:
        scan = f"CM2_Muslim_{person}_v1"
        check = f"sha256:{MUSLIM_SHA256}"
        people_rows.append({"scan_id": scan, "set": "CM2", "source": "Muslim", "dataset": "mendeley:8bctsm8jz7", "version": "1",
                            "commit": f"zip sha256 {MUSLIM_SHA256}", "person": person, "session": "", "group": "MS", "age": age,
                            "age_years": age, "age_group": age_group(age), "band_ends_at_45_or_less": "", "flair": flair_file,
                            "t1": t1_file, "flair_check": check, "t1_check": check, "list": "muslim"})
        lists["muslim"].append((scan, f"zip+{MUSLIM_URL}#{flair_file}", f"zip+{MUSLIM_URL}#{t1_file}", check, check))
    counts["CM2 Muslim 8bctsm8jz7"] = {"version": "1", "zip_sha256": MUSLIM_SHA256, "in_plan": 60, "listed": len(chosen),
                                       "missing": missing, "age_group": dict(Counter(age_group(a) for *_, a in chosen)),
                                       "note": "NIfTI files without geometry (qform/sform 0, voxel 1 x 1 x 1 mm)"}
    for name, rows in lists.items():
        (out / f"confirm_v2_{name}.tsv").write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    (out / "confirm_v2.tsv").write_text("".join("\t".join(r) + "\n" for n in ("healthy", "ms", "muslim") for r in lists[n]),
                                        encoding="utf-8", newline="\n")
    with open(out / "confirm_v2_people.csv", "w", newline="\n", encoding="utf-8") as f:
        writer = csv.DictWriter(f, people_rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(people_rows)
    counts["lists"] = {n: len(r) for n, r in lists.items()}
    (out / "confirm_v2_counts.json").write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(counts, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "worklists")
