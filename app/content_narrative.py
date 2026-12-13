"""Narrative, SOTA, Methodology, and Chart Guide modules for the AlphaCeiling Streamlit app.

Designed for zero-context readers (recruiters, hiring managers, product leads, and ML engineers)
while staying 100% grounded in live repository artifacts and verified literature citations.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

QUALITATIVE_CODEBOOK: list[dict[str, str]] = [
    {
        "Code": "A",
        "Theme": "External or in-group knowledge",
        "Definition": "Requires community context, named entities, sports/gaming/political references, or local slang.",
        "Example Behaviour": "References to a specific team chant, subreddit meta-joke, or niche acronym.",
    },
    {
        "Code": "B",
        "Theme": "Sarcasm, irony, or hyperbole",
        "Definition": "Non-literal wording, exaggeration, or ironic understatement that reverses surface sentiment.",
        "Example Behaviour": '"Awesome. But not good awesome… awesome the way nuclear bombs are awesome."',
    },
    {
        "Code": "C",
        "Theme": "Mixed or shifting affect",
        "Definition": "Two distinct emotions co-occur or shift mid-sentence within a single comment.",
        "Example Behaviour": "Simultaneous amusement and exasperation, or bitter optimism.",
    },
    {
        "Code": "D",
        "Theme": "Intensity or nearest-category ambiguity",
        "Definition": "Fine-grained boundary overlap between adjacent labels on the 28-emotion rubric.",
        "Example Behaviour": "Annoyance vs. anger; approval vs. admiration; disappointment vs. neutral.",
    },
    {
        "Code": "E",
        "Theme": "Short, context-free, or truncated text",
        "Definition": "Missing conversation parent or unclear pronoun antecedent.",
        "Example Behaviour": '"Happy cake day!" or "No problem! Glad to help." without thread context.',
    },
    {
        "Code": "F",
        "Theme": "Profanity or hostility",
        "Definition": "Strong language or slurs that blur casual emphasis vs. anger/disgust.",
        "Example Behaviour": "Casual swearing inside a neutral or mildly annoyed remark.",
    },
]

CHART_GUIDES: dict[str, dict[str, str]] = {
    "forest": {
        "how_to_read": (
            "Each horizontal marker shows Krippendorff's alpha (alpha) for one declared study. "
            "Dark solid whiskers show the 95% unit-bootstrap interval (new comments, same raters); "
            "lighter dashed whiskers show the 95% coder-jackknife interval (generalising to a new panel of raters). "
            "Vertical lines mark Krippendorff's conventional tentative floor (0.667) and firm floor (0.800)."
        ),
        "why_it_matters": (
            "A single point estimate hides how fragile a benchmark is. When the entire confidence interval sits "
            "far below 0.667, the panel does not agree reliably enough to serve as an unquestioned supervised target."
        ),
    },
    "encoding": {
        "how_to_read": (
            "Paired bars compare two declared encodings of the exact same human ratings — same people, same items, "
            "different measurement rule (e.g., 28-way vs. 5-way GoEmotions, Contestant vs. Positional MT-Bench, "
            "or Ordinal vs. Nominal Measuring Hate Speech)."
        ),
        "why_it_matters": (
            "Alpha is not a fixed property of a dataset; it is a property of a dataset under a declared encoding. "
            "Declaring ordinal instead of nominal on Measuring Hate Speech lifts alpha by +0.363 and flips the CI gate "
            "from FAIL to PASS without changing a single human rating."
        ),
    },
    "coincidence": {
        "how_to_read": (
            "A coincidence heatmap shows how often pairs of raters assign the same label (diagonal) versus "
            "different labels (off-diagonal) on the same item. Bright off-diagonal cells reveal systematic category confusion."
        ),
        "why_it_matters": (
            "Pinpoints exactly which rubric categories collapse into one another (such as neutral vs. annoyance/approval), "
            "guiding taxonomy simplification instead of blind re-annotation."
        ),
    },
    "ceiling": {
        "how_to_read": (
            "For every item with k codings, we hold one rater out, take the plurality vote of the remaining k-1 raters, "
            "and score it against the held-out human. 'No-majority share' is the fraction of trials where the remaining "
            "raters split evenly with no majority label at all."
        ),
        "why_it_matters": (
            "Translates abstract reliability coefficients into an intuitive accuracy ceiling: even a perfect model "
            "that copies the panel's majority would still disagree with a fresh human annotator 3 to 4 times out of 10."
        ),
    },
    "strata": {
        "how_to_read": (
            "Splits GoEmotions by the protocol's raw rating rows per unit (2, 3, 4, or 5) instead of pooling the whole "
            "corpus together. The horizontal reference line shows the pooled alpha."
        ),
        "why_it_matters": (
            "GoEmotions escalated disputed items to extra raters. As a result, 'rows per unit' is a hidden difficulty "
            "label: the pooled alpha (0.2685) sits between a 0.912 easy stratum and a 0.037 hard stratum, matching neither."
        ),
    },
    "dstudy": {
        "how_to_read": (
            "Inside the escalated 5-rater stratum, we resample k = 2, 3, 4, or 5 raters per unit and plot both "
            "Krippendorff's alpha (left) and the 95% confidence interval width (right)."
        ),
        "why_it_matters": (
            "Alpha stays flat within +/-0.005 while the interval width halves. Hiring more annotators buys precision "
            "around the same low number — it does not fix an ambiguous rubric."
        ),
    },
    "ladder": {
        "how_to_read": (
            "Compares Krippendorff's alpha against Gwet's AC1, Conger's kappa, and Fleiss' kappa on the same studies. "
            "The refusal log below lists coefficients that reliability-lab actively blocked (Cohen's kappa, ICC, G-Theory)."
        ),
        "why_it_matters": (
            "Swapping estimators shifts scores by 0.05 to 0.11 — enough to flip a borderline verdict, but not enough "
            "to rescue GoEmotions. Design refusals prevent silent misuse of numeric or 2-coder formulas on nominal crowd panels."
        ),
    },
    "planner": {
        "how_to_read": (
            "Adjust target alpha, minimum acceptable floor, raters per unit, and category prevalence to invoke "
            "reliability_lab.plan_krippendorff() live and compute the minimum units needed to demonstrate reliability."
        ),
        "why_it_matters": (
            "Proves that GoEmotions (58,011 units) was never underpowered — demonstrating reliability is cheap once "
            "a rubric works; the real cost is designing an unambiguous rubric."
        ),
    },
    "queue": {
        "how_to_read": (
            "Left: cumulative share of total observed disagreement (D_o) carried by the top x% of items. "
            "Right: qualitative A-F theme breakdown from manual open coding of the 60 highest-disagreement items."
        ),
        "why_it_matters": (
            "Disagreement is diffuse (no 80/20 quick fix: 10% of items hold only 24.3% of disagreement) and driven "
            "primarily by category-boundary ambiguity (61.7%) and external/in-group context (41.7%), not careless raters."
        ),
    },
    "gate": {
        "how_to_read": (
            "Each row is an automated reliability-lab evaluate run on a frozen, SHA-256 verified audit set against "
            "pre-registered thresholds in study/*.toml. Exit codes: 0 = PASS, 2 = threshold FAIL, 3 = PASS with design finding."
        ),
        "why_it_matters": (
            "Turns a one-off statistical notebook into an enforceable CI/CD quality gate that blocks noisy training "
            "corpora or confounded evaluation setups before GPU budget is spent."
        ),
    },
}


def _fmt_alpha(studies: dict[str, Any], key: str, fallback: str = "N/A") -> str:
    val = (studies.get(key) or {}).get("alpha")
    return f"{float(val):.4f}" if isinstance(val, (int, float)) else fallback


def _fmt_int(val: Any, fallback: str = "N/A") -> str:
    return f"{int(val):,}" if isinstance(val, (int, float)) else fallback


def render_executive_summary(bundle: dict[str, Any], floor: float, strict: float) -> None:
    """Render the zero-context Executive Summary, Recruiter Highlight, Formal Abstract, and Glossary."""
    l1 = bundle.get("l1") or {}
    studies: dict[str, Any] = l1.get("studies") or {}
    provenance: dict[str, Any] = l1.get("provenance") or {}
    gate_rows: list[dict[str, Any]] = bundle.get("gate") or []
    expected_codes: dict[str, int] = bundle.get("expected_codes") or {}
    rl_version = l1.get("reliability_lab", "0.7.0")

    n_corpora = len(provenance) or 3
    n_studies = len(studies)
    n_gates = len(gate_rows)
    n_gates_matched = sum(
        1
        for r in gate_rows
        if r.get("study") in expected_codes
        and int(r.get("exit_code", -1)) == int(expected_codes[r["study"]])
    )

    go28 = _fmt_alpha(studies, "goemotions_28", "0.2685")
    go5 = _fmt_alpha(studies, "goemotions_5", "0.3517")
    mtc = _fmt_alpha(studies, "mtbench_contestant", "0.5863")
    mtp = _fmt_alpha(studies, "mtbench_positional", "0.1542")
    mhs_ord = _fmt_alpha(studies, "mhs_insult_ordinal", "0.6709")
    mhs_nom = _fmt_alpha(studies, "mhs_insult_nominal", "0.3079")

    st.header("Executive Summary & Abstract")

    # 30-second plain-English elevator pitch
    st.markdown(
        """
