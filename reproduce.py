"""Recomputes the result files of the paper from the per-person rows of this repository and compares them with the stored ones.
No image and no network are needed. Usage: python reproduce.py   (Python 3.11+, numpy, scipy, statsmodels, nibabel)"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# result file: command that writes it ({out} = a temporary file)
STEPS = {
    "results/results.json": "code/analyse.py code/cohort_list.csv results/decisions.csv {out} worklists/pan.tsv",
    "results/exploratory/e_results.json": "code/e_analysis.py code/cohort_list.csv results/decisions.csv results/exploratory/rows {out}",
    "results/lst3_noise.json": "posthoc/lst3_noise.py results/lst3_rows.jsonl {out}",
    "posthoc/conf2/CONFIRMATION_RESULTS_v2.json": "posthoc/confirm_v2.py worklists/confirm_v2_people.csv posthoc/conf2 {out}",
    "posthoc/site_adjusted.json": "posthoc/site_adjusted.py {out}",
    "results/posthoc_2026-12-23.json": "code/posthoc_2026_12_23.py {out}",
    "results/set_aside_scans.json": "code/set_aside_scans.py {out}",
    "results/brightness.json": "code/brightness.py {out}",
    "results/confirmation_two_runs.json": "posthoc/compare_runs.py posthoc/conf2_run1 posthoc/conf2 {out}",
    "posthoc/scanners_primary/scanners_primary.json": "posthoc/scanners.py worklists/scanners_people.csv posthoc/scanners_primary {out} --primary --not-run LST-AI,MindGlide,WMH-SynthSeg,SAMSEG",
    "posthoc/scanners/scanners.json": "posthoc/scanners.py worklists/scanners_people.csv posthoc/scanners {out} --not-run LST-AI,MindGlide,WMH-SynthSeg,SAMSEG",
    "posthoc/scanners/scanners_five.json": "posthoc/scanners.py worklists/scanners_people.csv posthoc/scanners {out} --primary",
    "posthoc/scanners_primary/beside_primary.json": "posthoc/beside.py scanners worklists/scanners_people.csv posthoc/scanners_primary {out} --primary",
    "posthoc/scanners/beside.json": "posthoc/beside.py scanners worklists/scanners_people.csv posthoc/scanners {out}",
    "posthoc/scanners/places.json": "posthoc/marks.py places worklists/scanners_people.csv posthoc/scanners/marks_scanners.jsonl posthoc/scanners/zones_scanners.jsonl posthoc/scanners/rows_scanners.jsonl {out}",
    "posthoc/scanners/random.json": "posthoc/marks.py random posthoc/scanners/random_groups.csv posthoc/scanners/marks_scanners.jsonl posthoc/scanners/zones_scanners.jsonl posthoc/scanners/rows_scanners.jsonl {out}",
    "posthoc/groups/beside_groups.json": "posthoc/beside.py groups worklists/groups_people.csv posthoc/groups {out}",
    "posthoc/groups/random_groups.json": "posthoc/marks.py random posthoc/groups/random_groups.csv posthoc/groups/marks_groups.jsonl posthoc/groups/zones_groups.jsonl posthoc/groups/rows_groups.jsonl {out}",
    "results/random_exact.json": "posthoc/random_exact.py . {out}",
    "results/deep_gray.json": "posthoc/deep_gray_summary.py . {out}",
    "results/marks_known.json": "posthoc/marks_known_data.py posthoc/marks_confirm.jsonl.gz posthoc/marks_pan.jsonl.gz posthoc {out}",
    "posthoc/scanners_primary/students.json": "posthoc/scanners_students.py worklists/scanners_people.csv posthoc/scanners_primary/rows_scanners.jsonl {out}",
    "posthoc/scanners/students.json": "posthoc/scanners_students.py worklists/scanners_people.csv posthoc/scanners/rows_scanners.jsonl {out}",
    "posthoc/scanners/pairs.json": "posthoc/scanners_pairs_change.py worklists/scanners_people.csv posthoc/scanners {out}",
    "posthoc/groups/groups.json": "posthoc/groups.py worklists/groups_people.csv posthoc/groups/planned {out} --not-run LST-AI:posthoc/PLANS_CHANGE.md MindGlide:posthoc/PLANS_CHANGE.md WMH-SynthSeg:posthoc/PLANS_CHANGE.md SAMSEG:posthoc/PLANS_CHANGE.md",
    "posthoc/groups/site_prediction_nine.json": "posthoc/site_prediction_nine.py posthoc/groups/groups.json {out}",
    "posthoc/groups/newer_tool.json": "posthoc/newer_tool.py count worklists/newer_tool.csv posthoc/groups/scanners_people_primary.csv worklists/groups_people.csv posthoc/groups/rows_newer_tool.jsonl {out}",
    "posthoc/groups/own_settings.json": "posthoc/own_settings.py count results/decisions.csv worklists/mirroring.tsv posthoc/groups/rows_mirroring.jsonl worklists/newer_tool.csv posthoc/groups/rows_lst_own.jsonl posthoc/groups/rows_lst_regions.jsonl {out}",
    "results/prespecified_extra.json": "code/prespecified_extra.py",                # writes in place: run on a copy
}


def close(a, b):
    """Same structure and text; numbers equal to 1 part in a million (the last digits depend on the numpy and scipy versions)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))
    return a == b


bad = 0
with tempfile.TemporaryDirectory() as t:
    copy = Path(t) / "repository"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "images"))
    for name, command in STEPS.items():
        out = Path(t) / "out.json" if "{out}" in command else copy / name
        out.unlink(missing_ok=True)
        run = subprocess.run([sys.executable, *(str(out) if w == "{out}" else w for w in command.split(" "))],
                             cwd=copy, capture_output=True, text=True, env={**os.environ, "PYTHONUTF8": "1"})
        same = run.returncode == 0 and out.exists() and close(json.loads(out.read_text(encoding="utf-8")), json.loads((ROOT / name).read_text(encoding="utf-8")))
        bad += not same
        print(("reproduced  " if same else "DIFFERENT   ") + name + ("" if run.returncode == 0 else "\n" + run.stderr[-600:]))
print(f"{len(STEPS) - bad} of {len(STEPS)} result files reproduced")
sys.exit(bool(bad))
