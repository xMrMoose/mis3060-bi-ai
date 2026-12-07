"""Shared page helpers: the active sidebar selection, empty states, insight titles and Plotly charts.

The Streamlit code lives here so that `metrics.py` stays free of it. Every number shown comes from
`metrics.py`; this file only words and draws it.
"""

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat.metrics import aum_by_month, money, pct

# One accent (Market Change blue, as in Assignment 7); everything else is gray.
ACCENT = "#1F5FA8"
GREY = "#7A8591"
LIGHT = "#C9CED4"
PLOTLY_CONFIG = {"displayModeBar": False}


def money_m(value):
    """Bar labels in one unit ($M) per chart, so $1,572.5M and $393.1M compare at a glance."""
    return money(value, 1e6, "M", 1)

MARKET_CHANGE_CAVEAT = (
    "**Caveat:** Market Change = AUM change − net flows. It is everything net new money doesn't explain: "
    "investment performance, plus fees and other cash effects (such as fee debits). It is not a pure "
    "investment return."
)


def _join(names):
    """'A', 'A and B', or 'A, B and C'."""
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


@dataclass(frozen=True)
class Selection:
    """The shared sidebar filters, as chosen on any page."""

    year: int
    tiers: tuple
    regions: tuple
    all_tiers: tuple
    all_regions: tuple

    @property
    def all_tiers_chosen(self):
        """True when every client tier is selected."""
        return set(self.tiers) == set(self.all_tiers)

    @property
    def all_regions_chosen(self):
        """True when every region is selected."""
        return set(self.regions) == set(self.all_regions)

    @property
    def caption(self):
        """The active-filter line shown at the top of every page."""
        tiers = "all" if self.all_tiers_chosen else ", ".join(self.tiers) or "none"
        regions = "all" if self.all_regions_chosen else ", ".join(self.regions) or "none"
        return f"Showing **{self.year}** · Client tiers: **{tiers}** · Regions: **{regions}**"

    @property
    def scope(self):
        """Who the numbers cover, for titles: 'the firm', 'UHNW clients', 'UHNW clients in the Northeast'."""
        if self.all_tiers_chosen and self.all_regions_chosen:
            return "the firm"
        who = "all clients" if self.all_tiers_chosen else f"{_join(self.tiers)} clients"
        if self.all_regions_chosen:
            return who
        where = f"the {self.regions[0]}" if len(self.regions) == 1 else f"{len(self.regions)} regions"
        return f"{who} in {where}"

    def apply(self, df):
        """Rows of df in the selected tiers and regions (all years kept, for prior-year comparisons)."""
        return df[df["client_tier"].isin(self.tiers) & df["region"].isin(self.regions)]


def selection():
    """Read the shared sidebar filters, show the active-filter caption, and stop on an empty filter."""
    monthly = st.session_state["monthly"]
    sel = Selection(
        year=st.session_state["year"],
        tiers=tuple(st.session_state["tiers"]),
        regions=tuple(st.session_state["regions"]),
        all_tiers=tuple(sorted(monthly["client_tier"].unique())),
        all_regions=tuple(sorted(monthly["region"].unique())),
    )
    st.caption(sel.caption)
    if not sel.tiers:
        stop("No client tier is selected. Pick at least one in the sidebar.")
    if not sel.regions:
        stop("No region is selected. Pick at least one in the sidebar.")
    return sel


def stop(message):
    """Empty state: show a warning and end the page here, never a traceback or an empty chart."""
    st.warning(message, icon=":material/filter_alt_off:")
    st.stop()


def chart_title(text):
    """An insight title above a chart: the finding in words."""
    st.markdown(f"##### {text}")


# ---- Insight titles ------------------------------------------------------------------------------

def headline(g, year, scope):
    """The Growth Overview headline: the Assignment 7 `[Page1 Title]` logic, same three branches."""
    change = g["aum_change"]
    if pd.isna(change):
        return (f"{year} is the first year in the data, so there is no prior year to split "
                f"growth into new money and markets")
    flows, market = g["net_flows"], g["market_change"]
    # Shares are shown only for a gain both parts added to. A share of a gain one part pulled
    # against reads as nonsense (e.g. "net flows were 9112% of the gain"), so use dollars then.
    if change > 0 and flows >= 0 and market >= 0:
        if g["market_change_share"] >= 0.5:
            return (f"Markets, not new money, drove {year} growth for {scope}: market change was "
                    f"{g['market_change_share']:.0%} of the {money(change)} AUM gain")
        return (f"New money drove {year} growth for {scope}: net flows were "
                f"{g['net_flows_share']:.0%} of the {money(change)} AUM gain")
    if change > 0 and market < 0:
        return (f"New money drove {year} growth for {scope}: net flows of {money(flows)} "
                f"outweighed market change of {money(market)}")
    if change > 0:
        return (f"Markets drove {year} growth for {scope}: market change of {money(market)} "
                f"outweighed net outflows of {money(flows)}")
    if change == 0:
        return f"AUM was flat for {scope} in {year}"
    if market < 0 and flows < 0:
        return (f"AUM fell {money(-change)} for {scope} in {year}: both markets ({money(market)}) "
                f"and net flows ({money(flows)}) took money off")
    if market < 0:
        return (f"AUM fell {money(-change)} for {scope} in {year}: market change of "
                f"{money(market)} outweighed net flows of {money(flows)}")
    return (f"AUM fell {money(-change)} for {scope} in {year}: net outflows of {money(flows)} "
            f"outweighed market change of {money(market)}")


