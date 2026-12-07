"""Shared code for the dashboard. Owner: C (team Six Seven). Every page imports this.
Change it only with team agreement (tell the group before you push)."""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------- paths (same files the Phase 2 pipeline makes) ----------------
ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
FEATURES = PROC / "nfhs5_features.csv"
DISTRICT = PROC / "district_profile.csv"
CLUSTERS = PROC / "cluster_profile.csv"
CHOOSE_K = PROC / "choose_k_metrics.csv"
NAMES = ROOT / "data" / "district_names.csv"      # optional (A): district_code,district_name
FIG = ROOT / "reports" / "figures"

# ---------------- project identity ----------------
PROJECT = "Nava Poshan"
TEAM = "Six Seven"
TEAM_ID = "DAV-26-066"

# ---------------- palette: "calm slate" (one blue family + one red for alerts) ----------------
NAVY = "#1F3A5F"        # main colour: titles, stunting, cluster 4
BLUE = "#4F78A8"        # second colour: wasting, cluster 3
STEEL = "#7F9DBF"       # third colour: underweight, cluster 2
MIST = "#A9BFD6"        # lightest data colour: cluster 1
ALERT = "#B23A3A"       # ONLY for "above average" / warnings
GREY = "#9AA4AE"        # context bars, "the rest"
LIGHT_GREY = "#D5DBE1"  # missing / no data
INK = "#1F2933"         # text
MUTED = "#5F6B7A"       # secondary text
GRID = "#E6E9ED"        # gridlines
SEQ = ["#E8EEF4", "#B9CBDD", "#7F9DBF", "#4F78A8", "#1F3A5F"]   # low -> high, one hue

# ---------------- fixed orders, labels, colours ----------------
WEALTH = ["Poorest", "Poorer", "Middle", "Richer", "Richest"]
EDU = ["No education", "Primary", "Secondary", "Higher"]
AGE = ["0-5", "6-11", "12-23", "24-35", "36-47", "48-59"]
INDICATORS = {"stunted": "Stunting", "wasted": "Wasting", "underweight": "Underweight"}
INDICATOR_COLOURS = {"Stunting": NAVY, "Wasting": BLUE, "Underweight": STEEL}
WEALTH_COLOURS = dict(zip(WEALTH, SEQ[::-1]))                    # poorest = darkest
NATIONAL_OFFICIAL = {"stunted": 35.5, "wasted": 19.2, "underweight": 32.1}   # NFHS-5 report

CLUSTER_INFO = {   # numbered 1 = lowest stunting ... 4 = highest (set in 04_selection_pca_clusters.py)
    1: {"name": "Better-off but not safe", "colour": MIST,
        "action": "Focus on mothers' nutrition and pregnancy care; low birth weight is the main gap."},
    2: {"name": "Rural, moderate burden", "colour": STEEL,
        "action": "Keep regular anganwadi growth checks so these districts do not slip into higher burden."},
    3: {"name": "Acute (thinness) hotspot", "colour": BLUE,
        "action": "Screen and treat severe wasting with extra feeding. Re-measure first: most flagged records."},
    4: {"name": "Deep deprivation", "colour": NAVY,
        "action": "Combine poverty support, mothers' education and nutrition programmes."},
}
CLUSTER_COLOURS = {f"{k}. {v['name']}": v["colour"] for k, v in CLUSTER_INFO.items()}
CLUSTER_ORDER = list(CLUSTER_COLOURS)

CHILD_COLS = ["state", "district_code", "sample_wt", "sex", "residence", "wealth_quintile", "mother_edu",
              "caste", "age_months", "age_group", "haz", "waz", "whz", "birth_weight_g",
              "stunted", "wasted", "underweight", "severe_stunt", "severe_wasted", "overweight",
              "any_failure", "n_failures", "low_birth_wt", "bw_recorded",
              "dhs_flag_haz", "dhs_flag_waz", "dhs_flag_whz", "dhs_flag_baz",
              "implausible_any", "haz_missing"]

# ---------------- one chart style for every page ----------------
pio.templates["nava"] = go.layout.Template(layout=go.Layout(
    font=dict(family="Source Sans Pro, Arial, sans-serif", size=13, color=INK),
    title=dict(font=dict(size=16, color=INK), x=0, xanchor="left"),
    colorway=[NAVY, BLUE, STEEL, MIST, GREY],
    paper_bgcolor="white", plot_bgcolor="white",
    xaxis=dict(showgrid=False, linecolor=LIGHT_GREY, ticks="", zeroline=False, title_font=dict(color=MUTED)),
    yaxis=dict(gridcolor=GRID, linecolor=LIGHT_GREY, ticks="", zeroline=False, title_font=dict(color=MUTED)),
    legend=dict(title_font=dict(color=MUTED), bgcolor="rgba(0,0,0,0)"),
    margin=dict(l=10, r=10, t=50, b=10),
    hoverlabel=dict(bgcolor="white", font_color=INK),
))
pio.templates.default = "nava"


def page_header(title, first_page=False):
    """Brand line + page title. Call right after st.set_page_config on EVERY page."""
    st.markdown(
        f"""<style>
        h1 {{font-size: 2rem !important; font-weight: 600 !important; color: {INK};}}
        .block-container {{padding-top: 2.2rem;}}
        .np-brand {{color: {NAVY}; font-weight: 600; font-size: 0.95rem; letter-spacing: 0.02em;}}
        .np-sub {{color: {MUTED}; font-size: 0.85rem;}}
        </style>""", unsafe_allow_html=True)
    sub = f" · Team {TEAM} · Team ID {TEAM_ID} · NIErnaya 2026" if first_page else " · NIErnaya 2026"
    st.markdown(f'<span class="np-brand">{PROJECT}</span><span class="np-sub">{sub}</span>', unsafe_allow_html=True)
    st.title(title)


