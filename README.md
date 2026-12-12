# AlphaCeiling

A reliability ceiling audit for public human annotation panels, built on
[`reliability-lab`](https://pypi.org/project/reliability-lab/).

**The question.** Before a human-labelled corpus is used as ground truth — to train a classifier, or to
score an LLM judge — its panel's reliability has to be measured, at a declared measurement level, with
an interval. Alpha is not a property of a corpus; it is a property of a corpus *under a declared
encoding*.

**The case study.** Two public panels, both content-pinned by Hugging Face revision sha:

| Corpus | Licence | Size | Panel |
| :--- | :--- | :--- | :--- |
| `google-research-datasets/go_emotions` (`add4922`) | Apache-2.0 | 211,225 ratings / 58,011 units | 82 raters, 1–5 per unit |
| `lmsys/mt_bench_human_judgments` (`f7d2896`) | CC BY 4.0 | 3,355 votes / 1,814 units | 65 judges |

## Layout

```
src/alphaceiling/
  corpora.py   # content-pinned loaders; explicit status per coding
  ceiling.py   # leave-one-coder-out majority-vote ceiling
  run_l1.py    # L1: four declared studies + slice sweep + ceilings -> artifacts/
  figures.py   # study-level figures from the saved tables -> artifacts/l1/figures/
research/
  concept-charter.md   # matrix, verification log, L1-L3 plan
  probes/              # exploratory scripts that produced the charter's numbers
artifacts/l1/          # versioned reports (JSON, Parquet, figures) — generated, not hand-edited
data/                  # corpus downloads (git-ignored)
```

## Run

```bash
C:/Python312/python.exe -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
PYTHONPATH=src ./.venv/Scripts/python.exe -m alphaceiling.run_l1
```

Corpora download on first run into `data/` and are verified against an expected row count.

## Declared encodings

| Study | Value domain | What it measures |
| :--- | :--- | :--- |
| `goemotions_28` | 28 emotion names | the task as published; multi-label ratings recorded `inapplicable`, not deleted |
| `goemotions_5` | Neutral / Positive / Negative / Ambiguous / Mixed | the same judgements at a level every rating can be expressed in |
| `mtbench_contestant` | 6 model names + tie | pairwise votes keyed by who won |
| `mtbench_positional` | `model_a` / `model_b` / tie | **counter-example only** — positional labels name a different model in every unit, so the pooled marginal is meaningless |

## Status

**L1 and L2 complete** (2026-12-12). L1: four declared studies, coverage of every rating status,
category skew, coder jackknife, a 167-slice subreddit sweep, and the plurality ceiling per protocol
stratum (`docs/findings-L1.md`). L2: coefficient ladder, protocol-stratum α, an empirical coder-count
curve, planning rules, and the adjudication queues (`docs/findings-L2.md`).

Four numbers carry the case: GoEmotions α **0.2685** at its published 28-way level (17.0 % of ratings
inexpressible there) against **0.3517** at five values; MT-Bench pairwise **0.5863** with the
admissible encoding against **0.1542** positional; the panel's own majority matching a held-out
annotator **58.3 %** of the time with **50.1 %** of trials having no majority at all; and the pooled
α sitting between a 0.435 and a 0.037 stratum, matching neither.

L3 (the CI gate, TOML specs, manifests) follows the charter in `research/concept-charter.md`.
