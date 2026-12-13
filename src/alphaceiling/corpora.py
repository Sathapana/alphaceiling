"""Corpus loaders for the AlphaCeiling study.

Every loader is content-pinned: the Hugging Face revision sha is part of the URL, so a re-download
either reproduces the same bytes or fails loudly. Downloads land in ``data/`` (git-ignored) and are
verified against an expected row count before use.
"""

from __future__ import annotations

import os
import urllib.request
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

# --- provenance -------------------------------------------------------------------------------
GOEMOTIONS = dict(
    repo="google-research-datasets/go_emotions",
    sha="add492243ff905527e67aeb8b80c082af02207c3",
    path="raw/train-00000-of-00001.parquet",
    license="Apache-2.0",
    url="https://huggingface.co/datasets/google-research-datasets/go_emotions/resolve/"
    "add492243ff905527e67aeb8b80c082af02207c3/raw/train-00000-of-00001.parquet",
    expected_rows=211_225,
)

MTBENCH = dict(
    repo="lmsys/mt_bench_human_judgments",
    sha="f7d2896d2cc5d80f8b55c2bbc722613555233c25",
    path="data/human-00000-of-00001-25f4910818759289.parquet",
    license="CC-BY-4.0",
    url="https://huggingface.co/datasets/lmsys/mt_bench_human_judgments/resolve/"
    "f7d2896d2cc5d80f8b55c2bbc722613555233c25/data/human-00000-of-00001-25f4910818759289.parquet",
    expected_rows=3_355,
)

EMOTIONS = [
    "admiration", "amusement", "anger", "annoyance", "approval", "caring", "confusion", "curiosity",
    "desire", "disappointment", "disapproval", "disgust", "embarrassment", "excitement", "fear",
    "gratitude", "grief", "joy", "love", "nervousness", "optimism", "pride", "realization", "relief",
    "remorse", "sadness", "surprise", "neutral",
]

POSITIVE = {"admiration", "amusement", "approval", "caring", "desire", "excitement", "gratitude",
            "joy", "love", "optimism", "pride", "relief"}
NEGATIVE = {"anger", "annoyance", "disappointment", "disapproval", "disgust", "embarrassment",
            "fear", "grief", "nervousness", "remorse", "sadness"}
AMBIGUOUS = {"confusion", "curiosity", "realization", "surprise"}

GROUP_OF = {e: "Neutral" if e == "neutral" else
            ("Positive" if e in POSITIVE else "Negative" if e in NEGATIVE else "Ambiguous")
            for e in EMOTIONS}
GROUPS5 = ["Neutral", "Positive", "Negative", "Ambiguous", "Mixed"]


