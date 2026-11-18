"""Streamlit + Plotly console over AFIP's finance warehouse.

The console runs the platform's own logic standalone: it loads the
committed star-schema CSVs when present and otherwise regenerates the
exact deterministic dataset from ``src.pipelines.generate_synthetic_data``
(seed 7 — the same generator that produced ``data/processed/``). The
agent views re-implement the SQL agents' logic in pandas: quarterly KPI
rollup (Data Retrieval), variance flagging at 1.6x the median (Anomaly),
QoQ cost drill-down (Root Cause), a Welch t-test (Stats Validation) and
the executive narrative (Explanation).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="AFIP Console", page_icon="🤖", layout="wide")

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(1200px 600px at 15% -10%, #0f3a2e 0%, transparent 55%),
                    radial-gradient(1000px 500px at 90% 0%, #3b1158 0%, transparent 50%),
                    #0e1117;
    }
    .af-hero {
        padding: 1.1rem 1.4rem; border-radius: 16px; margin-bottom: 0.6rem;
        background: linear-gradient(120deg, rgba(16,120,90,.55), rgba(110,40,180,.45));
        border: 1px solid rgba(140,255,200,.30);
        box-shadow: 0 8px 32px rgba(0,0,0,.45);
    }
    .af-hero h1 {
        margin: 0; font-size: 2.0rem; letter-spacing: .5px;
        background: linear-gradient(90deg,#9fffe0,#9fd0ff,#e3b3ff);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .af-hero p { margin: .25rem 0 0 0; color: #cfd8e3; font-size: .95rem; }
    div[data-testid="stMetric"] {
        background: rgba(22,27,34,.85); border: 1px solid rgba(110,254,190,.30);
        border-radius: 12px; padding: .6rem .8rem;
        box-shadow: 0 4px 18px rgba(0,0,0,.35);
    }
    div[data-testid="stMetric"]:hover { border-color: rgba(227,179,255,.7); }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; }
    .stTabs [data-baseweb="tab"] {
        background: rgba(22,27,34,.8); border-radius: 10px 10px 0 0; padding: 6px 14px;
    }
    section[data-testid="stSidebar"] { background: rgba(14,17,23,.92); }
    </style>
    <div class="af-hero">
      <h1>🤖 AFIP — Agentic Financial Intelligence Console</h1>
      <p>Revenue, cost, variance &amp; anomalies across 3 companies, 6 cost centers and
         8 products — the multi-agent workflow (retrieval → anomaly → root cause →
         stats validation → explanation) made visible. Drag the 3D finance space,
         press play on the animated charts, slice everything from the sidebar.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

ROOT = Path(__file__).resolve().parents[1]


@st.cache_data(ttl=3600)
def load_fact() -> pd.DataFrame:
    fact_path = ROOT / "data" / "processed" / "fact_finance_daily.csv"
    if fact_path.exists():
        fact = pd.read_csv(fact_path, parse_dates=["date_id"])
    else:
        from src.pipelines.generate_synthetic_data import generate_finance_daily

        fact = generate_finance_daily()["fact_finance_daily"].copy()
        fact["date_id"] = pd.to_datetime(fact["date_id"])
    fact["cost"] = fact["cogs"] + fact["opex"]
    fact["margin"] = fact["revenue"] - fact["cost"]
    fact["total_variance"] = (
        fact["price_var"] + fact["usage_var"] + fact["mix_var"].fillna(0)
    )
    fact["quarter_start"] = fact["date_id"].dt.to_period("Q").dt.start_time
    fact["quarter_label"] = (
        fact["date_id"].dt.year.astype(str) + "-Q" + fact["date_id"].dt.quarter.astype(str)
    )
    fact["month_start"] = fact["date_id"].dt.to_period("M").dt.start_time
    fact["anomaly_flag"] = fact["anomaly_flag"].astype(bool)
    return fact


fact = load_fact()

# ----------------------------------------------------------------------------
# Sidebar — global filters
# ----------------------------------------------------------------------------
st.sidebar.header("🎛️ Live filters")
dmin, dmax = fact["date_id"].min(), fact["date_id"].max()
picked = st.sidebar.date_input(
    "Date range", value=(dmin.date(), dmax.date()),
    min_value=dmin.date(), max_value=dmax.date(),
)
if isinstance(picked, (list, tuple)) and len(picked) == 2:
    start, end = pd.Timestamp(picked[0]), pd.Timestamp(picked[1])
else:
    start, end = dmin, dmax
all_companies = sorted(fact["company_id"].unique())
sel_companies = st.sidebar.multiselect("Companies", all_companies, default=all_companies)
all_cc = sorted(fact["cost_center_id"].unique())
sel_cc = st.sidebar.multiselect("Cost centers", all_cc, default=all_cc)
all_prod = sorted(fact["product_id"].unique())
sel_prod = st.sidebar.multiselect("Products (empty = all)", all_prod, default=[])
anomalies_only = st.sidebar.checkbox("Anomalies only", value=False)
min_rev = st.sidebar.slider("Min daily revenue per row ($)", 0, 15000, 0, 500)

f = fact[
    (fact["date_id"] >= start) & (fact["date_id"] <= end)
    & fact["company_id"].isin(sel_companies or all_companies)
    & fact["cost_center_id"].isin(sel_cc or all_cc)
]
if sel_prod:
    f = f[f["product_id"].isin(sel_prod)]
if min_rev > 0:
    f = f[f["revenue"] >= min_rev]
if anomalies_only:
    f = f[f["anomaly_flag"]]


def _money(x: float) -> str:
    ax = abs(x)
    if ax >= 1e9:
        return f"${x / 1e9:,.2f}B"
    if ax >= 1e6:
        return f"${x / 1e6:,.1f}M"
    if ax >= 1e3:
        return f"${x / 1e3:,.1f}K"
    return f"${x:,.0f}"


# ----------------------------------------------------------------------------
# KPI row — deltas vs prior equal-length period
# ----------------------------------------------------------------------------
if not f.empty:
    span = max((f["date_id"].max() - f["date_id"].min()).days, 1)
    prior_end = f["date_id"].min() - pd.Timedelta(days=1)
    prior_start = prior_end - pd.Timedelta(days=span)
    prior = fact[
        (fact["date_id"] >= prior_start) & (fact["date_id"] <= prior_end)
        & fact["company_id"].isin(sel_companies or all_companies)
        & fact["cost_center_id"].isin(sel_cc or all_cc)
    ]
    if sel_prod:
        prior = prior[prior["product_id"].isin(sel_prod)]
    rev, cost = float(f["revenue"].sum()), float(f["cost"].sum())
    prev_rev = float(prior["revenue"].sum()) if not prior.empty else 0.0
    margin_pct = (rev - cost) / rev * 100 if rev else 0.0
    prev_margin = (
        (prev_rev - float(prior["cost"].sum())) / prev_rev * 100 if prev_rev else 0.0
    )
    anoms = int(f["anomaly_flag"].sum())
    prev_anoms = int(prior["anomaly_flag"].sum()) if not prior.empty else 0
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Revenue (filtered)", _money(rev),
              delta=_money(rev - prev_rev) + " vs prior period" if not prior.empty else None)
    c2.metric("Total cost (COGS + opex)", _money(cost),
              delta=f"{f['cost_center_id'].nunique()} cost centers · {f['product_id'].nunique()} products")
    c3.metric("Margin", f"{margin_pct:.1f}%",
              delta=f"{margin_pct - prev_margin:+.1f} pts vs prior" if not prior.empty else None)
    c4.metric("Anomaly events", f"{anoms:,}",
              delta=f"{anoms - prev_anoms:+,} vs prior period" if not prior.empty else None)
    c5.metric("Total variance", _money(float(f["total_variance"].sum())),
              delta=f"{len(f):,} fact rows")

tab_over, tab_var, tab_3d, tab_anom, tab_agents = st.tabs(
    ["📈 Overview & forecast", "🧮 Variance decomposition", "🧊 3D finance space",
     "🚨 Anomalies", "🤖 Agent workflow"]
)

with tab_over:
    st.subheader("Press play — monthly revenue by company")
    if f.empty:
        st.info("No rows in the current filter.")
    else:
        monthly = (
            f.groupby(["month_start", "company_id"], as_index=False)["revenue"].sum()
        )
        monthly["frame"] = monthly["month_start"].dt.strftime("%Y-%m")
        monthly["revenue_m"] = monthly["revenue"] / 1e6
        lim = float(monthly["revenue_m"].max()) or 1.0
        fig_a = px.bar(
            monthly.sort_values(["month_start", "company_id"]),
            x="company_id", y="revenue_m", color="company_id",
            animation_frame="frame", range_y=[0, lim * 1.15],
            labels={"revenue_m": "Revenue ($M)", "company_id": "Company"},
            template="plotly_dark", title="Monthly revenue by company — animated",
        )
        fig_a.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        if fig_a.layout.updatemenus:
            fig_a.layout.updatemenus[0].buttons[0].args[1]["frame"]["duration"] = 300
        st.plotly_chart(fig_a, width="stretch")

        daily = f.groupby("date_id", as_index=False)[["revenue", "cost"]].sum()
        daily["cum_margin"] = (daily["revenue"] - daily["cost"]).cumsum() / 1e6
        fig_l = px.line(daily, x="date_id", y="cum_margin",
                        labels={"cum_margin": "Cumulative margin ($M)", "date_id": "Date"},
                        template="plotly_dark", title="Cumulative margin")
        fig_l.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_l, width="stretch")

        st.subheader("Baseline forecast — linear trend on daily revenue (next 90 days)")
        d = daily.copy()
        d["t"] = (d["date_id"] - d["date_id"].min()).dt.days
        if len(d) > 10:
            coef = np.polyfit(d["t"], d["revenue"], 1)
            future_t = np.arange(d["t"].max() + 1, d["t"].max() + 91)
            future_dates = d["date_id"].max() + pd.to_timedelta(future_t - d["t"].max(), unit="D")
            fig_f = go.Figure()
            fig_f.add_trace(go.Scatter(x=d["date_id"], y=d["revenue"] / 1e6,
                                       mode="lines", name="Daily revenue ($M)"))
            fig_f.add_trace(go.Scatter(x=future_dates, y=np.polyval(coef, future_t) / 1e6,
                                       mode="lines", name="Trend forecast",
                                       line=dict(dash="dash", color="#e3b3ff")))
            fig_f.update_layout(template="plotly_dark",
                                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_f, width="stretch")
            st.caption(
                f"Trend slope: {_money(float(coef[0]))} of revenue per day — the baseline "
                "projection the Forecast layer extrapolates from."
            )

with tab_var:
    st.subheader("Variance decomposition — price + usage + mix = total")
    if f.empty:
        st.info("No rows in the current filter.")
    else:
        q = (
            f.groupby(["quarter_start", "quarter_label"], as_index=False)[
                ["price_var", "usage_var", "mix_var"]
            ].sum(numeric_only=True)
        )
        melted = q.melt(
            id_vars=["quarter_start", "quarter_label"],
            value_vars=["price_var", "usage_var", "mix_var"],
            var_name="component", value_name="variance",
        )
        melted["variance_k"] = melted["variance"] / 1e3
        fig_v = px.bar(
            melted.sort_values("quarter_start"), x="quarter_label", y="variance_k",
            color="component", barmode="group",
            labels={"variance_k": "Variance ($K)", "quarter_label": "Quarter"},
            template="plotly_dark", title="Quarterly variance by component",
        )
        fig_v.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_v, width="stretch")

        st.subheader("▶ Animated — variance components by quarter")
        melted["frame"] = melted["quarter_label"]
        fig_va = px.bar(
            melted, x="component", y="variance_k", color="component",
            animation_frame="frame",
            labels={"variance_k": "Variance ($K)", "component": "Component"},
            template="plotly_dark", title="Variance components — animated by quarter",
        )
        fig_va.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        if fig_va.layout.updatemenus:
            fig_va.layout.updatemenus[0].buttons[0].args[1]["frame"]["duration"] = 600
        st.plotly_chart(fig_va, width="stretch")

        st.subheader("Total-variance heatmap — cost center × quarter")
        heat = (
            f.pivot_table(index="cost_center_id", columns="quarter_label",
                          values="total_variance", aggfunc="sum") / 1e3
        )
        fig_h = px.imshow(heat, color_continuous_scale="RdBu", color_continuous_midpoint=0,
                          labels={"color": "Total variance ($K)"}, template="plotly_dark")
        fig_h.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_h, width="stretch")

with tab_3d:
    st.subheader("🧊 3D finance space — drag to rotate, scroll to zoom")
    if f.empty:
        st.info("No rows in the current filter.")
    else:
        daily_cc = (
            f.groupby(["date_id", "company_id", "cost_center_id"], as_index=False)
            [["revenue", "cost", "total_variance", "anomaly_flag"]].sum()
        )
        daily_cc["var_k"] = daily_cc["total_variance"] / 1e3
        daily_cc["size"] = np.clip(daily_cc["revenue"] / 1e4, 2, 20)
        fig3 = px.scatter_3d(
            daily_cc.sort_values("date_id"), x="date_id", y="revenue", z="cost",
            color="company_id", size="size", size_max=16, opacity=0.85,
            hover_data=["cost_center_id", "var_k"],
            labels={"revenue": "Revenue ($)", "cost": "Cost ($)", "date_id": "Date"},
            template="plotly_dark",
            title="Daily company × cost-center totals in date × revenue × cost space",
        )
        fig3.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            scene=dict(xaxis=dict(backgroundcolor="rgba(20,24,32,.9)"),
                       yaxis=dict(backgroundcolor="rgba(20,24,32,.9)"),
                       zaxis=dict(backgroundcolor="rgba(20,24,32,.9)")),
            margin=dict(l=0, r=0, t=40, b=0),
        )
        st.plotly_chart(fig3, width="stretch")

        st.subheader("Variance surface — cost center × month terrain")
        surf = (
            f.pivot_table(index="cost_center_id", columns="month_start",
                          values="total_variance", aggfunc="sum").fillna(0.0) / 1e3
        )
        if surf.shape[0] > 1 and surf.shape[1] > 2:
            fig_s = go.Figure(data=[go.Surface(
                z=surf.to_numpy(),
                x=[d.strftime("%Y-%m") for d in surf.columns],
                y=list(surf.index), colorscale="RdBu",
                colorbar=dict(title="Total variance ($K)"),
            )])
            fig_s.update_layout(
                template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                scene=dict(xaxis_title="Month", yaxis_title="Cost center",
                           zaxis_title="Total variance ($K)",
                           camera=dict(eye=dict(x=1.5, y=-1.4, z=0.9))),
                margin=dict(l=0, r=0, t=10, b=0),
            )
            st.plotly_chart(fig_s, width="stretch")

with tab_anom:
    st.subheader("Injected anomaly events — spiked COGS / opex / usage variance")
    af = fact[
        (fact["date_id"] >= start) & (fact["date_id"] <= end)
        & fact["company_id"].isin(sel_companies or all_companies)
        & fact["cost_center_id"].isin(sel_cc or all_cc)
    ]
    anoms = af[af["anomaly_flag"]]
    st.metric("Anomaly rows in window (ignores the anomalies-only toggle)",
              f"{len(anoms):,}", delta=f"{len(af):,} rows scanned")
    if not anoms.empty:
        anoms = anoms.assign(size=np.clip(anoms["usage_var"].abs(), 50, None))
        fig_an = px.scatter(
            anoms, x="revenue", y="cogs", color="company_id", size="size",
            size_max=16, hover_data=["date_id", "cost_center_id", "product_id", "opex"],
            labels={"revenue": "Revenue ($)", "cogs": "COGS ($)"},
            template="plotly_dark", title="Anomaly rows: revenue vs COGS (bubble = usage variance)",
        )
        fig_an.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_an, width="stretch")
        by_month = anoms.groupby("month_start").size().reset_index(name="events")
        fig_b = px.bar(by_month, x="month_start", y="events",
                       labels={"month_start": "Month", "events": "Anomaly events"},
                       template="plotly_dark", title="Anomaly events by month")
        fig_b.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_b, width="stretch")
        st.dataframe(
            anoms.sort_values("date_id")[
                ["date_id", "company_id", "cost_center_id", "product_id",
                 "revenue", "cogs", "opex", "usage_var"]
            ].head(50),
            width="stretch",
        )

with tab_agents:
    st.subheader("The agent workflow, run live on the filtered data")
    if f.empty:
        st.info("No rows in the current filter.")
    else:
        # Data Retrieval Agent — KPI by quarter (same rollup as its SQL)
        kpi = (
            f.groupby(["quarter_start", "quarter_label"], as_index=False)
            .agg(revenue=("revenue", "sum"), cogs=("cogs", "sum"), opex=("opex", "sum"),
                 total_variance=("total_variance", "sum"),
                 anomaly_events=("anomaly_flag", "sum"))
            .sort_values("quarter_start")
        )
        st.markdown("**1 · Data Retrieval Agent — KPI by quarter**")
        st.dataframe(kpi, width="stretch")

        # Anomaly Agent — flag quarters above 1.6x median total variance
        median_var = float(kpi["total_variance"].median()) if len(kpi) else 0.0
        flagged = kpi[kpi["total_variance"] > 1.6 * median_var]
        st.markdown("**2 · Anomaly Agent — variance flagging (threshold 1.6 × median)**")
        if len(flagged):
            st.warning(
                f"Flagged quarters: {', '.join(flagged['quarter_label'])} "
                f"(median total variance {_money(median_var)})"
            )
        else:
            st.success(f"No quarters above 1.6 × median variance ({_money(median_var)}).")

        # Root Cause Agent — QoQ cost delta for the latest quarter + top drivers
        st.markdown("**3 · Root Cause Agent — QoQ cost delta, latest quarter**")
        quarters = sorted(f["quarter_start"].unique())
        if len(quarters) >= 2:
            cur_q, prev_q = quarters[-1], quarters[-2]
            cur = f[f["quarter_start"] == cur_q]
            prev = f[f["quarter_start"] == prev_q]
            cur_cost, prev_cost = float(cur["cost"].sum()), float(prev["cost"].sum())
            delta = cur_cost - prev_cost
            pct = delta / prev_cost * 100 if prev_cost else 0.0
            st.write(
                f"{pd.Timestamp(cur_q):%Y-%m-%d} cost {_money(cur_cost)} vs "
                f"{pd.Timestamp(prev_q):%Y-%m-%d} {_money(prev_cost)} — "
                f"Δ {_money(delta)} ({pct:+.2f}%)"
            )
            drivers = (
                cur.groupby(["cost_center_id", "product_id"], as_index=False)["cost"].sum()
                .merge(
                    prev.groupby(["cost_center_id", "product_id"], as_index=False)["cost"].sum(),
                    on=["cost_center_id", "product_id"], suffixes=("_cur", "_prev"), how="left",
                )
            )
            drivers["delta_cost"] = drivers["cost_cur"] - drivers["cost_prev"].fillna(0)
            st.dataframe(drivers.sort_values("delta_cost", ascending=False).head(10),
                         width="stretch")

            # Stats Validation Agent — Welch t-test on daily costs (normal-approx p)
            cur_daily = cur.groupby("date_id")["cost"].sum().to_numpy()
            prev_daily = prev.groupby("date_id")["cost"].sum().to_numpy()
            st.markdown("**4 · Stats Validation Agent — Welch t-test on daily costs**")
            if len(cur_daily) > 1 and len(prev_daily) > 1:
                m1, m2 = cur_daily.mean(), prev_daily.mean()
                v1, v2 = cur_daily.var(ddof=1), prev_daily.var(ddof=1)
                n1, n2 = len(cur_daily), len(prev_daily)
                t_stat = (m1 - m2) / math.sqrt(v1 / n1 + v2 / n2)
                p_val = math.erfc(abs(t_stat) / math.sqrt(2))
                st.write(
                    f"t = {t_stat:.2f}, p ≈ {p_val:.4f} — QoQ cost difference is "
                    f"{'statistically significant' if p_val < 0.05 else 'not statistically significant'} "
                    f"(α = 0.05, Welch t with normal-approximation p-value)."
                )

            # Explanation Agent — executive narrative
            st.markdown("**5 · Explanation Agent — executive summary**")
            top = drivers.sort_values("delta_cost", ascending=False).iloc[0]
            st.info(
                f"Quarter starting {pd.Timestamp(cur_q):%Y-%m-%d} cost {_money(cur_cost)} vs "
                f"{_money(prev_cost)} in the prior quarter (Δ {_money(delta)}, {pct:+.2f}%). "
                f"Top driver: {top['cost_center_id']}/{top['product_id']} "
                f"(Δ {_money(float(top['delta_cost']))}). "
                f"{len(flagged)} quarter(s) flagged by the Anomaly Agent in this window. "
                "Recommended: drill into the top cost-center/product pairs, separate one-off "
                "anomalies from structural baseline shifts, and alert on QoQ cost deltas."
            )
        else:
            st.info("Select at least two quarters of data for the QoQ agents.")
