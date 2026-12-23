"""Prespecified analyses of PROTOCOL_v6 that analyse.py did not write (found missing by the independent read of 2026-12-06),
computed on 2026-12-07 from the frozen result rows, with nothing chosen after seeing them:
  section 6 secondary (5): ten-year age bands within PAN and GRAND (Baycrest was not processed, section 15 D1), every tool;
  section 15 D3: GRAND reported apart, every tool (analyse.py wrote FLAMeS only);
  section 3 sensitivity: without the people the provider coded ineligible or annotated with MRI findings (NIMH eligibility.tsv,
  ds005752 2.1.0 phenotype; Leipzig and PAN publish no such code). The person annotated "consistent with MS" (sub-ON96522) has no
  analysed scan; two analysed people were coded ineligible for MRI findings (sub-ON30080, <50: "MRI abnormality"; sub-ON99620,
  >=50: "microvascular findings on MRI").
Usage: python code/prespecified_extra.py   (from papers/P1_independent) -> results/prespecified_extra.json
"""
import csv, json
from scipy.stats import beta

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
INELIGIBLE_FOR_MRI_FINDINGS = {"sub-ON30080", "sub-ON99620"}


def exact(k, n):
    if n == 0:
        return {"x": 0, "n": 0}
    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
    return {"x": k, "n": n, "p": k / n, "low": lo, "high": hi}


def band(c):
    try:
        a = float(c.get("age"))
    except (TypeError, ValueError):
        return None
    return f"{int(a // 10) * 10}-{int(a // 10) * 10 + 9}"


cohort = {(r["cohort"], r["person"]): r for r in csv.DictReader(open("code/cohort_list.csv")) if r["visit"] == "1"}
rows = [r for r in csv.DictReader(open("results/decisions.csv")) if r["visit"] == "1"]


def count(keep, tool):
    ok = [r for r in rows if r["tool"] == tool and r["status"] == "ok" and keep(r, cohort.get((r["cohort"], r["person"]), {}))]
    return exact(sum(r["pattern"] == "1" for r in ok), len(ok))


primary = lambda r, c: r["cohort"] in ("Leipzig", "NIMH") and c.get("age_group") == "<50"
older = lambda r, c: r["cohort"] in ("Leipzig", "NIMH", "PAN") and c.get("age_group") == ">=50"
out = {"check_primary_FLAMeS": count(primary, "FLAMeS"),
       "without_ineligible_for_mri_findings": {t: {"under_50": count(lambda r, c: primary(r, c) and r["person"] not in
                                                                    INELIGIBLE_FOR_MRI_FINDINGS, t),
                                                   "50_or_more": count(lambda r, c: older(r, c) and r["person"] not in
                                                                       INELIGIBLE_FOR_MRI_FINDINGS, t)} for t in TOOLS},
       "GRAND_by_tool": {t: {"under_50": count(lambda r, c: r["cohort"] == "GRAND" and c.get("age_group") == "<50", t),
                             "50_or_more": count(lambda r, c: r["cohort"] == "GRAND" and c.get("age_group") == ">=50", t)}
                         for t in TOOLS},
       "ten_year_bands": {}}
assert out["check_primary_FLAMeS"]["x"] == 85 and out["check_primary_FLAMeS"]["n"] == 147
for name in ("PAN", "GRAND"):
    bands = sorted({band(cohort.get((name, r["person"]), {})) for r in rows if r["cohort"] == name} - {None})
    out["ten_year_bands"][name] = {b: {t: count(lambda r, c, b=b: r["cohort"] == name and band(c) == b, t) for t in TOOLS}
                                   for b in bands}
json.dump(out, open("results/prespecified_extra.json", "w"), indent=1)
print("written results/prespecified_extra.json")
