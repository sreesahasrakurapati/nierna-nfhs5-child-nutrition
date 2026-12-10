"""Page 2 - Patterns (owner: B). Who is stunted, when does it start, and where?"""
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from scipy.stats import chi2_contingency
from dash_common import *

st.set_page_config(page_title="Patterns", layout="wide")
page_header("Patterns: when, who and where children fall behind")

df = load_children()
sel, label = sidebar_filters(df, keys=("state", "residence", "sex"))

# ---- KPI row (max 4) ----
nat = wpct(sel, "stunted")
byw = wtable(sel, "wealth_quintile", ("stunted",)).set_index("wealth_quintile").stunted
byage = wtable(sel, "age_group", ("stunted",)).set_index("age_group").stunted
st.subheader(f"Key numbers: {label}")
c = st.columns(4)
c[0].metric("Stunted", f"{nat:.1f}%", help="Share of children with height-for-age z-score below -2 (survey-weighted)")
c[1].metric("Poorest vs richest", f"{byw.get('Poorest', np.nan):.0f}% vs {byw.get('Richest', np.nan):.0f}%")
c[2].metric("Under 1 year vs 12-23 months",
            f"{(byage.get('0-5', np.nan) + byage.get('6-11', np.nan)) / 2:.0f}% vs {byage.get('12-23', np.nan):.0f}%",
            help="Under 1 year is the simple average of the 0-5 and 6-11 month groups")
c[3].metric("Children", fmt_in(len(sel)))

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Age", "Wealth & education", "States", "Statistical tests", "Insights & actions"])


def with_ci(d, by):
    """wtable_ci result -> columns for error bars."""
    d = d.copy()
    d["up"] = d.high - d.pct
    d["down"] = d.pct - d.low
    return d


# ---------------- tab 1: when ----------------
with tab1:
    left, right = st.columns(2, gap="large")
    with left:
        t = with_ci(wtable_ci(sel, "age_group", "stunted"), "age_group")
        fig = px.line(t, x="age_group", y="pct", markers=True, error_y="up", error_y_minus="down",
                      category_orders={"age_group": AGE}, color_discrete_sequence=[NAVY],
                      labels={"age_group": "Age (months)", "pct": "% stunted"},
                      title="Stunting jumps after the first birthday", height=400)
        st.plotly_chart(fig, width="stretch")
        so_what("About 25% under 1 year, about 40% at 12-23 months. Growth checks and feeding support matter most before the jump.")
    with right:
        t = wtable(sel, ["age_group", "wealth_quintile"], ("stunted",))
        fig = px.line(t, x="age_group", y="stunted", color="wealth_quintile", markers=True,
                      category_orders={"age_group": AGE, "wealth_quintile": WEALTH},
                      color_discrete_map=WEALTH_COLOURS,
                      labels={"age_group": "Age (months)", "stunted": "% stunted", "wealth_quintile": "Wealth"},
                      title="The poor-rich gap opens with age", height=400)
        st.plotly_chart(fig, width="stretch")
        so_what("About 6 points apart under 6 months, about 24 points apart at 12-23 months. Reach poor families in the first two years.")

# ---------------- tab 2: who ----------------
with tab2:
    left, right = st.columns(2, gap="large")
    with left:
        t = with_ci(wtable_ci(sel, "wealth_quintile", "stunted"), "wealth_quintile")
        fig = px.bar(t, x="wealth_quintile", y="pct", error_y="up", error_y_minus="down",
                     category_orders={"wealth_quintile": WEALTH}, color_discrete_sequence=[NAVY],
                     labels={"wealth_quintile": "Wealth group", "pct": "% stunted"},
                     title="Stunting falls as wealth rises", height=400)
        st.plotly_chart(fig, width="stretch")
        so_what("Poorest about 46% vs richest about 23%. Poverty support is also nutrition support.")
    with right:
        t = with_ci(wtable_ci(sel, "mother_edu", "stunted"), "mother_edu")
        fig = px.bar(t, x="mother_edu", y="pct", error_y="up", error_y_minus="down",
                     category_orders={"mother_edu": EDU}, color_discrete_sequence=[NAVY],
                     labels={"mother_edu": "Mother's education", "pct": "% stunted"},
                     title="Same pattern by mother's education", height=400)
        st.plotly_chart(fig, width="stretch")
        so_what("About 46% with no schooling vs about 23% with higher education. A link, not proof of cause.")
    left, right = st.columns(2, gap="large")
    with left:
        t = wtable(sel, ["wealth_quintile", "residence"], ("stunted",))
        fig = px.bar(t, x="wealth_quintile", y="stunted", color="residence", barmode="group",
                     category_orders={"wealth_quintile": WEALTH},
                     color_discrete_map={"Rural": NAVY, "Urban": GREY},
                     labels={"wealth_quintile": "Wealth group", "stunted": "% stunted", "residence": ""},
                     title="Rural vs urban at the same wealth", height=400)
        st.plotly_chart(fig, width="stretch")
        so_what("Rural looks worse overall (about 37% vs 30%), but at the same wealth the gap almost disappears: it is mainly poverty.")
    with right:
        t = wtable(sel, ["mother_edu", "wealth_quintile"], ("stunted",))
        t.loc[t.n < 500, "stunted"] = np.nan          # hide very small cells
        pv = t.pivot(index="mother_edu", columns="wealth_quintile", values="stunted").reindex(index=EDU, columns=WEALTH)
        fig = px.imshow(pv.round(1), text_auto=True, aspect="auto", color_continuous_scale=SEQ,
                        labels={"x": "Wealth group", "y": "Mother's education", "color": "% stunted"},
                        title="Wealth and education both matter", height=400)
        st.plotly_chart(fig, width="stretch")
        so_what("About 50% (poorest, no schooling) vs about 19% (richest, higher education). Cells with under 500 children are hidden.")

