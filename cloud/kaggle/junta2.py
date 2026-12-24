"""Joins what the free machines returned into the files that posthoc/scanners.py (SCANNER_PLAN.md) and posthoc/groups.py (GROUPS_PLAN.md, parts A and B) count.

Usage: python junta2.py <scanners|groups> <folder with one folder per job> <P1 folder> <out folder>
  Each job: rows.jsonl, masks/<scan>.tgz and, when FLAMeS ran, contrast.jsonl. The tools of one scan come from different jobs and are joined.
  The first complete result counts; another one is only taken when the first was a technical failure. The nine MR750 scans come from the stored confirmation.
Prints what is still missing. It counts nothing: no decision is printed or added up here.
"""
import csv, io, json, subprocess, sys, tarfile
from pathlib import Path

what, jobs, P1, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]); assert what in ("scanners", "groups")
listed = list(csv.DictReader(open(P1 / f"worklists/{what}_people.csv", encoding="utf-8"))); scans_tsv = P1 / f"worklists/{what}.tsv"
stored = {r["scan_id"]: f"CH2_ONHarmony_{r['person']}_v1" for r in listed if r.get("processed_before") == "1"}
wanted = {r["scan_id"] for r in listed}; TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
(out / "masks").mkdir(parents=True, exist_ok=True)
read = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if Path(p).exists() else []
write = lambda p, rows: Path(p).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
technical = lambda r: r["status"] != "ok" and "registration" not in str(r.get("error", "")).lower()          # anything but the check of the registration

kept, contrast, notes = {}, {}, []
for job in sorted(d for d in jobs.iterdir() if (d / "rows.jsonl").exists() and d.name.startswith("p1-onh-")):
    for r in read(job / "rows.jsonl"):
        key = (r["scan"], r["tool"])
        if r["scan"] not in wanted: continue
        assert r["tool"] in TOOLS, key
        if key not in kept or (technical(kept[key][0]) and not technical(r)): kept[key] = (r, job.name)
        elif not technical(r): notes.append(f"second result left out: {key} in {job.name}")
    for r in read(job / "contrast.jsonl"):
        if r["scan"] in wanted: contrast.setdefault(r["scan"], r)
for new, old in stored.items():
    for r in read(P1 / "posthoc/conf2/rows_conf2-h.jsonl"):
        if r["scan"] == old: kept[(new, r["tool"])] = (dict(r, scan=new), "conf2")
write(out / f"rows_{what}.jsonl", [kept[k][0] for k in sorted(kept)]); write(out / f"contrast_{what}.jsonl", [contrast[k] for k in sorted(contrast)])

for scan in sorted(wanted - set(stored)):                                       # one file per scan with the masks of every tool
    target = out / "masks" / f"{scan}.tgz"; parts = {}
    for job in dict.fromkeys(kept[(scan, t)][1] for t in TOOLS if (scan, t) in kept):          # FLAMeS before the rest: its job made the regions
        f = jobs / job / "masks" / f"{scan}.tgz"
        if f.exists():
            with tarfile.open(f) as t:
                for m in t.getmembers():
                    if m.isfile(): parts.setdefault(Path(m.name).name, t.extractfile(m).read())
    if parts:
        if target.exists():
            with tarfile.open(target) as t: same = {Path(n).name for n in t.getnames()} == set(parts)
            if same: continue
        with tarfile.open(target, "w:gz", compresslevel=1) as t:
            for name in sorted(parts): i = tarfile.TarInfo(name); i.size = len(parts[name]); t.addfile(i, io.BytesIO(parts[name]))

rules, only = out / "rules", out / "masks_flames"; rules.mkdir(exist_ok=True); only.mkdir(exist_ok=True)
for f in sorted((out / "masks").glob("*.tgz")):                                 # the plans apply the rules to FLAMeS alone: its map and the regions are all they need
    target = only / f.name
    with tarfile.open(f) as t: files = {n: t.extractfile(n).read() for n in t.getnames() if n in ("flames.nii.gz", "labels_on_flair.nii.gz")}
    if len(files) == 2 and not target.exists():
        with tarfile.open(target, "w:gz", compresslevel=1) as t:
            for name in sorted(files): i = tarfile.TarInfo(name); i.size = len(files[name]); t.addfile(i, io.BytesIO(files[name]))
subprocess.run([sys.executable, "-X", "utf8", str(P1 / "posthoc/run_rules_scanners.py"), str(only), str(P1 / "code"), str(P1 / "posthoc/zones.py"), str(out / "work"), str(scans_tsv), str(rules)], check=True, stdout=subprocess.DEVNULL)
for name in ("zones", "e1"):                                                    # the rules only see the maps; the decision of a failed scan stays failed
    rows = [r for r in read(rules / f"{name}_scanners.jsonl") if r["tool"] in ("FLAMeS", "all")]; have = {(r["scan"], r["tool"]) for r in rows}; again = {(r["scan"], r["tool"]) for r in read(out / f"{name}_{what}.jsonl")}
    rows += [dict(r, scan=new) for new, old in stored.items() for r in read(P1 / f"posthoc/conf2/{name}_conf2-h.jsonl") if r["scan"] == old and (new, r["tool"]) not in have]
    write(out / f"{name}_{what}.jsonl", rows)

sets = {"primary": {r["scan_id"] for r in listed if r.get("primary_set") == "1"}, "all": wanted} if what == "scanners" else {g: {r["scan_id"] for r in listed if r["group"] == g} for g in ("Stockholm", "Bonn epilepsy")}
for name, group in sets.items():
    have = {t: sum((s, t) in kept for s in group) for t in TOOLS}; bad = [(s, t, str(kept[s, t][0].get("error"))[:90]) for s in sorted(group) for t in TOOLS if (s, t) in kept and technical(kept[s, t][0])]
    print(name, "| scans", len(group), "| results", have, "| failed registration", sum(kept[s, "FLAMeS"][0]["status"] != "ok" and not technical(kept[s, "FLAMeS"][0]) for s in group if (s, "FLAMeS") in kept), "| technical failures", len(bad), bad[:4],
          "| zone rows", len({r["scan"] for r in read(out / f"zones_{what}.jsonl")} & group), "| size rows", len({r["scan"] for r in read(out / f"e1_{what}.jsonl")} & group), "| contrast", len(set(contrast) & group))
print("\n".join(notes[:10]))
