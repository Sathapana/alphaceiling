"""AlphaCeiling x reliability-lab interactive study-case dashboard.

Run from the repository root:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Ensure sibling imports work whether launched via `streamlit run app/streamlit_app.py`
# or as a module.
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import content_narrative as cn  # noqa: E402
import data_loader as dl  # noqa: E402

st.set_page_config(
    page_title="AlphaCeiling × reliability-lab",
    page_icon="📐",
    layout="wide",
)

NAV_SECTIONS = [
    "🏠 Executive Summary & Abstract",
    "📚 State of the Art & Literature",
    "🧪 Methodology & Architecture",
    "📊 Reliability & Encoding Lab",
    "🎯 Ceilings, D-Study & Live Planner",
    "🚦 Disagreement Audit & CI Gate",
]


@st.cache_data(show_spinner=False)
def get_bundle() -> dict[str, Any]:
    return dl.load_dashboard_bundle()


@st.cache_data(show_spinner=False)
def get_coincidence(study: str) -> pd.DataFrame | None:
    return dl.load_coincidence(study)


@st.cache_data(show_spinner=False)
def get_queue(study: str) -> pd.DataFrame | None:
    return dl.load_queue(study)


def _exit_badge(code: int | None) -> str:
    if code == 0:
        return "✅ 0 — pass"
    if code == 2:
        return "❌ 2 — threshold fail"
    if code == 3:
        return "⚠️ 3 — pass with findings"
    return f"❓ {code}"


def _render_chart_guide(key: str) -> None:
    guide = cn.CHART_GUIDES.get(key)
    if not guide:
        return
    with st.expander("💡 How to read this chart & why it matters", expanded=False):
        if guide.get("how_to_read"):
            st.markdown(f"**How to read:** {guide['how_to_read']}")
        if guide.get("why_it_matters"):
            st.markdown(f"**Why it matters:** {guide['why_it_matters']}")


def _render_hero_banner(bundle: dict[str, Any]) -> None:
    l1 = bundle.get("l1") or {}
    l2 = bundle.get("l2") or {}
    n_corpora = len(l1.get("provenance") or {})
    n_studies = len(l1.get("studies") or {})
    n_gates = len(bundle.get("gate") or [])
    rl_version = l1.get("reliability_lab") or l2.get("reliability_lab") or "0.7.0"

    st.markdown(
        f"""
        <div style="
            padding: 1.15rem 1.4rem;
            border-radius: 0.75rem;
            border: 1px solid rgba(128, 128, 128, 0.25);
            background: linear-gradient(135deg, rgba(31, 78, 121, 0.12), rgba(217, 119, 6, 0.08));
            margin-bottom: 1.1rem;
        ">
            <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:0.6rem;">
                <div>
                    <div style="font-size:1.65rem; font-weight:700; line-height:1.2;">
                        📐 AlphaCeiling × <code>reliability-lab</code>
                    </div>
                    <div style="font-size:0.96rem; opacity:0.86; margin-top:0.3rem;">
                        Krippendorff's α depends on the declared encoding and measurement level —
                        and <code>reliability-lab</code> turns that declaration into an automated CI gate.
                    </div>
                </div>
                <div style="
                    font-size:0.82rem;
                    font-weight:600;
                    padding:0.35rem 0.75rem;
                    border-radius:999px;
                    border:1px solid rgba(31, 78, 121, 0.35);
                    background:rgba(31, 78, 121, 0.10);
                    white-space:nowrap;
                ">
                    {n_corpora} HF Corpora · {n_studies} Declared Studies · {n_gates} CI Gates · reliability-lab {rl_version}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _build_forest_figure(
    studies: dict[str, dict[str, Any]],
    selected: list[str],
    floor: float,
    strict: float,
) -> go.Figure:
    fig = go.Figure()
    ordered = [s for s in selected if s in studies]
    if not ordered:
        return fig

    y_labels = ordered[::-1]
    u_x, u_y, u_err_plus, u_err_minus, u_hover = [], [], [], [], []
    j_x, j_y, j_err_plus, j_err_minus, j_hover = [], [], [], [], []

    for name in y_labels:
        info = studies[name]
        alpha = info.get("alpha")
        if alpha is None:
            continue
        iu = info.get("interval_units") or {}
        if iu.get("low") is not None and iu.get("high") is not None:
            u_x.append(alpha)
            u_y.append(name)
            u_err_plus.append(max(0.0, iu["high"] - alpha))
            u_err_minus.append(max(0.0, alpha - iu["low"]))
            u_hover.append(
                f"<b>{name}</b><br>α = {alpha:.4f}<br>"
                f"Unit-bootstrap CI: [{iu['low']:.4f}, {iu['high']:.4f}]<br>"
                f"Measurement: {info.get('measurement', '—')} | Units: {info.get('units', '—'):,}"
            )
        jk = info.get("jackknife") or {}
        if jk.get("low") is not None and jk.get("high") is not None:
            j_x.append(alpha)
            j_y.append(name)
            j_err_plus.append(max(0.0, jk["high"] - alpha))
            j_err_minus.append(max(0.0, alpha - jk["low"]))
            j_hover.append(
                f"<b>{name}</b><br>α = {alpha:.4f}<br>"
                f"Coder-jackknife CI: [{jk['low']:.4f}, {jk['high']:.4f}]<br>"
                f"SE = {jk.get('se', 0.0):.4f}"
            )

    if j_x:
        fig.add_trace(
            go.Scatter(
                x=j_x,
                y=j_y,
                mode="markers",
                name="Coder-jackknife 95% CI",
                marker=dict(size=10, color="#d97706", symbol="diamond-open", line=dict(width=2)),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=j_err_plus,
                    arrayminus=j_err_minus,
                    color="#d97706",
                    thickness=2,
                    width=6,
                ),
                hovertext=j_hover,
                hoverinfo="text",
            )
        )

    if u_x:
        fig.add_trace(
            go.Scatter(
                x=u_x,
                y=u_y,
                mode="markers",
                name="Unit-bootstrap 95% CI",
                marker=dict(size=10, color="#1f4e79", symbol="circle"),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=u_err_plus,
                    arrayminus=u_err_minus,
                    color="#1f4e79",
                    thickness=3,
                    width=0,
                ),
                hovertext=u_hover,
                hoverinfo="text",
            )
        )

    fig.add_vline(
        x=floor,
        line_dash="dash",
        line_color="#b91c1c",
        annotation_text=f"Floor ({floor:.3f})",
        annotation_position="top",
    )
    fig.add_vline(
        x=strict,
        line_dash="dot",
        line_color="#15803d",
        annotation_text=f"Strict ({strict:.2f})",
        annotation_position="top",
    )
    fig.update_layout(
        title="Krippendorff's α across declared studies (unit bootstrap vs. coder jackknife)",
        xaxis_title="Krippendorff's α",
        yaxis_title="",
        xaxis=dict(range=[0.0, 1.0]),
        height=max(320, 70 * len(y_labels) + 120),
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=70, b=40),
    )
    return fig