# ---------------- tab 3: where ----------------
with tab3:
    rows = []
    for s, g in sel.groupby("state", observed=True):
        p, lo, hi, n = wpct_ci(g, "stunted")
        rows.append({"state": s, "pct": p, "up": hi - p, "down": p - lo, "n": n})
    t = pd.DataFrame(rows).dropna(subset=["pct"]).sort_values("pct", ascending=False)
    nat_all = wpct(df, "stunted")
    t["vs"] = np.where(t.pct > nat_all, "Above national average", "At or below")
    fig = px.bar(t, x="pct", y="state", orientation="h", error_x="up", error_x_minus="down", color="vs",
                 color_discrete_map={"Above national average": ALERT, "At or below": NAVY},
                 labels={"pct": "% stunted", "state": "", "vs": ""},
                 title=f"Stunting by state / UT (national average {nat_all:.1f}%)", height=max(400, 22 * len(t) + 120))
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"))
    st.plotly_chart(fig, width="stretch")
    so_what("Meghalaya, Bihar and Jharkhand are highest; Puducherry is lowest. Small states have wide bars, so do not rank them closely.")

# ---------------- tab 4: statistical tests ----------------
with tab4:
    FACTORS = {"wealth_quintile": "Wealth", "mother_edu": "Mother's education", "state": "State",
               "age_group": "Age group", "caste": "Caste", "low_birth_wt": "Low birth weight",
               "residence": "Residence", "sex": "Sex"}
    d = sel.dropna(subset=["stunted"])
    out = []
    for k, name in FACTORS.items():
        if k not in d or d[k].nunique() < 2:
            continue
        tab = pd.crosstab(d[k].astype("string"), d["stunted"])
        tab = tab.loc[tab.sum(axis=1) > 0, tab.sum(axis=0) > 0]
        if tab.shape[0] < 2 or tab.shape[1] < 2:
            continue
        chi2, p, _, _ = chi2_contingency(tab)
        v = float(np.sqrt(chi2 / (tab.values.sum() * (min(tab.shape) - 1))))
        out.append({"Factor": name, "Cramér's V": round(v, 3), "p-value": "<0.001" if p < 0.001 else f"{p:.3f}"})
    res = pd.DataFrame(out).sort_values("Cramér's V", ascending=False)
    left, right = st.columns([3, 2], gap="large")
    with left:
        fig = px.bar(res, x="Cramér's V", y="Factor", orientation="h", color_discrete_sequence=[NAVY],
                     title="How strongly each factor is linked to stunting", height=400)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, width="stretch")
    with right:
        st.dataframe(res, hide_index=True)
        st.caption("Chi-square test of independence on children (unweighted). 0 = no link, 1 = perfect link.")
    so_what("All links are real but modest (V about 0.16 at most), so no single factor explains stunting. Links, not causes.")

# ---------------- tab 5: insights and actions ----------------
with tab5:
    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            st.markdown("**Insights**")
            st.markdown(
                "1. **1 in 3 children is stunted** (35.5%) and 52.9% have at least one problem.\n"
                "2. **Children fall behind after age one**: about 25% under 1 year, about 40% at 12-23 months.\n"
                "3. **Poverty gradient**: 46% poorest vs 23% richest; mother's education shows the same pattern.\n"
                "4. **Both wealth and education matter**: about 50% vs 19% at the extremes.\n"
                "5. **The gap opens with age**: about 6 points under 6 months, about 24 at 12-23 months.\n"
                "6. **Rural-urban gap is mostly wealth**: nearly equal at the same wealth.\n"
                "7. **Large state differences**: Meghalaya, Bihar, Jharkhand highest; Puducherry lowest.")
    with right:
        with st.container(border=True):
            st.markdown("**Recommendations**")
            st.markdown(
                "1. **Reach poor families in the first two years**, before the 12-23 month jump.\n"
                "2. **Target by wealth and mother's education together**, not one alone.\n"
                "3. **Start with high-burden states and districts** (see the District Explorer), and check error bars before ranking small places.\n"
                "4. **Re-measure flagged records first** so real at-risk children are not missed.")

source_note()
