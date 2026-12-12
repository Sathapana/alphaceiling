"""Empirical majority-vote ceiling.

The question this answers: if a model reproduced the panel's own majority label perfectly, how often
would it still disagree with a fresh annotator? That number — not alpha — is what tells a reader
whether a benchmark's labels can support a claim.

Estimator: for every unit with exactly ``k`` codings, hold one coder out, take the plurality of the
remaining ``k-1``, and score it against the held-out coder. Rotate so every coder is held out once.

Two variants are reported:

``strict``      the plurality must be unique; ties are dropped from the denominator
``tie_broken``  ties are broken alphabetically (reproduces the exploratory probe, which gave 0.366)
"""

from __future__ import annotations

from collections import Counter

import pandas as pd


def plurality_ceiling(frame: pd.DataFrame, k: int, unit: str = "unit",
                     coder: str = "rater", value: str = "value",
                     status: str = "status") -> dict:
    if k < 3:
        raise ValueError("plurality_ceiling needs k >= 3: with two coders the 'plurality' of the "
                         "remaining one is trivially that coder's own label")
    if status in frame.columns:
        frame = frame[frame[status] == "observed"]
    frame = frame[frame[value].notna()]
    grouped = frame.groupby(unit)[value].agg(list)
    grouped = grouped[grouped.apply(len) == k]

    strict_hits = strict_n = broken_hits = broken_n = 0
    for values in grouped:
        for i in range(k):
            rest = [values[j] for j in range(k) if j != i]
            counts = Counter(rest)
            top = max(counts.values())
            winners = [v for v, c in counts.items() if c == top]
            if len(winners) == 1:
                strict_hits += int(winners[0] == values[i])
                strict_n += 1
                broken_hits += int(winners[0] == values[i])
                broken_n += 1
            else:
                broken_n += 1
                broken_hits += int(min(winners) == values[i])

    return {
        "k_coders_per_unit": k,
        "units": int(len(grouped)),
        "strict": {"trials": strict_n, "accuracy": round(strict_hits / strict_n, 4) if strict_n else None},
        "tie_broken": {"trials": broken_n, "accuracy": round(broken_hits / broken_n, 4) if broken_n else None},
        "tie_share": round(1 - (strict_n / broken_n), 4) if broken_n else None,
    }


def ceiling_table(frame: pd.DataFrame, ks: tuple[int, ...] = (3, 5)) -> list[dict]:
    return [plurality_ceiling(frame, k) for k in ks]
