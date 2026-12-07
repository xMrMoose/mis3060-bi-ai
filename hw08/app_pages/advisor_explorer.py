"""Advisor Explorer: a fee-rate scorecard for every advisor, and a drill into one book (the Assignment 7 Segment Detail page)."""

import streamlit as st

from wildcat import ui
from wildcat.metrics import (
    FEE_FLAG_BPS, advisor_scorecard, alpha_signal, avg_aum_per_client, bps, effective_fee_rate_bps,
    ending_aum, ending_clients, fee_yield_bps, growth_split, money, pct, top_client_share, top_clients,
    weighted_alpha,
)

ALL_ADVISORS = "All advisors in the selection"

st.title("Advisor Explorer")
sel = ui.selection()
monthly = sel.apply(st.session_state["monthly"])
year = sel.year
this_year = monthly[monthly["year"] == year]
if this_year.empty:
    ui.stop(f"No advisor has clients in {year} with these filters. Widen the client tier or region selection.")

# ---- Scorecard: every advisor in the selection ----
card = advisor_scorecard(this_year)
firm_rate = effective_fee_rate_bps(this_year)
above = int((card["flag"] == "Above firm").sum())
below = int((card["flag"] == "Below firm").sum())
benchmark = "the firm's" if sel.scope == "the firm" else "the selection's"

st.subheader(
    f"{above} of {len(card)} advisors charge more than {FEE_FLAG_BPS:.0f} bps above {benchmark} "
    f"{bps(firm_rate)} fee rate; {below} charge more than {FEE_FLAG_BPS:.0f} bps below"
)
st.caption(
    f"Fee rate = Effective Fee Rate: fees × 12 × 10,000 ÷ the AUM the fees were charged on, for {year}. "
    f"Gap vs. firm = advisor's rate − {bps(firm_rate)} (all advisors in the current selection). "
    f"Flag: more than ±{FEE_FLAG_BPS:.0f} bps from it. Click a column header to sort."
)

table = card.assign(
    ending_aum_m=card["ending_aum"] / 1e6,
    aum_share=card["ending_aum"] / card["ending_aum"].sum() * 100,  # in %, for a fixed 1-decimal format
)
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    height=35 * (len(table) + 1) + 3,
    column_order=["advisor", "region", "ending_aum_m", "aum_share", "ending_clients", "fee_rate_bps",
                  "gap_bps", "flag"],
    column_config={
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "ending_aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.1fM",
                                                      help=f"December {year} balance"),
        "aum_share": st.column_config.ProgressColumn("Share of AUM", format="%.1f%%", min_value=0,
                                                     max_value=float(table["aum_share"].max())),
        "ending_clients": st.column_config.NumberColumn("Clients", format="%d", help=f"Clients on the December {year} snapshot"),
        "fee_rate_bps": st.column_config.NumberColumn("Fee rate", format="%.2f bps"),
        "gap_bps": st.column_config.NumberColumn("Gap vs. firm", format="%+.2f bps"),
        "flag": st.column_config.TextColumn("Flag"),
    },
    alt=f"Advisor scorecard for {year}: {len(card)} advisors; {above} above and {below} below the "
        f"{bps(firm_rate)} fee rate by more than {FEE_FLAG_BPS:.0f} bps.",
)

# ---- Drill-down: one advisor's book, or the whole selection (= Assignment 7 Segment Detail) ----
st.divider()
st.header("Drill into a book")
options = [ALL_ADVISORS] + sorted(card["advisor"])
if st.session_state.get("advisor_pick") not in options:  # e.g. the advisor left the selection
    st.session_state["advisor_pick"] = ALL_ADVISORS
pick = st.selectbox("Advisor", options, key="advisor_pick",
                    help=f"'{ALL_ADVISORS}' with one client tier reproduces the Assignment 7 Segment Detail page.")

clients = sel.apply(st.session_state["clients"])
clients = clients[clients["year"] == year]
book = monthly
if pick == ALL_ADVISORS:
    tiers = "all" if sel.all_tiers_chosen else " + ".join(sel.tiers)
    who = f"Segment detail: {tiers} clients"
    scope = sel.scope
else:
    advisor_id = card.loc[card["advisor"] == pick, "advisor_id"].iloc[0]
    book = monthly[monthly["advisor_id"] == advisor_id]
    clients = clients[clients["advisor_id"] == advisor_id]
    region = card.loc[card["advisor"] == pick, "region"].iloc[0]
    who = f"{pick} ({region})"
    scope = f"{pick}'s " + ("" if sel.all_tiers_chosen else " and ".join(sel.tiers) + " ") + "clients"

book_year = book[book["year"] == year]
if book_year.empty or clients.empty:
    ui.stop(f"{pick} has no clients in {year} with these filters.")

regions = "all regions" if sel.all_regions_chosen else ", ".join(sel.regions)
st.subheader(f"{who} · {year} · {regions}")

alpha = weighted_alpha(book_year)
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Ending AUM", money(ending_aum(book_year)), border=True)
k2.metric("Ending Clients", f"{ending_clients(book_year):,}", border=True)
k3.metric("Avg AUM per Client", money(avg_aum_per_client(book_year), decimals=2), border=True)
k4.metric("Fee Yield", bps(fee_yield_bps(book_year)), border=True,
          help="Fees × 12 × 10,000 ÷ the sum of monthly AUM (all managed months, billed or not).")
k5.metric("AUM-Weighted Alpha", pct(alpha), delta=f"Alpha Signal: {alpha_signal(alpha)}",
          delta_color="off", delta_arrow="off", border=True,
          help="Weighted by AUM on the last month; suspect returns excluded. "
               "Signal: ≥ +2.00% Outperforming, ≤ −2.00% Lagging, otherwise In line.")

left, right = st.columns(2)
with left:
    g = growth_split(book, year)
    fig, alt, trend = ui.trend_chart(book, year)
    ui.chart_title(ui.trend_title(g, trend, year, scope))
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG, alt=alt)

with right:
    top = top_clients(clients, 10)
    share = top_client_share(clients, 10)
    whose = "the segment's AUM" if pick == ALL_ADVISORS else f"{pick}'s book"
    book_size = int((clients["month"] == clients["month"].max()).sum())
    if book_size <= 10:  # every client fits in the table, so a "top 10 share" would read 100%
        ui.chart_title(f"All {book_size} clients in {whose}; the largest holds {pct(top['share'].iloc[0])}")
    else:
        ui.chart_title(f"Top 10 clients hold {pct(share)} of {whose}")
    st.dataframe(
        top.assign(aum_m=top["aum"] / 1e6, share=top["share"] * 100),  # share in %, 2 decimals as in Power BI
        hide_index=True,
        width="stretch",
        height=35 * (len(top) + 1) + 3,
        column_order=["rank", "client_id", "client", "client_tier", "aum_m", "share"],
        column_config={
            "rank": st.column_config.NumberColumn("Rank", format="%d", width="small"),
            "client_id": st.column_config.NumberColumn("ID", format="%d", width="small"),
            "client": st.column_config.TextColumn("Client"),
            "client_tier": st.column_config.TextColumn("Tier", width="small"),
            "aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.2fM"),
            # A plain % column, as in the Power BI table: a progress bar doesn't fit in a half-width table.
        "share": st.column_config.NumberColumn("% of AUM", format="%.2f%%"),
        },
        alt=f"Top 10 clients by December {year} AUM; together {pct(share)} of the book.",
    )
