"""Supplementary Table 20 after posthoc/PLANS_CHANGE.md. Two tables written by make_etable_scan.py become one: FLAMeS on the 164 scans, and the four other tools on the 80 scans of the primary set, the only ones on which
they were run. No number is computed or changed here. Also the notes of Supplementary Tables 20 and 21, which say what was not run.
Usage: python join_scan_tables.py <etable20.md, 164 scans, FLAMeS> <etable20.md, primary set, five tools> <out.md>
       python join_scan_tables.py --groups <etable21.md> <out.md>"""
import re, sys
from pathlib import Path

OTHERS = ("LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"); SAMSEG = " SAMSEG did not repeat one of two stored decisions on the machines used (Supplementary Methods, part 2)."
NOTE = " LST-AI, MindGlide, WMH-SynthSeg, and SAMSEG were run only on the four scanners that imaged all 20 people (dated change of December 24, posthoc/PLANS_CHANGE.md); a dash marks what was not run or does not apply. Their results on the GE Discovery MR750 are in eTable 13."
GROUPS = " LST-AI, MindGlide, WMH-SynthSeg, and SAMSEG were not run in these groups (dated change of December 24, posthoc/PLANS_CHANGE.md)."


def cells(line): return [c.strip() for c in line.strip()[1:-1].split("|")]
def parts(text): L = [l for l in text.splitlines() if l.strip()]; rows = [cells(l) for l in L[1:-1]]; assert L[0].startswith("**eTable") and not L[-1].startswith("|"); return L[0], rows[0], rows[2:], L[-1]


def join(every, primary):
    title, head, rows, note = parts(every); _, head5, rows5, note5 = parts(primary); assert head[1] == head5[1] == "FLAMeS" and tuple(head5[2:6]) == OTHERS and head5[6:] == head[2:], (head, head5)
    five = {r[0]: r for r in rows5}; assert len(five) == len(rows5) and set(five) <= {r[0] for r in rows}, set(five) - {r[0] for r in rows}
    L = [title, "| | " + " | ".join([head[1], *OTHERS, *head[2:]]) + " |", "|" + " --- |" * (len(head) + len(OTHERS))]
    for r in rows:
        other = five.get(r[0])
        if r[0].startswith("**"): L.append(f"| {r[0]} |" + "  |" * (len(head) - 1 + len(OTHERS))); continue
        if other: assert [other[1], *other[6:]] == r[1:], ("FLAMeS does not give the same in the two tables", r[0])          # the 80 scans are part of the 164
        L.append("| " + " | ".join([r[0], r[1], *(other[2:6] if other else ["–"] * 4), *r[2:]]) + " |")
    note, gone = re.subn(r" Not run on these machines: [^.]*\.", "", note); assert gone == 1 and note.count(SAMSEG) == 1
    trained = re.search(r" LST-AI was trained only with images of a Philips Achieva .*?(?= Participants aged | Variance of |$)", note5); assert trained, "the sentence about LST-AI is missing"
    return "\n".join([*L, note.replace(SAMSEG, SAMSEG + trained.group(0) + NOTE)]) + "\n"


def groups(text):
    """The note of Supplementary Table 21: the tools that were not run, in words, and nothing about SAMSEG."""
    L = text.rstrip("\n").splitlines(); note, gone = re.subn(r" Not run on these machines: .*$", "", L[-1]); assert gone == 1 and note.count(SAMSEG) == 1; return "\n".join([*L[:-1], note.replace(SAMSEG, "") + GROUPS]) + "\n"


if __name__ == "__main__":
    read = lambda f: Path(f).read_text(encoding="utf-8"); a = sys.argv[1:]
    out, text = (a[2], groups(read(a[1]))) if a[0] == "--groups" else (a[2], join(read(a[0]), read(a[1]))); Path(out).write_text(text, encoding="utf-8", newline="\n"); print(text)