def _render_reliability_encoding_lab(
    bundle: dict[str, Any],
    selected_studies: list[str],
    floor: float,
    strict: float,
) -> None:
    l1: dict[str, Any] = bundle["l1"]
    gate_rows: list[dict[str, Any]] = bundle["gate"]
    coincidence_paths: dict[str, Path] = bundle["coincidence_paths"]
    l1_studies: dict[str, dict[str, Any]] = l1.get("studies") or {}
    study_groups: dict[str, list[str]] = bundle["study_groups"]

    st.header("📊 Reliability & Encoding Lab")
    sub_overview, sub_encoding, sub_coinc = st.tabs(
        [
            "Overview & Forest Plot",
            "Encoding & Measurement Pairs",
            "Coincidence Residuals",
        ]
    )

    with sub_overview:
        active = {k: l1_studies[k] for k in selected_studies if k in l1_studies}
        alphas = [v["alpha"] for v in active.values() if v.get("alpha") is not None]
        gate_pass = sum(1 for r in gate_rows if r.get("exit_code") == 0)
        gate_findings = sum(1 for r in gate_rows if r.get("exit_code") == 3)
        gate_fail = sum(1 for r in gate_rows if r.get("exit_code") == 2)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Selected L1 Studies", f"{len(active)} / {len(l1_studies)}")
        c2.metric("Highest α", f"{max(alphas):.4f}" if alphas else "—")
        c3.metric("Lowest α", f"{min(alphas):.4f}" if alphas else "—")
        c4.metric(
            "CI Gate Verdicts",
            f"{gate_pass} pass · {gate_findings} findings · {gate_fail} fail",
        )

        if active:
            st.plotly_chart(
                _build_forest_figure(l1_studies, selected_studies, floor, strict),
                width="stretch",
            )
            _render_chart_guide("forest")

            summary_rows = []
            for name, info in active.items():
                iu = info.get("interval_units") or {}
                jk = info.get("jackknife") or {}
                alpha = info.get("alpha")
                summary_rows.append(
                    {
                        "study": name,
                        "measurement": info.get("measurement"),
                        "values": info.get("values"),
                        "units": info.get("units"),
                        "coders": info.get("coders"),
                        "observed": info.get("observed"),
                        "alpha": alpha,
                        "unit_ci": (
                            f"[{iu['low']:.4f}, {iu['high']:.4f}]"
                            if iu.get("low") is not None
                            else "—"
                        ),
                        "jackknife_ci": (
                            f"[{jk['low']:.4f}, {jk['high']:.4f}]"
                            if jk.get("low") is not None
                            else "—"
                        ),
                        "meets_floor": bool(alpha is not None and alpha >= floor),
                        "meets_strict": bool(alpha is not None and alpha >= strict),
                        "note": info.get("note", ""),
                    }
                )
            st.subheader("Declared Study Summary")
            st.dataframe(pd.DataFrame(summary_rows), width="stretch", hide_index=True)
        else:
            st.info("Select at least one study in the sidebar to view the forest plot.")

        provenance = l1.get("provenance") or {}
        if provenance:
            st.subheader("Hugging Face Corpus Provenance")
            prov_df = pd.DataFrame([{"corpus": k, **v} for k, v in provenance.items()])
            st.dataframe(prov_df, width="stretch", hide_index=True)

    with sub_encoding:
        st.subheader("Side-by-Side Declaration Comparison")
        paired_families = {k: v for k, v in study_groups.items() if len(v) >= 2}
        if paired_families:
            family = st.selectbox(
                "Corpus family (paired declarations)",
                options=list(paired_families.keys()),
            )
            pair_names = paired_families[family]
        else:
            pair_names = selected_studies[:2]

        if pair_names:
            cols = st.columns(len(pair_names))
            for col, name in zip(cols, pair_names):
                info = l1_studies.get(name, {})
                with col:
                    st.markdown(f"#### `{name}`")
                    st.caption(info.get("note", ""))
                    alpha = info.get("alpha")
                    st.metric(
                        "Krippendorff's α",
                        f"{alpha:.4f}" if alpha is not None else "—",
                        delta=f"{alpha - floor:+.4f} vs floor" if alpha is not None else None,
                    )
                    st.markdown(
                        f"- **Measurement**: `{info.get('measurement', '—')}`\n"
                        f"- **Values**: `{info.get('values', '—')}`\n"
                        f"- **Declared**: `{info.get('declared', {})}`\n"
                        f"- **Agreement**: `{info.get('agreement', '—')}` | "
                        f"**Density**: `{info.get('coding_density', '—')}`"
                    )
            _render_chart_guide("encoding")

            status_records = []
            for name in pair_names:
                sc = (l1_studies.get(name) or {}).get("status_counts") or {}
                for status, count in sc.items():
                    if count:
                        status_records.append(
                            {"study": name, "status": status, "ratings": int(count)}
                        )
            if status_records:
                st.subheader("Rating Status Breakdown (Observed vs. Inapplicable)")
                fig_status = px.bar(
                    pd.DataFrame(status_records),
                    x="study",
                    y="ratings",
                    color="status",
                    barmode="stack",
                    text_auto=True,
                )
                fig_status.update_layout(height=340, margin=dict(l=20, r=20, t=30, b=30))
                st.plotly_chart(fig_status, width="stretch")
        else:
            st.info("No L1 studies available for comparison.")

    with sub_coinc:
        st.subheader("Coincidence Residual Heatmap")
        available_coinc = [s for s in selected_studies if s in coincidence_paths] or list(
            coincidence_paths.keys()
        )
        if available_coinc:
            c_col1, c_col2 = st.columns([2, 1])
            with c_col1:
                coinc_study = st.selectbox("Study coincidence table", options=available_coinc)
            with c_col2:
                norm_mode = st.radio(
                    "Residual scale",
                    options=["Raw (O − E)", "Relative ((O − E) / E)"],
                    horizontal=True,
                )
            cdf = get_coincidence(coinc_study)
            if cdf is not None and not cdf.empty:
                estimates = (
                    sorted(cdf["estimate"].dropna().unique().tolist())
                    if "estimate" in cdf.columns
                    else []
                )
                if len(estimates) > 1:
                    est = st.selectbox("Missingness policy (`estimate`)", options=estimates)
                    cdf = cdf[cdf["estimate"] == est].copy()
                if norm_mode.startswith("Raw"):
                    cdf["residual"] = cdf["coincidence"] - cdf["expected"]
                    z_title = "O − E"
                else:
                    cdf["residual"] = (cdf["coincidence"] - cdf["expected"]) / cdf[
                        "expected"
                    ].replace(0, pd.NA)
                    z_title = "(O − E) / E"
                pivot = cdf.pivot_table(
                    index="value_a", columns="value_b", values="residual", aggfunc="mean"
                ).fillna(0.0)
                max_abs = float(pivot.abs().to_numpy().max()) if not pivot.empty else 1.0
                if max_abs == 0.0:
                    max_abs = 1.0
                fig_hm = px.imshow(
                    pivot,
                    color_continuous_scale="RdBu",
                    zmin=-max_abs,
                    zmax=max_abs,
                    labels=dict(color=z_title, x="Value B", y="Value A"),
                    aspect="auto",
                )
                fig_hm.update_layout(
                    title=f"Coincidence residuals — {coinc_study}",
                    height=max(420, min(760, 26 * len(pivot.index) + 140)),
                )
                st.plotly_chart(fig_hm, width="stretch")
                _render_chart_guide("coincidence")
            else:
                st.info(f"Coincidence table for `{coinc_study}` is empty.")
        else:
            st.info("No `coincidence.parquet` tables discovered under `artifacts/l1/`.")


