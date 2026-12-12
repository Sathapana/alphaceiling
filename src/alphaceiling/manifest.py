"""Frozen audit-set manifests.

A gate that re-runs on a fresh sample cannot tell a regression from sampling noise. The manifest pins
the units once (hash-ranked by sha256 of ``seed:unit``), stores the id list and its digest, and every
later audit is filtered to exactly those units. Changing the manifest requires a deliberate re-freeze,
which is the point.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MANIFESTS = ROOT / "study" / "manifests"


def _digest(ids: list[str]) -> str:
    return hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()


def select_ids(units, n: int, seed: int = 7) -> list[str]:
    """Deterministic, platform-independent subset: keep the ids with the lowest hash of seed:unit."""
    unique = sorted({str(u) for u in units})
    ranked = sorted(unique, key=lambda u: hashlib.sha256(f"{seed}:{u}".encode("utf-8")).hexdigest())
    return sorted(ranked[:n])


def build(study: str, frame: pd.DataFrame, n: int, corpus_sha: dict, seed: int = 7) -> dict:
    ids = select_ids(frame["unit"], n, seed=seed)
    manifest = {
        "study": study,
        "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": seed,
        "n_units_requested": n,
        "n_units": len(ids),
        "corpus_sha": corpus_sha,
        "ids_sha256": _digest(ids),
        "ids": ids,
    }
    MANIFESTS.mkdir(parents=True, exist_ok=True)
    path = MANIFESTS / f"{study}.json"
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def load(study: str) -> dict:
    path = MANIFESTS / f"{study}.json"
    if not path.exists():
        raise FileNotFoundError(f"no frozen manifest for {study}: run `python -m alphaceiling.export` first")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if _digest(manifest["ids"]) != manifest["ids_sha256"]:
        raise RuntimeError(f"manifest for {study} has been edited: digest mismatch")
    return manifest


def apply(frame: pd.DataFrame, manifest: dict) -> pd.DataFrame:
    keep = set(manifest["ids"])
    subset = frame[frame["unit"].isin(keep)]
    missing = keep - set(subset["unit"])
    if missing:
        raise RuntimeError(f"{len(missing)} manifest units are absent from the ratings table")
    return subset
