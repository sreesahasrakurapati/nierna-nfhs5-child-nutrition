"""Page 3 - District explorer (owner: C). Which districts need help first?"""
import numpy as np
import streamlit as st
import plotly.express as px
from scipy.stats import spearmanr
from dash_common import *

st.set_page_config(page_title="District explorer", layout="wide")
page_header("District explorer: which districts need help first?")

d = load_districts()
METRICS = {"stunting": "Stunting %", "wasting": "Wasting %", "underweight": "Underweight %",
           "low_bw": "Low birth weight %", "pct_poorest": "% poorest households",
           "pct_mom_no_edu": "% mothers with no schooling", "pct_implausible": "% records flagged",
           "pct_haz_missing": "% height missing"}

# ---- sidebar filters ----
st.sidebar.header("Filters")
states = st.sidebar.multiselect("State", sorted(d.state.unique()))
clusters = st.sidebar.multiselect("Cluster", CLUSTER_ORDER)
mask = np.ones(len(d), dtype=bool)
if states:
    mask &= d.state.isin(states).to_numpy()
if clusters:
    mask &= d.cluster_name.isin(clusters).to_numpy()
view = d[mask]
st.sidebar.caption(f"{len(view)} of {len(d)} districts selected")
if view.empty:
    st.warning("No districts match these filters. Remove one.")
    st.stop()

# ---- KPI row ----
c = st.columns(4)
c[0].metric("Districts shown", len(view))
c[1].metric("Average stunting", f"{view.stunting.mean():.1f}%", help="Simple mean of the district percentages")
top = view.loc[view.stunting.idxmax()]
c[2].metric("Highest stunting", f"{top.stunting:.1f}%")
c[2].caption(top.district_label)
c[3].metric("Deep-deprivation districts", int((view.cluster == 4).sum()))

hover = {"stunting": ":.1f", "wasting": ":.1f", "pct_implausible": ":.1f", "cluster_name": True}
tab1, tab2, tab3 = st.tabs(["District profiles", "Look up a district", "All districts"])

# ---- tab 1: where districts sit, and the strongest link ----
with tab1:
    colour = st.columns(3)[0].selectbox("Colour districts by", ["cluster_name", *METRICS],
                          format_func=lambda k: "Cluster" if k == "cluster_name" else METRICS[k])
    left, right = st.columns(2, gap="large")
    with left:
        if colour == "cluster_name":
            args = dict(color_discrete_map=CLUSTER_COLOURS, category_orders={"cluster_name": CLUSTER_ORDER})
        else:
            args = dict(color_continuous_scale=SEQ)
        fig = px.scatter(view, x="PC1", y="PC2", color=colour, hover_name="district_label", hover_data=hover,
                         labels={"PC1": "PC1: overall deprivation →", "PC2": "PC2", "cluster_name": "Cluster", **METRICS},
                         title=f"{len(view)} districts, 4 risk profiles", height=460, **args)
        fig.update_traces(marker=dict(size=8, line=dict(width=0.5, color="white")))
        fig.update_layout(legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, width="stretch")
        so_what("Districts further right are more deprived. Each cluster needs a different kind of help (see Clusters page).")
    with right:
        rho, p = spearmanr(view.stunting, view.pct_mom_no_edu, nan_policy="omit")
        fig = px.scatter(view, x="pct_mom_no_edu", y="stunting", color="cluster_name", size="n", size_max=14,
                         color_discrete_map=CLUSTER_COLOURS, category_orders={"cluster_name": CLUSTER_ORDER},
                         hover_name="district_label", hover_data=hover,
                         labels={"pct_mom_no_edu": "% mothers with no schooling", "stunting": "Stunting %", "cluster_name": "Cluster"},
                         title="More unschooled mothers, more stunting", height=460)
        fig.update_traces(marker=dict(line=dict(width=0.5, color="white")))
        fig.update_layout(legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Spearman ρ = {rho:.2f}, p = {p:.2g}, {len(view)} districts")
        so_what("A link, not proof of cause: mothers' education belongs in the nutrition plan for high-burden districts.")

# ---- tab 2: one district ----
with tab2:
    pick = st.selectbox("District", sorted(view.district_label))
    r = view[view.district_label == pick].iloc[0]
    info = CLUSTER_INFO[int(r.cluster)]
    c = st.columns(4)
    for box, k in zip(c, ["stunting", "wasting", "underweight", "pct_implausible"]):
        box.metric(METRICS[k], f"{r[k]:.1f}%", f"{r[k] - d[k].median():+.1f} vs median district", delta_color="inverse")
    with st.container(border=True):
        st.markdown(f"**Cluster {int(r.cluster)}: {info['name']}**")
        st.markdown(f"Recommended action: {info['action']}")
        st.caption(f"{r.state} · {int(r.n)} children surveyed · {r.pct_poorest:.1f}% poorest households · "
                   f"{r.pct_mom_no_edu:.1f}% mothers with no schooling")
    if r.pct_implausible > d.pct_implausible.quantile(0.75):
        st.warning("This district is in the top 25% for flagged records. Re-measure before acting on its wasting figure.")

# ---- tab 3: table ----
with tab3:
    cols = ["district_label", "cluster_name", "n", *METRICS]
    st.dataframe(view[cols].sort_values("stunting", ascending=False).round(1), hide_index=True, width="stretch",
                 height=520, column_config={"district_label": "District", "cluster_name": "Cluster", "n": "Children", **METRICS})
    st.download_button("Download this table (CSV)", view[cols].to_csv(index=False), "districts.csv", "text/csv")

source_note()
