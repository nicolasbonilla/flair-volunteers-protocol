"""The two tables of the scanners become one without a change of number. Artificial tables. Usage: python -m pytest test_join_scan_tables.py -q"""
import re, sys
from pathlib import Path

import pytest

P = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(P / "posthoc"), str(Path(__file__).parent)]
import scanners as sc
from join_scan_tables import NOTE, OTHERS, SAMSEG, cells, groups, join, parts
from make_etable_scan import table
from test_scan_text import invented, quicker  # noqa: F401  (quicker: fewer random exchanges in these tests)


def both(tmp_path):
    """The same invented study counted twice by the sealed program: on every scan with FLAMeS, and on the primary set with the five tools."""
    invented(tmp_path, {"NOT1ACH": range(4), "NOT2ING": range(7), "OXF1PRI": range(6), "OXF2PRI": range(5), "OXF3TRI": range(3), "NOT4GEP": range(12, 18), "OXF4GEP": range(12, 16)})
    every = sc.main(tmp_path / "people.csv", tmp_path, tmp_path / "every.json", not_run=OTHERS); primary = sc.main(tmp_path / "people.csv", tmp_path, tmp_path / "primary.json", primary=True)
    return ["\n".join(table(r)) + "\n" for r in (every, primary)], every, primary


def test_every_cell_comes_from_one_of_the_two(tmp_path):
    (a, b), every, primary = both(tmp_path); t = join(a, b); title, head, rows, note = parts(t); one, five = ({r[0]: r for r in parts(x)[2]} for x in (a, b))
    assert head[1:6] == ["FLAMeS", *OTHERS] and all(len(r) == len(head) for r in rows) and [r[0] for r in rows] == list(one)
    for r in rows:
        if r[0].startswith("**"): continue
        assert [r[1], *r[6:]] == one[r[0]][1:] and r[2:6] == (five[r[0]][2:6] if r[0] in five else ["–"] * 4), r[0]
    assert sum(r[0] in five and not r[0].startswith("**") for r in rows) >= 6 and any("GE Signa Premier" in r[0] and r[2:6] == ["–"] * 4 for r in rows)
    assert "Not run on these machines" not in note and NOTE in note and note.count("LST-AI was trained only") == 1 and SAMSEG in note


def test_a_different_number_for_flames_stops_it(tmp_path):
    (a, b), *_ = both(tmp_path); line = next(l for l in b.splitlines() if l.startswith("| Philips Achieva")); first = cells(line)[1]; assert re.match(r"\d+/20", first)
    with pytest.raises(AssertionError): join(a, b.replace(line, line.replace(first, "19/20, 95.0 (75.1–99.9)", 1)))


def test_the_note_of_the_groups():
    text = "**eTable 21: x**\n| a |\n| --- |\n| b |\nAges of the people with epilepsy, 21 to 65 y." + SAMSEG + " Not run on these machines: LST-AI:posthoc/PLANS_CHANGE.md; SAMSEG:posthoc/PLANS_CHANGE.md.\n"
    out = groups(text); assert out.endswith("21 to 65 y. LST-AI, MindGlide, WMH-SynthSeg, and SAMSEG were not run in these groups (dated change of December 24, posthoc/PLANS_CHANGE.md).\n") and "did not repeat" not in out
