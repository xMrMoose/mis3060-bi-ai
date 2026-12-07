"""Wildcat Capital KPI Overview: a Streamlit dashboard page for managers."""

import base64
from pathlib import Path

import plotly.express as px
import streamlit as st

from wildcat_data import (
    aum_by_month,
    build_monthly,
    fees_by_tier,
    kpi_summary,
    load_tables,
    top_advisors,
)

BLUE = "#118DFF"
GREY = "#C8C8C8"

st.set_page_config(page_title="Wildcat Capital — KPI Overview", layout="wide")


@st.cache_data
def get_monthly():
    """Read the CSVs and build the monthly table once; later reruns reuse the result."""
    return build_monthly(load_tables())


monthly = get_monthly()

# ---- Sidebar filters -------------------------------------------------------
all_years = sorted(monthly["year"].unique())
all_tiers = sorted(monthly["client_tier"].unique())
all_regions = sorted(monthly["region"].unique())

st.sidebar.header("Filters")
year = st.sidebar.selectbox("Year", all_years, index=len(all_years) - 1)
tiers = st.sidebar.multiselect("Client tier", all_tiers, default=all_tiers)
regions = st.sidebar.multiselect("Region", all_regions, default=all_regions)

# ---- A little dancing guy, just for fun ----------------------------------------
# The figure and its dance live in dancer.svg, next to this file. It is shown as an
# image (an <img> with the file packed into a data: link), because Streamlit removes
# <svg> drawings placed straight into the page; the animation inside the image still plays.
dancer_svg = (Path(__file__).parent / "dancer.svg").read_bytes()
dancer_src = "data:image/svg+xml;base64," + base64.b64encode(dancer_svg).decode()
st.sidebar.html(
    f'<div style="text-align: center; margin-top: 2rem;">'
    f'<img src="{dancer_src}" width="96" height="128" alt="A little figure dancing"></div>'
)

# ---- Apply the filters: the ONE place filtering happens ---------------------
# Keeps every year, so the trend chart can show history and the cards can
# compare with the year before. Everything below reads `filtered`.
filtered = monthly[monthly["client_tier"].isin(tiers) & monthly["region"].isin(regions)]


def describe(chosen, every):
    """'All' when everything is picked, 'None' when nothing is, otherwise the picked names."""
    if not chosen:
        return "None"
    return "All" if len(chosen) == len(every) else ", ".join(chosen)


st.title("Wildcat Capital — KPI Overview")
st.caption(
    f"Filters: Year {year} · Client tier: {describe(tiers, all_tiers)} · "
    f"Region: {describe(regions, all_regions)}"
)

kpis = kpi_summary(filtered, year)
if kpis is None:
    st.warning(
        "No data matches these filters. Pick at least one client tier and one region "
        "in the sidebar."
    )
    st.stop()


def change_text(kpi):
    """Text shown under a card, e.g. '+19.6% vs 2023', or nothing if there is no prior year."""
    if kpi["pct_change"] is None:
        return None
    return f"{kpi['pct_change']:+.1%} vs {year - 1}"


def money(value, scale, unit, decimals):
    """Dollar text with the minus sign in front: money(-512000, 1e6, 'M', 1) -> '-$0.5M'."""
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value) / scale:,.{decimals}f}{unit}"


if year == all_years[0]:
    compare_note = f"{year} is the first year in the data, so there is no % change."
else:
    compare_note = f"Cards compare {year} with {year - 1}."
st.caption(f"Ending AUM is the December {year} balance. {compare_note}")

col1, col2, col3, col4 = st.columns(4)

with col1:
    aum = kpis["ending_aum"]
    st.metric("Ending AUM", money(aum["value"], 1e9, "B", 2), change_text(aum), border=True)

with col2:
    fees = kpis["total_fees"]
    st.metric("Total Fees", money(fees["value"], 1e6, "M", 1), change_text(fees), border=True)

with col3:
    flows = kpis["net_flows"]
    st.metric("Net Flows", money(flows["value"], 1e6, "M", 1), change_text(flows), border=True)

with col4:
    rate = kpis["fee_rate_bps"]
    st.metric("Effective Fee Rate", f"{rate['value']:.1f} bps", border=True)

trend_tab, tier_tab, advisor_tab = st.tabs(["Trend", "Fees by tier", "Top advisors"])

# ---- Tab 1: Trend ------------------------------------------------------------
with trend_tab:
    aum_trend = aum_by_month(filtered)
    fig = px.line(
        x=aum_trend["month"],
        y=aum_trend["ending_aum"] / 1e9,
        markers=True,
        title="Ending AUM by Month",
        labels={"x": "Month", "y": "Ending AUM ($ billions)"},
    )
    fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="B")
    fig.update_traces(hovertemplate="%{x|%b %Y}<br>Ending AUM: $%{y:.2f}B<extra></extra>")
    st.plotly_chart(fig, width="stretch")

# ---- Tab 2: Fees by tier -----------------------------------------------------
with tier_tab:
    tier_fees = fees_by_tier(filtered, year)
    top_tier = tier_fees["client_tier"].iloc[0]
    bar_colors = [BLUE if tier == top_tier else GREY for tier in tier_fees["client_tier"]]

    fig = px.bar(
        tier_fees,
        x="fees",
        y="client_tier",
        orientation="h",
        title=f"{top_tier} generates the most fees in {year}",
        labels={"fees": "Total fees", "client_tier": "Client tier"},
    )
    fig.update_traces(
        marker_color=bar_colors,
        hovertemplate="%{y}<br>Fees: $%{x:,.0f}<extra></extra>",
    )
    fig.update_yaxes(categoryorder="total ascending")
    fig.update_xaxes(tickprefix="$", tickformat="~s")
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

# ---- Tab 3: Top advisors -----------------------------------------------------
with advisor_tab:
    advisors = top_advisors(filtered, year)

    fig = px.bar(
        advisors,
        x="fees",
        y="advisor",
        orientation="h",
        title=f"Top {len(advisors)} advisors by fees in {year}",
        labels={"fees": "Total fees", "advisor": "Advisor"},
    )
    fig.update_traces(marker_color=BLUE, hovertemplate="%{y}<br>Fees: $%{x:,.0f}<extra></extra>")
    fig.update_yaxes(categoryorder="total ascending")
    fig.update_xaxes(tickprefix="$", tickformat="~s")
    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        advisors,
        hide_index=True,
        column_config={
            "advisor": st.column_config.TextColumn("Advisor"),
            "region": st.column_config.TextColumn("Region"),
            "fees": st.column_config.NumberColumn("Fees", format="dollar"),
            "fee_rate_bps": st.column_config.NumberColumn("Fee rate (bps)", format="%.1f"),
        },
    )
    st.download_button(
        "Download table as CSV",
        data=advisors.to_csv(index=False),
        file_name=f"top_advisors_{year}.csv",
        mime="text/csv",
    )
