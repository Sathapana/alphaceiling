"""Pure-Python, repo-anchored data loader for the AlphaCeiling x reliability-lab app.

All discovery is data-driven (zero hardcoded study lists) so new corpora or
declarations added to ``artifacts/`` and ``study/`` appear automatically.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _read_json(path: Path) -> Any | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_l1_index(root: Path = ROOT) -> dict[str, Any]:
    return _read_json(root / "artifacts" / "l1" / "index.json") or {}


def load_l2_index(root: Path = ROOT) -> dict[str, Any]:
    return _read_json(root / "artifacts" / "l2" / "index.json") or {}


def load_adjudication(root: Path = ROOT) -> dict[str, Any]:
    return _read_json(root / "artifacts" / "l2" / "adjudication.json") or {}


def load_gate_results(root: Path = ROOT) -> list[dict[str, Any]]:
    data = _read_json(root / "artifacts" / "gate" / "results.json")
    return data if isinstance(data, list) else []


def load_qualitative_summary(root: Path = ROOT) -> dict[str, Any] | None:
    return _read_json(root / "analysis" / "qualitative_summary.json")


def load_qualitative_coding(root: Path = ROOT) -> pd.DataFrame | None:
    path = root / "analysis" / "qualitative_coding.csv"
    if not path.exists():
        return None
    return pd.read_csv(path)


def discover_coincidence_tables(root: Path = ROOT) -> dict[str, Path]:
    l1_dir = root / "artifacts" / "l1"
    if not l1_dir.exists():
        return {}
    found: dict[str, Path] = {}
    for pq in sorted(l1_dir.glob("*/tables/coincidence.parquet")):
        study_name = pq.parents[1].name
        found[study_name] = pq
    return found


def load_coincidence(study: str, root: Path = ROOT) -> pd.DataFrame | None:
    path = root / "artifacts" / "l1" / study / "tables" / "coincidence.parquet"
    if not path.exists():
        return None
    return pd.read_parquet(path)


def discover_queues(root: Path = ROOT) -> dict[str, Path]:
    l2_dir = root / "artifacts" / "l2"
    if not l2_dir.exists():
        return {}
    found: dict[str, Path] = {}
    for csv_path in sorted(l2_dir.glob("queue_*.csv")):
        study_name = csv_path.stem.removeprefix("queue_")
        found[study_name] = csv_path
    return found


def load_queue(study: str, root: Path = ROOT) -> pd.DataFrame | None:
    path = root / "artifacts" / "l2" / f"queue_{study}.csv"
    if not path.exists():
        return None
    return pd.read_csv(path)


def discover_specs(root: Path = ROOT) -> dict[str, dict[str, Any]]:
    study_dir = root / "study"
    if not study_dir.exists():
        return {}
    specs: dict[str, dict[str, Any]] = {}
    for toml_path in sorted(study_dir.glob("*.toml")):
        raw = toml_path.read_text(encoding="utf-8")
        try:
            parsed = tomllib.loads(raw)
        except tomllib.TOMLDecodeError:
            parsed = {}
        specs[toml_path.stem] = {
            "path": toml_path,
            "raw": raw,
            "parsed": parsed,
        }
    return specs


def load_expected_exit_codes(root: Path = ROOT) -> dict[str, int]:
    data = _read_json(root / "study" / "expected_exit_codes.json")
    if not isinstance(data, dict):
        return {}
    return {k: int(v) for k, v in data.items() if k != "_comment"}


def discover_studies(
    l1_index: dict[str, Any],
    l2_index: dict[str, Any] | None = None,
    gate_results: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Return all study names discovered across L1, L2, and gate artifacts."""
    ordered: list[str] = []
    seen: set[str] = set()

    def _add(name: str) -> None:
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)

    for name in (l1_index.get("studies") or {}).keys():
        _add(name)
    if l2_index:
        for name in (l2_index.get("coefficients") or {}).keys():
            _add(name)
    if gate_results:
        for row in gate_results:
            _add(str(row.get("study", "")))
    return ordered


def group_study_pairs(studies: dict[str, dict[str, Any]]) -> dict[str, list[str]]:
    """Group L1 studies by corpus family prefix (e.g. ``goemotions_28`` + ``goemotions_5``)."""
    groups: dict[str, list[str]] = {}
    for name in studies:
        prefix = name.split("_", 1)[0]
        groups.setdefault(prefix, []).append(name)
    return groups


def load_dashboard_bundle(root: Path = ROOT) -> dict[str, Any]:
    """Load all dashboard artifacts and discovered asset paths in one call."""
    l1 = load_l1_index(root)
    l2 = load_l2_index(root)
    adjudication = load_adjudication(root)
    gate = load_gate_results(root)
    qual_summary = load_qualitative_summary(root)
    qual_coding = load_qualitative_coding(root)
    coincidence_paths = discover_coincidence_tables(root)
    queue_paths = discover_queues(root)
    specs = discover_specs(root)
    expected_codes = load_expected_exit_codes(root)
    l1_studies = list((l1.get("studies") or {}).keys())
    all_studies = discover_studies(l1, l2, gate)
    study_groups = group_study_pairs(l1.get("studies") or {})

    return {
        "l1": l1,
        "l2": l2,
        "adjudication": adjudication,
        "gate": gate,
        "qual_summary": qual_summary,
        "qual_coding": qual_coding,
        "coincidence_paths": coincidence_paths,
        "queue_paths": queue_paths,
        "specs": specs,
        "expected_codes": expected_codes,
        "l1_studies": l1_studies,
        "all_studies": all_studies,
        "study_groups": study_groups,
    }
