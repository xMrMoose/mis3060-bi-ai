"""Growth Overview: the Assignment 7 Growth Drivers page. Did growth come from markets or new money, and who drove it?"""

import pandas as pd
import streamlit as st

from wildcat import ui
from wildcat.metrics import growth_split, growth_split_by, money, pct

st.title("Growth Overview")
sel = ui.selection()
monthly = sel.apply(st.session_state["monthly"])
year = sel.year

if monthly[monthly["year"] == year].empty:
    ui.stop(f"No data for {year} with these filters. Widen the client tier or region selection.")

g = growth_split(monthly, year)
first_year = pd.isna(g["aum_change"])  # the first year (2020) has no prior December


def share_text(share):
    """Card subtitle: the part's share of the AUM change. Shown only for a gain both parts added to."""
    if first_year:
        return None
    if g["aum_change"] > 0 and 0 <= g["net_flows_share"] <= 1 and 0 <= g["market_change_share"] <= 1:
        return f"{pct(share, 1)} of the year's AUM change"
    # A share of a fall, or of a gain one part pulled against, reads backwards (e.g. "110.8%"): show the change.
    return f"Part of a {money(g['aum_change'])} AUM change"



st.subheader(ui.headline(g, year, sel.scope))
st.caption(ui.MARKET_CHANGE_CAVEAT)

# ---- KPI cards (Assignment 7 P1-5 to P1-8) ----
c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Ending AUM", money(g["ending_aum"]),
    delta=None if first_year else pct(g["aum_yoy_pct"]),
    delta_description=None if first_year else f"vs Dec {year - 1} ({money(g['ending_aum_ly'])})",
    delta_color="off",  # gray arrow: the page keeps one accent color
    help=f"Sum of AUM on the December {year} snapshot. A balance: never added across months.",
    border=True,
)
c2.metric(
    "Net Flows", money(g["net_flows"]),
    delta=share_text(g["net_flows_share"]),
    delta_color="off", delta_arrow="off",
    help="Deposits minus withdrawals over the year.",
    border=True,
)
c3.metric(
    "Market Change", money(g["market_change"]),
    delta=share_text(g["market_change_share"]),
    delta_color="off", delta_arrow="off",
    help="(Ending AUM − Ending AUM LY) − Net Flows. See the caveat above.",
    border=True,
)
c4.metric(
    "Organic Growth Rate", pct(g["organic_growth_rate"]),
    delta=None if first_year else f"Net flows ÷ Dec {year - 1} AUM",
    delta_color="off", delta_arrow="off",
    help="Net Flows ÷ Ending AUM LY: growth from client decisions alone, without market moves.",
    border=True,
)

if first_year:
    st.info(
        f"{year} is the first year in the data, so Ending AUM LY, AUM YoY %, Market Change and Organic "
        f"Growth have no value (n/a, not zero). Pick 2021 or later to see where growth came from. "
        f"The AUM trend below still shows {year}.",
        icon=":material/info:",
    )

# ---- Flows vs. market bridge (P1-9) and the AUM trend (added) ----
left, right = st.columns(2)
if not first_year:
    with left:
        fig, alt = ui.bridge_chart(g, year)
        ui.chart_title(ui.bridge_title(g, year))
        st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG, alt=alt)

with right if not first_year else left:
    fig, alt, trend = ui.trend_chart(monthly, year)
    ui.chart_title(ui.trend_title(g, trend, year, sel.scope))
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG, alt=alt)

# ---- The same split by client tier (P1-10) and by region (P1-11) ----
if not first_year:
    left, right = st.columns(2)
    for column, by, label in [(left, "client_tier", "client tier"), (right, "region", "region")]:
        with column:
            split = growth_split_by(monthly, year, by)
            fig, alt = ui.segment_chart(split, by)
            ui.chart_title(ui.segment_title(split, by))
            st.caption(f"By {label}, sorted by market change. Hover a bar for organic growth and AUM YoY %.")
            st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG, alt=alt)
