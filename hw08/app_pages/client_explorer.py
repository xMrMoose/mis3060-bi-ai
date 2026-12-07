"""Client Explorer: find clients by profile, download the list, and check one client's return against its benchmark."""

import streamlit as st

from wildcat import ui
from wildcat.metrics import alpha_signal, money, pct

# Ending AUM bands. Client AUM is very skewed (median about $0.6M, largest about $82M), so a linear
# slider would squeeze most clients into its first few pixels.
BANDS = {"$0": 0, "$250K": 250e3, "$500K": 500e3, "$1M": 1e6, "$5M": 5e6, "$25M": 25e6, "$100M": 100e6}
LABELS = list(BANDS)

st.title("Client Explorer")
sel = ui.selection()
year = sel.year
snaps = sel.apply(st.session_state["clients"])
year_rows = snaps[snaps["year"] == year]
if year_rows.empty:
    ui.stop(f"No clients in {year} with these filters. Widen the client tier or region selection.")

# The client list is the clients with a balance on the year's last month: the same population as
# Ending Clients, so balances from different dates are never mixed.
last_month = year_rows["month"].max()
current = year_rows[year_rows["month"] == last_month]

# ---- Page filters ----
# Options from every profile in the data, not just the current selection: options that shrink with
# the sidebar would never come back when it widens again (Claude Code review finding).
profiles = sorted(st.session_state["clients"]["risk_profile"].unique())
chosen_profiles = st.multiselect("Risk profile", profiles, default=profiles, key="risk_profiles")
f2, f3 = st.columns([3, 1])
low, high = f2.select_slider("Ending AUM", options=LABELS, value=(LABELS[0], LABELS[-1]), key="aum_band",
                             help=f"Client AUM on the {last_month:%B %Y} snapshot.")
exclude_suspect = f3.checkbox("Exclude suspect returns", value=True, key="exclude_suspect",
                              help="Hide clients whose latest return is flagged as suspect (is_return_suspect = 1).")
f3.caption(f"{int(current['is_return_suspect'].sum())} flagged in {last_month:%b %Y}")

listed = current[current["risk_profile"].isin(chosen_profiles)]
listed = listed[listed["aum"] >= BANDS[low]]
if high != LABELS[-1]:  # the top band is open-ended
    listed = listed[listed["aum"] < BANDS[high]]
if exclude_suspect:
    listed = listed[listed["is_return_suspect"] == 0]
listed = listed.sort_values("aum", ascending=False, ignore_index=True)

if not chosen_profiles:
    ui.stop("No risk profile is selected. Pick at least one above.")
if listed.empty:
    ui.stop("No clients match these filters. Widen the AUM range or add risk profiles.")

# ---- Client list ----
clean = listed[listed["is_return_suspect"] == 0]
beating = int((clean["active_alpha_ytd"] > 0).sum())
st.subheader(
    f"{len(listed):,} clients match, holding {money(listed['aum'].sum())}; {beating:,} of the "
    f"{len(clean):,} with a reliable return ({pct(beating / len(clean), 0) if len(clean) else 'n/a'}) "
    f"are beating their benchmark in {year}"
)
st.caption(f"Balances and year-to-date returns as of {last_month:%B %Y}. Largest clients first; click a column header to sort.")

RETURNS = ["return_ytd", "benchmark_return_ytd", "active_alpha_ytd"]
st.dataframe(
    listed.assign(**{c: listed[c] * 100 for c in RETURNS}),  # in %, for a fixed 2-decimal format
    hide_index=True,
    width="stretch",
    height=420,
    column_order=["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
                  "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd"]
                 + ([] if exclude_suspect else ["is_return_suspect"]),
    column_config={
        "client_id": st.column_config.NumberColumn("Client ID", format="%d"),
        "client": st.column_config.TextColumn("Client"),
        "client_tier": st.column_config.TextColumn("Tier"),
        "risk_profile": st.column_config.TextColumn("Risk profile"),
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "benchmark": st.column_config.TextColumn("Benchmark"),
        "aum": st.column_config.NumberColumn("Ending AUM ($)", format="compact",
                                             help="Compact: 485K = \\$485 thousand, 2.9M = \\$2.9 million. The download keeps full values."),
        "return_ytd": st.column_config.NumberColumn("Return YTD", format="%.2f%%"),
        "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark YTD", format="%.2f%%"),
        "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="%.2f%%"),
        "is_return_suspect": st.column_config.CheckboxColumn("Suspect return"),
    },
    alt=f"Client list: {len(listed)} clients, largest first.",
)

download = listed[["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
                   "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]]
st.download_button(
    "Download this list (CSV)",
    data=download.to_csv(index=False).encode("utf-8"),
    file_name=f"wildcat_clients_{year}.csv",
    mime="text/csv",
    icon=":material/download:",
)

# ---- Detail: one client's return vs. its benchmark ----
st.divider()
st.header("Client detail")
ids = listed["client_id"].astype(int).tolist()  # plain ints, so the stored pick always matches an option
names = dict(zip(ids, listed["client"]))
balances = dict(zip(ids, listed["aum"]))
if st.session_state.get("client_pick") not in names:  # e.g. the client was filtered out
    st.session_state["client_pick"] = int(listed["client_id"].iloc[0])
pick = st.selectbox("Client", list(names), key="client_pick",
                    format_func=lambda cid: f"{names[cid]} (ID {cid}) · {money(balances[cid])}",
                    help="Clients in the list above, largest first. Type to search.")

rows = year_rows[year_rows["client_id"] == pick].sort_values("month")
latest = rows.iloc[-1]
alpha = latest["active_alpha_ytd"]
benchmark = latest["benchmark"]
suspect_months = int(rows["is_return_suspect"].sum())

if alpha == 0:
    st.subheader(f"{latest['client']} matched the {benchmark} in {year}, year to date")
else:
    verb = "beat" if alpha > 0 else "trailed"
    st.subheader(f"{latest['client']} {verb} the {benchmark} by {pct(abs(alpha))} in {year}, year to date")
st.caption(f"{latest['client_tier']} · {latest['risk_profile']} · Advisor: {latest['advisor']} ({latest['region']})")

d1, d2, d3, d4 = st.columns(4)
d1.metric("Ending AUM", money(latest["aum"]), border=True)
d2.metric("Return YTD", pct(latest["return_ytd"]), border=True)
d3.metric("Benchmark YTD", pct(latest["benchmark_return_ytd"]), border=True, help=benchmark)
d4.metric("Alpha YTD", pct(alpha), delta=f"Alpha Signal: {alpha_signal(alpha)}", delta_color="off",
          delta_arrow="off", border=True, help="Return YTD − Benchmark YTD (active_alpha_ytd)")

if suspect_months:
    st.warning(
        f"{suspect_months} of {len(rows)} months in {year} have a return flagged as suspect (marked ✕). "
        f"Treat those returns with caution: they are left out of AUM-Weighted Alpha.",
        icon=":material/warning:",
    )
st.plotly_chart(
    ui.return_chart(rows, benchmark), width="stretch", config=ui.PLOTLY_CONFIG,
    alt=f"Line chart of {latest['client']}'s year-to-date return against the {benchmark} by month in {year}: "
        f"{pct(latest['return_ytd'])} vs {pct(latest['benchmark_return_ytd'])} in {latest['month']:%B}.",
)
