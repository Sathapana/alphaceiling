import json

import pandas as pd
import pytest

from alphaceiling import manifest


def frame(units):
    return pd.DataFrame({"unit": units, "rater": "a", "value": "x", "status": "observed"})


def test_selection_is_deterministic_and_order_independent():
    a = manifest.select_ids(["u3", "u1", "u2", "u4"], n=2, seed=7)
    b = manifest.select_ids(["u4", "u2", "u1", "u3"], n=2, seed=7)
    assert a == b
    assert len(a) == 2
    assert manifest.select_ids(["u3", "u1", "u2", "u4"], n=2, seed=8) != a


def test_selection_is_a_stable_subset():
    units = [f"u{i}" for i in range(500)]
    picked = manifest.select_ids(units, n=50)
    assert set(picked) <= set(units)
    assert len(picked) == 50
    assert manifest.select_ids(units, n=5000) == sorted(units)  # capped by the corpus


def test_build_then_load_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(manifest, "MANIFESTS", tmp_path)
    built = manifest.build("demo", frame(["a", "b", "c", "d"]), n=3, corpus_sha={"sha": "x"})
    loaded = manifest.load("demo")
    assert loaded["ids"] == built["ids"]
    assert loaded["ids_sha256"] == built["ids_sha256"]
    assert loaded["corpus_sha"] == {"sha": "x"}


def test_edited_manifest_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(manifest, "MANIFESTS", tmp_path)
    manifest.build("demo", frame(["a", "b", "c"]), n=2, corpus_sha={})
    path = tmp_path / "demo.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["ids"] = payload["ids"] + ["injected"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(RuntimeError, match="digest mismatch"):
        manifest.load("demo")


def test_apply_refuses_units_that_are_not_there(tmp_path, monkeypatch):
    monkeypatch.setattr(manifest, "MANIFESTS", tmp_path)
    frozen = manifest.build("demo", frame(["a", "b"]), n=2, corpus_sha={})
    subset = manifest.apply(frame(["a", "b", "c"]), frozen)
    assert sorted(subset["unit"]) == ["a", "b"]
    with pytest.raises(RuntimeError, match="absent from the ratings table"):
        manifest.apply(frame(["a"]), frozen)
