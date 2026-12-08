
"""Page 2 - Data Quality (owner: A).
Shows DHS measurement flags, missingness and their relationship
with nutritional risk.
"""

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from scipy.stats import spearmanr
from dash_common import *


st.set_page_config(page_title="Data Quality", layout="wide")
page_header("Data quality: separating errors from real nutritional risk")

df = load_children()
sel, label = sidebar_filters(df)


# --------------------------------------------------
# Helper: survey-weighted missingness percentage
# --------------------------------------------------
def weighted_missing(data, col):
    missing = data[col].isna().astype(float)
    temp = data.copy()
    temp["_missing"] = missing
    return wpct(temp, "_missing")


def missing_by_group(data, group, measures):
    rows = []

    for value, part in data.groupby(group, observed=True):
        row = {group: value}

        for measure in measures:
            row[measure] = weighted_missing(part, measure)

        rows.append(row)

    return pd.DataFrame(rows)


# --------------------------------------------------
# KPIs
# --------------------------------------------------
st.subheader(f"Data quality overview: {label}")

c = st.columns(4)

c[0].metric(
    "DHS-flagged records",
    f"{wpct(sel, 'implausible_any'):.2f}%"
)

c[1].metric(
    "HAZ missing",
    f"{weighted_missing(sel, 'haz'):.2f}%"
)

c[2].metric(
    "WAZ missing",
    f"{weighted_missing(sel, 'waz'):.2f}%"
)

c[3].metric(
    "WHZ missing",
    f"{weighted_missing(sel, 'whz'):.2f}%"
)

st.caption(
    "DHS-flagged means at least one HAZ, WAZ or WHZ measurement "
    "was flagged. Missing measurements are not automatically errors."
)


tab1, tab2, tab3 = st.tabs([
    "Errors vs real risk",
    "Where errors happen",
    "Do errors change results?"
])


# ==================================================
# TAB 1: ERRORS VS REAL RISK
# ==================================================
with tab1:

    st.subheader("Four groups: measurement flags and nutritional risk")

    valid = (
        sel["implausible_any"].notna()
        & sel["any_failure"].notna()
        & sel["sample_wt"].notna()
        & (sel["sample_wt"] > 0)
    )

    t = sel.loc[
        valid,
        ["implausible_any", "any_failure", "sample_wt"]
    ].copy()

    conditions = [
        (t.implausible_any == 1) & (t.any_failure == 1),
        (t.implausible_any == 1) & (t.any_failure == 0),
        (t.implausible_any == 0) & (t.any_failure == 1),
        (t.implausible_any == 0) & (t.any_failure == 0)
    ]

    labels = [
        "Flagged + nutritional risk",
        "Flagged + no identified risk",
        "Not flagged + nutritional risk",
        "Not flagged + no identified risk"
    ]

    t["group"] = np.select(
        conditions,
        labels,
        default="Other"
    )

    summary = (
        t.groupby("group")["sample_wt"].sum()
        .reindex(labels, fill_value=0)
        .reset_index()
    )

    total_weight = summary["sample_wt"].sum()

    if total_weight > 0:
        summary["percentage"] = (
            summary["sample_wt"] / total_weight * 100
        )
    else:
        summary["percentage"] = 0

    fig = px.bar(
        summary,
        x="group",
        y="percentage",
        color="group",
        color_discrete_sequence=[ALERT, GREY, BLUE, NAVY],
        title="Children grouped by data flags and nutritional risk",
        labels={
            "group": "",
            "percentage": "Weighted share (%)"
        },
        text_auto=".1f",
        height=430
    )

    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

    so_what(
        "A measurement flag and nutritional risk are different concepts. "
        "Children need valid measurements before nutritional decisions are made."
    )

    st.caption(
        "Four-group percentages use children with both a known flag status "
        "and a known nutritional outcome."
    )


