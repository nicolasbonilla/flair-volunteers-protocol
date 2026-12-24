"""Puts the sentences of region_text.py and region_labels_text.py in their places (marks ⟦REGION: …⟧ and ⟦LABELS: …⟧ of manuscript.md and supplement_text.md).
Usage: python fill_regions.py <folder with region_text.json and region_labels_text.json> <folder with the sources> [--write] [--not-finished]
--not-finished: the author did not finish block 1; the article then says that the check was planned and not finished (posthoc/REGION_CHECK_PLAN.md).
Without --write it only says what it would do. A place that is missing or repeated stops the program; the sources before the change are kept as *_before_regions.md."""
import json
import re
import sys
from pathlib import Path

SAME = {"REGION: SUPPLEMENT METHODS", "REGION: SUPPLEMENT FIGURE", "REGION: SUPPLEMENT", "LABELS: SUPPLEMENT METHODS", "LABELS: SUPPLEMENT"}
NOT_FINISHED = {"REGION: METHODS": "", "REGION: RESULTS": "", "REGION: ABSTRACT": "", "REGION: CONCLUSION": "",
                "REGION: LIMITS": "Regions were assigned by software and not compared with a human reading; a check by the author was planned and not finished.",
                "REGION: SUPPLEMENT METHODS": "On December 24, 2026, after the results were known, a plan was timestamped and published in which the author assigns the regions again (posthoc/REGION_CHECK_PLAN.md). The check was not finished when this article was sent.",
                "REGION: SUPPLEMENT FIGURE": "", "REGION: SUPPLEMENT": ""}
FIGURE = "Supplementary Fig. 4 shows the view with which each practice component opened."


def fill(t, texts, name):
    here = {k: v for k, v in texts.items() if (k in SAME) == (name == "supplement_text.md")}
    for k, v in here.items():
        n = t.count(f"⟦{k}⟧")
        assert n == 1, (name, k, n)
        t = t.replace(f"⟦{k}⟧", v) if v else re.sub(rf" ?⟦{re.escape(k)}⟧", "", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    left = re.findall(r"⟦((?:REGION|LABELS): [^⟧]*)⟧", t)
    assert not re.search(r"[^\s|]  +\S", t) or name == "supplement_text.md", name
    return t, len(here), left


if __name__ == "__main__":
    texts, folder = {}, Path(sys.argv[2])
    for f in ("region_text.json", "region_labels_text.json"):
        if (Path(sys.argv[1]) / f).exists():
            texts |= json.loads((Path(sys.argv[1]) / f).read_text(encoding="utf-8"))
    if "--not-finished" in sys.argv:
        assert not any(k.startswith("REGION") for k in texts)
        texts |= NOT_FINISHED
    elif any(k.startswith("REGION") for k in texts):
        texts["REGION: SUPPLEMENT FIGURE"] = FIGURE
    for name in ("manuscript.md", "supplement_text.md"):
        old = (folder / name).read_text(encoding="utf-8")
        new, n, left = fill(old, texts, name)
        print(name, "filled", n, "| still open:", left)
        if "--write" in sys.argv:
            keep = folder / name.replace(".md", "_before_regions.md")
            assert not keep.exists(), keep
            keep.write_text(old, encoding="utf-8", newline="\n")
            (folder / name).write_text(new, encoding="utf-8", newline="\n")