def _times(ratio):
    """'26x' for large ratios, '1.4x' below 10, so a ratio near 1 never reads as '1x'."""
    return f"{ratio:.0f}x" if ratio >= 10 else f"{ratio:.1f}x"


def bridge_title(g, year):
    """Title for the flows-vs-market bridge, e.g. 'Market change was 26x net flows in 2024'."""
    flows, market = g["net_flows"], g["market_change"]
    if flows > 0 and market > 0:
        if max(market, flows) / min(market, flows) < 1.1:
            return (f"Market change ({money(market)}) and net flows ({money(flows)}) were about "
                    f"equal in {year}")
        if market >= flows:
            return f"Market change was {_times(market / flows)} net flows in {year}"
        return f"Net flows were {_times(flows / market)} market change in {year}"
    if market < 0:
        return (f"Markets took {money(-market)} off AUM in {year}, while net flows "
                f"{'added' if flows >= 0 else 'removed'} {money(abs(flows))}")
    return f"Net flows were {money(flows)} and market change {money(market)} in {year}"


def segment_title(split, by):
    """Title for a tier or region chart: who drove market change and who brought the most new money."""
    if len(split) == 1:
        row = split.iloc[0]
        return (f"{row[by]}: {money(row['market_change'])} market change, "
                f"{money(row['net_flows'])} net flows")
    label = by.replace("client_", "").replace("_", " ")
    market = split["market_change"]
    if (market >= 0).all() and market.sum() > 0:
        # A share of the total only makes sense when no segment pulls the total down.
        lead = split.loc[market.idxmax()]
        first = f"{lead[by]} drove {lead['market_change'] / market.sum():.0%} of market change"
    elif (market > 0).any():
        lead = split.loc[market.idxmax()]
        first = f"{lead[by]} led market change ({money(lead['market_change'])})"
    else:
        lead = split.loc[market.idxmin()]
        first = f"{lead[by]} lost the most to markets ({money(lead['market_change'])})"

    top_flows = split.loc[split["net_flows"].idxmax()]
    if top_flows["net_flows"] <= 0:
        return f"{first}; net flows were negative in every {label}"
    if top_flows[by] == lead[by]:
        return f"{first} and brought in the most new money ({money(top_flows['net_flows'])})"
    return f"{first}; {top_flows[by]} brought in the most new money ({money(top_flows['net_flows'])})"


def trend_title(g, trend, year, scope):
    """Title for the AUM trend, e.g. 'UHNW clients' AUM rose $1.58B in 2024: $1.57B from markets, $8.1M net flows'."""
    change = g["aum_change"]
    if pd.isna(change):
        first, last = trend["ending_aum"].iloc[0], trend["ending_aum"].iloc[-1]
        return f"AUM for {scope} went from {money(first)} in January {year} to {money(last)} in December"
    verb = "rose" if change >= 0 else "fell"
    return (f"AUM for {scope} {verb} {money(abs(change))} in {year}: {money(g['market_change'])} "
            f"from markets, {money(g['net_flows'])} net flows")


# ---- Charts --------------------------------------------------------------------------------------

