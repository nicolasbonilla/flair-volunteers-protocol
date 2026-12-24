"""The house style of the figures in the size of the journal page: drawn at 152 mm and saved for 174 mm (full page width), so that the letters, drawn at 6.2-9 pt, are printed
at 7-10 pt; lowercase panel letters; one file name per figure. Import before any program that imports figstyle."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; SOURCE = HERE; sys.path[:0] = [str(SOURCE)]
import figstyle as S

DRAWN, PRINTED = 6.0, 174 / 25.4
S.WIDTH = DRAWN
letter = S.panel_letter
S.panel_letter = lambda ax, name, *a, **k: letter(ax, name.lower(), *a, **k)


def save(fig, stem, names={}):
    stem = HERE / names.get(Path(stem).name, Path(stem).name); dpi = 600 * PRINTED / DRAWN
    fig.savefig(f"{stem}.png", dpi=dpi, bbox_inches="tight", pad_inches=0.03); fig.savefig(f"{stem}.pdf", bbox_inches="tight", pad_inches=0.03); print("ok", stem.name)


S.save = save
