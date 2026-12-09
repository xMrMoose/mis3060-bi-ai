"""Final Trades 2025 scorecard: would following CNBC Halftime Report picks have beaten SPY?"""
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import market as m

st.set_page_config(page_title="Final Trades 2025 Scorecard", layout="wide")

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#8a8a8a"   # picks / SPY / reference lines
DISCLAIMER = "Educational analysis, not investment advice."

LABELS = {
    "mention_id": "ID", "episode_date": "Episode", "guest": "Analyst", "ticker": "Ticker", "company": "Company",
    "entry_date": "Bought", "exit_date": "Sold", "trading_days": "Trading days", "months": "Months",
    "return": "Return", "spy_return": "SPY return", "excess": "Excess vs SPY", "pnl": "P&L ($1,000 each)",
    "beat_spy": "Beat SPY", "mentions": "Mentions", "avg_return": "Avg return", "avg_spy_return": "Avg SPY return",
    "avg_excess": "Avg excess vs SPY", "hit_rate": "Share beat SPY", "analyst": "Analyst",
}
PERCENT_COLS = {"return", "spy_return", "excess", "avg_return", "avg_spy_return", "avg_excess", "hit_rate"}


@st.cache_data(ttl=6 * 60 * 60, show_spinner="Loading prices...")
def load_data(live: bool, end: str):
    """Trades plus prices for every picked ticker and SPY, remembered for 6 hours."""
    trades = m.load_trades()
    tickers = list(trades["ticker"]) + [m.BENCH]
    prices, source = m.get_prices(tickers, m.PRICE_START, end, live=live)
    return trades, prices, source


def money(x: float) -> str:
    """Dollars with the minus sign in front: -$1,041, not $-1,041."""
    return f"{'-' if x < 0 else ''}${abs(x):,.0f}"


def points(x: float) -> str:
    """A return difference as percentage points, e.g. 4.1 points."""
    return f"{abs(x) * 100:.1f} percentage points"


def show_table(df: pd.DataFrame, height="auto"):
    """A table with readable column names, percentages (one decimal) and dollars."""
    df = df.copy()                                     # change the display copy only, never the data
    config = {}
    for col in df.columns:
        label = LABELS.get(col, col)
        if col in PERCENT_COLS:
            df[col] = df[col] * 100                    # 0.166 -> 16.6, shown as "16.6%"
            config[col] = st.column_config.NumberColumn(label, format="%.1f%%")
        elif col == "pnl":
            config[col] = st.column_config.NumberColumn(label, format="dollar")
        elif col.endswith("_date"):
            config[col] = st.column_config.DateColumn(label, format="YYYY-MM-DD")
        else:
            config[col] = label
    st.dataframe(df, column_config=config, hide_index=True, height=height)


def stop_with(message: str):
    """Show a warning (and the disclaimer) instead of the rest of the page."""
    st.warning(message)
    st.info(DISCLAIMER)
    st.stop()


# ---------- Sidebar ----------
st.sidebar.header("Settings")
live = st.sidebar.toggle("Try live prices (Yahoo Finance)", value=False,
                         help="About 300 tickers: the download can take a minute. Falls back to the snapshot if it fails.")
horizon_label = st.sidebar.selectbox("Holding period", list(m.HORIZONS),
                                     index=list(m.HORIZONS).index("12 months (252 trading days)"))
horizon = m.HORIZONS[horizon_label]

# yfinance treats the end date as "up to but not including", so tomorrow includes today's close.
trades, prices, source = load_data(live, (date.today() + timedelta(days=1)).isoformat())

all_analysts = sorted(trades["guest"].unique())
analysts = st.sidebar.multiselect("Analysts to include", all_analysts, default=all_analysts)

# ---------- Title and data captions ----------
st.title("Final Trades 2025: would following the picks have beaten the market?")
last_price = prices["date"].max()
st.caption(f"Prices: {source} · last price date {last_price:%b %d, %Y} · "
           f"$1,000 per mention, bought at the close on the episode day, compared with SPY over the same dates.")

selected = trades[trades["guest"].isin(analysts)]
if selected.empty:
    stop_with("No analysts selected. Pick at least one in the sidebar.")

r = m.mention_returns(selected, prices, horizon)
s = m.summary(r)

skipped = len(selected) - len(r)
no_buy_price = len(selected) - len(m.mention_returns(selected, prices, 0))   # no price on the buy day
not_done = skipped - no_buy_price
reasons = []
if not_done:
    reasons.append(f"{not_done} have not reached the selling day by {last_price:%b %d, %Y} (or lack a price that day)")
