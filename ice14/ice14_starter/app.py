"""Final Trades 2025 scorecard: would following CNBC Halftime Report picks have beaten SPY?"""
import html
import math
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import market as m

st.set_page_config(page_title="Final Trades 2025 Scorecard", page_icon=":material/query_stats:", layout="wide")

# Palette (the theme lives in .streamlit/config.toml next to this file)
GOLD, INK, MUTED, SURFACE = "#c9a45a", "#f3ede2", "#8f8a84", "#181512"   # gilt, vellum, ash, lacquer
SAPPHIRE, COPPER = "#4a86d8", "#d0743c"          # picks / beat SPY, SPY / trailed SPY
GRID, LINE, SOFT = "#221e19", "#2b2620", "#d8d2c8"
DISCLAIMER = "Educational analysis, not investment advice."

LABELS = {
    "mention_id": "ID", "episode_date": "Episode", "guest": "Analyst", "ticker": "Ticker", "company": "Company",
    "entry_date": "Bought", "exit_date": "Sold", "trading_days": "Trading days", "months": "Months",
    "return": "Return", "spy_return": "SPY return", "excess": "Excess vs SPY", "pnl": "P&L ($1,000 each)",
    "beat_spy": "Beat SPY", "mentions": "Mentions", "avg_return": "Avg return", "avg_spy_return": "Avg SPY return",
    "avg_excess": "Avg excess vs SPY", "hit_rate": "Share beat SPY", "analyst": "Analyst",
    "invested": "Invested", "picks_value": "Picks value", "spy_value": "Same dollars in SPY",
    "picks_gain": "Picks gain", "spy_gain": "SPY gain", "lead": "Lead over SPY", "worst_drop": "Worst drop",
}
PERCENT_COLS = {"return", "spy_return", "excess", "avg_return", "avg_spy_return", "avg_excess", "hit_rate",
                "picks_gain", "spy_gain", "lead", "worst_drop"}
MONEY_COLS = {"pnl", "invested", "picks_value", "spy_value"}
ANALYST_COLOURS = ["#00a888", "#d28e05", "#338ced"]   # aqua, amber, blue: validated as a set on this ground

