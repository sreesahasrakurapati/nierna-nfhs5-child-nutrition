"""Page 4 - Cluster profiles and recommended actions (owner: C)."""
import pandas as pd
import streamlit as st
import plotly.express as px
from dash_common import *

st.set_page_config(page_title="Clusters and actions", layout="wide")
page_header("Four district profiles, four different actions")

prof = load_clusters()
d = load_districts()
prof["cluster_name"] = [f"{k}. {CLUSTER_INFO[k]['name']}" for k in prof.index]

tab1, tab2, tab3 = st.tabs(["The 4 profiles", "Compare clusters", "Why 4 clusters"])

# ---- tab 1: one card per cluster ----
with tab1:
    cols = st.columns(4)
    for box, (k, r) in zip(cols, prof.iterrows()):
        info = CLUSTER_INFO[k]
        with box.container(border=True):
            st.markdown(f'<div style="height:6px;background:{info["colour"]};border-radius:3px;margin-bottom:10px"></div>',
                        unsafe_allow_html=True)
            st.markdown(f"**Cluster {k}**  \n{info['name']}")
            st.caption(f"{int(r.districts)} districts · {fmt_in(r.children)} children")
            a, b = st.columns(2)
            a.metric("Stunting", f"{r.stunting:.1f}%")
            b.metric("Wasting", f"{r.wasting:.1f}%")
            st.markdown(f"**Action:** {info['action']}")
            st.caption(f"Flagged records {r.pct_implausible:.1f}% · height missing {r.pct_haz_missing:.1f}%")
    so_what("One national plan does not fit: wasting needs screening and feeding, stunting needs long-term poverty and education support.")

# ---- tab 2: compare + worst districts ----
with tab2:
    left, right = st.columns([3, 2], gap="large")
    with left:
        show = {"stunting": "Stunting", "wasting": "Wasting", "low_bw": "Low birth weight",
                "pct_poorest": "% poorest", "pct_mom_no_edu": "% mothers no school", "pct_implausible": "% flagged"}
        t = prof.reset_index().melt(id_vars=["cluster", "cluster_name"], value_vars=list(show),
                                    var_name="measure", value_name="pct")
        t["measure"] = t.measure.map(show)
        fig = px.bar(t, x="measure", y="pct", color="cluster_name", barmode="group",
                     color_discrete_map=CLUSTER_COLOURS, category_orders={"cluster_name": CLUSTER_ORDER},
                     labels={"pct": "Mean of district %", "measure": "", "cluster_name": ""},
                     title="Cluster 4 is poorest and most stunted; cluster 3 stands out for wasting", height=460)
        fig.update_layout(legend=dict(orientation="h", y=-0.15), bargap=0.25)
        st.plotly_chart(fig, width="stretch")
    with right:
        k = st.selectbox("Highest-stunting districts in", prof.index, format_func=lambda i: prof.loc[i, "cluster_name"])
        top = d[d.cluster == k].nlargest(10, "stunting")[["district_label", "stunting", "wasting"]]
        st.dataframe(top.round(1), hide_index=True, width="stretch",
                     column_config={"district_label": "District", "stunting": "Stunting %", "wasting": "Wasting %"})
    so_what("Start with the top districts of cluster 4 for long-term support and cluster 3 for urgent wasting screening.")

# ---- tab 3: why k = 4 ----
with tab3:
    if CHOOSE_K.exists():
        km = pd.read_csv(CHOOSE_K)
        left, right = st.columns([3, 2], gap="large")
        with left:
            t = km.melt(id_vars="k", value_vars=["silhouette", "stability_ari"], var_name="score")
            t["score"] = t.score.map({"silhouette": "Silhouette (higher = cleaner groups)",
                                      "stability_ari": "Stability across 10 runs (ARI)"})
            fig = px.line(t, x="k", y="value", color="score", markers=True,
                          color_discrete_sequence=[NAVY, STEEL], labels={"value": "Score", "score": ""},
                          title="k = 4: very stable, and every group needs a different action", height=420)
            fig.add_vline(x=4, line_dash="dash", line_color=GREY)
            fig.update_layout(legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig, width="stretch")
        with right:
            st.dataframe(km[["k", "silhouette", "stability_ari", "smallest_cluster"]].round(2),
                         hide_index=True, width="stretch",
                         column_config={"silhouette": "Silhouette", "stability_ari": "Stability",
                                        "smallest_cluster": "Smallest group"})
        so_what("k = 2 only splits high vs low. From k = 3 to 10 silhouette is nearly flat; k = 4 is stable and gives four distinct actions.")
    else:
        st.info("Run 04_selection_pca_clusters.py to create choose_k_metrics.csv.")

source_note()
