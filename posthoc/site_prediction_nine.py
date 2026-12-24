"""GROUPS_PLAN.md, "A and B, secondary": the prediction for a new site with nine groups of healthy adults, Stockholm added to the eight of the study, for every tool. The model is that of
site_prediction.py, unchanged. Written on 2026-12-24, before any result of that plan was seen.
Usage: python site_prediction_nine.py <groups.json> <out.json>          Test: python site_prediction_nine.py --test"""
import json, sys

from site_prediction import GROUPS, MET, N, check, fit


def nine(stockholm):
    """stockholm: {tool: {"k": people with the pattern, "n": completed scans}}"""
    out = {}
    for t, met in MET.items():
        if t not in stockholm: continue          # posthoc/PLANS_CHANGE.md: in Stockholm, of the five tools, only FLAMeS was run
        m, n = (*met, stockholm[t]["k"]), (*N, stockholm[t]["n"]); out[t] = {"eight": fit(met, N), "nine": {**fit(m, n), "check": check(m, n)}}
    return {"groups": [*GROUPS, "Stockholm"], "stockholm": {t: [v["k"], v["n"]] for t, v in stockholm.items() if t in MET}, "result": out}


if __name__ == "__main__":
    if "--test" in sys.argv:
        near, far = (nine({t: {"k": round(p * 45), "n": 45} for t in MET})["result"]["FLAMeS"] for p in (.27, .9)); wide = lambda r: r["prediction95_new_site"][1] - r["prediction95_new_site"][0]
        assert near["eight"] == far["eight"] and near["nine"]["sites"] == 9 and wide(near["nine"]) < wide(near["eight"]) and far["nine"]["typical_site_pct"] > near["nine"]["typical_site_pct"]; print("ok", near["nine"], far["nine"])
    else:
        r = nine(json.load(open(sys.argv[1], encoding="utf-8"))["Stockholm"]["tools"]); open(sys.argv[2], "w", encoding="utf-8").write(json.dumps(r, indent=1)); print(json.dumps({t: v["nine"] for t, v in r["result"].items()}))
