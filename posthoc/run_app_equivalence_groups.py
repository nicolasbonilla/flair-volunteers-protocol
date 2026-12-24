"""app_equivalence.py, unchanged, in its "study" mode on maps kept in a folder: the check of the review aid of MSTool-AI that GROUPS_PLAN.md asks for under "Also" (groups A and B).
Usage: python run_app_equivalence_groups.py <folder with <scan>.tgz> <code dir> <backend dir> <work dir> <scan list> <out.jsonl> <summary.json>
Only where the maps are read changes. The scans that failed the registration check are left out of the list, as in the study. A scan that is missing or fails stops the summary."""
import json, sys
from pathlib import Path

folder, code, backend, work, scan_list, out_path, summary = sys.argv[1:8]
text = (Path(__file__).parent / "app_equivalence.py").read_text(encoding="utf-8")
old = 'get(f"p1run/main-1/masks/{case}.tgz")'; assert text.count(old) == 1, old
sys.argv = ["app_equivalence.py", code, backend, work, "study", scan_list, out_path]
exec(compile(text.replace(old, 'Path(FOLDER, f"{case}.tgz").read_bytes()'), "app_equivalence.py", "exec"), {"__name__": "__main__", "FOLDER": folder})
wanted = [l.split()[0] for l in open(scan_list, encoding="utf-8") if l.strip()]; rows = {r["case"]: r for r in map(json.loads, open(out_path, encoding="utf-8"))}
bad = [c for c in wanted if "components" not in rows.get(c, {})]; assert not bad, ("not compared", bad[:5])
result = {"scans": len(wanted), "components": sum(rows[c]["components"] for c in wanted), "zone_differs": sum(rows[c]["differ"] for c in wanted), "last_digit_only": sum(rows[c]["rounding_only"] for c in wanted)}
Path(summary).write_text(json.dumps(result, indent=1), encoding="utf-8"); print(result)
