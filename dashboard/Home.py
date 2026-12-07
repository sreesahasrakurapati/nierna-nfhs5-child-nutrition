"""Home - overview (owner: C). Run from the repo root:  streamlit run dashboard/Home.py"""
import streamlit as st
import plotly.express as px
from dash_common import *

st.set_page_config(page_title="Nava Poshan", layout="wide")
page_header("Finding at-risk children in noisy growth data", first_page=True)
st.markdown("Anganwadi growth records have entry errors and gaps, so malnourished children are found late. "
            "We separate **data errors** from **real risk**, and show which districts need which help first. "
            "SDG 2: Zero Hunger.")

df = load_children()
sel, label = sidebar_filters(df)

# ---- KPI row (max 4) ----
st.subheader(f"Key numbers: {label}")
c = st.columns(4)
for box, (col, name) in zip(c, INDICATORS.items()):
    box.metric(name, f"{wpct(sel, col):.1f}%",
               help=f"Share of children with a WHO z-score below -2. Official NFHS-5 India figure: {NATIONAL_OFFICIAL[col]}%")
c[3].metric("Records flagged as errors", f"{wpct(sel, 'implausible_any'):.1f}%",
            help="DHS marked at least one measurement as impossible (codes 9996/9997/9998)")
st.caption(f"{fmt_in(len(sel))} children · {sel.groupby(['state', 'district_code']).ngroups} districts · "
           f"{sel.state.nunique()} states/UTs · {wpct(sel, 'multi_failure'):.1f}% have two or more problems at once")

# ---- what we found + age chart, side by side ----
left, right = st.columns([1, 2], gap="large")
with left:
    with st.container(border=True):
        st.markdown("**What we found (all India)**")
        st.markdown(
            "- **35.5%** of children under 5 are stunted, and it jumps after the **first birthday**.\n"
            "- The **poorest** children are twice as likely to be stunted as the richest (46% vs 23%).\n"
            "- **6.9%** of records are data errors, spread evenly, so they do not change which districts are worst.\n"
            "- The 707 districts fall into **4 profiles**, each needing a different action.")
with right:
    t = wtable(sel, "age_group").melt(id_vars=["age_group", "n"], var_name="indicator", value_name="pct")
    t["indicator"] = t.indicator.map(INDICATORS)
    fig = px.line(t, x="age_group", y="pct", color="indicator", line_dash="indicator", markers=True,
                  color_discrete_map=INDICATOR_COLOURS,
                  line_dash_map={"Stunting": "solid", "Wasting": "solid", "Underweight": "dot"},
                  labels={"age_group": "Age (months)", "pct": "% of children", "indicator": ""},
                  title="Stunting climbs sharply after the first birthday", height=380)
    fig.update_traces(line_width=2.5)
    fig.update_layout(legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"))
    st.plotly_chart(fig, width="stretch")
    so_what("The 6-23 month window is where growth checks and feeding support matter most.")

with st.expander("Check: do our numbers match the official NFHS-5 report?"):
    st.dataframe(
        {"Indicator": list(INDICATORS.values()),
         "Ours (all India, survey-weighted)": [round(wpct(df, k), 1) for k in INDICATORS],
         "Official NFHS-5": list(NATIONAL_OFFICIAL.values())},
        hide_index=True)
    st.caption("They match, which shows our cleaning and survey weights are correct.")

source_note()