st.html(f"""<style>
:root {{ --ease-out: cubic-bezier(0.23, 1, 0.32, 1); }}

/* Header */
.ft-hero h1 {{ font-family: "Outfit", sans-serif; font-weight: 300; font-size: clamp(2.1rem, 3.6vw, 3.3rem);
  line-height: 1.06; letter-spacing: -0.035em; color: {INK}; margin: 0; padding: .5rem 0 0; max-width: 22ch; }}
.ft-lede {{ color: {MUTED}; font-size: 1.05rem; line-height: 1.55; margin: 1rem 0 0; max-width: 62ch; }}
.ft-brand {{ font-family: "Outfit", sans-serif; font-weight: 400; font-size: 1.2rem; letter-spacing: -0.02em; color: {INK}; }}
.ft-brand span {{ display: block; font-size: .85rem; color: {MUTED}; margin-top: .15rem; letter-spacing: 0; }}

/* The verdict: the page's answer, drawn as two engraved bars */
.ft-verdict {{ max-width: 780px; margin: 2.2rem 0 0; }}
.ft-row {{ display: grid; grid-template-columns: 10rem 1fr 7rem; align-items: center; gap: 1.25rem; padding: .5rem 0; }}
.ft-lab {{ color: {MUTED}; font-size: .95rem; }}
.ft-track {{ height: 12px; }}
.ft-bar {{ display: block; height: 100%; width: var(--w); background: var(--c); border-radius: 1px;
  animation: ft-draw 520ms var(--ease-out) var(--d, 0ms) both; }}
.ft-bar.neg {{ background: transparent; box-shadow: inset 0 0 0 1px var(--c); }}
.ft-num {{ font-family: "DM Mono", monospace; font-weight: 300; font-size: 1.7rem; letter-spacing: -0.03em;
  color: {INK}; text-align: right; font-variant-numeric: tabular-nums; }}
.ft-say {{ color: #d8d2c8; font-size: 1.05rem; line-height: 1.55; margin: 1rem 0 0; max-width: 62ch; }}
@keyframes ft-draw {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}

/* Data provenance, under a hairline */
.ft-meta {{ display: flex; flex-wrap: wrap; gap: .3rem 2.4rem; font-size: .88rem; color: {MUTED};
  border-top: 1px solid {LINE}; margin-top: 2rem; padding-top: 1rem; }}
.ft-meta b {{ font-weight: 400; color: #d8d2c8; margin-left: .4rem; font-variant-numeric: tabular-nums; }}
.ft-note {{ font-size: .82rem; color: #6f6a64; margin: .35rem 0 1.6rem; }}

/* First visit only: the header settles in, in reading order */
@keyframes ft-in {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
.ft-first > * {{ animation: ft-in 420ms var(--ease-out) both; }}
.ft-first > :nth-child(2) {{ animation-delay: 60ms; }}

/* KPI figures read like a statement line: no boxes, hairlines between */
[data-testid="stMetricValue"] {{ font-family: "DM Mono", monospace; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; font-size: .85rem; }}
.st-key-kpis, .st-key-follow_kpis {{ border-top: 1px solid {LINE}; border-bottom: 1px solid {LINE}; padding: 1.1rem 0; }}
.st-key-kpis [data-testid="stColumn"] + [data-testid="stColumn"],
.st-key-follow_kpis [data-testid="stColumn"] + [data-testid="stColumn"] {{ border-left: 1px solid {LINE}; padding-left: 1.4rem; }}
@media (max-width: 640px) {{
  .ft-row {{ grid-template-columns: 6.5rem 1fr 5rem; gap: .75rem; }}
  .ft-num {{ font-size: 1.3rem; }}
  .st-key-kpis [data-testid="stColumn"] + [data-testid="stColumn"],
  .st-key-follow_kpis [data-testid="stColumn"] + [data-testid="stColumn"] {{ border-left: 0; padding-left: 0; border-top: 1px solid {LINE}; padding-top: .8rem; }}
}}

/* Insight titles */
h3 {{ letter-spacing: -0.02em; font-weight: 400; }}

/* Analyst chips: quiet, so 22 names don't shout */
[data-testid="stMultiSelect"] [data-tag] {{ background: #231f1a; border: 1px solid #3a3229; color: #e8dcc2; }}
[data-testid="stMultiSelect"] [data-tag] span, [data-testid="stMultiSelect"] [data-tag] svg {{ color: #e8dcc2; fill: #e8dcc2; }}

/* Switching tabs: a quick fade so the new panel doesn't jump in */
@keyframes ft-fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
[data-testid="stTabPanel"] {{ animation: ft-fade 180ms var(--ease-out); }}

/* Press feedback on the download button; hover colour only where there is a real pointer */
.stDownloadButton button {{ transition: transform 140ms var(--ease-out), border-color 150ms ease, color 150ms ease; }}
.stDownloadButton button:active {{ transform: scale(0.97); }}
@media (hover: hover) and (pointer: fine) {{
  [role="tab"] p {{ transition: color 150ms ease; }}
  [role="tab"]:hover p {{ color: {GOLD}; }}
  .stDownloadButton button:hover {{ border-color: {GOLD}; color: {GOLD}; }}
}}

/* Reduced motion: keep the fades, drop movement and the bar draw */
@media (prefers-reduced-motion: reduce) {{
  .ft-first > * {{ animation: ft-fade 200ms ease both; }}
  .ft-bar {{ animation: none; }}
  .stDownloadButton button:active {{ transform: none; }}
}}
</style>""")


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


def style(fig: go.Figure, height: int = 420, legend: bool = True) -> go.Figure:
    """Dark, quiet chart chrome that matches the app theme."""
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit, sans-serif", color=MUTED, size=13),
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=GOLD, font=dict(family="Outfit, sans-serif", color=INK, size=13)),
        showlegend=legend, legend=dict(orientation="h", x=0, y=1.1, font=dict(color=SOFT, size=13), bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=10, r=30, t=50, b=10),
    )
    axis = dict(gridcolor=GRID, linecolor=LINE, zeroline=False, showline=True, automargin=True,
                tickfont=dict(family="Outfit, sans-serif", size=12, color=MUTED), title_font=dict(size=13, color=MUTED))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def show_chart(fig: go.Figure):
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def show_table(df: pd.DataFrame, height="auto"):
    """A table with readable column names, percentages (one decimal) and dollars."""
    df = df.copy()                                     # change the display copy only, never the data
    config = {}
    for col in df.columns:
        label = LABELS.get(col, col)
        if col in PERCENT_COLS:
            df[col] = df[col] * 100                    # 0.166 -> 16.6, shown as "16.6%"
            config[col] = st.column_config.NumberColumn(label, format="%.1f%%")
        elif col in MONEY_COLS:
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
st.sidebar.html('<div class="ft-brand">Final Trades<span>2025 scorecard</span></div>')
first_visit = not st.session_state.get("seen", False)   # the header entrance plays once per visit
st.session_state["seen"] = True
enter = " ft-first" if first_visit else ""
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

