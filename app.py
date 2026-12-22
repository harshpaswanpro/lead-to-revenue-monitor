"""Dashboard. Start it with: streamlit run app.py"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from leadfunnel.analysis import explain_change
from leadfunnel.config import load_config
from leadfunnel.pipeline import build
from leadfunnel.report import collect, month_groups

BLUE, GREY, RED = "#2a78d6", "#b9b8b2", "#c93434"
st.set_page_config(page_title="Lead-to-revenue monitor", layout="wide")


@st.cache_resource
def load():
    cfg = load_config(Path(__file__).with_name("config.yml"))
    con, checks = build(cfg)
    leads = con.execute("select * from mart_leads where in_scope").df()
    return con, checks, collect(con, cfg), leads


con, checks, reports, leads = load()
st.title("Lead-to-revenue monitor")
st.caption("Real, anonymised leads from Olist, a Brazilian online marketplace. January to May 2018. "
           "Won means closed within 90 days. Revenue is in Brazilian reais, up to 31 August 2018.")

sources = st.multiselect("Lead source", sorted(leads["source"].unique()), placeholder="All sources")
view = leads[leads["source"].isin(sources)] if sources else leads
won = view[view["won"]]
sold = won["first_sale_date"].notna().sum()
tiles = st.columns(5)
tiles[0].metric("Leads", f"{len(view):,}")
tiles[1].metric("Deals won", f"{len(won):,}")
tiles[2].metric("Conversion", f"{len(won) / len(view):.1%}")
tiles[3].metric("Deals that sold", f"{sold / len(won):.0%}" if len(won) else "n/a")
tiles[4].metric("Revenue", f"{won['revenue_total'].sum():,.0f}")

alerts_tab, source_tab, change_tab, data_tab = st.tabs(
    ["Weekly alerts", "Sources", "What changed", "Data checks"])

with alerts_tab:
    st.caption("All sources together. The source filter does not apply here.")
    a = reports["weekly_alerts"].assign(lead_week=lambda d: pd.to_datetime(d["lead_week"]))
    base = alt.Chart(a).encode(
        x=alt.X("lead_week:T", title="Week of first contact", axis=alt.Axis(format="%b", tickCount="month")))
    y = alt.Y("conversion:Q", title="Won within 30 days", axis=alt.Axis(format="%"))
    tip = [alt.Tooltip("lead_week:T", title="Week"), alt.Tooltip("leads:Q", title="Leads"),
           alt.Tooltip("conversion:Q", title="Actual", format=".1%"),
           alt.Tooltip("expected:Q", title="Expected", format=".1%"), alt.Tooltip("status:N", title="Status")]
    st.altair_chart(
        base.mark_line(color=GREY, strokeDash=[5, 4]).encode(y="expected:Q")
        + base.mark_line(color=BLUE).encode(y=y)
        + base.mark_circle(size=90, opacity=1).encode(y=y, tooltip=tip, color=alt.condition(
            "datum.status == 'low'", alt.value(RED), alt.value(BLUE))))
    st.markdown("The dashed line is what earlier weeks predict. **Red weeks are lower than chance would explain.**")
    st.dataframe(a[a["status"].isin(["low", "high"])][["lead_week", "leads", "conversion", "expected", "status"]],
                 hide_index=True, column_config={
                     "lead_week": st.column_config.DateColumn("Week"),
                     "conversion": st.column_config.NumberColumn("Actual", format="percent"),
                     "expected": st.column_config.NumberColumn("Expected", format="percent")})

with source_tab:
    left, right = st.columns(2)
    s = reports["by_source"].query("leads >= 100")
    s = s[s["source"].isin(sources)] if sources else s
    order = alt.Y("source:N", title=None, sort=list(s.sort_values("conversion", ascending=False)["source"]))
    left.subheader("Conversion, with 95% range")
    left.altair_chart(
        alt.Chart(s).mark_rule(color=GREY, strokeWidth=3).encode(
            y=order, x=alt.X("low:Q", title="Won within 90 days", axis=alt.Axis(format="%")), x2="high:Q")
        + alt.Chart(s).mark_circle(color=BLUE, size=110, opacity=1).encode(
            y=order, x="conversion:Q", tooltip=["source", "leads", "won", alt.Tooltip("conversion:Q", format=".1%")]))
    t = reports["source_without_top_seller"]
    t = t[t["source"].isin(sources)] if sources else t
    right.subheader("Revenue per lead")
    right.dataframe(t, hide_index=True, column_config={
        "source": "Source",
        "revenue_per_lead": st.column_config.NumberColumn("All sellers", format="%.0f"),
        "without_top_seller": st.column_config.NumberColumn("Without the largest seller", format="%.0f")})
    right.caption("One seller brings 17.5% of all revenue and has no recorded source. "
                  "It alone makes 'unknown' look twice as valuable as search.")

with change_tab:
    months = list(reports["by_month"]["lead_month"])
    names = {m: f"{pd.Timestamp(m):%B %Y}" for m in months}
    c1, c2, c3 = st.columns(3)
    before = c1.selectbox("Compare", months, index=len(months) - 2, format_func=names.get)
    after = c2.selectbox("With", months, index=len(months) - 1, format_func=names.get)
    key = c3.selectbox("Split by", ["source", "landing_page"], format_func=lambda k: k.replace("_", " "))
    d = explain_change(month_groups(con, before, key), month_groups(con, after, key), key)
    m1, m2, m3 = st.columns(3)
    m1.metric("Total change", f"{d['total'].sum() * 100:+.1f} points")
    m2.metric("From lead mix", f"{d['mix'].sum() * 100:+.1f} points")
    m3.metric("From how each group converts", f"{d['rate'].sum() * 100:+.1f} points")
    st.altair_chart(alt.Chart(d.head(8)).mark_bar(color=BLUE).encode(
        y=alt.Y(f"{key}:N", sort="x", title=None, axis=alt.Axis(labelLimit=180)),
        x=alt.X("total:Q", title="Effect on overall conversion", axis=alt.Axis(format="+.1%")),
        tooltip=[key, "leads_before", "leads_after", alt.Tooltip("rate_before:Q", format=".1%"),
                 alt.Tooltip("rate_after:Q", format=".1%")]))

with data_tab:
    st.dataframe(pd.DataFrame([c.as_dict() for c in checks]), hide_index=True)
    st.download_button("Download the leads table (CSV)", view.to_csv(index=False), "leads.csv", "text/csv")