def _render_ceilings_dstudy_planner(
    bundle: dict[str, Any],
    selected_studies: list[str],
    floor: float,
    strict: float,
) -> None:
    l1: dict[str, Any] = bundle["l1"]
    l2: dict[str, Any] = bundle["l2"]

    st.header("🎯 Ceilings, D-Study & Live Planner")
    sub_ceil, sub_strata, sub_ladder = st.tabs(
        [
            "Plurality Ceiling",
            "Protocol Strata & D-Study",
            "Coefficient Ladder & Live Planner",
        ]
    )

    with sub_ceil:
        ceilings = l1.get("ceilings") or {}
        avail_ceil = [s for s in selected_studies if s in ceilings] or list(ceilings.keys())
        st.subheader("Leave-One-Coder-Out Plurality Ceiling")
        if avail_ceil:
            ceil_records = []
            for study_name in avail_ceil:
                for row in ceilings.get(study_name) or []:
                    strict_acc = (row.get("strict") or {}).get("accuracy")
                    tb_acc = (row.get("tie_broken") or {}).get("accuracy")
                    if strict_acc is not None:
                        ceil_records.append(
                            {
                                "study": study_name,
                                "k": f"k={row.get('k_coders_per_unit')}",
                                "units": row.get("units", 0),
                                "strict_accuracy": strict_acc,
                                "tie_broken_accuracy": tb_acc,
                                "tie_share": row.get("tie_share"),
                            }
                        )
            if ceil_records:
                ceil_df = pd.DataFrame(ceil_records)
                melted = ceil_df.melt(
                    id_vars=["study", "k", "units"],
                    value_vars=["strict_accuracy", "tie_broken_accuracy", "tie_share"],
                    var_name="metric",
                    value_name="value",
                )
                fig_ceil = px.bar(
                    melted,
                    x="k",
                    y="value",
                    color="metric",
                    facet_col="study",
                    barmode="group",
                    text_auto=".3f",
                )
                fig_ceil.update_layout(height=380, yaxis_title="Proportion", yaxis_range=[0, 1])
                st.plotly_chart(fig_ceil, width="stretch")
                _render_chart_guide("ceiling")
                st.dataframe(ceil_df, width="stretch", hide_index=True)
            else:
                st.info("No non-empty plurality ceiling strata for the selected studies.")
        else:
            st.info("No plurality ceiling records found in `artifacts/l1/index.json`.")

    with sub_strata:
        col_s, col_d = st.columns(2)
        with col_s:
            st.subheader("Protocol-Stratum α Curve")
            strata_map = l2.get("strata") or {}
            avail_strata = [s for s in selected_studies if s in strata_map] or list(
                strata_map.keys()
            )
            if avail_strata:
                fig_st = go.Figure()
                for s_name in avail_strata:
                    rows = strata_map.get(s_name) or []
                    if not rows:
                        continue
                    sdf = pd.DataFrame(rows)
                    fig_st.add_trace(
                        go.Scatter(
                            x=sdf["rows_per_unit"],
                            y=sdf["alpha"],
                            mode="lines+markers",
                            name=s_name,
                            error_y=dict(
                                type="data",
                                symmetric=False,
                                array=(sdf["high"] - sdf["alpha"]).clip(lower=0),
                                arrayminus=(sdf["alpha"] - sdf["low"]).clip(lower=0),
                            ),
                            customdata=sdf["units"],
                            hovertemplate="rows/unit=%{x}<br>α=%{y:.4f}<br>units=%{customdata:,}<extra>"
                            + s_name
                            + "</extra>",
                        )
                    )
                fig_st.add_hline(y=floor, line_dash="dash", line_color="#b91c1c")
                fig_st.update_layout(
                    xaxis_title="Raw rating rows per unit",
                    yaxis_title="Krippendorff's α",
                    height=380,
                )
                st.plotly_chart(fig_st, width="stretch")
                _render_chart_guide("strata")
            else:
                st.info("No protocol-stratum data found in `artifacts/l2/index.json`.")

        with col_d:
            st.subheader("Empirical D-Study Coder Curve")
            cc_map = l2.get("coder_curve") or {}
            avail_cc = [s for s in selected_studies if s in cc_map] or list(cc_map.keys())
            if avail_cc:
                fig_cc = go.Figure()
                for s_name in avail_cc:
                    rows = cc_map.get(s_name) or []
                    if not rows:
                        continue
                    cdf = pd.DataFrame(rows)
                    fig_cc.add_trace(
                        go.Scatter(
                            x=cdf["coders_per_unit"],
                            y=cdf["interval_width"],
                            mode="lines+markers",
                            name=f"{s_name} (CI width)",
                            customdata=cdf["alpha"],
                            hovertemplate="coders/unit=%{x}<br>CI width=%{y:.4f}<br>α=%{customdata:.4f}<extra>"
                            + s_name
                            + "</extra>",
                        )
                    )
                fig_cc.update_layout(
                    xaxis_title="Coders per unit (subsampled from 5-coder stratum)",
                    yaxis_title="95% CI width",
                    height=380,
                )
                st.plotly_chart(fig_cc, width="stretch")
                _render_chart_guide("dstudy")
            else:
                st.info("No coder-curve data found in `artifacts/l2/index.json`.")

    with sub_ladder:
        coeffs_map = l2.get("coefficients") or {}
        avail_coeff = [s for s in selected_studies if s in coeffs_map] or list(coeffs_map.keys())
        st.subheader("Coefficient Ladder & Refused Estimators")
        if avail_coeff:
            ladder_rows = []
            refusal_rows = []
            for s_name in avail_coeff:
                entry = coeffs_map[s_name]
                a_val = (entry.get("alpha") or {}).get("alpha")
                if a_val is not None:
                    ladder_rows.append(
                        {"study": s_name, "estimator": "Krippendorff α", "value": a_val}
                    )
                for key, label in [
                    ("gwet_ac1", "Gwet AC1"),
                    ("kappa_conger", "Conger κ"),
                    ("kappa_fleiss", "Fleiss κ"),
                ]:
                    c_obj = (entry.get("coefficients") or {}).get(key)
                    if c_obj:
                        val = c_obj.get("ac") if "ac" in c_obj else c_obj.get("kappa")
                        if val is not None:
                            ladder_rows.append(
                                {"study": s_name, "estimator": label, "value": val}
                            )
                for r_key, reason in (entry.get("refused") or {}).items():
                    refusal_rows.append(
                        {"study": s_name, "estimator": r_key, "refusal_reason": reason}
                    )

            if ladder_rows:
                fig_lad = px.bar(
                    pd.DataFrame(ladder_rows),
                    x="study",
                    y="value",
                    color="estimator",
                    barmode="group",
                    text_auto=".3f",
                )
                fig_lad.add_hline(y=floor, line_dash="dash", line_color="#b91c1c")
                fig_lad.add_hline(y=strict, line_dash="dot", line_color="#15803d")
                fig_lad.update_layout(height=380, yaxis_range=[0, 1], yaxis_title="Coefficient")
                st.plotly_chart(fig_lad, width="stretch")
                _render_chart_guide("ladder")

            if refusal_rows:
                with st.expander("Why `reliability-lab` refused invalid estimators", expanded=True):
                    st.dataframe(
                        pd.DataFrame(refusal_rows), width="stretch", hide_index=True
                    )
        else:
            st.info("No coefficient ladder entries found in `artifacts/l2/index.json`.")

        st.divider()
        st.subheader("Live Interactive `reliability_lab.plan_krippendorff()` Calculator")
        st.caption(
            "Analytical nominal sample-size rule (Krippendorff, 2011; Bloch & Kraemer, 1989) "
            "computed live via `reliability_lab.plan_krippendorff`."
        )
        p_col1, p_col2, p_col3, p_col4, p_col5 = st.columns(5)
        with p_col1:
            p_alpha_min = st.slider("Target α_min", 0.50, 0.95, float(floor), 0.01, key="plan_a")
        with p_col2:
            p_prev = st.slider(
                "Smallest prevalence", 0.02, 0.50, 0.10, 0.01, key="plan_prev"
            )
        with p_col3:
            p_coders = st.slider("Coders / unit", 2, 10, 3, 1, key="plan_coders")
        with p_col4:
            p_sig = st.slider("Significance (α)", 0.01, 0.10, 0.05, 0.01, key="plan_sig")
        with p_col5:
            p_miss = st.slider("Missing rate", 0.00, 0.30, 0.00, 0.05, key="plan_miss")

        try:
            import reliability_lab as rl

            plan = rl.plan_krippendorff(
                alpha_min=p_alpha_min,
                smallest_prevalence=p_prev,
                significance=p_sig,
                n_coders=p_coders,
                missing=p_miss,
            )
            m1, m2, m3 = st.columns(3)
            m1.metric("Planned units", f"{plan.n_units:,}")
            m2.metric("Pairable values", f"{plan.n_values:,}")
            m3.metric("Coders / unit", f"{plan.n_coders}")
            _render_chart_guide("planner")
            with st.expander("Full `SampleSizePlan.summary()` output"):
                st.code(plan.summary(), language="text")
        except Exception as exc:
            st.warning(f"Live planner unavailable: {exc}")

        planning = l2.get("planning") or {}
        if planning:
            with st.expander("Stored L2 planning benchmarks (analytical + simulation)"):
                if planning.get("analytical"):
                    st.dataframe(
                        pd.DataFrame(
                            [
                                {
                                    "smallest_prevalence": r.get("smallest_prevalence"),
                                    "planned_units": r.get("planned_units"),
                                    "note": r.get("note", ""),
                                }
                                for r in planning["analytical"]
                            ]
                        ),
                        width="stretch",
                        hide_index=True,
                    )
                sim = planning.get("simulation") or {}
                if sim.get("summary"):
                    st.code(sim["summary"], language="text")