def _require(path):
    if not path.exists():
        st.error(f"Missing file: `{path.relative_to(ROOT)}`. Run `./run_all.sh` first (see the build guide).")
        st.stop()


# ---------------- loading (cached: read once, reused by every page) ----------------
@st.cache_data(show_spinner="Loading 2.2 lakh child records...")
def _load_children():
    head = pd.read_csv(FEATURES, nrows=0).columns
    df = pd.read_csv(FEATURES, usecols=[c for c in CHILD_COLS if c in head], low_memory=False)
    for col, order in [("wealth_quintile", WEALTH), ("mother_edu", EDU), ("age_group", AGE)]:
        if col in df:
            df[col] = pd.Categorical(df[col].astype("string"), categories=order, ordered=True)
    df["multi_failure"] = np.where(df.n_failures.isna(), np.nan, (df.n_failures >= 2).astype(float))
    return df


def load_children():
    _require(FEATURES)
    return _load_children()


@st.cache_data
def _load_districts():
    d = pd.read_csv(DISTRICT)
    if NAMES.exists():
        d = d.merge(pd.read_csv(NAMES), on="district_code", how="left")
    else:
        d["district_name"] = np.nan
    d["district_label"] = np.where(d.district_name.notna(),
                                   d.district_name.astype(str) + ", " + d.state,
                                   d.state + " - district " + d.district_code.astype(str))
    d["cluster_name"] = d.cluster.map(lambda k: f"{k}. {CLUSTER_INFO[k]['name']}")
    return d


def load_districts():
    _require(DISTRICT)
    return _load_districts()


@st.cache_data
def _load_clusters():
    return pd.read_csv(CLUSTERS, index_col="cluster")


def load_clusters():
    _require(CLUSTERS)
    return _load_clusters()


# ---------------- survey-weighted numbers (team rule 1) ----------------
def wpct(df, col):
    """Survey-weighted % of children with col == 1 (blanks ignored)."""
    m = df[col].notna()
    if not m.any():
        return np.nan
    return float(np.average(df.loc[m, col], weights=df.loc[m, "sample_wt"]) * 100)


def wpct_ci(df, col):
    """Weighted % with an approximate 95% interval (Kish effective n; ignores survey clustering,
    so the true interval is a bit wider). Returns (pct, low, high, n)."""
    m = df[col].notna()
    if not m.any():
        return np.nan, np.nan, np.nan, 0
    x, w = df.loc[m, col].astype(float), df.loc[m, "sample_wt"]
    p = np.average(x, weights=w)
    neff = w.sum() ** 2 / (w ** 2).sum()
    half = 1.96 * np.sqrt(p * (1 - p) / neff)
    return p * 100, max(p - half, 0) * 100, min(p + half, 1) * 100, int(m.sum())


def wtable(df, by, cols=tuple(INDICATORS)):
    """Weighted % of each col for every group in `by` (fast, vectorised). Adds n = children in group."""
    by = [by] if isinstance(by, str) else list(by)
    res = {}
    for c in cols:
        m = df[c].notna()
        keys = [df.loc[m, b] for b in by]
        num = (df.loc[m, c] * df.loc[m, "sample_wt"]).groupby(keys, observed=True).sum()
        den = df.loc[m, "sample_wt"].groupby(keys, observed=True).sum()
        res[c] = num / den * 100
    out = pd.DataFrame(res)
    out["n"] = df.groupby(by, observed=True).size()
    return out.reset_index()


def wtable_ci(df, by, col):
    """One indicator by group, with 95% interval columns (pct, low, high, n). Use for error bars."""
    rows = []
    for key, g in df.groupby(by, observed=True):
        p, lo, hi, n = wpct_ci(g, col)
        rows.append({by: key, "pct": p, "low": lo, "high": hi, "n": n})
    return pd.DataFrame(rows)


# ---------------- shared page pieces ----------------
FILTER_LABELS = {"state": "State", "residence": "Rural / urban", "sex": "Sex",
                 "wealth_quintile": "Wealth group", "mother_edu": "Mother's education", "age_group": "Age (months)",
                 "caste": "Caste group", "low_birth_wt": "Low birth weight"}


def sidebar_filters(df, keys=("state", "residence", "sex", "wealth_quintile", "age_group")):
    """Sidebar multiselects. Empty = everyone. Returns (filtered df, text describing the filter)."""
    st.sidebar.header("Filters")
    out, chosen = df, []
    for k in keys:
        if k not in df:
            continue
        col = df[k]
        opts = list(col.cat.categories) if isinstance(col.dtype, pd.CategoricalDtype) else sorted(col.dropna().unique())
        pick = st.sidebar.multiselect(FILTER_LABELS[k], opts, key=f"filter_{k}")
        if pick:
            out = out[out[k].isin(pick)]
            chosen.append(f"{FILTER_LABELS[k]}: {', '.join(map(str, pick))}")
    st.sidebar.caption(f"{len(out):,} children selected (unweighted count)")
    if out.empty:
        st.warning("No children match these filters. Remove one.")
        st.stop()
    return out, ("; ".join(chosen) or "All India")


def fmt_in(n):
    """Whole number in Indian grouping: 221263 -> '2,21,263'."""
    s = str(int(round(n)))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([head, *parts, tail])


def so_what(text):
    """One-line takeaway under every chart (pattern -> reason -> action)."""
    st.caption(f"**So what:** {text}")


def source_note():
    st.caption("Source: NFHS-5 (2019-21), children under 5. Percentages are survey-weighted. "
               "Links shown are associations, not causes.")