# ---------- Header ----------
last_price = prices["date"].max()
st.html(f"""<div class="ft-hero{enter}">
  <h1>Would following the picks have beaten the market?</h1>
  <p class="ft-lede">Every final trade named on CNBC's Halftime Report in 2025, {len(trades):,} in all, bought with
  $1,000 at the close on the day it aired and measured against SPY over the same dates.</p>
</div>""")
period = f"for {horizon_label.split(' (')[0]}" if horizon else "to the latest close"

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

meta = f"""<div class="ft-meta">
  <span>Prices<b>{html.escape(source)}</b></span>
  <span>Last close<b>{last_price:%b %d, %Y}</b></span>
  <span>Included<b>{len(r):,} of {len(selected):,} mentions</b></span>
</div>
<p class="ft-note">{html.escape("Skipped: " + "; ".join(reasons) + ".") if reasons else "No mentions skipped."}</p>"""

if r.empty:
    st.html(meta)
    stop_with("No mentions have a result for these filters. Try a shorter holding period or more analysts.")


def verdict_row(label: str, value: float, colour: str, scale: float, delay_ms: int) -> str:
    """One engraved bar: length is the return's size; an outlined bar means a loss."""
    width = abs(value) / scale * 100 if scale else 0
    neg = " neg" if value < 0 else ""
    return (f'<div class="ft-row"><span class="ft-lab">{label}</span>'
            f'<span class="ft-track"><span class="ft-bar{neg}" style="--w:{width:.1f}%;--c:{colour};--d:{delay_ms}ms"></span></span>'
            f'<span class="ft-num">{value:+.1%}</span></div>')


pick_ret, spy_ret, excess = s["avg_return"], s["avg_spy_return"], s["avg_excess"]
scale = max(abs(pick_ret), abs(spy_ret))
verb = "beat" if excess > 0 else "trailed"
st.html(f"""<div class="ft-verdict{enter}">
  {verdict_row("Average pick", pick_ret, SAPPHIRE, scale, 120)}
  {verdict_row("SPY, same dates", spy_ret, COPPER, scale, 180)}
  <p class="ft-say">Held {period}, the average pick {verb} SPY by {points(excess)}.</p>
</div>{meta}""")

# ---------- KPI row ----------
with st.container(key="kpis"):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Mentions included", f"{s['mentions']:,}")
    c2.metric("Average return", f"{s['avg_return']:.1%}", delta=f"{s['avg_excess']:+.1%} vs SPY")
    c3.metric("Beat SPY", f"{s['hit_rate']:.0%}",
              help="Share of mentions whose return was higher than SPY's over the same dates")
    c4.metric("Total P&L ($1,000 each)", money(s["pnl"]))

