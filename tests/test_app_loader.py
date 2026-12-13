"""Unit tests for app/data_loader.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "app") not in sys.path:
    sys.path.insert(0, str(ROOT / "app"))

import data_loader as dl  # noqa: E402


def test_load_real_repo_bundle():
    bundle = dl.load_dashboard_bundle()
    assert bundle["l1"].get("studies"), "expected L1 studies in artifacts/l1/index.json"
    assert bundle["l2"].get("coefficients"), "expected L2 coefficients in artifacts/l2/index.json"
    assert bundle["gate"], "expected gate verdicts in artifacts/gate/results.json"
    assert bundle["specs"], "expected study/*.toml specs"
    assert bundle["expected_codes"], "expected study/expected_exit_codes.json"

    # Every TOML spec should parse into a non-empty dict
    for name, spec in bundle["specs"].items():
        assert spec["raw"], f"{name}.toml should have raw text"
        assert isinstance(spec["parsed"], dict) and spec["parsed"], f"{name}.toml should parse"

    # Dynamic discovery should find coincidence tables and queues for existing studies
    assert bundle["coincidence_paths"], "expected at least one coincidence.parquet"
    assert bundle["queue_paths"], "expected at least one queue_*.csv"

    first_coinc = next(iter(bundle["coincidence_paths"]))
    cdf = dl.load_coincidence(first_coinc)
    assert isinstance(cdf, pd.DataFrame) and not cdf.empty
    assert {"value_a", "value_b", "coincidence", "expected"} <= set(cdf.columns)

    first_queue = next(iter(bundle["queue_paths"]))
    qdf = dl.load_queue(first_queue)
    assert isinstance(qdf, pd.DataFrame) and not qdf.empty
    assert "unit_id" in qdf.columns


def test_dynamic_discovery_with_new_ordinal_nominal_studies(tmp_path):
    (tmp_path / "artifacts" / "l1" / "mhs_insult_ordinal" / "tables").mkdir(parents=True)
    (tmp_path / "artifacts" / "l2").mkdir(parents=True)
    (tmp_path / "artifacts" / "gate").mkdir(parents=True)
    (tmp_path / "study").mkdir(parents=True)

    l1_payload = {
        "reliability_lab": "0.7.0",
        "studies": {
            "mhs_insult_ordinal": {"measurement": "ordinal", "alpha": 0.62},
            "mhs_insult_nominal": {"measurement": "nominal", "alpha": 0.38},
        },
    }
    (tmp_path / "artifacts" / "l1" / "index.json").write_text(
        json.dumps(l1_payload), encoding="utf-8"
    )
    pd.DataFrame(
        {"estimate": ["as_missing"], "value_a": ["0"], "value_b": ["0"], "coincidence": [10.0], "expected": [4.0]}
    ).to_parquet(
        tmp_path / "artifacts" / "l1" / "mhs_insult_ordinal" / "tables" / "coincidence.parquet",
        index=False,
    )
    (tmp_path / "study" / "mhs_insult_ordinal.toml").write_text(
        '[study]\nname = "mhs_insult_ordinal"\nmeasurement = "ordinal"\n',
        encoding="utf-8",
    )
    (tmp_path / "study" / "expected_exit_codes.json").write_text(
        json.dumps({"_comment": "test", "mhs_insult_ordinal": 2}),
        encoding="utf-8",
    )

    bundle = dl.load_dashboard_bundle(root=tmp_path)
    assert bundle["l1_studies"] == ["mhs_insult_ordinal", "mhs_insult_nominal"]
    assert bundle["all_studies"] == ["mhs_insult_ordinal", "mhs_insult_nominal"]
    assert bundle["study_groups"] == {"mhs": ["mhs_insult_ordinal", "mhs_insult_nominal"]}
    assert "mhs_insult_ordinal" in bundle["coincidence_paths"]
    assert bundle["specs"]["mhs_insult_ordinal"]["parsed"]["study"]["measurement"] == "ordinal"
    assert bundle["expected_codes"] == {"mhs_insult_ordinal": 2}
    # Optional files absent -> graceful None / empty
    assert bundle["qual_summary"] is None
    assert bundle["qual_coding"] is None
    assert bundle["queue_paths"] == {}


def test_missing_optional_files_handled_safely(tmp_path):
    bundle = dl.load_dashboard_bundle(root=tmp_path)
    assert bundle["l1"] == {}
    assert bundle["l2"] == {}
    assert bundle["adjudication"] == {}
    assert bundle["gate"] == []
    assert bundle["qual_summary"] is None
    assert bundle["qual_coding"] is None
    assert bundle["coincidence_paths"] == {}
    assert bundle["queue_paths"] == {}
    assert bundle["specs"] == {}
    assert bundle["expected_codes"] == {}
    assert bundle["all_studies"] == []
    assert dl.load_coincidence("nonexistent", root=tmp_path) is None
    assert dl.load_queue("nonexistent", root=tmp_path) is None


def test_streamlit_app_all_nav_sections():
    """Verify every sidebar navigation section renders cleanly with zero exceptions."""
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=30)
    at.run()
    assert not at.exception, f"Default section raised: {at.exception}"

    nav = at.sidebar.radio(key="nav_section")
    assert len(nav.options) == 6
    for option in nav.options:
        nav.set_value(option).run()
        assert not at.exception, f"Section {option!r} raised: {at.exception}"