def _download(spec: dict) -> Path:
    DATA.mkdir(parents=True, exist_ok=True)
    dest = DATA / f"{spec['repo'].split('/')[-1]}-{spec['sha'][:8]}.parquet"
    if not dest.exists():
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        req = urllib.request.Request(spec["url"], headers={"User-Agent": "alphaceiling/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as fh:
                fh.write(r.read())
            os.replace(tmp, dest)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
    n = pq.read_metadata(dest).num_rows
    if n != spec["expected_rows"]:
        raise RuntimeError(f"{spec['repo']}: expected {spec['expected_rows']} rows, got {n}")
    return dest


# --- GoEmotions ---------------------------------------------------------------------------------
def load_goemotions_raw() -> pd.DataFrame:
    df = pd.read_parquet(_download(GOEMOTIONS))
    missing = [c for c in EMOTIONS if c not in df.columns]
    if missing:
        raise RuntimeError(f"GoEmotions: emotion columns missing: {missing}")
    return df


def _collapse(labels: list[str]) -> str:
    if not labels:
        return "Neutral"
    groups = {GROUP_OF[e] for e in labels}
    if len(groups) == 1:
        return labels and next(iter(groups))
    return "Mixed"


def goemotions_long(level: str = "28") -> pd.DataFrame:
    """Long-form ratings with an explicit status per coding.

    ``level="28"`` maps a rating to a single emotion. A rating that carries two or more emotions
    cannot be represented in that single-value domain, so it is recorded as ``inapplicable`` rather
    than deleted: the count stays visible in the coverage report.

    ``level="5"`` collapses the 28 emotions into Neutral/Positive/Negative/Ambiguous/Mixed, where
    every rating is representable and therefore ``observed``.
    """
    if level not in {"28", "5"}:
        raise ValueError(level)
    df = load_goemotions_raw()
    lab = df[EMOTIONS].to_numpy(dtype="int8")
    n_lab = lab.sum(axis=1)

    if level == "28":
        idx = lab.argmax(axis=1)
        value = [EMOTIONS[i] if n == 1 else ("neutral" if n == 0 else None)
                 for i, n in zip(idx, n_lab)]
        status = ["observed" if n <= 1 else "inapplicable" for n in n_lab]
    else:
        value, status = [], []
        for row in lab:
            on = [EMOTIONS[i] for i in row.nonzero()[0]]
            value.append(_collapse(on))
            status.append("observed")

    out = pd.DataFrame({
        "unit": df["id"].astype(str).to_numpy(),
        "rater": df["rater_id"].astype(str).to_numpy(),
        "value": value,
        "status": status,
        "subreddit": df["subreddit"].to_numpy(),
        # protocol stratum: how many rating rows this unit received, independent of any encoding
        "rows": df.groupby("id")["id"].transform("size").to_numpy(),
    })
    return out


# --- MT-Bench human judgments -------------------------------------------------------------------
def load_mtbench_raw() -> pd.DataFrame:
    df = pd.read_parquet(_download(MTBENCH))
    need = {"question_id", "model_a", "model_b", "winner", "judge", "turn"}
    absent = need - set(df.columns)
    if absent:
        raise RuntimeError(f"MT-Bench: columns missing: {sorted(absent)}")
    return df


def mtbench_long(encoding: str = "contestant") -> tuple[pd.DataFrame, dict]:
    """Long-form human votes.

    The unit is (question, model pair, turn): turn-1 and turn-2 votes are separate judgements, and
    collapsing them makes one coder rate a unit twice, which the library rejects.

    ``encoding="contestant"`` names the winner (``tie`` for a draw). ``encoding="positional"`` keeps
    ``model_a``/``model_b``, which name a different model in every unit; it is kept only as a
    counter-example of an inadmissible value domain.
    """
    df = load_mtbench_raw().copy()
    df["pair"] = [f"{a}|{b}" if a <= b else f"{b}|{a}"
                  for a, b in zip(df["model_a"], df["model_b"])]
    df["unit"] = (df["question_id"].astype(str) + "|" + df["pair"] + "|t" + df["turn"].astype(str))

    before = len(df)
    df = df.drop_duplicates(["unit", "judge"], keep="first")
    removed = before - len(df)

    valid_winners = {"model_a", "model_b", "tie", "tie (bothbad)"}
    if df["winner"].isna().any():
        raise ValueError("MT-Bench: null winner value(s) found")
    unexpected_winners = set(df["winner"].unique()) - valid_winners
    if unexpected_winners:
        raise ValueError(f"MT-Bench: unexpected winner value(s): {sorted(unexpected_winners)}")

    if encoding == "contestant":
        df["value"] = [a if w == "model_a" else b if w == "model_b" else "tie"
                       for a, b, w in zip(df["model_a"], df["model_b"], df["winner"])]
    elif encoding == "positional":
        df["value"] = df["winner"].astype(str)
    else:
        raise ValueError(encoding)

    out = pd.DataFrame({
        "unit": df["unit"], "rater": df["judge"].astype(str),
        "value": df["value"], "status": "observed",
        "turn": df["turn"], "question": df["question_id"],
    })
    meta = {"duplicate_rows_removed": int(removed), "rows": int(len(out)),
            "units": int(out["unit"].nunique()), "judges": int(out["rater"].nunique())}
    return out, meta


def provenance() -> dict:
    return {
        "goemotions": {k: GOEMOTIONS[k] for k in ("repo", "sha", "path", "license", "expected_rows")},
        "mtbench": {k: MTBENCH[k] for k in ("repo", "sha", "path", "license", "expected_rows")},
    }
