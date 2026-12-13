"""Write the canonical ratings tables the gate runs on.

Canonical columns are ``unit_id``, ``rater_id``, ``value``, ``status`` — the names the TOML
``[columns]`` block declares. Each table is filtered to its frozen manifest, so a re-export is the
same table and a gate failure means the judgements changed, not the sample.

    PYTHONPATH=src ./.venv/Scripts/python.exe -m alphaceiling.export
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import corpora, manifest

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "data" / "audit"


def canonical(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.rename(columns={"unit": "unit_id", "rater": "rater_id"})[
        ["unit_id", "rater_id", "value", "status"]
    ]


def export_study(name: str, frame: pd.DataFrame, values: list[str], n_units: int,
                 corpus_sha: dict) -> dict:
    try:
        frozen = manifest.load(name)
    except FileNotFoundError:
        frozen = manifest.build(name, frame, n_units, corpus_sha)
    subset = manifest.apply(frame, frozen)
    table = canonical(subset)
    AUDIT.mkdir(parents=True, exist_ok=True)
    path = AUDIT / f"{name}.parquet"
    table.to_parquet(path, index=False)
    summary = {
        "study": name,
        "path": path.relative_to(ROOT).as_posix(),
        "rows": int(len(table)),
        "units": int(table["unit_id"].nunique()),
        "values": len(values),
        "manifest_age": frozen["frozen_at"],
        "synthetic": False,
    }
    print(f"{name}: {summary['rows']} rows, {summary['units']} units -> {path.name}")
    return summary


def export_trace_fixture() -> dict:
    """A passing study that carries a design finding, so exit code 3 is exercised.

    Two prompt conditions of one model, both with the same error rate, plus a trace sidecar in which
    the two conditions differ in *both* the prompt and the temperature. The alpha passes; the design
    warning is what turns a pass into exit 3 under ``--strict``.
    """
    import numpy as np

    rng = np.random.default_rng(3)
    rows = []
    for i in range(300):
        truth = "good" if rng.random() < 0.6 else "bad"
        for condition in ("prompt_v1", "prompt_v2"):
            value = truth if rng.random() > 0.04 else ("bad" if truth == "good" else "good")
            rows.append((f"u{i}", "judge", value, "observed", condition, "qwen2.5-7b"))
    ratings = pd.DataFrame(rows, columns=["unit_id", "rater_id", "value", "status",
                                          "condition_id", "model_id"])
    trace = pd.DataFrame([
        {"condition_id": "prompt_v1", "prompt_sha": "aaa111", "temperature": 0.0},
        {"condition_id": "prompt_v2", "prompt_sha": "bbb222", "temperature": 0.7},
    ])
    AUDIT.mkdir(parents=True, exist_ok=True)
    ratings_path = AUDIT / "trace_fixture.parquet"
    trace_path = AUDIT / "trace_fixture.trace.parquet"
    ratings.to_parquet(ratings_path, index=False)
    trace.to_parquet(trace_path, index=False)
    summary = {
        "study": "trace_fixture",
        "path": ratings_path.relative_to(ROOT).as_posix(),
        "trace": trace_path.relative_to(ROOT).as_posix(),
        "rows": int(len(ratings)),
        "units": int(ratings["unit_id"].nunique()),
        "values": 2,
        "manifest_age": None,
        "synthetic": True,
    }
    print(f"trace_fixture: {summary['rows']} rows, {summary['units']} units -> {ratings_path.name}")
    return summary


def export_synthetic() -> dict:
    """A study that *passes*, so the gate is seen to open as well as close.

    Simulated coders at alpha = 0.85 give a fixture whose verdict does not depend on any corpus:
    if this one ever fails, the gate is broken, not the data.
    """
    import reliability_lab as rl

    ratings = rl.simulate_ratings("nominal", ["a", "b", "c"], n_units=800, n_coders=3, alpha=0.85,
                                  errors="random", missing=0.02, failures=0.02, random_state=11)
    frame = ratings.to_frame().rename(columns={"unit_id": "unit", "rater_id": "rater"})
    AUDIT.mkdir(parents=True, exist_ok=True)
    path = AUDIT / "synthetic_pass.parquet"
    canonical(frame).to_parquet(path, index=False)
    summary = {
        "study": "synthetic_pass",
        "path": path.relative_to(ROOT).as_posix(),
        "rows": int(len(frame)),
        "units": int(frame["unit"].nunique()),
        "values": 3,
        "manifest_age": None,
        "synthetic": True,
    }
    print(f"synthetic_pass: {summary['rows']} rows, {summary['units']} units -> {path.name}")
    return summary


def main() -> int:
    sha = {k: v["sha"] for k, v in corpora.provenance().items()}
    summaries = [
        export_study("goemotions_28", corpora.goemotions_long("28"), corpora.EMOTIONS, 5_000, sha),
        export_study("goemotions_5", corpora.goemotions_long("5"), corpora.GROUPS5, 5_000, sha),
    ]
    mt, _ = corpora.mtbench_long("contestant")
    summaries.append(export_study("mtbench_contestant", mt, sorted(set(mt["value"]) | {"tie"}),
                                  10_000, sha))
    mhs = corpora.mhs_long("insult")
    summaries.append(export_study("mhs_insult_ordinal", mhs, corpora.MHS_LIKERT5, 10_000, sha))
    summaries.append(export_study("mhs_insult_nominal", mhs, corpora.MHS_LIKERT5, 10_000, sha))
    summaries.append(export_synthetic())
    summaries.append(export_trace_fixture())
    (AUDIT / "index.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")
    print(f"\nwrote {AUDIT/'index.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
