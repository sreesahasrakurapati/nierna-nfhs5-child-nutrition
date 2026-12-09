
"""Page 1 - Data Quality (owner: A).
Shows measurement flags, missingness and their relationship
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
# Helper functions
# --------------------------------------------------

def weighted_missing(data, col):
    missing = data[col].isna().astype(float)
    temp = data.copy()
    temp["_missing"] = missing
    return wpct(temp, "_missing")


def weighted_percentage(data, condition):
    temp = data.copy()
    temp["_value"] = condition.astype(float)
    return wpct(temp, "_value")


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
    "% Flagged",
    f"{wpct(sel, 'implausible_any'):.2f}%"
)

c[1].metric(
    "% Height missing",
    f"{weighted_percentage(sel, sel['haz_missing'].eq(1)):.2f}%"
)

c[2].metric(
    "% Birth weight not recorded",
    f"{weighted_percentage(sel, sel['bw_recorded'].eq(0)):.2f}%"
)

c[3].metric(
    "Flagged HAZ count",
    f"{sel['dhs_flag_haz'].eq(1).sum():,}"
)

st.caption(
    "DHS flags identify measurements requiring quality checks. "
    "Missing measurements are not automatically errors."
)


tab1, tab2, tab3 = st.tabs([
    "Errors vs real risk",
    "Where errors happen",
    "Do errors change results?"
])


# ==================================================
# TAB 1: FOUR GROUPS
# ==================================================

with tab1:

    st.subheader("Four groups: data quality and nutritional outcome")

    valid = (
        sel["implausible_any"].notna()
        & sel["any_failure"].notna().isin([True, False])
        & sel["sample_wt"].notna()
        & (sel["sample_wt"] > 0)
    )

    # Include all records with valid weights and flag status.
    # Missing nutritional outcomes are assigned to Missing.
    t = sel.loc[
        sel["implausible_any"].notna()
        & sel["sample_wt"].notna()
        & (sel["sample_wt"] > 0),
        ["implausible_any", "any_failure", "sample_wt"]
    ].copy()

    conditions = [
        t["implausible_any"].eq(1),
        t["implausible_any"].eq(0) & t["any_failure"].isna(),
        t["implausible_any"].eq(0) & t["any_failure"].eq(1),
        t["implausible_any"].eq(0) & t["any_failure"].eq(0)
    ]

    labels = [
        "Data error",
        "Missing",
        "Real risk",
        "Normal"
    ]

    t["group"] = np.select(
        conditions,
        labels,
        default="Other"
    )

    summary = (
        t.groupby("group", observed=True)["sample_wt"]
        .sum()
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
        category_orders={"group": labels},
        color_discrete_map={
            "Data error": ALERT,
            "Missing": GREY,
            "Real risk": NAVY,
            "Normal": BLUE
        },
        title="Children classified into four groups",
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
        "Data errors, missing measurements and genuine nutritional risk "
        "are separate groups. Nutritional decisions should use valid "
        "measurements rather than flagged records."
    )

    st.caption(
        "Each child is assigned to one group. Flagged records are classified "
        "as Data error first; unflagged records are then classified by "
        "missing or available nutritional outcome."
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
            color="Measure",
            category_orders={
                "wealth_quintile": WEALTH,
                "Measure": ["HAZ", "WAZ", "WHZ"]
            },
            color_discrete_map={
                "HAZ": NAVY,
                "WAZ": BLUE,
                "WHZ": STEEL
            },
            title="Missing measurements across wealth groups",
            labels={
                "wealth_quintile": "Wealth group",
                "Missing percentage": "Weighted missing (%)"
            },
            barmode="group",
            height=400
        )

        st.plotly_chart(fig, width="stretch")

        so_what(
            "Missingness differs across wealth groups. "
            "This should be considered when comparing nutrition outcomes."
        )

    # --------------------------------------------------
    # Flagged percentage by state
    # --------------------------------------------------

    st.subheader("DHS-flagged records by state/UT")

    # Use the complete dataset so the state comparison
    # and national reference line remain consistent.
    state_rows = []

    for state, part in df.groupby("state", observed=True):
        state_rows.append({
            "state": state,
            "Flagged percentage": wpct(part, "implausible_any")
        })

    state_data = pd.DataFrame(state_rows)

    national_flagged = wpct(df, "implausible_any")

    state_data["Comparison"] = np.where(
        state_data["Flagged percentage"] > national_flagged,
        "Above national average",
        "At or below national average"
    )

    state_data = state_data.sort_values(
        "Flagged percentage",
        ascending=True
    )

    fig = px.bar(
        state_data,
        x="Flagged percentage",
        y="state",
        orientation="h",
        color="Comparison",
        color_discrete_map={
            "Above national average": ALERT,
            "At or below national average": GREY
        },
        title="Ranked DHS-flagged percentage by state/UT",
        labels={
            "state": "State / UT",
            "Flagged percentage": "Weighted flagged (%)"
        },
        height=750
    )

    fig.add_vline(
        x=national_flagged,
        line_dash="dash",
        line_color=NAVY,
        annotation_text=f"National average: {national_flagged:.2f}%"
    )

    st.plotly_chart(fig, width="stretch")

    so_what(
        "States above the national average may need closer review of "
        "measurement and data-recording quality."
    )

    st.caption(
        "State comparison uses all available records across India, "
        "independent of child-level sidebar filters."
    )


# ==================================================
# TAB 3: DO ERRORS CHANGE RESULTS?
# ==================================================

with tab3:

    st.subheader("Relationship between flagged records and stunting")

    d = load_districts()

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
        "Spearman correlation",
        f"{rho:.2f}"
    )

    st.caption(
        f"p-value: {p:.4g} | Districts analysed: {len(valid_d)}"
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
            caption="Before vs after cleaning",
            width="stretch"
        )

    else:

        st.warning(
            "Comparison image not found. Check reports/figures/09_dist_before_after.png."
        )

    so_what(
        "Comparing raw and cleaned data helps show how data-quality "
        "corrections affect the interpretation of results."
    )


# --------------------------------------------------
# SOURCE NOTE
# --------------------------------------------------

source_note()