def _render_disagreement_and_gate(bundle: dict[str, Any]) -> None:
    adjudication: dict[str, Any] = bundle["adjudication"]
    gate_rows: list[dict[str, Any]] = bundle["gate"]
    qual_summary: dict[str, Any] | None = bundle["qual_summary"]
    qual_coding: pd.DataFrame | None = bundle["qual_coding"]
    queue_paths: dict[str, Path] = bundle["queue_paths"]
    specs: dict[str, dict[str, Any]] = bundle["specs"]
    expected_codes: dict[str, int] = bundle["expected_codes"]

    st.header("🚦 Disagreement Audit & CI Gate")
    sub_queue, sub_gate = st.tabs(
        [
            "Disagreement Queue & Qualitative Audit",
            "CI Gate Verdicts & Specs",
        ]
    )

    with sub_queue:
        st.subheader("Disagreement Concentration")
        conc = adjudication.get("concentration") or {}
        if conc:
            conc_rows = []
            for study_name, tiers in conc.items():
                for tier, vals in tiers.items():
                    conc_rows.append(
                        {
                            "study": study_name,
                            "tier": tier,
                            "units": vals.get("units"),
                            "share_of_mass": vals.get("share_of_observation_mass"),
                        }
                    )
            conc_df = pd.DataFrame(conc_rows)
            fig_conc = px.bar(
                conc_df,
                x="tier",
                y="share_of_mass",
                color="study",
                barmode="group",
                text_auto=".1%",
            )
            fig_conc.update_layout(
                height=340,
                yaxis_title="Share of disagreement mass",
                yaxis_tickformat=".0%",
            )
            st.plotly_chart(fig_conc, width="stretch")
            _render_chart_guide("queue")
            overlap = adjudication.get("overlap") or {}
            if overlap:
                st.caption(
                    f"Top-{overlap.get('top_units_each')} queue overlap across encodings: "
                    f"**{overlap.get('shared')} shared units** "
                    f"(Jaccard = `{overlap.get('jaccard')}`)."
                )
        else:
            st.info("No `artifacts/l2/adjudication.json` concentration data found.")

        st.subheader("Searchable Adjudication Queue Explorer")
        avail_queues = list(queue_paths.keys())
        if avail_queues:
            q_col1, q_col2, q_col3 = st.columns([2, 2, 1])
            with q_col1:
                q_study = st.selectbox("Queue study", options=avail_queues)
            with q_col2:
                q_search = st.text_input("Filter text or unit_id", value="")
            with q_col3:
                q_limit = st.slider("Rows to display", 10, 200, 50, 10)
            qdf = get_queue(q_study)
            if qdf is not None and not qdf.empty:
                if q_search.strip():
                    mask = qdf["unit_id"].astype(str).str.contains(q_search, case=False, na=False)
                    if "text" in qdf.columns:
                        mask = mask | qdf["text"].astype(str).str.contains(
                            q_search, case=False, na=False
                        )
                    qdf = qdf[mask]
                st.dataframe(qdf.head(q_limit), width="stretch", hide_index=True)
        else:
            st.info("No `artifacts/l2/queue_*.csv` files discovered.")

        st.subheader("Qualitative Coding Audit (Codes A–F)")
        if qual_summary and qual_summary.get("codes"):
            code_labels = {
                "A": "A — External / in-group knowledge",
                "B": "B — Sarcasm, irony, hyperbole",
                "C": "C — Mixed / shifting affect",
                "D": "D — Intensity / nearest category",
                "E": "E — Short, context-free, garbled",
                "F": "F — Profanity or hostility",
            }
            q_rows = [
                {
                    "code": code_labels.get(k, k),
                    "units": v,
                    "share": (qual_summary.get("share") or {}).get(k, 0.0),
                }
                for k, v in qual_summary["codes"].items()
            ]
            q_summary_df = pd.DataFrame(q_rows).sort_values("units", ascending=True)
            fig_qual = px.bar(
                q_summary_df,
                x="units",
                y="code",
                orientation="h",
                text_auto=True,
                title=(
                    f"Qualitative mechanisms across {qual_summary.get('units_coded')} "
                    f"highest-disagreement units (mean {qual_summary.get('mean_codes_per_unit')} codes/unit)"
                ),
            )
            fig_qual.update_layout(height=340, xaxis_title="Units carrying code", yaxis_title="")
            st.plotly_chart(fig_qual, width="stretch")

            if qual_coding is not None and not qual_coding.empty:
                with st.expander("Browse coded units (`analysis/qualitative_coding.csv`)"):
                    st.dataframe(qual_coding, width="stretch", hide_index=True)
        else:
            st.info("Qualitative coding artifacts (`analysis/qualitative_*`) not present.")

    with sub_gate:
        st.subheader("CI Reliability Gate Verdicts (`artifacts/gate/results.json`)")
        if gate_rows:
            g_cols = st.columns(min(len(gate_rows), 4))
            for idx, row in enumerate(gate_rows):
                with g_cols[idx % len(g_cols)]:
                    alpha = row.get("alpha")
                    code = row.get("exit_code")
                    st.metric(
                        label=str(row.get("study")),
                        value=f"α = {alpha:.4f}" if alpha is not None else "—",
                        delta=_exit_badge(code),
                        delta_color="off",
                    )
            _render_chart_guide("gate")

            table_rows = []
            for r in gate_rows:
                s_name = str(r.get("study"))
                exp = expected_codes.get(s_name)
                actual = r.get("exit_code")
                table_rows.append(
                    {
                        "study": s_name,
                        "alpha": r.get("alpha"),
                        "exit_code": actual,
                        "expected_exit_code": exp,
                        "matches_expected": (actual == exp) if exp is not None else None,
                        "decision": r.get("decision"),
                        "report": r.get("report"),
                    }
                )
            st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)

            selected_gate = st.selectbox(
                "Inspect gate CLI output",
                options=[str(r.get("study")) for r in gate_rows],
            )
            matched = next((r for r in gate_rows if str(r.get("study")) == selected_gate), None)
            if matched and matched.get("stdout_tail"):
                st.code("\n".join(matched["stdout_tail"]), language="text")
        else:
            st.info("No `artifacts/gate/results.json` found.")

        st.subheader("Declared Study Specifications (`study/*.toml`)")
        if specs:
            spec_name = st.selectbox("Select TOML spec", options=list(specs.keys()))
            spec_entry = specs[spec_name]
            s_col1, s_col2 = st.columns([3, 2])
            with s_col1:
                st.code(spec_entry["raw"], language="toml")
            with s_col2:
                st.markdown("**Reproducible CLI command**")
                st.code(
                    f"reliability-lab evaluate study/{spec_name}.toml\n"
                    f"# Or via alphaceiling gate wrapper:\n"
                    f"python -m alphaceiling.gate --study {spec_name}",
                    language="bash",
                )
                if spec_entry.get("parsed"):
                    st.json(spec_entry["parsed"])
        else:
            st.info("No `study/*.toml` specifications found.")


