"""Puts the sentences written by scan_text.py or groups_text.py in their places. Usage: python fill_scan.py <scan_text.json or groups_text.json> <folder with the sources> [--write]
Without --write it only says what it would do. A place that is missing or repeated stops the program; the sources before the change are kept as *_before_scan.md or *_before_groups.md."""
import json, re, sys
from pathlib import Path

F, D = Path(sys.argv[1]), Path(sys.argv[2]); S = json.loads(F.read_text(encoding="utf-8")); GROUPS = F.stem == "groups_text"
if GROUPS:
    take = lambda *names: {f"GROUPS: {n}": S[n] for n in names if n in S}
    PLACES = {"manuscript.md": take("ABSTRACT TOOL", "RESULTS", "DISCUSSION NEWER TOOL", "DISCUSSION SAME MODEL", "LIMITS PEOPLE"), "supplement_text.md": take("INSTALLATION", "SETTINGS", "REVIEW AID"), "letter.md": take("ABSTRACT TOOL")}
else:
    T1 = S["TABLE 1"]
    PLACES = {"manuscript.md": {"SCAN: ABSTRACT": S["ABSTRACT"], "SCAN: RESULTS": S["RESULTS"], "SCAN: DISCUSSION OPENING": S["DISCUSSION OPENING"], "SCAN: DISCUSSION SCANNER": S["DISCUSSION SCANNER"], "SCAN: LIMITS": S["LIMITS"],
                                "SCAN: ABSTRACT CONCLUSION": S["ABSTRACT CONCLUSION"], "SCAN: CONCLUSION": S["CONCLUSION"], "SCAN: STRENGTH": S["STRENGTH"], **({"SCAN: STUDENTS": S["STUDENTS"]} if "STUDENTS" in S else {})},
              "tables.md": {"SCAN: TABLE 1, analyzed on the Achieva": str(T1["NOT1ACH"]), "SCAN: TABLE 1, analyzed on the Ingenia": str(T1["NOT2ING"]), "SCAN: TABLE 1, analyzed on Prisma A": str(T1["OXF1PRI"]),
                            "SCAN: TABLE 1, analyzed on Prisma B": str(T1["OXF2PRI"]), "SCAN: TABLE 3": S["TABLE 3"]},
              "legends.md": {"SCAN: FIGURE 2 LEGEND": S["FIGURE 2 LEGEND"]}, "letter.md": {"SCAN: LETTER": S["LETTER"]}}
KIND, new = "GROUPS" if GROUPS else "SCAN", {}
for name, places in PLACES.items():
    t = (D / name).read_text(encoding="utf-8")
    for mark, text in places.items():
        n = t.count(f"⟦{mark}⟧"); assert n == 1, (name, mark, n); t = t.replace(f"⟦{mark}⟧", text) if text else re.sub(rf" ?⟦{re.escape(mark)}⟧", "", t)
    left = [m for m in re.findall(rf"⟦({KIND}: [^⟧…]*)⟧", t)]; print(name, "filled", len(places), "| still open:", left); assert "  " not in re.sub(r"\n.*\|.*", "", t).replace("\n  ", ""), name; new[name] = t
if "--write" in sys.argv:
    for name, t in new.items():
        old = D / name; keep = D / name.replace(".md", f"_before_{KIND.lower()}.md"); assert not keep.exists(), keep; keep.write_text(old.read_text(encoding="utf-8"), encoding="utf-8", newline="\n"); old.write_text(t, encoding="utf-8", newline="\n")
    print("written")