# ==================================================
# TAB 2: WHERE ERRORS HAPPEN
# ==================================================
with tab2:

    st.subheader("DHS-flagged measurements by indicator")

    flag_cols = {
        "HAZ": "dhs_flag_haz",
        "WAZ": "dhs_flag_waz",
        "WHZ": "dhs_flag_whz",
        "BAZ": "dhs_flag_baz"
    }

    flag_data = pd.DataFrame({
        "Measure": list(flag_cols.keys()),
        "Flagged percentage": [
            wpct(sel, col) for col in flag_cols.values()
        ]
    })

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            flag_data,
            x="Measure",
            y="Flagged percentage",
            color="Measure",
            color_discrete_sequence=[NAVY, BLUE, STEEL, MIST],
            title="DHS-flagged records by measurement",
            labels={
                "Flagged percentage": "Weighted flagged (%)"
            },
            text_auto=".1f",
            height=400
        )

        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, width="stretch")

        so_what(
            "Different indicators have different flag rates. "
            "Each measurement needs separate quality checks."
        )

    with right:

        wealth_data = missing_by_group(
            sel,
            "wealth_quintile",
            ["haz", "waz", "whz"]
        )

        wealth_long = wealth_data.melt(
            id_vars="wealth_quintile",
            var_name="Measure",
            value_name="Missing percentage"
        )

        wealth_long["Measure"] = wealth_long["Measure"].map({
            "haz": "HAZ",
            "waz": "WAZ",
            "whz": "WHZ"
        })

        fig = px.bar(
            wealth_long,
            x="wealth_quintile",
            y="Missing percentage",
            color="wealth_quintile",
            category_orders={"wealth_quintile": WEALTH},
            color_discrete_map=WEALTH_COLOURS,
            title="Missing measurements across wealth groups",
            labels={
                "wealth_quintile": "Wealth group",
                "Missing percentage": "Weighted missing (%)"
            },
            barmode="group",
            height=400
        )

        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, width="stretch")

        so_what(
            "Missingness differs across wealth groups. "
            "This should be considered when comparing nutrition outcomes."
        )

    st.subheader("Missing measurements across states")

    state_data = missing_by_group(
        sel,
        "state",
        ["haz", "waz", "whz"]
    )

    state_long = state_data.melt(
        id_vars="state",
        var_name="Measure",
        value_name="Missing percentage"
    )

    state_long["Measure"] = state_long["Measure"].map({
        "haz": "HAZ",
        "waz": "WAZ",
        "whz": "WHZ"
    })

    fig = px.bar(
        state_long,
        x="Missing percentage",
        y="state",
        color="Measure",
        barmode="group",
        color_discrete_map={
            "HAZ": NAVY,
            "WAZ": BLUE,
            "WHZ": STEEL
        },
        title="Weighted missingness by state/UT",
        labels={
            "state": "",
            "Missing percentage": "Missing (%)",
            "Measure": "Measurement"
        },
        height=750
    )

    st.plotly_chart(fig, width="stretch")

    so_what(
        "States with higher missingness need stronger measurement "
        "and recording checks before comparisons are made."
    )


# ==================================================
# TAB 3: DO ERRORS CHANGE RESULTS?
# ==================================================
with tab3:

    st.subheader("Relationship between flagged records and stunting")

    d = load_districts()

    # Use only districts with both values available
    valid_d = d[
        ["pct_implausible", "stunting", "district_label"]
    ].dropna(
        subset=["pct_implausible", "stunting"]
    )

    rho, p = spearmanr(
        valid_d["pct_implausible"],
        valid_d["stunting"]
    )

    fig = px.scatter(
        valid_d,
        x="pct_implausible",
        y="stunting",
        hover_name="district_label",
        labels={
            "pct_implausible": "DHS-flagged records (%)",
            "stunting": "Stunting (%)"
        },
        title="District-level relationship: flagged records and stunting",
        color_discrete_sequence=[NAVY],
        height=480
    )

    fig.update_traces(
        marker=dict(size=9, opacity=0.7)
    )

    st.plotly_chart(fig, width="stretch")

    st.metric(
        "Spearman correlation (ρ)",
        f"{rho:.2f}"
    )

    st.caption(
        f"p-value: {p:.4g} · Districts analysed: {len(valid_d)}"
    )

    st.caption(
        "This comparison uses all available districts across India. "
        "Child-level sidebar filters do not apply to this district-level chart."
    )

    so_what(
        "The weak district-level association suggests that flagged-record "
        "rates alone do not explain differences in stunting. "
        "Data quality and genuine nutritional risk both need attention."
    )

    st.subheader("Before and after comparison")

    comparison_image = FIG / "09_dist_before_after.png"

    if comparison_image.exists():

        st.image(
            str(comparison_image),
            caption="District comparison before and after accounting for flagged records",
            width="stretch"
        )

    else:

        st.warning(
            "Comparison image not found. Check reports/figures/09_dist_before_after.png."
        )

    so_what(
        "Checking the results before and after accounting for flagged "
        "measurements helps us understand whether data-quality issues "
        "change district-level interpretation."
    )


# --------------------------------------------------
# SOURCE NOTE
# --------------------------------------------------
source_note()
