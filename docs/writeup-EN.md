# Human ground truth is not a constant

*A reliability audit of two public annotation panels, with the code that produces every number.*

Benchmarks rest on an assumption nobody checks: that the label is a fact. It is not. A label is a
judgement produced by a panel under a rubric, and like any measurement it has a coefficient and an
interval. When the corpus is public, so is the audit. This is what two of them look like.

## The instrument reading

**GoEmotions, at the level it publishes: α = 0.2685** (95 % interval 0.2400–0.2969 when the coders
are treated as a sample; 17 % of the ratings cannot even be expressed at that level). Krippendorff's
alpha is chance-corrected agreement; 0.667 is the conventional floor for tentative conclusions and 0.8
for firm ones. GoEmotions sits 0.40 below the first.

That is not a claim that the annotators were careless. It is a claim about the task: 28 emotions, a
comment that may carry two at once, and a marginal spread across 14 effective categories. Raters agree
on 37 % of pairs where chance predicts 14 %. The rubric is asking for a distinction the text does not
carry.

**The same judgements at five values: α = 0.3517.** Same people, same comments, same day. Changing
only the declared measurement level buys +0.083 and makes every rating expressible, because
"positive/negative/neutral/ambiguous/mixed" can hold the multi-label cases that the 28-way coding had
to reject — 35,994 ratings, 17 % of the corpus, which the nominal reduction cannot represent at all.

**MT-Bench pairwise votes, two encodings of the same 3,354 votes: α = 0.5863 against 0.1542.** The
difference is not statistical. In one encoding each vote is labelled with the contestant that won; in
the other it is labelled `model_a`/`model_b` — and `model_a` means a different model in every unit, so
the pooled marginal, and therefore the expected disagreement, is meaningless. The second number is
kept in the study as a warning label, not a result.

A study that reported 0.1542 would be wrong about a corpus that is actually around 0.59. A study that
reported 0.5863 without saying which encoding produced it would be unfalsifiable.

## What a perfect model would still get wrong

Alpha is a coefficient; readers want a ceiling. For every unit with exactly *k* codings, hold one coder
out, take the plurality of the rest, and score it against the held-out coder:

| Stratum | Accuracy | Trials with no majority at all |
| :--- | ---: | ---: |
| 5-way, 3 coders | **71.8 %** | 39.1 % |
| 5-way, 5 coders | 50.1 % | 18.2 % |
| 28-way, 3 coders | 59.3 % | 45.3 % |

A model that reproduced the panel's majority label perfectly would still disagree with a fresh
annotator roughly three times in ten on the five-value wording (and four times in ten at 28 values),
and in nearly half of the 28-way trials there is no majority to reproduce. This is the number to hand
anyone who plans to use the corpus as a supervised target.

## The corpus is not one population

The protocol escalated units to extra annotators. Splitting by rating rows per unit recovers the
gradient the protocol encoded:

| Rows per unit | Units | α, 28-way | α, 5-way |
| ---: | ---: | :--- | :--- |
| 2 | 592 | 0.9120 | 0.8167 |
| 3 | 37,335 | 0.4354 | 0.4679 |
| 4 | 2,104 | 0.0371 | 0.1065 |
| 5 | 17,910 | 0.1008 | 0.2184 |
| pooled | 58,011 | **0.2685** | **0.3517** |

The pooled value matches no stratum. It is a weighted average of a 0.91 population and a 0.04
population, and a model scored against "the corpus" is scored against an average of two incompatible
tasks.

The same structure appears in the panel-size question. Resampling *k* of the five codings inside the
escalated stratum:

| k | α, 28-way | Interval width |
| ---: | ---: | ---: |
| 2 | 0.0974 | 0.0145 |
| 3 | 0.0990 | 0.0095 |
| 4 | 0.1016 | 0.0082 |
| 5 | 0.1008 | 0.0070 |

Alpha is flat to within ±0.005 while the interval halves. **Annotators buy precision, not
reliability.** Hiring more people gives you a tighter estimate of the same number; only changing the
rubric moves the number. Collapsing 28 emotions to 5 more than doubles alpha in this stratum
(0.1008 → 0.2184) and still leaves it far below the floor.

## Why gate it

Because a coefficient without a threshold is an opinion. `reliability-lab` exposes its study design as
a TOML file and a CLI with structured exit codes, so the audit can be a check that runs on every
change:

```
reliability-lab evaluate study/goemotions_28.toml data/audit/goemotions_28.parquet
  → exit 2   alpha=0.2725, floor=0.667
  failure: alpha < min_alpha; low=0.2615 < min_low
```

Four codes, four meanings: `0` pass, `1` usage or schema error, `2` threshold failure, `3` pass with a
design finding. A gate that can only fail is not a gate, so the repository ships fixtures that pass
(`synthetic_pass`, α = 0.847) and one that passes while reporting a confound (`trace_fixture`, α =
0.795, exit 3, because its two conditions differ in temperature as well as in prompt). The expected
codes are committed in `study/expected_exit_codes.json`; the CI fails if any gate drifts from its
pre-registered verdict.

The audit set is frozen: unit ids are hash-selected once, stored with a sha256 digest, and every later
run is filtered to exactly those units. A gate re-run on a fresh sample cannot tell a regression from
sampling noise.

## What would change the verdict

The planning rules say what it would take. A rubric that reached α = 0.70 would need **980 units** at
three coders to demonstrate ≥ 0.667 at 80 % power; the analytical rule needs only **23 units** at the
largest category's prevalence once reliability exists. The corpus already has 58,011 units. Sample
size was never the constraint.

What would change the verdict is a different category set, a narrower task, or a rubric that carries
the ambiguous cases instead of discarding them. Nothing in the data can be fixed at the analysis stage.

## What this does not say

Reliability is not validity. Coders can agree consistently and be wrong in the same way; a corpus can
be reliable and biased. Nothing here says the GoEmotions labels are incorrect — it says the instrument
does not produce a repeatable reading at 28 values, which is a precondition for using it as a target,
not a substitute for validating it.

It also does not compare designs: human panels, repeated runs of one judge, and inter-model agreement
answer different questions and are never pooled. The single number a reader should distrust most is the
one that arrives without its declaration attached.

## Reproduce

```bash
python -m venv .venv
# Activate .venv (Linux/macOS: source .venv/bin/activate | Windows: .venv\Scripts\Activate.ps1)
python -m pip install -r requirements.txt
PYTHONPATH=src python -m alphaceiling.run_l1   # ~90 s: the headline numbers and the ceiling
PYTHONPATH=src python -m alphaceiling.run_l2   # ~145 s: strata, coder curve, planning, queues
PYTHONPATH=src python -m alphaceiling.specs
PYTHONPATH=src python -m alphaceiling.export
PYTHONPATH=src python -m alphaceiling.gate --study all --expect study/expected_exit_codes.json
```

Corpora are content-pinned by Hugging Face revision sha
(`add492243ff9…` for GoEmotions, `f7d2896d…` for the MT-Bench human votes) and verified against row
counts before use.