def _style(fig, height):
    """Shared layout: compact margins, legend on top, no chart title (the insight title sits above)."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None),
        hoverlabel=dict(align="left"),
    )
    return fig


def bridge_chart(g, year):
    """Flows-vs-market bridge from $0: Net flows, then Market change on top of it, then the total AUM change."""
    # Bars with a `base` rather than go.Waterfall, because go.Waterfall colors bars only by direction
    # (up/down/total). Here Net flows stays gray and Market change keeps the one accent color, as in A7.
    flows, market, change = g["net_flows"], g["market_change"], g["aum_change"]
    labels = ["Net flows", "Market change", f"AUM change {year}"]
    bases = [0, flows, 0]
    values = [flows, market, change]
    fig = go.Figure(go.Bar(
        x=labels,
        y=[v / 1e6 for v in values],
        base=[b / 1e6 for b in bases],
        marker_color=[GREY, ACCENT, LIGHT],
        text=[money_m(v) for v in values],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x}: %{text}<extra></extra>",
    ))
    # Dotted connector from the top of Net flows to the start of Market change.
    fig.add_shape(type="line", x0=0.4, x1=0.6, y0=flows / 1e6, y1=flows / 1e6,
                  line=dict(color=GREY, dash="dot", width=1))
    fig.update_yaxes(tickprefix="$", ticksuffix="M", tickformat=",.0f", zeroline=True,
                     zerolinecolor=GREY, rangemode="tozero")
    fig.update_layout(showlegend=False)
    alt = (f"Bridge chart for {year}: net flows {money(flows)}, plus market change {money(market)}, "
           f"equals an AUM change of {money(change)}.")
    return _style(fig, 380), alt


def segment_chart(split, by):
    """Horizontal grouped bars from zero: Net flows (gray) and Market change (accent) per segment, sorted by market change."""
    data = split.sort_values("market_change")  # Plotly draws the first row at the bottom: largest ends on top
    hover = ("<b>%{y}</b><br>%{fullData.name}: %{text}<br>"
             "Organic growth: %{customdata[0]}<br>AUM YoY: %{customdata[1]}<extra></extra>")
    custom = list(zip([pct(v) for v in data["organic_growth_rate"]], [pct(v) for v in data["aum_yoy_pct"]]))
    fig = go.Figure()
    for column, name, color in [("net_flows", "Net flows", GREY), ("market_change", "Market change", ACCENT)]:
        fig.add_bar(
            y=data[by], x=data[column] / 1e6, name=name, orientation="h", marker_color=color,
            text=[money_m(v) for v in data[column]], textposition="outside", cliponaxis=False,
            customdata=custom, hovertemplate=hover,
        )
    low = min(0, data["market_change"].min(), data["net_flows"].min()) / 1e6
    high = max(0, data["market_change"].max(), data["net_flows"].max()) / 1e6
    pad = (high - low) * 0.18  # room for the outside labels
    fig.update_xaxes(tickprefix="$", ticksuffix="M", tickformat=",.0f", zeroline=True, zerolinecolor=GREY,
                     range=[low - (pad if low < 0 else 0), high + pad])
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05)
    parts = "; ".join(f"{r[by]}: market change {money(r['market_change'])}, net flows {money(r['net_flows'])}"
                      for _, r in data.iloc[::-1].iterrows())
    alt = f"Bar chart of net flows and market change by {by.replace('_', ' ')}. {parts}."
    return _style(fig, 110 + 70 * len(data)), alt


def trend_chart(df, year):
    """Monthly Ending AUM from December of the prior year to December of `year` (13 points; 12 for the first year)."""
    months = aum_by_month(df)
    start = pd.Timestamp(year=year - 1, month=12, day=1)
    trend = months[(months["month"] >= start) & (months["month"].dt.year <= year)].reset_index(drop=True)
    fig = go.Figure(go.Scatter(
        x=trend["month"], y=trend["ending_aum"] / 1e9, mode="lines+markers",
        line=dict(color=ACCENT, width=2.5), marker=dict(size=6),
        text=[money(v) for v in trend["ending_aum"]],
        hovertemplate="%{x|%b %Y}: %{text}<extra></extra>",
    ))
    last = trend.iloc[-1]
    fig.add_annotation(x=last["month"], y=last["ending_aum"] / 1e9, text=money(last["ending_aum"]),
                       showarrow=False, xanchor="left", xshift=8, font=dict(color=ACCENT))
    fig.update_yaxes(tickprefix="$", ticksuffix="B", tickformat=",.2f")
    # Ticks on every other month, counted back from the last one, so both ends are labeled and the
    # axis never shows a month past the data (e.g. a stray "Jan 2025").
    fig.update_xaxes(tickvals=trend["month"].iloc[::-2], tickformat="%b %Y")
    first = trend.iloc[0]
    alt = (f"Line chart of month-end AUM from {first['month']:%B %Y} ({money(first['ending_aum'])}) "
           f"to {last['month']:%B %Y} ({money(last['ending_aum'])}).")
    return _style(fig, 380), alt, trend


def return_chart(rows, benchmark):
    """One client's YTD return vs. its benchmark's YTD return, month by month; suspect months marked."""
    fig = go.Figure()
    fig.add_scatter(x=rows["month"], y=rows["benchmark_return_ytd"], name=f"Benchmark: {benchmark}",
                    mode="lines", line=dict(color=GREY, width=2, dash="dash"),
                    hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>Benchmark</extra>")
    fig.add_scatter(x=rows["month"], y=rows["return_ytd"], name="Client", mode="lines+markers",
                    line=dict(color=ACCENT, width=2.5), marker=dict(size=6),
                    hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>Client</extra>")
    suspect = rows[rows["is_return_suspect"] == 1]
    if not suspect.empty:
        fig.add_scatter(x=suspect["month"], y=suspect["return_ytd"], name="Suspect return", mode="markers",
                        marker=dict(symbol="x", size=11, color="#1F2933"),  # dark text color: keeps one accent
                        hovertemplate="%{x|%b %Y}: %{y:.2%} (flagged suspect)<extra></extra>")
    fig.update_yaxes(tickformat=".0%", zeroline=True, zerolinecolor=GREY)
    fig.update_xaxes(tickformat="%b", dtick="M1")
    return _style(fig, 360)
