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
    "mhs_insult_ordinal": "Measuring Hate Speech · ordinal",
    "mhs_insult_nominal": "Measuring Hate Speech · nominal",
}
COLOURS = {
    "goemotions_28": "#1f4e79",
    "goemotions_5": "#2e75b6",
    "mtbench_contestant": "#548235",
    "mtbench_positional": "#a5a5a5",
    "mhs_insult_ordinal": "#7030a0",
    "mhs_insult_nominal": "#c55a11",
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
        "mhs_insult": "Measuring Hate Speech",
    }
    for corpus, block in index["ceilings"].items():
        for r in block:
            rows.append((f"{corpus_label.get(corpus, corpus)}\nk={r['k_coders_per_unit']}",
                         r["strict"]["accuracy"] or 0.0, r["tie_share"] or 0.0))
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


def alpha_by_coders(index: dict, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    for name, label in (("goemotions_28", "GoEmotions 28-way"), ("goemotions_5", "GoEmotions 5-way")):
        rows = index["coder_curve"][name]
        ks = [r["coders_per_unit"] for r in rows]
        a = [r["alpha"] for r in rows]
        lo = [r["alpha"] - r["low"] for r in rows]
        hi = [r["high"] - r["alpha"] for r in rows]
        ax.errorbar(ks, a, yerr=[lo, hi], marker="o", lw=2, capsize=3, color=COLOURS[name], label=label)
        ax.annotate(f"{a[-1]:.3f}", (ks[-1], a[-1]), textcoords="offset points", xytext=(6, 6),
                    fontsize=8, color=COLOURS[name])
    ax.axhline(0.667, color="#c00000", ls="--", lw=1)
    ax.text(2.02, 0.675, "0.667 conventional floor", color="#c00000", fontsize=8)
    ax.set_xticks([r["coders_per_unit"] for r in index["coder_curve"]["goemotions_28"]])
    ax.set_xlabel("coders per unit (empirically resampled from the 5-coder units)")
    ax.set_ylabel("Krippendorff's alpha")
    ax.set_ylim(0.0, 0.72)
    ax.set_title("Adding annotators buys precision, not reliability", fontsize=10)
    ax.legend(fontsize=8, frameon=False, loc="center right")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def coefficient_ladder(index: dict, path: Path) -> Path:
    studies = list(index["coefficients"])
    keys = [("alpha", "Krippendorff's alpha"), ("gwet_ac1", "Gwet's AC1"),
            ("kappa_conger", "Conger's kappa"), ("kappa_fleiss", "Fleiss' kappa")]
    values = {}
    for k, _ in keys:
        row = []
        for s in studies:
            entry = index["coefficients"][s]
            if k == "alpha":
                row.append(entry["alpha"].get("alpha"))
            else:
                payload = entry["coefficients"].get(k) or {}
                row.append(payload.get("ac") if k == "gwet_ac1" else payload.get("kappa"))
        values[k] = row

    x = np.arange(len(studies))
    width = 0.2
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    for i, (k, label) in enumerate(keys):
        bars = ax.bar(x + (i - 1.5) * width, values[k], width, label=label)
        for b, v in zip(bars, values[k]):
            if v is not None:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.008, f"{v:.2f}", ha="center", fontsize=7)
    ax.axhline(0.667, color="#c00000", ls="--", lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS.get(s, s) for s in studies], fontsize=8, rotation=15, ha="right")
    ax.set_ylabel("coefficient value")
    ax.set_ylim(0, 0.78)
    ax.set_title("Same ratings, four coefficients: the choice is part of the declaration", fontsize=10)
    ax.legend(fontsize=7.5, frameon=False, ncol=2, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def queue_concentration(path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    for name, label in (("goemotions_28", "GoEmotions 28-way"), ("goemotions_5", "GoEmotions 5-way")):
        per_unit = pd.read_parquet(L1 / name / "per_unit.parquet")
        mass = per_unit["d_o_contribution"].sort_values(ascending=False).to_numpy()
        cumulative = np.cumsum(mass) / mass.sum()
        frac = np.arange(1, len(cumulative) + 1) / len(cumulative)
        ax.plot(frac * 100, cumulative * 100, lw=2, color=COLOURS[name], label=label,
                ls="-" if name == "goemotions_28" else "--")
        for pct in (1, 10):
            idx = max(1, int(len(cumulative) * pct / 100)) - 1
            ax.plot([pct], [cumulative[idx] * 100], "o", color=COLOURS[name], ms=5)
            ax.annotate(f"{cumulative[idx]*100:.0f}%", (pct, cumulative[idx] * 100),
                        textcoords="offset points", xytext=(4, -10), fontsize=8, color=COLOURS[name])
    ax.set_xscale("log")
    ax.set_xlabel("share of units, ranked by disagreement contribution (%, log scale)")
    ax.set_ylabel("share of total observed disagreement (%)")
    ax.set_title("Disagreement is diffuse: there is no short adjudication queue", fontsize=10)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def strata_alpha_curve(index: dict, path: Path) -> Path:
    """Alpha by protocol stratum (rating rows per unit), both declared levels."""
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    for name, label in (("goemotions_28", "28-way"), ("goemotions_5", "5-way")):
        rows = index["strata"][name]
        xs = [r["rows_per_unit"] for r in rows]
        ys = [r["alpha"] for r in rows]
        lo = [r["alpha"] - r["low"] for r in rows]
        hi = [r["high"] - r["alpha"] for r in rows]
        ax.errorbar(xs, ys, yerr=[lo, hi], marker="o", lw=2, capsize=3,
                    color=COLOURS["goemotions_28" if name.endswith("28") else "goemotions_5"], label=label)
        for x, r in zip(xs, rows):
            ax.annotate(f"{r['alpha']:.2f}", (x, r["alpha"]), textcoords="offset points",
                        xytext=(0, 9), ha="center", fontsize=7,
                        color=COLOURS["goemotions_28" if name.endswith("28") else "goemotions_5"])
    ax.axhline(0.667, color="#c00000", ls="--", lw=1)
    ax.text(4.05, 0.675, "0.667 floor", color="#c00000", fontsize=8, ha="right")
    ax.set_xticks([2, 3, 4, 5])
    ax.set_xlabel("rating rows per unit (the protocol's escalation)")
    ax.set_ylabel("Krippendorff's alpha")
    ax.set_ylim(0, 1.0)
    ax.set_title("Every stratum is a different task: the pooled value matches none", fontsize=10)
    ax.legend(fontsize=8, frameon=False, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def panel_shape(path: Path) -> Path:
    """How the corpus is shaped: units per stratum, and where the 28-way reduction bites."""
    from . import corpora

    frame = corpora.goemotions_long("28")
    shape = (frame.groupby("rows")
             .agg(units=("unit", "nunique"),
                  ratings=("unit", "size"),
                  inapplicable=("status", lambda s: float((s == "inapplicable").mean())))
             .reset_index())

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.3))
    ax = axes[0]
    ax.bar(shape["rows"].astype(str), shape["units"], color="#2e75b6")
    ax.set_yscale("log")
    for x, (_, r) in enumerate(shape.iterrows()):
        ax.annotate(f"{int(r['units']):,}", (x, r["units"]), textcoords="offset points",
                    xytext=(0, 3), ha="center", fontsize=7)
    ax.set_xlabel("rating rows per unit")
    ax.set_ylabel("units (log scale)")
    ax.set_title("Corpus shape", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)

    ax = axes[1]
    ax.bar(shape["rows"].astype(str), shape["inapplicable"] * 100, color="#c00000", alpha=0.8)
    for x, (_, r) in enumerate(shape.iterrows()):
        ax.annotate(f"{r['inapplicable']*100:.1f}%", (x, r["inapplicable"] * 100),
                    textcoords="offset points", xytext=(0, 3), ha="center", fontsize=7)
    ax.set_xlabel("rating rows per unit")
    ax.set_ylabel("ratings inexpressible at 28 values (%)")
    ax.set_title("Where the single-label reduction bites", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle("The escalation protocol is visible in the data", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def l2_figures(index: dict, figdir: Path) -> list[Path]:
    figdir.mkdir(parents=True, exist_ok=True)
    made = [
        alpha_by_coders(index, figdir / "alpha_by_coders.png"),
        coefficient_ladder(index, figdir / "coefficient_ladder.png"),
        queue_concentration(figdir / "queue_concentration.png"),
    ]
    for p in made:
        print("   wrote", p.name, f"{p.stat().st_size/1e3:.0f} kB")
    return made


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
