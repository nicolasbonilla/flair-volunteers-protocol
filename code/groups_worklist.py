"""Work list of posthoc/GROUPS_PLAN.md (written 2026-12-23, before any image of these groups was downloaded).

Usage: python groups_worklist.py [out folder, default ../worklists]
Reads file names, participants tables, annex keys, and FLAIR sidecar files of two OpenNeuro data sets at one fixed version (functions of
cohort.py and make_worklist.py, unchanged). No image is downloaded.
  Stockholm  ds000201 1.0.3: every person of AgeGroup "Young" (20 to 30 years) with a FLAIR and a T1w in one session; the earliest such session.
             The FLAIR is stored under the name T2w: the sidecar gives "Sag CUBE T2 flair", 3D, spin echo with inversion recovery.
  Bonn       ds004199 1.0.6, group "fcd" (people with epilepsy and a focal cortical dysplasia): age bands 21-25 to 61-65 years (those of the controls) and a 3D FLAIR;
             T1w acq-iso08, else acq-sag111 (as for the controls of the confirmation). acq-T2sel is the FLAIR protocol of those controls.
Outputs: groups.tsv (scan_id, flair_url, t1_url, flair_check, t1_check) and groups_people.csv (one row per scan, with the file that holds the lesion
drawn by the providers).
"""
import csv, json, re, sys, tempfile, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from cohort import read_version, visits          # noqa: E402  (frozen study code, reused unchanged)
from confirm_v2_worklist import bonn_band        # noqa: E402
from make_worklist import S3, annex_hashes       # noqa: E402

GZ = r"\.nii\.gz$"
FACTS = ("SeriesDescription", "MRAcquisitionType", "ManufacturersModelName", "RepetitionTime", "EchoTime", "InversionTime")


def sidecar(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=60).read())


def main(out):
    out, rows = Path(out), []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        commit, names, table = read_version("ds000201", "1.0.3", Path(tmp) / "names")
        found = visits(names, r"_T2w" + GZ, [r"_T1w" + GZ]); young = {r["participant_id"]: r for r in table if r["AgeGroup"] == "Young"}
        for p in sorted(young):
            if p in found:
                session, flair, t1 = found[p][0]
                rows.append(dict(scan_id=f"G_Stockholm_{p}_v1", group="Stockholm", dataset="ds000201", version="1.0.3", commit=commit, person=p, session=session, age="20-30", sex=young[p]["Sex"], reading="", flair=flair, t1=t1, lesion=""))
        commit, names, table = read_version("ds004199", "1.0.6", Path(tmp) / "names2"); person = "participant_id" if "participant_id" in table[0] else "\ufeffparticipant_id"
        found = visits(names, r"_acq-(T2sel|tse3dvfl|32ch10)_FLAIR" + GZ, [r"_acq-iso08_T1w" + GZ, r"_acq-sag111_T1w" + GZ])
        for r in sorted((r for r in table if r["group"] == "fcd" and 5 <= int(r["age_scan"]) <= 13), key=lambda r: r[person]):
            p = r[person]
            if p not in found: continue
            session, flair, t1 = found[p][0]; lesion = [n for n in names if n.startswith(f"{p}/anat/") and n.endswith("_FLAIR_roi.nii.gz")]
            same = [n for n in lesion if n == flair.replace("_FLAIR.nii.gz", "_FLAIR_roi.nii.gz")]
            rows.append(dict(scan_id=f"G_BonnEpilepsy_{p}_v1", group="Bonn epilepsy", dataset="ds004199", version="1.0.6", commit=commit, person=p, session=session, age=bonn_band(r["age_scan"]), sex=r["sex"], reading=r["mri_diagnosis"], flair=flair, t1=t1, lesion=(same or lesion or [""])[0]))
        check = {}
        for d, v in (("ds000201", "1.0.3"), ("ds004199", "1.0.6")):
            mine = [r for r in rows if r["dataset"] == d]
            check.update({(d, k): h for k, h in annex_hashes(d, v, mine[0]["commit"], sorted({r[c] for r in mine for c in ("flair", "t1", "lesion") if r[c]}), Path(tmp) / f"keys-{d}").items()})
    general = sidecar(f"{S3}/ds000201/T2w.json")                       # Stockholm keeps the shared facts in one file at the top level
    def facts(r): return {**(general if r["group"] == "Stockholm" else {}), **sidecar(f"{S3}/{r['dataset']}/{r['flair'].replace('.nii.gz', '.json')}")}
    with ThreadPoolExecutor(6) as pool: known = list(pool.map(facts, rows))
    for r, f in zip(rows, known):
        if f["MRAcquisitionType"] != "3D" or not f.get("InversionTime"): raise SystemExit(f"{r['scan_id']}: not a 3D FLAIR: {f}")
        r.update({k: f.get(k) for k in FACTS}); r.update(flair_check=check[(r["dataset"], r["flair"])], t1_check=check[(r["dataset"], r["t1"])], lesion_check=check.get((r["dataset"], r["lesion"]), ""))
    (out / "groups.tsv").write_text("".join("\t".join((r["scan_id"], f"{S3}/{r['dataset']}/{r['flair']}", f"{S3}/{r['dataset']}/{r['t1']}", r["flair_check"], r["t1_check"])) + "\n" for r in rows), encoding="utf-8", newline="\n")
    with open(out / "groups_people.csv", "w", newline="\n", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    for g in ("Stockholm", "Bonn epilepsy"):
        mine = [r for r in rows if r["group"] == g]
        print(g, len(mine), Counter(r["sex"] for r in mine), Counter(r["age"] for r in mine), Counter((r["ManufacturersModelName"], r["RepetitionTime"], r["EchoTime"], r["InversionTime"], re.sub(r".*sub-\w+?_", "", r["flair"])) for r in mine), Counter(r["reading"] for r in mine), "without a drawn lesion:", sum(not r["lesion"] for r in mine))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "worklists")