st.write("")
# ---------- Tabs ----------
tab_curve, tab_follow, tab_analysts, tab_h2h, tab_mentions, tab_lookup = st.tabs(
    ["Holding period", "Follow the picks", "Analysts", "Head to head", "Mentions", "Stock lookup"])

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
        for col, name, colour in [("avg_return", "Picks (average)", SAPPHIRE),
                                  ("avg_spy_return", "SPY over the same dates", COPPER)]:
            fig.add_scatter(x=curve["months"], y=curve[col], name=name, mode="lines+markers",
                            line=dict(color=colour, width=2),
                            marker=dict(size=9, color=colour, line=dict(color="#0c0a08", width=2)),
                            hovertemplate="%{y:.1%}")
            fig.add_annotation(x=curve["months"].iloc[-1], y=curve[col].iloc[-1], text=f"{curve[col].iloc[-1]:.1%}",
                               showarrow=False, xanchor="left", xshift=12,
                               font=dict(family="DM Mono, monospace", size=13, color=SOFT))
        style(fig)
        fig.update_layout(hovermode="x unified")
        fig.update_xaxes(title="Months held", tickvals=curve["months"], ticksuffix=" mo",
                         range=[curve["months"].min() - 0.8, curve["months"].max() + 1.4], showgrid=False)
        fig.update_yaxes(title="Average return", tickformat=".0%", rangemode="tozero")
        show_chart(fig)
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
        growth = m.growth_index(port)
        dd_picks, dd_spy = m.drawdown(growth["picks_index"]), m.drawdown(growth["spy_index"])
        with st.container(key="follow_kpis"):
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Invested ($1,000 per mention)", money(invested))
            k2.metric("Picks portfolio", money(picks), delta=f"{picks / invested - 1:+.1%}")
            k3.metric("Same dollars in SPY", money(spy), delta=f"{spy / invested - 1:+.1%}")
            k4.metric("Worst drop from a peak", f"{dd_picks.min():.1%}", delta=f"SPY {dd_spy.min():.1%}",
                      delta_color="off", delta_arrow="off",
                      help="The largest fall from a previous high, measured on growth of $1 with each day's "
                           "new purchases taken out, so fresh money doesn't hide a fall.")

        fig = go.Figure()
        fig.add_scatter(x=port["date"], y=port["picks_value"], name="Picks portfolio", line=dict(color=SAPPHIRE, width=2))
        fig.add_scatter(x=port["date"], y=port["spy_value"], name="Same dollars in SPY", line=dict(color=COPPER, width=2))
        fig.add_scatter(x=port["date"], y=port["invested"], name="Dollars invested",
                        line=dict(color="#6f6a64", width=1.5, dash="dot"))
        fig.update_traces(hovertemplate="$%{y:,.0f}")
        style(fig, height=440)
        fig.update_layout(hovermode="x unified")
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(title="Value", tickprefix="$", tickformat=",.0f")
        show_chart(fig)
        st.caption(f"$1,000 bought at each mention's entry close and held to {last_price:%b %d, %Y}; "
                   "SPY bought with the same dollars on the same days. Not affected by the holding-period choice.")

        worst_day = growth.loc[dd_picks.idxmin(), "date"]
        deeper = "deeper than" if dd_picks.min() < dd_spy.min() else "shallower than"
        st.subheader(f"At their worst, on {worst_day:%b %d, %Y}, the picks were {abs(dd_picks.min()):.1%} below their "
                     f"previous high, {deeper} SPY's worst fall of {abs(dd_spy.min()):.1%}")
        fig = go.Figure()
        fig.add_scatter(x=growth["date"], y=dd_picks, name="Picks portfolio", line=dict(color=SAPPHIRE, width=2))
        fig.add_scatter(x=growth["date"], y=dd_spy, name="Same dollars in SPY", line=dict(color=COPPER, width=2))
        fig.update_traces(hovertemplate="%{y:.1%}")
        style(fig, height=320)
        fig.update_layout(hovermode="x unified")
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(title="Below previous high", tickformat=".0%")
        show_chart(fig)
        st.caption(f"Growth of $1 with each day's new purchases taken out, like a fund's unit price: "
                   f"the picks turned $1 into ${growth['picks_index'].iloc[-1]:.2f}, SPY into "
                   f"${growth['spy_index'].iloc[-1]:.2f}. 0% means at a new high.")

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
        best, worst = shown.iloc[-1], shown.iloc[0]
        if len(shown) == 1:
            how = "beat" if best["avg_excess"] > 0 else "trailed"
            title = f"{best['analyst']} {how} SPY by {points(best['avg_excess'])} on average, held {period}"
        else:
            ahead = int((shown["avg_excess"] > 0).sum())
            lead = f"{ahead} of {len(shown)} analysts" if ahead else f"None of the {len(shown)} analysts"
            title = (f"{lead} beat SPY on average, held {period}; best: {best['analyst']} ({best['avg_excess']:+.1%}), "
                     f"worst: {worst['analyst']} ({worst['avg_excess']:+.1%})")
        st.subheader(title)

        fig = go.Figure(go.Bar(
            x=shown["avg_excess"], y=shown["analyst"], orientation="h",
            marker=dict(color=[SAPPHIRE if v > 0 else COPPER for v in shown["avg_excess"]], line=dict(width=0)),
            text=[f"{v:+.1%}" for v in shown["avg_excess"]], textposition="outside", cliponaxis=False,
            textfont=dict(family="DM Mono, monospace", size=12, color=SOFT),
            customdata=shown["mentions"],
            hovertemplate="%{y}<br>Avg excess vs SPY: %{x:+.1%}<br>Mentions: %{customdata}<extra></extra>"))
        style(fig, height=140 + 30 * len(shown), legend=False)
        fig.update_layout(bargap=0.35, margin=dict(l=10, r=70, t=20, b=10))
        fig.update_xaxes(title="Average excess return vs SPY", tickformat=".0%",
                         zeroline=True, zerolinecolor=MUTED, zerolinewidth=1)
        fig.update_yaxes(showgrid=False, showline=False, tickfont=dict(family="Outfit, sans-serif", size=13, color=SOFT))
        show_chart(fig)
        st.caption("Sapphire: beat SPY on average. Copper: trailed SPY on average.")
        show_table(shown.sort_values("avg_excess", ascending=False))