def main() -> None:
    bundle = get_bundle()
    l1: dict[str, Any] = bundle["l1"]
    l2: dict[str, Any] = bundle["l2"]
    specs: dict[str, dict[str, Any]] = bundle["specs"]
    l1_studies: dict[str, dict[str, Any]] = l1.get("studies") or {}

    # --- Sidebar ---
    with st.sidebar:
        st.markdown("### 📐 AlphaCeiling")
        section = st.radio(
            "Navigate",
            options=NAV_SECTIONS,
            index=0,
            key="nav_section",
        )

        st.divider()
        with st.expander("⚙️ Interactive Controls", expanded=True):
            l2_thresholds = l2.get("thresholds") or {}
            floor = st.slider(
                "Conventional floor (α)",
                min_value=0.40,
                max_value=0.90,
                value=float(l2_thresholds.get("conventional_floor", 0.667)),
                step=0.005,
                format="%.3f",
            )
            strict = st.slider(
                "Strict threshold (α)",
                min_value=0.50,
                max_value=0.95,
                value=float(l2_thresholds.get("strict", 0.80)),
                step=0.01,
                format="%.2f",
            )

            all_measurements = sorted(
                {str(v.get("measurement", "unknown")) for v in l1_studies.values()}
            )
            selected_measurements = st.multiselect(
                "Measurement level",
                options=all_measurements,
                default=all_measurements,
            )

            filtered_l1_names = [
                name
                for name, info in l1_studies.items()
                if str(info.get("measurement", "unknown")) in selected_measurements
            ]
            selected_studies = st.multiselect(
                "Studies",
                options=filtered_l1_names,
                default=filtered_l1_names,
            )

        st.divider()
        rl_ver = l1.get("reliability_lab") or l2.get("reliability_lab", "—")
        st.caption(
            f"**reliability-lab** `{rl_ver}` · "
            f"**L1**: `{str(l1.get('generated', '—'))[:10]}` · "
            f"**Specs**: `{len(specs)}`"
        )

    # --- Hero banner ---
    _render_hero_banner(bundle)

    # --- Active Section ---
    if section == NAV_SECTIONS[0]:
        cn.render_executive_summary(bundle, floor, strict)
    elif section == NAV_SECTIONS[1]:
        cn.render_sota(bundle)
    elif section == NAV_SECTIONS[2]:
        cn.render_methodology(bundle)
    elif section == NAV_SECTIONS[3]:
        _render_reliability_encoding_lab(bundle, selected_studies, floor, strict)
    elif section == NAV_SECTIONS[4]:
        _render_ceilings_dstudy_planner(bundle, selected_studies, floor, strict)
    elif section == NAV_SECTIONS[5]:
        _render_disagreement_and_gate(bundle)


if __name__ == "__main__":
    main()
