# AlphaCeiling

A reliability ceiling audit for public human annotation panels, built on
[`reliability-lab`](https://pypi.org/project/reliability-lab/).

**The question.** Before a human-labelled corpus is used as ground truth — to train a classifier, or to
score an LLM judge — its panel's reliability has to be measured, at a declared measurement level, with
an interval. Alpha is not a property of a corpus; it is a property of a corpus *under a declared
encoding*.

**The case study.** Three public panels, all content-pinned by Hugging Face revision sha:

| Corpus | Licence | Size | Panel |
| :--- | :--- | :--- | :--- |
| `google-research-datasets/go_emotions` (`add4922`) | Apache-2.0 | 211,225 ratings / 58,011 units | 82 raters, 1–5 per unit |
| `lmsys/mt_bench_human_judgments` (`f7d2896`) | CC BY 4.0 | 3,355 votes / 1,814 units | 65 judges |
| `ucberkeley-dlab/measuring-hate-speech` (`5468f6e`) | CC BY 4.0 | 135,556 ratings / 39,565 units (active slice: 7,273 / 5,122) | 7,912 raters (top 300 active) |

## Layout

```
src/alphaceiling/
  corpora.py   # content-pinned loaders; explicit status per coding
  ceiling.py   # leave-one-coder-out plurality ceiling
  manifest.py  # hash-selected, digest-checked audit sets
  run_l1.py    # L1: six declared studies + slice sweep + ceilings -> artifacts/l1/
  run_l2.py    # L2: coefficient ladder, strata, coder curve, planning, queues -> artifacts/l2/
  figures.py   # study-level figures
  specs.py     # writes the TOML study specifications from the same declarations
  export.py    # writes the canonical ratings tables the gate runs on
  gate.py      # runs reliability-lab evaluate and maps its exit code to a verdict
app/
  streamlit_app.py           # interactive Streamlit study case for reliability-lab
study/
  *.toml                     # generated study specifications (one per gate)
  manifests/*.json           # frozen audit sets: unit ids + sha256 digest
  expected_exit_codes.json   # the pre-registered verdicts CI asserts
research/concept-charter.md  # matrix, verification log, L1-L3 plan
analysis/                    # qualitative coding of top-disagreement units (CSV + summary JSON)
scripts/                     # report rendering, qualitative coding, and thesis figure scripts
tests/                       # unit and gate regression tests
docs/                        # findings, writeups (EN, FR), and full research reports (TH)
artifacts/                   # versioned reports, figures, gate output — generated, not hand-edited
data/                        # corpus downloads and audit tables (git-ignored)
```

## Run

```bash
python -m venv .venv
# Activate .venv (Linux/macOS: source .venv/bin/activate | Windows: .venv\Scripts\Activate.ps1)
python -m pip install -r requirements.txt
PYTHONPATH=src python -m alphaceiling.run_l1   # headline + ceiling, ~90 s
PYTHONPATH=src python -m alphaceiling.run_l2   # decisions, ~145 s
```

Corpora download on first run into `data/` and are verified against an expected row count.

## The gate

```bash
PYTHONPATH=src python -m alphaceiling.specs       # TOML specs from the declarations
PYTHONPATH=src python -m alphaceiling.export      # canonical tables, filtered to the frozen manifest
PYTHONPATH=src python -m alphaceiling.gate --study all --expect study/expected_exit_codes.json
```

| study | α (audit set) | exit | meaning |
| :--- | ---: | ---: | :--- |
| `goemotions_28` | 0.2725 | 2 | below the 0.667 floor |
| `goemotions_5` | 0.3507 | 2 | below the floor |
| `mtbench_contestant` | 0.5863 | 2 | below the floor |
| `mhs_insult_ordinal` | 0.6709 | 0 | passes — ordinal declaration clears the 0.667 floor |
| `mhs_insult_nominal` | 0.3079 | 2 | fails — same 7,273 ratings treated as nominal (−0.363) |
| `synthetic_pass` | 0.8469 | 0 | passes — the gate opens |
| `trace_fixture` | 0.7951 | 3 | passes, but its two conditions differ in temperature as well as prompt |

Exit codes are the library's: `0` pass, `1` usage/schema, `2` threshold failure, `3` pass with a design
finding. `.github/workflows/reliability-gate.yml` runs all seven and fails if any drifts from
`study/expected_exit_codes.json`.

## Declared encodings

| Study | Value domain | What it measures |
| :--- | :--- | :--- |
| `goemotions_28` | 28 emotion names | the task as published; multi-label ratings recorded `inapplicable`, not deleted |
| `goemotions_5` | Neutral / Positive / Negative / Ambiguous / Mixed | the same judgements at a level every rating can be expressed in |
| `mtbench_contestant` | 6 model names + tie | pairwise votes keyed by who won |
| `mtbench_positional` | `model_a` / `model_b` / tie | **counter-example only** — positional labels name a different model in every unit, so the pooled marginal is meaningless |
| `mhs_insult_ordinal` | `0`–`4` (ordinal Likert) | UC Berkeley Measuring Hate Speech `insult` scale at its admissible ordinal level (α = **0.6709**, gate **PASS**) |
| `mhs_insult_nominal` | `0`–`4` (nominal) | **counter-example** — exact same 7,273 ratings declared nominal instead of ordinal (α = **0.3079**, gate **FAIL**, −0.363 drop) |

## Interactive Study Case App (Streamlit)

Explore `alphaceiling` as an interactive showcase for `reliability-lab` across all six studies and seven CI gates:

```bash
python -m pip install -e ".[app]"   # or: python -m pip install streamlit plotly
streamlit run app/streamlit_app.py
```

The app provides **6 interactive tabs**:
1. **Overview & KPIs** — headline α, unit-bootstrap vs. coder-jackknife CIs, and coverage across all panels.
2. **Encoding & Measurement Comparison** — side-by-side contrasts of GoEmotions 28-way vs. 5-way, MT-Bench contestant vs. positional, and Measuring Hate Speech ordinal vs. nominal (+0.363 purely from declaring `measurement="ordinal"`).
3. **Human Ceiling & Protocol Strata** — leave-one-coder-out plurality ceilings, no-majority rates, and GoEmotions escalation strata.
4. **Coefficient Ladder & Coder Curve** — Krippendorff's α vs. Gwet AC1 / Conger κ / Fleiss κ (plus `reliability-lab` design refusals) and the empirical D-study coder curve.
5. **Adjudication & Qualitative Strand** — disagreement concentration, top-disagreement queues, and qualitative A–F theme breakdown.
6. **CI Gate & Live Sample-Size Planner** — live verdicts from `artifacts/gate/results.json` alongside an interactive `reliability_lab.plan_krippendorff()` sample-size planning widget.

## Documents

| file | what it is |
| :--- | :--- |
| `docs/findings-L1.md` | L1: the measurements, the ceiling, the slice sweep |
| `docs/findings-L2.md` | L2: coefficient ladder, protocol strata, coder curve, planning, queues |
| `docs/writeup-EN.md` · `docs/writeup-FR.md` | the portfolio pieces |
| `docs/report-TH.md` | full research report and methodology, in Thai (รายงานฉบับเต็ม) |
| `docs/report-TH.html` | the same report rendered with the figures inlined (`scripts/render_report.py`) |
| `docs/report-TH-thesis.md` | five-chapter mixed-methods report (บทที่ 1–5, Thai): QUAN → qual → integration, with the qualitative coding in `analysis/` and the code frame in §3.3 |
| `docs/report-TH-thesis.html` | the thesis report rendered self-contained |

## Status

**L1, L2 and L3 complete** (2026-12-12). L1: four declared studies, coverage of every rating status,
category skew, coder jackknife, a 167-slice subreddit sweep, and the plurality ceiling per protocol
stratum (`docs/findings-L1.md`). L2: coefficient ladder, protocol-stratum α, an empirical coder-count
curve, planning rules, and the adjudication queues (`docs/findings-L2.md`). L3: TOML specs, frozen
audit manifests, the CI gate with all four exit codes exercised, and bilingual writeups
(`docs/writeup-EN.md`, `docs/writeup-FR.md`).

Five findings carry the case: GoEmotions α **0.2685** at its published 28-way level (17.0 % of ratings
inexpressible there) against **0.3517** at five values; MT-Bench pairwise **0.5863** with the
admissible encoding against **0.1542** positional; Measuring Hate Speech `insult` **0.6709** (gate exit 0,
PASS) declared ordinal against **0.3079** (gate exit 2, FAIL) declared nominal on the exact same 7,273
ratings (+0.363 purely from measurement-level declaration); the panel's own majority matching a held-out
annotator **59.3 %** of the time (rows-3 stratum) with **45.3 %** of trials having no majority at all; and the pooled
α sitting between a 0.435 and a 0.037 stratum, matching neither.