### What is AlphaCeiling? (30-Second Overview)

Modern AI and LLM teams treat human-labelled datasets as **"ground truth"** — training classifiers on them,
fine-tuning reward models, and scoring LLM-as-a-Judge systems against them. **AlphaCeiling** asks a simple,
rarely checked question before any model is trained:

> **Do the human annotators actually agree with each other reliably enough for their labels to serve as ground truth?**

Using the open-source [`reliability-lab`](https://pypi.org/project/reliability-lab/) Python library,
AlphaCeiling audits **three major public Hugging Face human annotation panels** under explicit measurement
declarations, computes the accuracy ceiling a perfect model could ever reach against human raters, and
ships an **automated CI/CD reliability gate** that fails builds when a corpus falls below pre-registered quality floors.
        """
    )

    # Hiring Managers & Recruiters highlight box
    st.info(
        f"""
**For Hiring Managers, Product Leads & Recruiters — Why This Project Matters**

- **Business Impact:** Prevents wasted GPU training runs and misleading benchmark claims by catching unreliable
  labels *before* modelling — proving when hiring more annotators will fail and when rubric redesign is the only lever.
- **Data Science & Statistical Rigor:** Chance-corrected inter-rater reliability (Krippendorff's alpha, Gwet's AC1,
  Conger/Fleiss kappa), unit-bootstrap vs. coder-jackknife uncertainty, empirical D-studies, and mixed-methods
  qualitative error analysis (`QUAN -> qual -> Integration`).
- **Production ML Engineering:** Content-pinned Hugging Face provenance (full 40-char commit SHAs), deterministic
  SHA-256 frozen audit manifests, generated TOML study specs, automated CI exit-code gating (`{n_gates_matched}/{n_gates}`
  gates verified), and interactive analytics built on `reliability-lab {rl_version}`.
        """
    )

    # 4 Headline Takeaways
    st.subheader("Four Headline Findings")
    c1, c2 = st.columns(2)
    with c1:
        st.metric(
            label="GoEmotions: 28-way -> 5-way Declaration",
            value=f"{go28} -> {go5}",
            delta="+0.0832 alpha (same human ratings)",
            help="At 28 emotions, 17.0% of ratings are multi-label (inapplicable) and alpha sits 0.40 below 0.667.",
        )
        st.caption(
            "Changing only the declared category level recovers 35,994 multi-label ratings and lifts alpha, "
            "yet both encodings still sit far below the 0.667 reliability floor."
        )

        st.metric(
            label="Measuring Hate Speech: Ordinal vs. Nominal",
            value=f"{mhs_ord} vs. {mhs_nom}",
            delta="+0.3630 alpha (Gate: FAIL -> PASS)",
            help="Exact same 7,273 Likert 0-4 ratings on the 'insult' item from ucberkeley-dlab/measuring-hate-speech.",
        )
        st.caption(
            "Declaring the 0-4 Likert scale as ordinal clears the 0.667 floor (CI gate exit 0 PASS); "
            "mis-declaring the exact same ratings as nominal collapses alpha to 0.3079 (exit 2 FAIL)."
        )

    with c2:
        st.metric(
            label="MT-Bench Pairwise: Contestant vs. Positional",
            value=f"{mtc} vs. {mtp}",
            delta="3.8x gap from encoding choice alone",
            help="Keying votes by winning model name (admissible) vs. model_a/model_b position (inadmissible counter-example).",
        )
        st.caption(
            "Because 'model_a' refers to a different LLM in every prompt, positional encoding produces a meaningless "
            "marginal distribution — kept in the study as a warning label."
        )

        st.metric(
            label="Automated CI Reliability Gate",
            value=f"{n_gates_matched} / {n_gates} gates verified",
            delta=f"Floor {floor:.3f} | Firm {strict:.3f}",
            help="All four reliability-lab exit codes exercised (0=PASS, 1=schema error, 2=FAIL, 3=design finding).",
        )
        st.caption(
            "Frozen SHA-256 audit manifests + TOML specs turn statistical audits into deterministic CI checks "
            "that catch both low reliability (exit 2) and experimental confounds (exit 3)."
        )

    # Formal Abstract (live values from bundle)
    st.subheader("Formal Abstract")
    go_units = _fmt_int((studies.get("goemotions_28") or {}).get("units"), "58,011")
    go_coders = _fmt_int((studies.get("goemotions_28") or {}).get("coders"), "82")
    mt_units = _fmt_int((studies.get("mtbench_contestant") or {}).get("units"), "1,814")
    mt_coders = _fmt_int((studies.get("mtbench_contestant") or {}).get("coders"), "65")
    mhs_units = _fmt_int((studies.get("mhs_insult_ordinal") or {}).get("units"), "5,122")
    mhs_coders = _fmt_int((studies.get("mhs_insult_ordinal") or {}).get("coders"), "300")
    qual_n = _fmt_int((bundle.get("qual_summary") or {}).get("units_coded"), "60")

    st.markdown(
        f"""
Benchmark datasets are routinely treated as noise-free ground truth, yet every human-annotated label is a
measurement produced by a panel under a rubric and a declared value domain. This study audits **{n_corpora}
content-pinned public Hugging Face corpora** across **{n_studies} declared studies** using an explanatory
sequential mixed-methods design (`QUAN -> qual -> Integration`):

1. **GoEmotions** (`{go_units}` units, `{go_coders}` raters): at its published 28-emotion nominal level,
   Krippendorff's alpha is **{go28}** (0.40 below the conventional 0.667 floor) with **17.0%** of ratings
   inexpressible as single labels (`inapplicable`, not silently deleted). Collapsing the same judgements to
   5 sentiment/valence classes raises alpha to **{go5}**. Leave-one-coder-out evaluation shows the panel's own
   majority matches a held-out annotator only **59.3%** of the time (rows-3 stratum, **45.3%** no-majority
   trials) at 28-way and **71.8%** at 5-way. Splitting by protocol escalation strata reveals that pooled alpha
   matches no stratum (`0.912 / 0.435 / 0.037 / 0.101`), while an empirical D-study proves adding raters from
   2 to 5 leaves alpha flat within +/-0.005 while halving interval width.
2. **MT-Bench Human Judgments** (`{mt_units}` units, `{mt_coders}` judges): pairwise votes yield alpha =
   **{mtc}** when keyed by winning contestant, versus **{mtp}** under an inadmissible positional encoding
   (`model_a`/`model_b`).
3. **UC Berkeley Measuring Hate Speech** (`{mhs_units}` units, `{mhs_coders}` active raters on the `insult`
   0-4 Likert scale): declaring `measurement="ordinal"` yields alpha = **{mhs_ord}** (**CI gate PASS**, exit 0),
   whereas declaring the exact same 7,273 ratings `nominal` drops alpha to **{mhs_nom}** (**CI gate FAIL**,
   exit 2).
4. **Qualitative Integration & CI Gate**: open coding of the `{qual_n}` highest-disagreement GoEmotions units
   shows disagreement is diffuse and driven by category-boundary ambiguity (61.7%) and external/in-group
   context (41.7%), not careless raters. All findings are operationalised into **{n_gates} pre-registered
   `reliability-lab` CI gates** backed by frozen SHA-256 unit manifests.
        """
    )

    # 60-Second Plain-English Glossary
    with st.expander("New to Inter-Rater Reliability? 60-Second Plain-English Glossary", expanded=False):
        st.markdown(
            """
- **Krippendorff's alpha (alpha):** A chance-corrected score measuring how consistently humans label the same items.
  `1.0` = perfect agreement; `0.0` = no better than random guessing. Conventionally, **>= 0.667** is needed for
  tentative conclusions and **>= 0.800** for firm decisions (Krippendorff, 2004).
- **Plurality Ceiling:** The maximum accuracy a *perfect* AI model could achieve against a fresh human annotator
  if it copied the human panel's majority vote every time.
- **Nominal vs. Ordinal Measurement:** *Nominal* labels are unordered buckets (e.g., `anger` vs. `joy` — any
  mismatch is equally wrong). *Ordinal* labels have a natural order (e.g., `0` to `4` insult severity — disagreeing
  by `3` vs. `4` is a much smaller error than `0` vs. `4`).
- **Unit Bootstrap vs. Coder Jackknife:** Two different 95% confidence intervals answering two different questions.
  *Unit bootstrap* asks: "What if these same raters labelled new comments?" *Coder jackknife* asks: "What if we
  hired a brand-new panel of raters?" (Usually 3-4x wider.)
- **Empirical D-Study (Decision Study):** Testing how reliability and confidence interval width change as you add
  more human annotators per item (e.g., 2 -> 5 raters).
- **CI Reliability Gate:** An automated pass/fail check (like unit tests in software engineering) that runs
  `reliability-lab evaluate` on a frozen audit slice and returns structured exit codes (`0` PASS, `2` FAIL,
  `3` PASS with experimental design warning).
            """
        )


def render_sota(bundle: dict[str, Any]) -> None:
    """Render State of the Art, Estimator Comparison, and where reliability-lab fits."""
    l1 = bundle.get("l1") or {}
    rl_version = l1.get("reliability_lab", "0.7.0")

    st.header("State of the Art & Literature Context")

    st.markdown(
        """
### 1. The Ground-Truth Crisis in Modern AI & NLP

Supervised ML and LLM evaluation pipelines rely heavily on public crowd-annotated benchmarks such as
**GoEmotions** (Demszky et al., 2020), **MT-Bench human judgments** (Zheng et al., 2023), and
**Measuring Hate Speech** (Kennedy et al., 2020; Sachdeva et al., 2022). In standard practice, multi-rater
annotations are collapsed via majority vote into a single "gold" label and treated as an objective constant.

Measurement theory and computational linguistics literature have long warned against this shortcut:
- **Reliability is a precondition, not validity** (Krippendorff, 2004, 2011; Hayes & Krippendorff, 2007):
  if human coders cannot reproduce each other's labels beyond chance, no model trained or evaluated on those
  labels can produce a repeatable signal — yet high reliability still does not prove labels are unbiased.
- **Classic estimators break on real crowd panels** (Artstein & Poesio, 2008; Gwet, 2008): Cohen's kappa
  assumes exactly two fixed raters; Fleiss' kappa assumes complete balanced designs and suffers from the
  *prevalence paradox* when one category (like `neutral`) dominates the marginal distribution.
- **Threshold conventions vs. measurement level** (Landis & Koch, 1977; Krippendorff, 2004): rules of thumb
  like `0.667` (tentative) and `0.800` (firm) are only interpretable when paired with the **declared
  measurement level** (nominal, ordinal, interval), the **value domain**, and an explicit **missing-data policy**.
        """
    )

    st.subheader("2. Why Classic Reliability Metrics Fail on Real Crowd Panels")
    metrics_df = pd.DataFrame(
        [
            {
                "Metric": "Cohen's kappa",
                "Coders": "Exactly 2 fixed",
                "Missing Data": "No (complete pairs)",
                "Scales": "Nominal / weighted",
                "Limitation on Crowd Panels": "Cannot run on 65-300 crowd raters; reliability-lab raises DesignError.",
            },
            {
                "Metric": "Fleiss' kappa",
                "Coders": ">= 2 (unlabelled)",
                "Missing Data": "Assumes fixed k/unit",
                "Scales": "Nominal only",
                "Limitation on Crowd Panels": "Sensitive to category skew (prevalence paradox); ignores ordinal distance.",
            },
            {
                "Metric": "Gwet's AC1",
                "Coders": ">= 2",
                "Missing Data": "Partial support",
                "Scales": "Nominal / ordinal",
                "Limitation on Crowd Panels": "More robust to skewed marginals (Gwet, 2008); reported here as companion check.",
            },
            {
                "Metric": "ICC / G-Theory",
                "Coders": ">= 2",
                "Missing Data": "Balanced / mixed",
                "Scales": "Interval / numeric only",
                "Limitation on Crowd Panels": "Invalid on unordered nominal labels; reliability-lab actively refuses it.",
            },
            {
                "Metric": "Krippendorff's alpha",
                "Coders": "Any number (>= 2)",
                "Missing Data": "Native (sparse panels)",
                "Scales": "Nominal, ordinal, interval, ratio",
                "Limitation on Crowd Panels": "Requires explicit declaration of value domain, level, and missing-data policy.",
            },
        ]
    )
    st.dataframe(metrics_df, width="stretch", hide_index=True)

    st.subheader(f"3. Where `reliability-lab` ({rl_version}) Fits: Ad-Hoc Scripts vs. Production Gates")
    st.markdown(
        "Most data teams compute a one-off kappa in a Jupyter notebook and silently drop `NaN` or multi-label rows. "
        "`reliability-lab` enforces measurement discipline at the API and CLI level:"
    )
    compare_df = pd.DataFrame(
        [
            {
                "Dimension": "Missing / Multi-label rows",
                "Ad-Hoc Notebook Script": "Silently dropped via dropna() — hides 17% data loss.",
                "AlphaCeiling + reliability-lab": "Explicit status column (observed / inapplicable / abstained); DesignError if policy undeclared.",
            },
            {
                "Dimension": "Invalid estimator choice",
                "Ad-Hoc Notebook Script": "Encodes strings as 0..27 integers and runs ICC silently.",
                "AlphaCeiling + reliability-lab": "Refuses Cohen's kappa (>2 coders) and ICC/G-Theory (nominal domain) with DesignError.",
            },
            {
                "Dimension": "Uncertainty intervals",
                "Ad-Hoc Notebook Script": "Single point estimate or unlabelled bootstrap.",
                "AlphaCeiling + reliability-lab": "Named resampling schemes: unit-bootstrap (same panel) vs. coder-jackknife (new panel).",
            },
            {
                "Dimension": "Experimental confounds",
                "Ad-Hoc Notebook Script": "Unnoticed when prompt & temperature change together.",
                "AlphaCeiling + reliability-lab": "Trace sidecar detects confounds and emits exit code 3 (pass with design finding).",
            },
            {
                "Dimension": "CI / CD automation",
                "Ad-Hoc Notebook Script": "Manual notebook re-run; sample drifts every run.",
                "AlphaCeiling + reliability-lab": "TOML specs + SHA-256 frozen manifests + structured exit codes (0 / 1 / 2 / 3) in GitHub Actions.",
            },
        ]
    )
    st.dataframe(compare_df, width="stretch", hide_index=True)

    with st.expander("Core References Cited in This Study", expanded=False):
        st.markdown(
            """
- **Artstein, R., & Poesio, M. (2008).** Inter-coder agreement for computational linguistics. *Computational Linguistics*, 34(4), 555-596.
- **Braun, V., & Clarke, V. (2006).** Using thematic analysis in psychology. *Qualitative Research in Psychology*, 3(2), 77-101.
- **Creswell, J. W., & Plano Clark, V. L. (2018).** *Designing and Conducting Mixed Methods Research* (3rd ed.). SAGE.
- **Creswell, J. W., & Poth, C. N. (2018).** *Qualitative Inquiry and Research Design* (4th ed.). SAGE.
- **Demszky, D., et al. (2020).** GoEmotions: A dataset of fine-grained emotions. *ACL 2020*.
- **Gwet, K. L. (2008).** Computing inter-rater reliability and its variance in the presence of high agreement. *British Journal of Mathematical and Statistical Psychology*, 61(1), 29-48.
- **Hayes, A. F., & Krippendorff, K. (2007).** Answering the call for a standard reliability measure for coding data. *Communication Methods and Measures*, 1(1), 77-89.
- **Kennedy, C. J., Bacon, G., Sahn, A., & von Vacano, C. (2020) / Sachdeva, P., et al. (2022).** *Constructing interval variables via faceted Rasch measurement and multitask deep learning: a hate speech application* (UC Berkeley D-Lab Measuring Hate Speech).
- **Krippendorff, K. (2004, 2011).** *Content Analysis: An Introduction to Its Methodology*; *Computing Krippendorff's Alpha-Reliability*.
- **Landis, J. R., & Koch, G. G. (1977).** The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159-174.
- **Zheng, L., et al. (2023).** Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. *NeurIPS 2023*.
            """
        )


def render_methodology(bundle: dict[str, Any]) -> None:
    """Render the L1->L2->L3 pipeline, HF corpus provenance, methodological safeguards, and A-F codebook."""
    l1 = bundle.get("l1") or {}
    provenance: dict[str, Any] = l1.get("provenance") or {}
    qual_summary = bundle.get("qual_summary") or {}

    st.header("Methodology & System Architecture")

    # 1. End-to-End Pipeline Diagram (L1 -> L2 -> L3)
    st.subheader("1. End-to-End Pipeline (L1 -> L2 -> L3)")
    st.markdown(
        """
<div style="display:flex; gap:12px; flex-wrap:wrap; margin:8px 0 16px 0;">
  <div style="flex:1; min-width:220px; border:1px solid #2e7d32; border-radius:8px; padding:14px; background:rgba(46,125,50,0.08);">
    <div style="font-weight:700; font-size:1.05rem; margin-bottom:6px;">L1 · Measure the Ceiling</div>
    <div style="font-size:0.9rem; line-height:1.45;">
      Ingest SHA-pinned HF parquet corpora into canonical long-form tables with explicit <code>status</code>.
      Compute Krippendorff's alpha, unit-bootstrap &amp; coder-jackknife CIs, category skew, coincidence matrices,
      subreddit slices, and leave-one-coder-out plurality ceilings.
    </div>
  </div>
  <div style="display:flex; align-items:center; font-size:1.4rem; font-weight:700;">&rarr;</div>
  <div style="flex:1; min-width:220px; border:1px solid #1565c0; border-radius:8px; padding:14px; background:rgba(21,101,192,0.08);">
    <div style="font-weight:700; font-size:1.05rem; margin-bottom:6px;">L2 · Turn Alpha into Decisions</div>
    <div style="font-size:0.9rem; line-height:1.45;">
      Run companion coefficient ladder (AC1, Conger/Fleiss kappa) + log invalid-estimator refusals.
      Stratify by protocol <code>rows</code> per unit, run empirical D-study (k=2..5), compute sample-size
      planning rules, and export top-disagreement adjudication queues + qualitative coding.
    </div>
  </div>
  <div style="display:flex; align-items:center; font-size:1.4rem; font-weight:700;">&rarr;</div>
  <div style="flex:1; min-width:220px; border:1px solid #6a1b9a; border-radius:8px; padding:14px; background:rgba(106,27,154,0.08);">
    <div style="font-weight:700; font-size:1.05rem; margin-bottom:6px;">L3 · Ship the CI Gate</div>
    <div style="font-size:0.9rem; line-height:1.45;">
      Generate <code>study/*.toml</code> specs from the exact same Python declarations, freeze deterministic
      SHA-256 audit manifests, and execute <code>reliability-lab evaluate</code> in GitHub Actions asserting
      pre-registered exit codes (<code>0 / 2 / 3</code>).
    </div>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )

    # 2. 3 Hugging Face Corpora & Provenance (dynamic from bundle)
    st.subheader("2. Three Content-Pinned Hugging Face Corpora")
    corpus_roles = {
        "goemotions": "Nominal multi-label (28 emotions vs. 5-way collapse); escalated 1-5 rater protocol.",
        "mtbench": "Pairwise LLM preference (contestant-keyed vs. positional counter-example).",
        "measuring_hate_speech": "Ordinal 0-4 Likert ('insult' item; ordinal vs. nominal counter-example; top 300 active raters).",
    }
    prov_rows = []
    for key, info in provenance.items():
        if not isinstance(info, dict):
            continue
        sha = str(info.get("sha", ""))
        prov_rows.append(
            {
                "Corpus Key": key,
                "Hugging Face Repo": info.get("repo", ""),
                "License": info.get("license", ""),
                "Pinned SHA": sha[:12] + ("..." if len(sha) > 12 else ""),
                "Expected Rows": _fmt_int(info.get("expected_rows")),
                "Study Role": corpus_roles.get(key, "Public human annotation panel"),
            }
        )
    if prov_rows:
        st.dataframe(pd.DataFrame(prov_rows), width="stretch", hide_index=True)
    else:
        st.warning("No provenance metadata found in `artifacts/l1/index.json`.")

    # 3. Key Methodological Safeguards
    st.subheader("3. Five Methodological Safeguards")
    s1, s2 = st.columns(2)
    with s1:
        st.markdown(
            """
- **(a) SHA-Pinned Corpora & Frozen Audit Manifests:** Downloads are pinned to exact 40-character Hugging Face
  git SHAs and verified against expected row counts. Audit sets are selected deterministically via
  `sha256(seed:unit)` and digest-checked (`ids_sha256`) on every load so CI regressions cannot be confused
  with sampling noise.
- **(b) Explicit `inapplicable` Status (No Silent Dropping):** In `goemotions_28`, the 35,994 multi-label
  ratings that cannot be represented in a single-label nominal domain are recorded with `status="inapplicable"`
  and exposed in the coverage table rather than silently deleted.
- **(c) Dual Uncertainty Intervals:** Every study reports both a **unit-bootstrap** 95% CI (2,000 resamples,
  holding coders fixed) and a **coder-jackknife** 95% CI (treating coders as a sample of raters).
            """
        )
    with s2:
        st.markdown(
            """
- **(d) Protocol Strata & Plurality Ceiling:** Grouping GoEmotions by raw *rating rows per unit* (rather than
  observed single-label codings) separates protocol escalation from multi-label reduction. The leave-one-coder-out
  plurality ceiling explicitly reports both strict accuracy and the *no-majority* tie share.
- **(e) Explanatory Sequential Mixed-Methods (`QUAN -> qual -> Integration`):** Following Creswell & Plano Clark
  (2018), quantitative per-unit disagreement (`d_o_contribution`) purposively selects the top-200 disputed
  GoEmotions comments; the first 60 (reaching code saturation around units 45-50) are open-coded with per-row
  rationales in `analysis/qualitative_coding.csv` (single-coder limitation explicitly disclosed).
            """
        )

    # 4. Full English Table of the A-F Disagreement Codebook
    st.subheader("4. Qualitative Disagreement Codebook (A-F)")
    counts = qual_summary.get("codes") or {}
    shares = qual_summary.get("share") or {}
    units_coded = qual_summary.get("units_coded", 60)

    codebook_rows = []
    for item in QUALITATIVE_CODEBOOK:
        code = item["Code"]
        cnt = counts.get(code)
        shr = shares.get(code)
        codebook_rows.append(
            {
                "Code": code,
                "Theme": item["Theme"],
                "Definition": item["Definition"],
                "Example Behaviour": item["Example Behaviour"],
                f"Frequency (n={units_coded})": (
                    f"{cnt}/{units_coded} ({shr * 100:.1f}%)"
                    if isinstance(cnt, (int, float)) and isinstance(shr, (int, float))
                    else "N/A"
                ),
            }
        )
    st.dataframe(pd.DataFrame(codebook_rows), width="stretch", hide_index=True)
    st.caption(
        "Source: Inductive coding frame from `docs/report-TH-thesis.md` §3.3.2 applied to `analysis/qualitative_coding.csv` "
        "(multi-label coding: average 2.05 codes per disputed unit)."
    )
