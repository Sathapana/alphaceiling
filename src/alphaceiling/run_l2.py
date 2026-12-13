"""L2 — turn the coefficient into decisions.

Four blocks:

A. **Coefficient ladder.** Alpha, Gwet's AC1 and Conger/Fleiss kappa on the same ratings, plus the
   coefficients the library refuses to compute (ICC, G-theory) and why. The point is not that one is
   right: it is that the coefficient is part of the declaration.
B. **Coder-count curve.** An empirical D-study on the units that were actually rated five times:
   resample k of the five coders per unit and re-estimate, for k = 2..5. This answers "would more
   annotators fix it?" without assuming a variance model.
C. **Planning.** The analytical Krippendorff rule (cheap once reliability exists) and the simulation
   plan for a rubric that reaches the 0.667 floor.
D. **Adjudication queue.** Which units carry the observed disagreement, how concentrated it is, and
   whether the 28-way and 5-way queues are the same units.

    PYTHONPATH=src ./.venv/Scripts/python.exe -m alphaceiling.run_l2
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import reliability_lab as rl

from . import corpora, figures

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "l2"
SEED = 7
THRESHOLDS = {"conventional_floor": 0.667, "strict": 0.80}


def build_study(frame: pd.DataFrame, values: list[str], measurement: str = "nominal",
                **kwargs) -> rl.ReliabilityStudy:
    ratings = rl.RatingFrame.from_long(
        frame[["unit", "rater", "value", "status"]],
        unit="unit", rater="rater", value="value", status="status",
    )
    return rl.ReliabilityStudy(
        ratings, measurement=measurement, values=values,
        coders=rl.CoderSpec(by="rater_id"), design="human_panel", **kwargs,
    )


# --------------------------------------------------------------------------------------------- A
def coefficient_ladder(studies: dict[str, rl.ReliabilityStudy]) -> dict:
    out: dict = {}
    for name, study in studies.items():
        entry: dict = {"alpha": None, "coefficients": {}, "refused": {}}
        alpha = study.alpha()
        est = alpha.to_dict()["estimates"]["as_missing"]
        entry["alpha"] = {k: est.get(k) for k in ("alpha", "d_o", "d_e", "observed_agreement")}
        entry["alpha"]["units"] = alpha.coverage.n_units
        entry["alpha"]["pairable_values"] = alpha.coverage.n_observed

        for label, call in (
            ("gwet_ac1", lambda: study.gwet()),
            ("kappa_conger", lambda: study.kappa(variant="conger")),
            ("kappa_fleiss", lambda: study.kappa(variant="fleiss")),
            ("kappa_cohen", lambda: study.kappa(variant="cohen")),
            ("icc", lambda: study.icc()),
            ("g_theory", lambda: study.g_theory(k=[1, 2, 3, 5])),
        ):
            try:
                res = call()
                payload = res.to_dict()["estimates"]["as_missing"]
                entry["coefficients"][label] = {
                    k: payload.get(k) for k in
                    ("coefficient", "ac", "kappa", "se", "low", "high", "pa", "pe", "value", "icc")
                    if k in payload
                }
            except Exception as exc:
                entry["refused"][label] = f"{type(exc).__name__}: {exc}"
        out[name] = entry
    return out


# --------------------------------------------------------------------------------------------- B
def stratum_alpha(frame: pd.DataFrame, values: list[str], strata=(2, 3, 4, 5), **kwargs) -> list[dict]:
    """Alpha computed inside one stratum of *rating rows* per unit.

    The stratum is the protocol, not the encoding: how many ratings the unit received. Using the
    number of *observed* codings instead confounds the protocol with the single-label reduction (a
    three-row unit that lost a multi-label rating looks like a two-row unit), which is why this
    function groups on ``rows``.
    """
    rows = []
    for k in strata:
        units = frame.loc[frame["rows"] == k, "unit"].unique()
        if len(units) < 50:
            continue
        part = frame[frame["unit"].isin(units)]
        study = build_study(part, values, **kwargs)
        res = study.alpha()
        boot = res.bootstrap(scheme="units", n_resamples=200, random_state=SEED)
        iv = boot.intervals["as_missing"]
        rows.append({
            "rows_per_unit": k,
            "units": int(res.coverage.n_units),
            "observed": int(res.coverage.n_observed),
            "alpha": round(float(res["as_missing"].alpha), 4),
            "low": round(float(iv.low), 4),
            "high": round(float(iv.high), 4),
        })
    return rows


def coder_curve(frame: pd.DataFrame, values: list[str], ks=(2, 3, 4, 5), n_resamples: int = 300,
                **kwargs) -> list[dict]:
    """Empirical D-study inside the five-row stratum: sample k of the five codings per unit.

    Sampling *rows* (not observed labels) keeps the 28-way and 5-way curves comparable: a sampled
    multi-label rating stays ``inapplicable`` exactly as it would in a real panel.
    """
    units = frame.loc[frame["rows"] == 5, "unit"].unique()
    subset = frame[frame["unit"].isin(units)]
    rng = np.random.default_rng(SEED)
    by_unit = {u: g[["rater", "value", "status"]].to_numpy() for u, g in subset.groupby("unit")}

    rows: list[dict] = []
    for k in ks:
        picked = []
        for unit, ratings in by_unit.items():
            idx = rng.choice(len(ratings), size=k, replace=False)
            for rater, value, status in ratings[idx]:
                picked.append((unit, rater, value, status))
        frame_k = pd.DataFrame(picked, columns=["unit", "rater", "value", "status"])
        study = build_study(frame_k, values, **kwargs)
        res = study.alpha()
        boot = res.bootstrap(scheme="units", n_resamples=n_resamples, random_state=SEED)
        iv = boot.intervals["as_missing"]
        rows.append({
            "coders_per_unit": k,
            "units": int(res.coverage.n_units),
            "ratings": int(res.coverage.n_observed),
            "alpha": round(float(res["as_missing"].alpha), 4),
            "low": round(float(iv.low), 4),
            "high": round(float(iv.high), 4),
            "interval_width": round(float(iv.high - iv.low), 4),
        })
        print(f"  k={k}: alpha={rows[-1]['alpha']} [{rows[-1]['low']}, {rows[-1]['high']}] "
              f"width={rows[-1]['interval_width']}")
    return rows


def ceiling_by_rows(frame: pd.DataFrame, values: list[str], strata=(3, 5), **kwargs) -> list[dict]:
    """Plurality ceiling per protocol stratum, restricted to units where every rating is observed.

    A unit that lost a rating to the single-label reduction cannot be scored by plurality without
    changing its stratum, so it is excluded and counted.
    """
    from . import ceiling as ceiling_mod

    out = []
    for k in strata:
        units = frame.loc[frame["rows"] == k, "unit"].unique()
        part = frame[frame["unit"].isin(units)]
        complete = part.groupby("unit")["status"].agg(lambda s: (s == "observed").all())
        keep = complete[complete].index
        scoreable = part[part["unit"].isin(keep)]
        row = ceiling_mod.plurality_ceiling(scoreable, k=k)
        row.update({"rows_per_unit": k, "units_dropped_incomplete": int(len(units) - len(keep))})
        out.append(row)
    return out


# --------------------------------------------------------------------------------------------- C
def planning(values: list[str]) -> dict:
    started = time.time()
    out: dict = {"analytical": [], "simulation": {}}

    for prev, note in ((0.341, "neutral, the largest category"), (0.1, "a mid-frequency label"),
                       (0.032, "grief, the rarest label")):
        plan = rl.plan_krippendorff(alpha_min=THRESHOLDS["conventional_floor"], smallest_prevalence=prev,
                                    significance=0.05, n_coders=3)
        out["analytical"].append({
            "smallest_prevalence": prev, "note": note,
            "summary": str(plan.summary()),
            "planned_units": getattr(plan, "n_units", None),
        })

    t0 = time.time()
    sim = rl.plan_alpha("nominal", values, alpha=0.70, alpha_min=THRESHOLDS["conventional_floor"],
                        power=0.80, n_coders=3, n_sim=120, n_resamples=400, max_units=2000,
                        random_state=SEED)
    out["simulation"] = {
        "question": "a rewritten rubric that reaches alpha=0.70; 3 coders per unit",
        "summary": str(sim.summary()),
        "planned_units": getattr(sim, "n_units", None),
        "elapsed_s": round(time.time() - t0, 1),
    }
    out["elapsed_s"] = round(time.time() - started, 1)
    return out


# --------------------------------------------------------------------------------------------- D
def adjudication(studies: dict[str, rl.ReliabilityStudy], raw: pd.DataFrame) -> dict:
    text_of = dict(zip(raw["id"].astype(str), raw["text"].astype(str)))
    out: dict = {"concentration": {}, "queue": {}, "overlap": {}}
    tops: dict[str, set] = {}

    for name, study in studies.items():
        per_unit = study.alpha()["as_missing"].per_unit.sort_values("d_o_contribution", ascending=False)
        total = float(per_unit["d_o_contribution"].sum())
        conc = {}
        for frac in (0.01, 0.05, 0.10, 0.25):
            n = max(1, int(round(len(per_unit) * frac)))
            conc[f"top_{int(frac*100)}pct"] = {
                "units": n,
                "share_of_observation_mass": round(float(per_unit.head(n)["d_o_contribution"].sum() / total), 4),
            }
        out["concentration"][name] = conc

        queue = per_unit.head(200).copy()
        queue["text"] = [text_of.get(str(u), "")[:160] for u in queue["unit_id"]]
        out["queue"][name] = queue.to_dict("records")
        queue.to_csv(OUT / f"queue_{name}.csv", index=False, encoding="utf-8")
        tops[name] = set(per_unit.head(1000)["unit_id"].astype(str))

    if "goemotions_28" in tops and "goemotions_5" in tops:
        a, b = tops["goemotions_28"], tops["goemotions_5"]
        out["overlap"] = {
            "top_units_each": 1000,
            "shared": len(a & b),
            "jaccard": round(len(a & b) / len(a | b), 4),
        }
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "figures").mkdir(exist_ok=True)
    started = time.time()

    ge28 = corpora.goemotions_long("28")
    ge5 = corpora.goemotions_long("5")
    mt, _ = corpora.mtbench_long("contestant")
    mhs = corpora.mhs_long("insult")

    studies = {
        "goemotions_28": build_study(ge28, corpora.EMOTIONS, inapplicable_as="missing"),
        "goemotions_5": build_study(ge5, corpora.GROUPS5),
        "mtbench_contestant": build_study(mt, sorted(set(mt["value"]) | {"tie"})),
        "mhs_insult_ordinal": build_study(mhs, corpora.MHS_LIKERT5, measurement="ordinal"),
        "mhs_insult_nominal": build_study(mhs, corpora.MHS_LIKERT5, measurement="nominal"),
    }

    index: dict = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reliability_lab": getattr(rl, "__version__", "unknown"),
        "thresholds": THRESHOLDS,
    }

    print("A. coefficient ladder")
    index["coefficients"] = coefficient_ladder(studies)

    print("B. protocol strata and coder-count curve (empirical D-study)")
    index["strata"] = {
        "goemotions_28": stratum_alpha(ge28, corpora.EMOTIONS, inapplicable_as="missing"),
        "goemotions_5": stratum_alpha(ge5, corpora.GROUPS5),
    }
    for name, rows in index["strata"].items():
        print(f"   {name}:", ", ".join(f"rows={r['rows_per_unit']}->{r['alpha']} (n={r['units']})"
                                       for r in rows))
    index["ceilings_by_rows"] = {
        "goemotions_28": ceiling_by_rows(ge28, corpora.EMOTIONS, inapplicable_as="missing"),
        "goemotions_5": ceiling_by_rows(ge5, corpora.GROUPS5),
    }
    for name, rows in index["ceilings_by_rows"].items():
        print(f"   ceiling {name}:", ", ".join(
            f"rows={r['rows_per_unit']}->{r['strict']['accuracy']} (no-plurality {r['tie_share']}, "
            f"dropped {r['units_dropped_incomplete']})" for r in rows))
    index["coder_curve"] = {
        "goemotions_28": coder_curve(ge28, corpora.EMOTIONS, inapplicable_as="missing"),
        "goemotions_5": coder_curve(ge5, corpora.GROUPS5),
    }

    print("C. planning")
    index["planning"] = planning(corpora.EMOTIONS)
    print("   planned units:", index["planning"]["simulation"].get("planned_units"),
          "in", index["planning"]["simulation"].get("elapsed_s"), "s")

    print("D. adjudication queue")
    index["adjudication"] = adjudication(
        {k: studies[k] for k in ("goemotions_28", "goemotions_5")}, corpora.load_goemotions_raw()
    )
    (OUT / "adjudication.json").write_text(json.dumps(
        {"concentration": index["adjudication"]["concentration"],
         "overlap": index["adjudication"]["overlap"]}, indent=2), encoding="utf-8")

    print("E. verdicts")
    verdicts = {}
    for name, entry in index["coefficients"].items():
        a = entry["alpha"]["alpha"]
        verdicts[name] = {
            "alpha": a,
            "meets_floor_0667": bool(a >= THRESHOLDS["conventional_floor"]),
            "meets_strict_080": bool(a >= THRESHOLDS["strict"]),
            "margin_to_floor": round(a - THRESHOLDS["conventional_floor"], 4),
        }
    index["verdicts"] = verdicts

    print("F. figures")
    figures.l2_figures(index, OUT / "figures")

    index["elapsed_s"] = round(time.time() - started, 1)
    (OUT / "index.json").write_text(json.dumps(index, indent=2, default=str), encoding="utf-8")
    print(f"wrote {OUT/'index.json'} in {index['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
