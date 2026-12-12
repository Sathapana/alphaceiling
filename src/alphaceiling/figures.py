"""Study-level figures that the library's per-result plots cannot show.

The per-study `coincidence.png` is unreadable at 28 categories (labels collide, no colour scale), and
no single library call compares four declared encodings on one axis. These three figures do.

    PYTHONPATH=src ./.venv/Scripts/python.exe -m alphaceiling.figures
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parents[2]
L1 = ROOT / "artifacts" / "l1"
FIG = L1 / "figures"

LABELS = {
    "goemotions_28": "GoEmotions · 28-way",
    "goemotions_5": "GoEmotions · 5-way",
    "mtbench_contestant": "MT-Bench · contestant",
    "mtbench_positional": "MT-Bench · positional (invalid)",
}
COLOURS = {
    "goemotions_28": "#1f4e79",
    "goemotions_5": "#2e75b6",
    "mtbench_contestant": "#548235",
    "mtbench_positional": "#a5a5a5",
}


def study_forest(index: dict, path: Path) -> Path:
    names = [n for n in LABELS if n in index["studies"]]
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    ys = np.arange(len(names))[::-1]

    for y, name in zip(ys, names):
        s = index["studies"][name]
        u, j = s["interval_units"], s["jackknife"]
        colour = COLOURS[name]
        ax.plot([u["low"], u["high"]], [y + 0.14, y + 0.14], color=colour, alpha=0.35, lw=6,
                solid_capstyle="butt")
        ax.plot([j["low"], j["high"]], [y - 0.14, y - 0.14], color=colour, lw=2,
                solid_capstyle="butt")
        ax.plot([s["alpha"]], [y], "o", color=colour, ms=7, zorder=5)
        ax.text(u["high"] + 0.012, y, f"{s['alpha']:.3f}", va="center", fontsize=9, color=colour)

    ax.axvline(0.667, color="#c00000", ls="--", lw=1)
    ax.text(0.667, len(names) - 0.35, "  0.667 conventional floor", color="#c00000", fontsize=8,
            va="bottom")
    ax.set_yticks(ys)
    ax.set_yticklabels([LABELS[n] for n in names], fontsize=9)
    ax.set_xlim(-0.02, 0.78)
    ax.set_xlabel("Krippendorff's alpha (nominal)")
    ax.set_title("One panel, four declarations", fontsize=11)
    fig.text(0.5, 0.005,
             "thick faded bar = units resampled (coders fixed)   ·   thin solid bar = coders resampled "
             "(jackknife)",
             ha="center", fontsize=8, color="#444444")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def coincidence_residual(study: str, path: Path, top: int = 12) -> Path:
    tables = L1 / study / "tables" / "coincidence.parquet"
    df = pd.read_parquet(tables)
    df = df[df["estimate"] == "as_missing"]
    obs = df.pivot(index="value_a", columns="value_b", values="coincidence")
    exp = df.pivot(index="value_a", columns="value_b", values="expected")
    keep = obs.sum(axis=1).sort_values(ascending=False).index[:top]
    obs = obs.loc[keep, keep]
    exp = exp.loc[keep, keep]
    resid = np.log1p(obs.to_numpy()) - np.log1p(exp.to_numpy())

    lim = float(np.nanmax(np.abs(resid)))
    fig, ax = plt.subplots(figsize=(7.4, 6.2))
    im = ax.imshow(resid, cmap="RdBu_r", norm=TwoSlopeNorm(vcenter=0.0, vmin=-lim, vmax=lim))
    ax.set_xticks(range(len(obs.columns)))
    ax.set_xticklabels(obs.columns, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(obs.index)))
    ax.set_yticklabels(obs.index, fontsize=8)
    for i in range(len(obs.index)):
        for j in range(len(obs.columns)):
            ax.text(j, i, f"{resid[i, j]:+.1f}", ha="center", va="center", fontsize=6,
                    color="white" if abs(resid[i, j]) > lim * 0.55 else "#333333")
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cb.set_label("log1p(observed) − log1p(expected) coincidence", fontsize=8)
    ax.set_title(f"{LABELS.get(study, study)}: where agreement beats chance\n"
                 f"top {top} labels by observed mass · red = seen together more often than the "
                 f"marginals predict", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def ceiling_bars(index: dict, path: Path) -> Path:
    rows = []
    corpus_label = {
        "goemotions_28": "GoEmotions 28-way",
        "goemotions_5": "GoEmotions 5-way",
        "mtbench_contestant": "MT-Bench pairwise",
    }
    for corpus, block in index["ceilings"].items():
        for r in block:
            rows.append((f"{corpus_label.get(corpus, corpus)}\nk={r['k_coders_per_unit']}",
                         r["strict"]["accuracy"] or 0.0, r["tie_share"]))
    names = [r[0] for r in rows]
    acc = np.array([r[1] for r in rows])
    no_maj = np.array([r[2] for r in rows])

    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    ax.bar(x - 0.19, acc, width=0.36, color="#2e75b6",
           label="majority matches a held-out coder (trials with a unique plurality only)")
    ax.bar(x + 0.19, no_maj, width=0.36, color="#c00000", alpha=0.75,
           label="no plurality to reproduce (share of all trials)")
    for xi, a, m in zip(x, acc, no_maj):
        ax.text(xi - 0.19, a + 0.015, f"{a:.0%}", ha="center", fontsize=8)
        ax.text(xi + 0.19, m + 0.015, f"{m:.0%}", ha="center", fontsize=8, color="#7a0000")
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=8)
    ax.set_ylim(0, 0.95)
    ax.set_ylabel("share of held-out trials")
    ax.set_title("The ceiling: what a perfect model of the panel would still get wrong", fontsize=10)
    ax.legend(fontsize=7.5, frameon=False, loc="upper right")
    fig.text(0.5, 0.005,
             "k = coders per unit · denominators differ: blue is conditional on a unique plurality, "
             "red is unconditional", ha="center", fontsize=7.5, color="#444444")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    index = json.loads((L1 / "index.json").read_text(encoding="utf-8"))
    made = [
        study_forest(index, FIG / "studies_forest.png"),
        coincidence_residual("goemotions_28", FIG / "goemotions_28_residual.png"),
        ceiling_bars(index, FIG / "ceiling_bars.png"),
    ]
    for p in made:
        print("wrote", p, f"{p.stat().st_size/1e3:.0f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
