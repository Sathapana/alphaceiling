import json
from pathlib import Path

import pandas as pd
import pytest

from alphaceiling import export, gate

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data" / "audit"
SPECS = ROOT / "study"


def test_canonical_columns():
    frame = pd.DataFrame({
        "unit": ["u1"], "rater": ["r1"], "value": ["x"], "status": ["observed"],
        "subreddit": ["s"], "rows": [3],
    })
    out = export.canonical(frame)
    assert list(out.columns) == ["unit_id", "rater_id", "value", "status"]
    assert out.iloc[0]["unit_id"] == "u1"


def test_expected_exit_codes_cover_every_spec():
    specs = {p.stem for p in SPECS.glob("*.toml")}
    expected = json.loads((SPECS / "expected_exit_codes.json").read_text(encoding="utf-8"))
    expected.pop("_comment", None)
    assert specs == set(expected), "every TOML spec needs a pre-registered expected exit code"


@pytest.mark.integration
@pytest.mark.parametrize("study,expected", [("synthetic_pass", 0), ("goemotions_28", 2),
                                            ("trace_fixture", 3)])
def test_gate_matches_expected(study, expected):
    """Runs the library CLI end to end. Skipped until export.py has produced the audit tables."""
    if not (AUDIT / f"{study}.parquet").exists() or not (SPECS / f"{study}.toml").exists():
        pytest.skip("run `python -m alphaceiling.specs` and `python -m alphaceiling.export` first")
    result = gate.run_study(study)
    assert result["exit_code"] == expected, result
    if expected in (0, 3):
        assert result["alpha"] > 0.70
    if expected == 2:
        assert result["alpha"] < 0.667
