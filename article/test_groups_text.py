"""groups_text.py on invented results: every possible reading has its own words, and a part that is missing leaves no trace. Usage: python -m pytest test_groups_text.py -q"""
import json, re, sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "posthoc"), str(HERE.parent / "code")]
import beside as B
import groups as g
import groups_text as t
import newer_tool as nt
import own_settings as own
import test_groups as tg
import test_newer_tool as tn

NORMAL = json.loads((HERE.parent / "results/expert_normal.json").read_text(encoding="utf-8")); SIEMENS_1MM = (45, 121)


def note(met, once=None, contact=None, epilepsy=20):
    """What beside.py gives for an invented study (its own tests check the counts)."""
    est = lambda k, n: g.estimate({i: int(i < k) for i in range(n)}); empty = {"set_aside": [], "of_them_with_the_outlines_on_the_brain": [], "technical_failures": []}
    a = {**empty, "as_planned": est(met, 45), "each_mark_once": est(met if once is None else once, 45), "with_the_scans_set_aside": est(met, 45), "contact_within_1_mm": est(met if contact is None else contact, 45)}
    a["same_scanner_model"] = {"as_planned_with_28_of_32_at_NIMH": B.compared(a["as_planned"], B.SIEMENS, B.NIMH), "contact_within_1_mm": B.compared(a["contact_within_1_mm"], SIEMENS_1MM, B.NIMH_1MM)}
    return {"Stockholm": a, "Bonn epilepsy": {**empty, "as_planned": est(epilepsy, 58), "each_mark_once": est(epilepsy // 2, 58), "with_the_scans_set_aside": est(epilepsy, 58)}}


def ms(k): return {"people": 53, "met_on_the_expert_map": 51, "of_them_met_with_TimeLesSeg": g.share(k, 51), "of_them_met_with_FLAMeS": g.share(49, 51), "kept_75_percent": k >= .75 * 51}


def test_the_readings_of_the_same_scanner_model():
    words = {met: t.sentences(g.analyse(*tg.study(met)), beside=note(met)) for met in (38, 25, 12)}; d = {k: v["DISCUSSION SAME MODEL"] for k, v in words.items()}
    assert d[38].startswith("The result at NIMH was not a peculiarity") and "between those of the two kinds of sites" in d[25] and d[12].startswith("The scanner model alone does not explain") and all("Nottingham" in x for x in d.values())
    assert "in 38 of 45 healthy adults (84.4%; 95% CI 70.5–93.5), or 38 (84.4%) with the strict count. On the scanner model of NIMH in another hospital" in words[38]["RESULTS"] and "contact within 1 mm" not in words[38]["RESULTS"] and "as planned" not in words[38]["RESULTS"]
    top = t.sentences(g.analyse(*tg.study(45)), beside=note(45)); assert top["DISCUSSION SAME MODEL"].startswith("The result at NIMH was not a peculiarity")
    s = t.sentences(g.analyse(*tg.study(25)), beside=note(25, once=9, contact=40)); assert "With contact within 1 mm at every site, they met it in 40 (88.9%), and the reading was another one: on the scanner model of NIMH in another hospital, the proportion was again higher" in s["RESULTS"] and "depended on how contact was counted" in s["DISCUSSION SAME MODEL"] and "or 9 (20.0%) with the strict count" in s["RESULTS"]


def test_two_programs_that_do_not_agree_stop():
    with pytest.raises(AssertionError): t.sentences(g.analyse(*tg.study(38)), beside=note(37))


def test_epilepsy_and_the_margin():
    say = lambda stay: t.sentences(g.analyse(*tg.study(38, epilepsy=range(30), stay=range(stay))), beside=note(38, epilepsy=30))
    assert "in whom the excess was also found" in say(20)["LIMITS PEOPLE"] and "the result was inconclusive" in say(8)["LIMITS PEOPLE"] and "in people examined for epilepsy, the proportion was below the margin" in say(1)["LIMITS PEOPLE"]
    assert "In the people with epilepsy, without the marks on their own lesion, they met it in 20 of 58 (34.5%; 95% CI 22.5–48.1), above the margin (as produced, 30; with the strict count, 15)" in say(20)["RESULTS"]


def test_the_newer_tool():
    say = lambda a, b, k: t.sentences(new=nt.count(*tn.study(a, b)), ms=ms(k)); d = lambda *x: say(*x)["DISCUSSION NEWER TOOL"]
    assert "also exceeded the margin" in d(20, 65, 50) and d(2, 3, 47).endswith("stayed below the margin, and its maps met the pattern in 47 of 51 people with MS.") and d(2, 3, 30).endswith("stayed below the margin, but its maps met the pattern in only 30 of 51 people with MS.")
    assert d(12, 12, 47).endswith("gave an inconclusive result.") and d(12, 12, 30).endswith("gave an inconclusive result, and its maps met the pattern in only 30 of 51 people with MS.")
    s = say(20, 65, 50); assert s["RESULTS"].endswith("(Supplementary Table 23).") and "above the margin, and in 50 of the 51 people with MS whose expert map met it (98.0%; 89.6–100.0; FLAMeS maps, 49)" in s["RESULTS"] and s["ABSTRACT TOOL"] == ""
    assert say(2, 3, 47)["ABSTRACT TOOL"] == "; a newer sixth tool did not" and say(2, 3, 30)["ABSTRACT TOOL"] == "; a newer sixth tool did not (MS, 30 of 51)" and say(12, 12, 30)["ABSTRACT TOOL"] == "; a newer sixth tool was inconclusive"


def test_the_drawings_alone_and_the_tables():
    s = t.sentences(normal=NORMAL); assert set(s) == {"RESULTS"} and "39.4% (95% CI 37.2–41.7) lay in the two zones, against 30.1% (27.7–32.6) of those drawn as lesion (Supplementary Table 22)." in s["RESULTS"]
    study, random = g.analyse(*tg.study(38)), {k: {"at_random_mean_pct": 40.1, "at_random_p2.5_p97.5": [31.2, 48.9]} for k in ("Stockholm", "Bonn epilepsy")}; aside = note(38); aside["Stockholm"].update(set_aside=["a", "b"], of_them_with_the_outlines_on_the_brain=["a"])
    for T in (t.groups_table(study), t.groups_table(study, note(38), random), t.groups_table(study, aside, random), t.drawings_table(NORMAL), t.newer_table(nt.count(*tn.study(20, 65))), t.newer_table(nt.count(*tn.study(20, 65)), ms(40))):
        rows = [x for x in T if x.startswith("|")]; assert len({x.count("|") for x in rows}) == 1 and not re.search(r"nan\b|None|\{|\}", "\n".join(T))
    assert "of 2, 1; of 0, 0 |" in "\n".join(t.groups_table(study, aside, random)) and "(45/121)" in "\n".join(t.groups_table(study, note(38)))


def test_no_forbidden_word():
    for m in (45, 38, 25, 12, 0):
        s = t.sentences(g.analyse(*tg.study(m)), NORMAL, None, nt.count(*tn.study(20, 65)), gate={"median": .6, "n": 53}, aid={"scans": 103, "components": 10, "zone_differs": 1}, beside=note(m), ms=ms(40)); x = " ".join(v for v in s.values() if v)
        assert not re.search(r"\b(first|false|specificity|equivalent|likelihood ratio|as often as)\b", x, flags=re.I) and "the same in 9 of 10 components of 103 scans" in x and "  " not in x and ".." not in x