with tab_h2h:
    by_count = list(selected["guest"].value_counts().index)        # most mentions first
    chosen = st.multiselect("Analysts to compare (up to 3)", by_count, default=by_count[:2], max_selections=3,
                            key="h2h", help="Each analyst's own picks, $1,000 each, held to the last price date.")
    rows, fig = [], go.Figure()
    for name, colour in zip(chosen, ANALYST_COLOURS):
        curve_a = m.portfolio_curve(selected[selected["guest"] == name], prices)
        if curve_a.empty:
            continue
        gain = m.portfolio_gain(curve_a)
        end_a = curve_a.iloc[-1]
        rows.append({"analyst": name, "mentions": int(end_a["invested"] / m.STAKE), "invested": end_a["invested"],
                     "picks_value": end_a["picks_value"], "spy_value": end_a["spy_value"],
                     "picks_gain": gain["picks_gain"].iloc[-1], "spy_gain": gain["spy_gain"].iloc[-1],
                     "lead": gain["lead"].iloc[-1],
                     "worst_drop": m.drawdown(m.growth_index(curve_a)["picks_index"]).min()})
        fig.add_scatter(x=gain["date"], y=gain["lead"], name=name, line=dict(color=colour, width=2),
                        hovertemplate="%{y:+.1%}")
        fig.add_annotation(x=gain["date"].iloc[-1], y=gain["lead"].iloc[-1], text=f"{name.split()[-1]} {gain['lead'].iloc[-1]:+.1%}",
                           showarrow=False, xanchor="left", xshift=8, font=dict(size=13, color=SOFT))
    if not rows:
        st.info("Pick one or more analysts to compare.")
    else:
        table = pd.DataFrame(rows).sort_values("lead", ascending=False)
        top, bottom = table.iloc[0], table.iloc[-1]
        if len(table) == 1:
            st.subheader(f"{top['analyst']}'s picks finished {top['lead']:+.1%} against the same dollars in SPY")
        else:
            st.subheader(f"{top['analyst']} did best against SPY ({top['lead']:+.1%}); "
                         f"{bottom['analyst']} did worst ({bottom['lead']:+.1%})")
        fig.add_hline(y=0, line=dict(color=MUTED, width=1, dash="dash"))   # even with SPY
        style(fig, height=440)
        fig.update_layout(hovermode="x unified", margin=dict(l=10, r=150, t=50, b=10))
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(title="Picks gain minus SPY gain", tickformat=".0%")
        show_chart(fig)
        st.caption("Each line is one analyst's picks, $1,000 each, against the same dollars put into SPY on the same "
                   "days. Above the dashed line: ahead of SPY. Lines start at the analyst's first pick and can swing "
                   "while they hold only a few stocks. Not affected by the holding-period choice.")
        show_table(table)