if no_buy_price:
    reasons.append(f"{no_buy_price} have no price on the buy day")
st.caption(f"**{len(r)} of {len(selected)} mentions included** for {horizon_label.lower()}."
           + (f" Skipped: {'; '.join(reasons)}." if reasons else ""))

if r.empty:
    stop_with("No mentions have a result for these filters. Try a shorter holding period or more analysts.")

# ---------- KPI cards ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Mentions included", f"{s['mentions']:,}")
c2.metric("Average return", f"{s['avg_return']:.1%}", delta=f"{s['avg_excess']:+.1%} vs SPY")
c3.metric("Beat SPY", f"{s['hit_rate']:.0%}", help="Share of mentions whose return was higher than SPY's over the same dates")
c4.metric("Total P&L ($1,000 each)", money(s["pnl"]))

# ---------- Tabs ----------
tab_curve, tab_follow, tab_analysts, tab_mentions = st.tabs(
    ["Holding period", "Follow the picks", "Analysts", "Mentions"])

with tab_curve:
    curve = m.holding_curve(selected, prices)
    n_same = int(curve["mentions"].iloc[0])
    if n_same == 0:
        st.info("None of the selected mentions are 12 months old yet, so there is no holding-period curve.")
    else:
        last_excess, last_months = curve["avg_excess"].iloc[-1], int(curve["months"].iloc[-1])
        behind = int((curve["avg_excess"] < 0).sum())
        if behind == len(curve):
            title = f"The picks trailed SPY at every holding period, by {points(last_excess)} after {last_months} months"
        elif behind == 0:
            title = f"The picks beat SPY at every holding period, by {points(last_excess)} after {last_months} months"
        else:
            title = (f"The picks beat SPY at {len(curve) - behind} of {len(curve)} holding periods; "
                     f"after {last_months} months they were {last_excess:+.1%} vs SPY")
        st.subheader(title)

        fig = go.Figure()
        fig.add_scatter(x=curve["months"], y=curve["avg_return"], name="Picks (average)",
                        mode="lines+markers", line=dict(color=BLUE, width=2), marker=dict(size=8))
        fig.add_scatter(x=curve["months"], y=curve["avg_spy_return"], name="SPY over the same dates",
                        mode="lines+markers", line=dict(color=ORANGE, width=2), marker=dict(size=8))
        fig.update_traces(hovertemplate="%{y:.1%}")
        fig.update_layout(hovermode="x unified", legend=dict(orientation="h", y=1.08, x=0),
                          xaxis=dict(title="Months held", tickvals=curve["months"], ticksuffix=" mo"),
                          yaxis=dict(title="Average return", tickformat=".0%", rangemode="tozero"),
                          margin=dict(t=40))
        st.plotly_chart(fig, width="stretch")
        show_table(curve)
        st.caption(f"Uses the same {n_same} mentions at every point: the ones that had been held 12 months "
                   f"(252 trading days) by {last_price:%b %d, %Y}. Not affected by the holding-period choice.")

with tab_follow:
    port = m.portfolio_curve(selected, prices)
    if port.empty:
        st.info("No selected mentions have a price on their buy day, so there is no portfolio to show.")
    else:
        end = port.iloc[-1]
        invested, picks, spy = end["invested"], end["picks_value"], end["spy_value"]
        gap = picks - spy
        st.subheader(f"Following every pick turned {money(invested)} into {money(picks)}, "
                     f"{money(abs(gap))} {'more' if gap >= 0 else 'less'} than the same dollars in SPY")
        k1, k2, k3 = st.columns(3)
        k1.metric("Invested ($1,000 per mention)", money(invested))
        k2.metric("Picks portfolio", money(picks), delta=f"{picks / invested - 1:+.1%}")
        k3.metric("Same dollars in SPY", money(spy), delta=f"{spy / invested - 1:+.1%}")

        fig = go.Figure()
        fig.add_scatter(x=port["date"], y=port["picks_value"], name="Picks portfolio", line=dict(color=BLUE, width=2))
        fig.add_scatter(x=port["date"], y=port["spy_value"], name="Same dollars in SPY", line=dict(color=ORANGE, width=2))
        fig.add_scatter(x=port["date"], y=port["invested"], name="Dollars invested",
                        line=dict(color=GREY, width=2, dash="dot"))
        fig.update_traces(hovertemplate="$%{y:,.0f}")
        fig.update_layout(hovermode="x unified", legend=dict(orientation="h", y=1.08, x=0),
                          yaxis=dict(title="Value", tickprefix="$", tickformat=",.0f"), margin=dict(t=40))
        st.plotly_chart(fig, width="stretch")
        st.caption(f"$1,000 bought at each mention's entry close and held to {last_price:%b %d, %Y}; "
                   "SPY bought with the same dollars on the same days. Not affected by the holding-period choice.")

