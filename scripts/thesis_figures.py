"""Figures for the five-chapter report: conceptual framework, research design, sampling flow, codes.

Text is English because the plotting stack has no Thai glyphs; the Thai caption sits in the document.

    PYTHONPATH=src ./.venv/Scripts/python.exe scripts/thesis_figures.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "report" / "figures"
SUMMARY = ROOT / "analysis" / "qualitative_summary.json"

INK = "#1c1f23"
QUAN = "#1f4e79"
QUAL = "#8a5a1c"
INTEG = "#2e6b3a"
GREY = "#5b6570"


def _box(ax, x, y, w, h, text, colour, fontsize=8.2, alpha=0.10):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.018",
                                linewidth=1.1, edgecolor=colour, facecolor=colour, alpha=alpha))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, color=INK,
            wrap=True)


def _arrow(ax, xy_from, xy_to, colour=GREY, style="-|>", lw=1.2, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(xy_from, xy_to, arrowstyle=style, mutation_scale=11,
                                 linewidth=lw, color=colour, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}"))


def conceptual_framework(path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9.4, 6.0))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    ax.text(0.235, 0.965, "Quantitative strand (QUAN)", ha="center", fontsize=9.5, color=QUAN,
            fontweight="bold")
    ax.text(0.745, 0.965, "Qualitative strand (qual)", ha="center", fontsize=9.5, color=QUAL,
            fontweight="bold")

    quan = [
        "Ratings (long form, explicit status)",
        "Declaration: level / domain / coder",
        "alpha + interval (units, jackknife)",
        "Plurality ceiling (leave one coder out)",
        "Protocol strata (rating rows per unit)",
        "Gate: threshold + exit code",
    ]
    qual = [
        "Documents: dataset cards vs release",
        "Units with highest disagreement (top 200)",
        "Read 60 in full, open coding (6 codes)",
        "Theme frequencies + exemplar quotes",
        "Mechanism: why the coefficient sits there",
    ]

    h, pitch, top = 0.072, 0.115, 0.900
    for i, t in enumerate(quan):
        y = top - i * pitch - h
        _box(ax, 0.04, y, 0.39, h, t, QUAN)
        if i < len(quan) - 1:
            _arrow(ax, (0.235, y), (0.235, y - 0.043), lw=0.9)
    for i, t in enumerate(qual):
        y = top - i * pitch - h
        _box(ax, 0.55, y, 0.39, h, t, QUAL)
        if i < len(qual) - 1:
            _arrow(ax, (0.745, y), (0.745, y - 0.043), colour=QUAL, lw=0.9)

    quan_bottom = top - (len(quan) - 1) * pitch - h
    qual_bottom = top - (len(qual) - 1) * pitch - h

    _box(ax, 0.20, 0.045, 0.60, 0.105,
         "Integration: joint display\nquant result  x  qual mechanism  ->  inference", INTEG,
         fontsize=8.8)
    _arrow(ax, (0.235, quan_bottom), (0.34, 0.152), colour=INTEG, lw=1.5)
    _arrow(ax, (0.745, qual_bottom), (0.66, 0.152), colour=INTEG, lw=1.5)

    ax.set_title("Conceptual framework: two strands, one inference", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def research_design(path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9.4, 3.2))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    _box(ax, 0.02, 0.34, 0.27, 0.34,
         "Phase 1  QUAN\n\nalpha, intervals, ceiling,\nprotocol strata, planning", QUAN, fontsize=8.6)
    _box(ax, 0.375, 0.34, 0.25, 0.34,
         "Phase 2  qual\n\ndocument analysis +\nopen coding of top units", QUAL, fontsize=8.6)
    _box(ax, 0.70, 0.34, 0.28, 0.34,
         "Phase 3  integration\n\njoint display, reconciled\ninference, gate spec", INTEG, fontsize=8.6)

    _arrow(ax, (0.29, 0.51), (0.375, 0.51), lw=1.8)
    ax.text(0.333, 0.545, "results select\nthe units", ha="center", fontsize=7.2, color=GREY)
    _arrow(ax, (0.625, 0.51), (0.70, 0.51), lw=1.8)
    ax.text(0.663, 0.545, "explains\nand qualifies", ha="center", fontsize=7.2, color=GREY)

    ax.text(0.5, 0.12, "Explanatory sequential (QUAN -> qual -> integration): the qualitative phase is "
                       "chosen after, and by, the quantitative result.",
            ha="center", fontsize=8, color=GREY)
    ax.set_title("Research design", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def sampling_flow(path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    steps = [
        ("211,225 ratings\n58,011 units / 82 raters", QUAN),
        ("Drop to level: 28-way keeps 175,231 observed\n(35,994 multi-label ratings -> inapplicable)", QUAN),
        ("Protocol strata (rating rows per unit)\n2: 592   3: 37,335   4: 2,104   5: 17,910", QUAN),
        ("Rank units by d_o_contribution (share of observed disagreement)\nkeep the top 200", QUAL),
        ("Read 60 in full -> open coding (one coder)\n2.05 codes per unit", QUAL),
        ("Integration: quant finding x qualitative mechanism", INTEG),
    ]
    y = 0.86
    for i, (t, c) in enumerate(steps):
        _box(ax, 0.12, y - 0.105, 0.76, 0.105, t, c, fontsize=8.0)
        if i < len(steps) - 1:
            _arrow(ax, (0.5, y - 0.11), (0.5, y - 0.155))
        y -= 0.148

    ax.set_title("Sampling flow: from the corpus to the coded units", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def code_frequencies(path: Path) -> Path:
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    labels = {
        "D": "D  intensity / nearest category",
        "A": "A  external or in-group knowledge",
        "C": "C  mixed or shifting affect",
        "B": "B  sarcasm, irony, hyperbole",
        "E": "E  short, context-free, garbled",
        "F": "F  profanity or hostility",
    }
    order = sorted(summary["codes"], key=lambda k: -summary["codes"][k])
    values = [summary["codes"][k] for k in order]
    names = [labels.get(k, k) for k in order]

    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    bars = ax.barh(names[::-1], values[::-1], color=[QUAN if k in "DA" else QUAL for k in order][::-1])
    for b, v in zip(bars, values[::-1]):
        ax.text(v + 0.4, b.get_y() + b.get_height() / 2, f"{v}/60 ({v/60:.0%})",
                va="center", fontsize=8)
    ax.set_xlabel("units carrying the code (of 60 coded, multiple codes allowed)")
    ax.set_xlim(0, max(values) + 8)
    ax.set_title("Why the highest-disagreement units are disputed", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    made = [
        conceptual_framework(OUT / "fig_2_1_framework.png"),
        research_design(OUT / "fig_3_1_design.png"),
        sampling_flow(OUT / "fig_3_2_sampling.png"),
        code_frequencies(OUT / "fig_4_9_codes.png"),
    ]
    for p in made:
        print("wrote", p.relative_to(ROOT), f"{p.stat().st_size/1e3:.0f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
