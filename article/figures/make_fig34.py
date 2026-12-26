"""Figures 3 and 4 and Supplementary Figure 2 in the form of the journal: make_figure3_where.py and make_figure4_rule.py run with their own data and numbers, with the
style of the journal (style_jn.py) and the words of the article (marks, independent data). Of Figure 4 only the two panels with intervals are drawn.
Usage: python make_fig34.py [3|4] -> Fig3 and FigS2, Fig4 (.png and .pdf)"""
import sys
from style_jn import S, SOURCE, save

S.save = lambda fig, stem: save(fig, stem, {"figure3": "Fig3", "efigure1": "FigS2", "figure4_base": "Fig4"})
P = SOURCE.parents[1]
WORDS = {"make_figure3_where.py": (('"components ≥ 3 mm"', '("marks", "lesions")[i] + " ≥ 3 mm"'), ("{len(leipzig)} components", "{len(leipzig)} marks"), ("{len(ms_all):,} components", "{len(ms_all):,} lesions"),
                                   ("Position of the component center along its nearest lateral ventricle", "Position of the center along the nearest lateral ventricle"), ("FLAMeS components outlined by zone", "FLAMeS marks outlined by zone"),
                                   ("figsize=(S.WIDTH, 6.0)", "figsize=(S.WIDTH, 5.6)"), ("figsize=(S.WIDTH, 2.95)", "figsize=(S.WIDTH, 2.6)")),
         "make_figure4_rule.py": (("Confirmation: Bonn controls (primary)", "Independent data: Bonn (primary)"), ("Confirmation: four other data sets", "Independent data: four other sets"), ("Confirmation: Cornell", "Independent data: Cornell"), ("Later plan: Stockholm", "Independent data: Stockholm"),
                                  ("15-mm minimum lesion size", "15-mm minimum size"), ('"C" if target else "D"', '"A" if target else "B"'),
                                  ("Shaded rows: data not used to make the rule, analyzed under a plan timestamped before their images were downloaded.", "Shaded rows: data not used to write the rule, analyzed under a plan timestamped before their images were downloaded."))}
which = sys.argv[1:] or ["3", "4"]
for name, changes in WORDS.items():
    if name[len("make_figure")] not in which: continue
    text = (SOURCE / name).read_text(encoding="utf-8")
    for a, b in changes:
        assert text.count(a), (name, a); text = text.replace(a, b)
    sys.argv = [name, str(P / "posthoc/young_pos.jsonl"), str(P / "posthoc/ms_pos.jsonl")]; S.plt.close("all")
    exec(compile(text, str(SOURCE / name), "exec"), {"__name__": "__main__", "__file__": str(SOURCE / name)})