with tab_analysts:
    stats = pd.DataFrame([{"analyst": g, **m.summary(group)} for g, group in r.groupby("guest")])
    most = int(stats["mentions"].max())
    min_n = 1
    if most > 1:
        min_n = st.slider("Minimum mentions per analyst", 1, most, min(5, most),
                          help="Analysts with fewer mentions are hidden: a handful of picks says little.")
    shown = stats[stats["mentions"] >= min_n].sort_values("avg_excess")
    if shown.empty:
        st.info("No analyst has that many mentions. Lower the slider.")
    else:
        period = f"over {horizon_label.split(' (')[0]}" if horizon else "held to the latest close"
        best, worst = shown.iloc[-1], shown.iloc[0]
        if len(shown) == 1:
            verb = "beat" if best["avg_excess"] > 0 else "trailed"
            title = f"{best['analyst']} {verb} SPY by {points(best['avg_excess'])} on average, {period}"
        else:
            ahead = int((shown["avg_excess"] > 0).sum())
            lead = f"{ahead} of {len(shown)} analysts" if ahead else f"None of the {len(shown)} analysts"
            title = (f"{lead} beat SPY on average, {period}; best: {best['analyst']} ({best['avg_excess']:+.1%}), "
                     f"worst: {worst['analyst']} ({worst['avg_excess']:+.1%})")
        st.subheader(title)

        fig = go.Figure(go.Bar(
            x=shown["avg_excess"], y=shown["analyst"], orientation="h",
            marker=dict(color=[BLUE if v > 0 else ORANGE for v in shown["avg_excess"]]),
            text=[f"{v:+.1%}" for v in shown["avg_excess"]], textposition="outside", cliponaxis=False,
            customdata=shown["mentions"],
            hovertemplate="%{y}<br>Avg excess vs SPY: %{x:+.1%}<br>Mentions: %{customdata}<extra></extra>"))
        fig.update_layout(height=140 + 28 * len(shown), bargap=0.25, margin=dict(t=50, r=60),
                          xaxis=dict(title="Average excess return vs SPY", tickformat=".0%",
                                     zeroline=True, zerolinecolor=GREY, zerolinewidth=1))
        st.plotly_chart(fig, width="stretch")
        st.caption("Blue: beat SPY on average. Orange: trailed SPY on average.")
        show_table(shown.sort_values("avg_excess", ascending=False))

with tab_mentions:
    median_excess = float(r["excess"].median())
    st.subheader(f"{s['hit_rate']:.0%} of mentions beat SPY; the typical (median) mention "
                 f"{'trailed' if median_excess < 0 else 'beat'} it by {points(median_excess)}")
    fig = go.Figure(go.Histogram(x=r["excess"], nbinsx=40, marker=dict(color=BLUE),
                                 hovertemplate="Excess %{x}<br>%{y} mentions<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=GREY, width=2, dash="dash"),
                  annotation_text="Same as SPY", annotation_position="top")
    fig.update_layout(bargap=0.05, margin=dict(t=40),
                      xaxis=dict(title="Excess return vs SPY (left of the line = trailed SPY)", tickformat=".0%"),
                      yaxis=dict(title="Mentions"))
    st.plotly_chart(fig, width="stretch")

    cols = ["ticker", "guest", "episode_date", "return", "spy_return", "excess"]
    left, right = st.columns(2)
    with left:
        st.markdown("**Best 10 mentions** (largest excess vs SPY)")
        show_table(r.nlargest(10, "excess")[cols])
    with right:
        st.markdown("**Worst 10 mentions** (smallest excess vs SPY)")
        show_table(r.nsmallest(10, "excess")[cols])

    with st.expander(f"All mentions ({len(r)})"):
        show_table(r)
        file_name = f"final_trades_{horizon}_trading_days.csv" if horizon else "final_trades_to_latest_close.csv"
        st.download_button("Download CSV", r.to_csv(index=False), file_name=file_name, mime="text/csv")

st.info(DISCLAIMER)
