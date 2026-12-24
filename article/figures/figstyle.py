"""House style of the MSTool-AI papers (as in paper 1, version 4): Arial at final print size, 600 dpi, Okabe-Ito tool colours,
value labels beside every estimate, light row shading for the key rows, one legend at the top, no chart junk."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TOOLS = ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG")
COLOUR = {"FLAMeS": "#0072B2", "LST-AI": "#D55E00", "MindGlide": "#E69F00", "WMH-SynthSeg": "#CC79A7", "SAMSEG": "#009E73"}
INK, MUTED, FAINT, GRID, SHADE, SHADE_BLUE = "#111111", "#5f5f5f", "#9a9a9a", "#e4e4e4", "#f1f1f1", "#edf2f9"
ZONE = {"cap": "#E69F00", "posterior": "#D55E00", "other": "#56B4E9"}
WIDTH = 7.09                                   # inches: full page width (180 mm)


def setup():
    plt.rcParams.update({
        "font.family": "Arial", "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5,
        "ytick.labelsize": 7, "legend.fontsize": 6.8, "axes.edgecolor": INK, "axes.linewidth": 0.6, "axes.labelcolor": INK,
        "xtick.color": INK, "ytick.color": INK, "xtick.major.width": 0.6, "ytick.major.width": 0, "xtick.major.size": 2.5,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "savefig.dpi": 600,
        "pdf.fonttype": 42, "svg.fonttype": "none"})


def panel_letter(ax, letter, x=-0.02, y=1.02):
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=9, fontweight="bold", color=INK, ha="right", va="bottom")


def save(fig, stem):
    fig.savefig(f"{stem}.png", dpi=600, bbox_inches="tight", pad_inches=0.03)
    fig.savefig(f"{stem}.pdf", bbox_inches="tight", pad_inches=0.03)
