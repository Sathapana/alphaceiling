"""Generate the TOML study specifications the gate runs.

The specs are written from the same constants the analysis uses, so a value domain cannot drift
between the study and its gate: change `corpora.EMOTIONS` and the spec changes with it.

    PYTHONPATH=src ./.venv/Scripts/python.exe -m alphaceiling.specs
"""

from __future__ import annotations

from pathlib import Path

from . import corpora

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "study"

HEADER_MANIFEST = """# AlphaCeiling gate — {title}
# Audit set: study/manifests/{name}.json (frozen unit ids, digest-checked at load)
# Run: reliability-lab evaluate study/{name}.toml data/audit/{name}.parquet --output artifacts/gate/{name}.json
"""

HEADER_SYNTHETIC = """# AlphaCeiling gate — {title}
# Run: reliability-lab evaluate study/{name}.toml data/audit/{name}.parquet --output artifacts/gate/{name}.json
"""


def _values(values: list[str]) -> str:
    inner = ", ".join(f'"{v}"' for v in values)
    return f"[{inner}]"


def _spec(name: str, title: str, values: list[str], min_alpha: float, min_low: float,
          inapplicable: bool, measurement: str = "nominal", design: str = "human_panel",
          n_resamples: int = 1000, strict: bool = False, trace_path: str | None = None,
          extra_columns: dict[str, str] | None = None, has_manifest: bool = True) -> str:
    columns = ["unit = \"unit_id\"", "rater = \"rater_id\"", "value = \"value\"", "status = \"status\""]
    for key, col in (extra_columns or {}).items():
        columns.append(f'{key} = "{col}"')
    trace_block = ""
    if trace_path:
        trace_block = f"""
[trace]
path = "{trace_path}"
condition = "condition_id"
prompt_hash = "prompt_sha"
temperature = "temperature"
"""
    policies = '["as_missing", "as_category"]' if measurement == "nominal" else '["as_missing", "sensitivity"]'
    body = f"""
[study]
measurement = "{measurement}"
values = {_values(values)}
coders = {_coders(design)}
design = "{design}"
missing_policies = {policies}
{"inapplicable_as = \"missing\"" if inapplicable else "# inapplicable_as = \"missing\""}

[columns]
{chr(10).join(columns)}
{trace_block}
[bootstrap]
scheme = "units"
method = "percentile"
confidence = 0.95
n_resamples = {n_resamples}
seed = 7

[gate]
min_alpha = {min_alpha}
min_low = {min_low}
strict = {str(strict).lower()}
"""
    header = HEADER_MANIFEST if has_manifest else HEADER_SYNTHETIC
    return header.format(title=title, name=name) + body


def _coders(design: str) -> str:
    return '["condition_id"]' if design == "prompt_robustness" else '["rater_id"]'


def main() -> int:
    STUDY.mkdir(parents=True, exist_ok=True)
    mt, _ = corpora.mtbench_long("contestant")
    mt_values = sorted(set(mt["value"]) | {"tie"})

    specs = {
        "goemotions_28": _spec(
            "goemotions_28", "GoEmotions at its published 28-way level", corpora.EMOTIONS,
            min_alpha=0.667, min_low=0.60, inapplicable=True),
        "goemotions_5": _spec(
            "goemotions_5", "GoEmotions collapsed to five values", corpora.GROUPS5,
            min_alpha=0.667, min_low=0.60, inapplicable=False),
        "mtbench_contestant": _spec(
            "mtbench_contestant", "MT-Bench pairwise votes keyed by contestant", mt_values,
            min_alpha=0.667, min_low=0.55, inapplicable=False),
        "mhs_insult_ordinal": _spec(
            "mhs_insult_ordinal", "Measuring Hate Speech 0–4 insult scale (ordinal)",
            corpora.MHS_LIKERT5, min_alpha=0.667, min_low=0.60, inapplicable=False,
            measurement="ordinal"),
        "mhs_insult_nominal": _spec(
            "mhs_insult_nominal", "Measuring Hate Speech 0–4 insult scale (nominal)",
            corpora.MHS_LIKERT5, min_alpha=0.667, min_low=0.60, inapplicable=False,
            measurement="nominal"),
        "synthetic_pass": _spec(
            "synthetic_pass", "simulated panel at alpha = 0.85 (the gate must open here)",
            ["a", "b", "c"], min_alpha=0.70, min_low=0.65, inapplicable=False, n_resamples=500,
            has_manifest=False),
        "trace_fixture": _spec(
            "trace_fixture", "a passing judge study whose two conditions also differ in temperature "
            "(the gate must report a design finding, exit 3)",
            ["good", "bad"], min_alpha=0.70, min_low=0.60, inapplicable=False, n_resamples=500,
            design="prompt_robustness", strict=True,
            trace_path="../data/audit/trace_fixture.trace.parquet",
            extra_columns={"condition_id": "condition_id", "model_id": "model_id"},
            has_manifest=False),
    }
    for name, text in specs.items():
        path = STUDY / f"{name}.toml"
        path.write_text(text, encoding="utf-8")
        print("wrote", path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
