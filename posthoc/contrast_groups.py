"""Item 3 of posthoc/SCANNER_NOTE_2.md for the healthy groups of the study: the FLAIR signal of the cerebral cortex and of the lateral ventricles relative to
cerebral white matter, measured with posthoc/contrast.py, next to the proportion with the pattern that is already known. Descriptive.
Usage: python contrast_groups.py measure <rows.jsonl> <folder with <scan>.tgz>...      downloads each FLAIR image from OpenNeuro (CC0), reads it in memory, keeps no image
       python contrast_groups.py groups <rows.jsonl> <out.json>
"""
import csv, gzip, hashlib, json, sys, tarfile, urllib.parse, urllib.request
from pathlib import Path

import nibabel as nib
import numpy as np

P = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(P / "posthoc"))
from contrast import measure  # noqa: E402

GROUPS = {"Leipzig": "Leipzig, younger than 50", "NIMH": "NIMH, younger than 50", "Bonn": "Bonn", "Copenhagen": "Copenhagen", "FSM": "ds004958", "Cornell": "Cornell, controls", "ONHarmony": "ON-Harmony, GE MR750"}


def table(f, sep=","): return list(csv.DictReader(open(P / f, encoding="utf-8"), delimiter=sep))
def lines(f): return [json.loads(x) for x in open(P / f, encoding="utf-8") if x.strip()]


def people():
    """scan -> group, data set, path of the FLAIR image, FLAMeS decision (completed scans of the healthy groups only)"""
    out = {}; dec = {f"{r['cohort']}_{r['person']}_v{r['visit']}": r for r in table("results/decisions.csv") if r["tool"] == "FLAMeS" and r["status"] == "ok"}
    for r in table("code/cohort_list.csv"):
        s = f"{r['cohort']}_{r['person']}_v{r['visit']}"
        if r["cohort"] in ("Leipzig", "NIMH") and r["age_group"] == "<50" and r["development"] == "0" and s in dec: out[s] = (r["cohort"], r["dataset"], r["flair"], int(dec[s]["pattern"]))
    dec = {r["scan"]: r for r in lines("posthoc/conf2/rows_conf2-h.jsonl") if r["tool"] == "FLAMeS" and r["status"] == "ok"}
    for r in table("worklists/confirm_v2_people.csv"):
        if r["scan_id"] in dec: out[r["scan_id"]] = (r["scan_id"].split("_")[1], r["dataset"], r["flair"], int(dec[r["scan_id"]]["pattern"]))
    return out


def fetch(dataset, path):
    with urllib.request.urlopen(f"https://s3.amazonaws.com/openneuro.org/{dataset}/{urllib.parse.quote(path)}", timeout=300) as r: return r.read()


if __name__ == "__main__":
    who = people()
    if sys.argv[1] == "measure":
        listed = {r["scan_id"]: r["flair_check"] for r in table("worklists/confirm_v2_people.csv")}
        out = Path(sys.argv[2]); done = {json.loads(x)["scan"] for x in open(out, encoding="utf-8")} if out.exists() else set()
        files = {f.name[:-4]: f for d in sys.argv[3:] for f in Path(d).glob("*.tgz")}; print("completed scans without a stored label map:", sorted(set(who) - set(files)), flush=True)
        for s in sorted((set(who) & set(files)) - done):
            group, dataset, path, _ = who[s]; raw = fetch(dataset, path)
            with tarfile.open(files[s]) as t:
                names = t.getnames(); known = t.extractfile("inputs.sha256").read().decode() if "inputs.sha256" in names else ""
                lab = nib.Nifti1Image.from_bytes(gzip.decompress(t.extractfile("labels_on_flair.nii.gz").read()))
            image = nib.Nifti1Image.from_bytes(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw);          # the images of ds004332 are distributed uncompressed
            labels = np.rint(np.asanyarray(lab.dataobj)).astype(np.int16); flair = np.squeeze(np.asanyarray(image.dataobj, dtype=np.float32))
            row = {"scan": s, "group": group, "same_file_as_analyzed": hashlib.sha256(raw).hexdigest() in known or f"sha256:{hashlib.sha256(raw).hexdigest()}" == listed.get(s),          # ds004332 was compressed before the analysis, so its file is compared with the work list
                   "same_grid": bool(np.allclose(image.affine, lab.affine, atol=1e-3)), **measure(flair, labels)}
            with open(out, "a", encoding="utf-8", newline="\n") as g: g.write(json.dumps(row) + "\n")
    else:
        rows = {r["scan"]: r for r in map(json.loads, open(sys.argv[2], encoding="utf-8"))}; assert set(rows) <= set(who), (len(rows), len(who)); res = {}
        for g, name in GROUPS.items():
            s = [x for x in who if who[x][0] == g]; have = [x for x in s if x in rows]          # the ratio needs the stored label map; the pattern is counted in every completed scan
            if have: res[name] = {"measured": len(have), **{q: round(float(np.median([rows[x][q] for x in have])), 5) for q in ("cortex_to_white_matter", "ventricles_to_white_matter")}, "pattern": {"k": sum(who[x][3] for x in s), "n": len(s), "pct": round(100 * sum(who[x][3] for x in s) / len(s) + 1e-9, 1)}}
        Path(sys.argv[3]).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"); print(json.dumps(res, indent=1, ensure_ascii=False))
