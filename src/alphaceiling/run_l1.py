"""L1 — reproduce the reliability ceiling for two public human panels.

Runs four declared studies (GoEmotions 28-way and 5-way, MT-Bench contestant and positional
encodings), a subreddit slice sweep, and the majority-vote ceiling. Writes versioned artifacts under
``artifacts/l1/``.

    PYTHONPATH=src .venv/Scripts/python.exe -m alphaceiling.run_l1
"""

from __future__ import annotations

import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import reliability_lab as rl

from . import ceiling, corpora

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "l1"
SEED = 7
N_RESAMPLES = 2000


def _study(frame: pd.DataFrame, values: list[str], design: str, measurement: str = "nominal",
           **kwargs) -> rl.ReliabilityStudy:
    ratings = rl.RatingFrame.from_long(
        frame[["unit", "rater", "value", "status"]],
        unit="unit", rater="rater", value="value", status="status",
    )
    return rl.ReliabilityStudy(
        ratings, measurement=measurement, values=values,
        coders=rl.CoderSpec(by="rater_id"), design=design, **kwargs,
    )


def run_study(name: str, frame: pd.DataFrame, values: list[str], note: str,
              measurement: str = "nominal", n_resamples: int = N_RESAMPLES, **kwargs) -> dict:
    started = time.time()
    study = _study(frame, values, "human_panel", measurement=measurement, **kwargs)
    result = study.alpha()
    outdir = OUT / name
    outdir.mkdir(parents=True, exist_ok=True)

    boot = result.bootstrap(scheme="units", n_resamples=n_resamples, random_state=SEED)
    jack = result.coder_jackknife()

    (outdir / "summary.txt").write_text(
        "\n\n".join([str(result.summary()), str(boot.summary()), str(jack.summary())]),
        encoding="utf-8",
    )
    result.to_json(outdir / "alpha.json")
    result.to_parquet(outdir / "tables")
    result["as_missing"].per_unit.to_parquet(outdir / "per_unit.parquet")

    figures = {}
    for label, fn in (
        ("policy_forest.png", lambda p: boot.plot_forest(mode="light", path=p)),
        ("coincidence.png", lambda p: result.plot_coincidence(view="side_by_side", path=p)),
        ("coder_influence.png", lambda p: jack.plot_influence(path=p)),
    ):
        try:
            p = outdir / label
            fn(str(p))
            figures[label] = p.name
        except Exception as exc:  # plotting is optional, never fatal
            figures[label] = f"failed: {type(exc).__name__}: {exc}"

    estimate = result["as_missing"]
    interval = boot.intervals["as_missing"]
    coverage = result.coverage
    per_unit = result["as_missing"].per_unit

    influence = jack.influence
    try:
        influence.to_parquet(outdir / "coder_influence.parquet")
        top = (influence.sort_values("influence", ascending=False).head(5).to_dict("records")
               if "influence" in influence.columns else influence.head(5).to_dict("records"))
    except Exception:
        top = []

    summary = {
        "study": name,
        "note": note,
        "measurement": measurement,
        "values": len(values),
        "declared": dict(kwargs),
        "units": int(coverage.n_units),
        "ratings": int(coverage.n_ratings),
        "coders": int(coverage.n_coders),
        "observed": int(coverage.n_observed),
        "coding_density": round(coverage.coding_density, 4),
        "status_counts": dict(coverage.status_counts),
        "alpha": round(float(estimate.alpha), 4),
        "d_o": round(float(estimate.d_o), 4),
        "d_e": round(float(estimate.d_e), 4),
        "agreement": round(float(estimate.observed_agreement), 4),
        "pairable_values": int(estimate.n_pairable_values),
        "pairable_units": int(estimate.n_pairable_units),
        "units_below_two_pairable": int(estimate.n_unpairable_units),
        "interval_units": {"low": round(float(interval.low), 4), "high": round(float(interval.high), 4),
                           "method": interval.method_used, "resamples": interval.n_resamples},
        "jackknife": {
            "low": round(float(jack.intervals["as_missing"].low), 4),
            "high": round(float(jack.intervals["as_missing"].high), 4),
            "se": round(float(jack.standard_errors["as_missing"]), 4),
            "most_influential": top,
        },
        "category_skew": dict(result.diagnostics["category_skew"].values),
        "coder_agreement": dict(result.diagnostics["coder_agreement"].values),
        "figures": figures,
        "elapsed_s": round(time.time() - started, 1),
    }
    (outdir / "study.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(f"[{name}] alpha={summary['alpha']} interval=({summary['interval_units']['low']}, "
          f"{summary['interval_units']['high']}) units={summary['units']} "
          f"status={summary['status_counts']} {summary['elapsed_s']}s")
    return summary


def slice_sweep(frame: pd.DataFrame, values: list[str], min_units: int = 150) -> list[dict]:
    rows = []
    for sub, part in frame.groupby("subreddit"):
        if part["unit"].nunique() < min_units:
            continue
        study = _study(part, values, "human_panel", inapplicable_as="missing")
        res = study.alpha()
        boot = res.bootstrap(scheme="units", n_resamples=400, random_state=SEED)
        iv = boot.intervals["as_missing"]
        rows.append({
            "subreddit": sub,
            "units": int(part["unit"].nunique()),
            "ratings": int(len(part)),
            "alpha": round(float(res["as_missing"].alpha), 4),
            "low": round(float(iv.low), 4),
            "high": round(float(iv.high), 4),
        })
    rows.sort(key=lambda r: r["alpha"])
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    started = time.time()
    index: dict = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "reliability_lab": getattr(rl, "__version__", "unknown"),
        "provenance": corpora.provenance(),
        "studies": {},
        "slices": {},
        "ceilings": {},
    }

    # --- GoEmotions -------------------------------------------------------------------------
    ge28 = corpora.goemotions_long("28")
    ge5 = corpora.goemotions_long("5")
    index["studies"]["goemotions_28"] = run_study(
        "goemotions_28", ge28, corpora.EMOTIONS,
        "28-way nominal; multi-label ratings recorded as inapplicable, not deleted",
        inapplicable_as="missing",
    )
    index["studies"]["goemotions_5"] = run_study(
        "goemotions_5", ge5, corpora.GROUPS5,
        "5-way collapse; every rating representable, so nothing is inapplicable",
    )
    index["slices"]["goemotions_28"] = slice_sweep(ge28, corpora.EMOTIONS)
    index["ceilings"]["goemotions_28"] = ceiling.ceiling_table(ge28)
    index["ceilings"]["goemotions_5"] = ceiling.ceiling_table(ge5)

    # --- MT-Bench ---------------------------------------------------------------------------
    mt_contestant, meta = corpora.mtbench_long("contestant")
    mt_positional, _ = corpora.mtbench_long("positional")
    index["mtbench_meta"] = meta
    contestant_values = sorted(set(mt_contestant["value"]) | {"tie"})
    index["studies"]["mtbench_contestant"] = run_study(
        "mtbench_contestant", mt_contestant, contestant_values,
        "pairwise votes keyed by contestant name (admissible value domain)",
    )
    index["studies"]["mtbench_positional"] = run_study(
        "mtbench_positional", mt_positional, ["model_a", "model_b", "tie"],
        "counter-example only: positional labels name a different model in every unit",
    )
    index["ceilings"]["mtbench_contestant"] = ceiling.ceiling_table(mt_contestant, ks=(3,))

    # --- Measuring Hate Speech --------------------------------------------------------------
    mhs = corpora.mhs_long("insult")
    index["studies"]["mhs_insult_ordinal"] = run_study(
        "mhs_insult_ordinal", mhs, corpora.MHS_LIKERT5,
        "0–4 Likert insult scale (ordinal distance: respects rank order)",
        measurement="ordinal",
    )
    index["studies"]["mhs_insult_nominal"] = run_study(
        "mhs_insult_nominal", mhs, corpora.MHS_LIKERT5,
        "0–4 Likert insult scale (nominal distance: ignores rank order)",
        measurement="nominal",
    )
    index["ceilings"]["mhs_insult"] = ceiling.ceiling_table(mhs, ks=(3, 4))

    index["elapsed_s"] = round(time.time() - started, 1)
    (OUT / "index.json").write_text(json.dumps(index, indent=2, default=str), encoding="utf-8")
    print(f"\nwrote {OUT / 'index.json'} in {index['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