with tab_lookup:
    names = selected.groupby("ticker")["company"].first()
    counts = selected["ticker"].value_counts()
    tickers = sorted(counts.index, key=lambda t: (-counts[t], t))           # most mentions first
    ticker = st.selectbox("Stock", tickers, key="lookup",
                          format_func=lambda t: f"{t}, {names[t]} ({counts[t]} {'mention' if counts[t] == 1 else 'mentions'})")
    picks_t = selected[selected["ticker"] == ticker]
    series = prices[prices["ticker"] == ticker].sort_values("date")
    scored = m.mention_returns(picks_t, prices, horizon)
    entries = m.mention_returns(picks_t, prices, 0)                        # buy day and buy price check
    n = len(picks_t)
    times = "time" if n == 1 else "times"
    if entries.empty:
        st.subheader(f"{ticker} was mentioned {n} {times}, but the price data has no close on "
                     f"{'its buy day' if n == 1 else 'any of its buy days'}, so it can't be scored")
    elif scored.empty:
        st.subheader(f"{ticker} was mentioned {n} {times}; none has reached the selling day when held {period}")
    else:
        avg_t = m.summary(scored)["avg_excess"]
        st.subheader(f"{ticker} was mentioned {n} {times}; held {period}, {int(scored['beat_spy'].sum())} of "
                     f"{len(scored)} beat SPY, and on average they {'beat' if avg_t > 0 else 'trailed'} it "
                     f"by {points(avg_t)}")

    if series.empty:
        st.info(f"There are no prices for {ticker} in the price data, so there is nothing to chart.")
    else:
        price_on = series.set_index("date")["close"]
        status = dict(zip(scored["mention_id"], scored["beat_spy"]))
        excess_of = dict(zip(scored["mention_id"], scored["excess"]))
        fig = go.Figure()
        fig.add_scatter(x=series["date"], y=series["close"], name=f"{ticker} adjusted close",
                        line=dict(color=SOFT, width=1.5), hovertemplate="$%{y:,.2f}<extra></extra>")
        groups = [("Beat SPY", SAPPHIRE, lambda i: i in status and bool(status[i])),
                  ("Trailed SPY", COPPER, lambda i: i in status and not bool(status[i])),
                  ("No result yet", MUTED, lambda i: i not in status)]
        for label, colour, keep in groups:
            part = entries[[keep(i) for i in entries["mention_id"]]]
            if part.empty:
                continue
            notes = [f"{g}, {d:%b %d, %Y}<br>" + (f"{excess_of[i]:+.1%} vs SPY" if i in excess_of else "no result yet")
                     for g, d, i in zip(part["guest"], part["episode_date"], part["mention_id"])]
            fig.add_scatter(x=part["entry_date"], y=[price_on[d] for d in part["entry_date"]], mode="markers",
                            name=label, text=notes, hovertemplate="%{text}<extra></extra>",
                            marker=dict(size=11, color=colour, line=dict(color="#0c0a08", width=2)))
        style(fig, height=420)
        fig.update_layout(hovermode="closest")
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(title="Price", tickprefix="$")
        show_chart(fig)
        st.caption(f"Dots mark each buy, at the close on the day it aired; colour shows how it did when held {period}. "
                   "Prices are adjusted for splits and dividends.")
    if not scored.empty:
        show_table(scored[["guest", "episode_date", "entry_date", "exit_date", "return", "spy_return", "excess", "pnl"]])

with tab_mentions:
    median_excess = float(r["excess"].median())
    st.subheader(f"{s['hit_rate']:.0%} of mentions beat SPY; the typical (median) mention "
                 f"{'trailed' if median_excess < 0 else 'beat'} it by {points(median_excess)}")
    size = 0.05                                                  # 5-point-wide bars, with an edge exactly at zero
    bins = dict(start=math.floor(r["excess"].min() / size) * size, end=r["excess"].max() + size, size=size)
    fig = go.Figure()
    for part, name, colour in [(r[r["excess"] < 0], "Trailed SPY", COPPER), (r[r["excess"] >= 0], "Beat SPY", SAPPHIRE)]:
        fig.add_histogram(x=part["excess"], xbins=bins, name=f"{name} ({len(part)})", marker=dict(color=colour),
                          hovertemplate="Excess %{x}<br>%{y} mentions<extra></extra>")
    fig.add_vline(x=0, line=dict(color=MUTED, width=1, dash="dash"),
                  annotation_text="Same as SPY", annotation_position="top",
                  annotation_font=dict(family="Outfit, sans-serif", size=12, color=SOFT))
    style(fig)
    fig.update_layout(barmode="overlay", bargap=0.08)
    fig.update_xaxes(title="Excess return vs SPY", tickformat=".0%", showgrid=False)
    fig.update_yaxes(title="Mentions")
    show_chart(fig)

    cols = ["ticker", "guest", "episode_date", "return", "spy_return", "excess"]
    left, right = st.columns(2)
    with left:
        st.markdown("**Best 10 mentions**, by excess return over SPY")
        show_table(r.nlargest(10, "excess")[cols])
    with right:
        st.markdown("**Worst 10 mentions**, by excess return under SPY")
        show_table(r.nsmallest(10, "excess")[cols])

    with st.expander(f"All mentions ({len(r)})"):
        show_table(r)
        file_name = f"final_trades_{horizon}_trading_days.csv" if horizon else "final_trades_to_latest_close.csv"
        st.download_button("Download CSV", r.to_csv(index=False), file_name=file_name, mime="text/csv")

st.write("")
st.info(DISCLAIMER)
