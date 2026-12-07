"""About: KPI definitions, data limitations, and the audited AI-assisted summary for the managing director."""

import streamlit as st

from wildcat import ui

st.title("About this app")
ui.selection()  # shows the active filters, like every page; this page's text does not change with them

st.markdown(
    """
**Wildcat Capital Insights** extends the Assignment 7 Power BI report (*Where did 2024 growth come from?*)
to a web app. Every number comes from `wildcat/metrics.py`, whose functions mirror the Assignment 6
measures and are tested against the Assignment 6 verified values (`tests/test_metrics.py`).

| Page | The question it answers | Assignment 7 page |
|---|---|---|
| **Growth Overview** | Did growth come from markets or new money, and which tiers and regions drove it? | Rebuilds Page 1, *Growth Drivers* |
| **Advisor Explorer** | Which advisors' fee rates sit above or below the firm, and what does one book look like? | Extends Page 2, *Segment Detail* (its drill-down) |
| **Client Explorer** | Which clients fit a profile, and is a given client beating their benchmark? | New |
"""
)

st.header("KPI definitions")
st.markdown(
    """
Two kinds of number behave differently:

- **Balance:** a point-in-time amount, read on the **last month** of the selection and never added
  across months.
- **Flow:** an amount over a period, **summed**.

Rates are always recomputed from sums, never averaged.

| KPI | Definition | Kind | Function |
|---|---|---|---|
| Ending AUM | Sum of client AUM on the last month of the selection | Balance | `ending_aum` |
| Ending AUM LY | Ending AUM on December of the prior year | Balance | `growth_split` |
| AUM YoY % | (Ending AUM − Ending AUM LY) ÷ Ending AUM LY | Rate | `growth_split` |
| Ending Clients | Clients with a snapshot on the last month | Balance | `ending_clients` |
| Avg AUM per Client | Ending AUM ÷ Ending Clients | Rate | `avg_aum_per_client` |
| Total Fees | Sum of monthly fees charged | Flow | `total_fees` |
| Net Flows | Deposits − withdrawals (other transaction types excluded) | Flow | `net_flows` |
| Market Change | (Ending AUM − Ending AUM LY) − Net Flows | Flow (residual) | `growth_split` |
| Organic Growth Rate | Net Flows ÷ Ending AUM LY | Rate | `growth_split` |
| Effective Fee Rate | Fees × 12 × 10,000 ÷ AUM the fees were charged on (bps) | Rate | `effective_fee_rate_bps` |
| Fee Yield | Fees × 12 × 10,000 ÷ sum of monthly AUM, billed or not (bps) | Rate | `fee_yield_bps` |
| Gap vs. firm · Flag | Advisor fee rate − the selection's fee rate; flagged beyond ±2 bps | Rate | `advisor_scorecard` |
| AUM-Weighted Alpha | Σ(AUM × YTD alpha) ÷ Σ AUM on the last month, suspect returns excluded | Rate | `weighted_alpha` |
| Alpha Signal | ≥ +2.00% *Outperforming*, ≤ −2.00% *Lagging*, otherwise *In line* | Label | `alpha_signal` |
| Top 10 Client Share | AUM of the 10 largest clients ÷ all AUM, on the last month | Rate | `top_client_share` |
"""
)

st.header("Data limitations")
st.markdown(
    """
- **Synthetic data.**
  - Wildcat Capital is a fictional firm: 2,500 clients and 25 advisors.
  - There is one snapshot per client account per month, from January 2020 to December 2024.
  - The patterns are realistic, but no number describes a real firm or person.
- **Market Change is a residual, not an investment return.**
  - It is the part of the AUM change that net new money doesn't explain.
  - That includes investment performance, plus fees and other cash effects.
  - It has no value for **2020**, the first year, because there is no prior December. It shows *n/a*,
    not zero.
- **Suspect returns.**
  - 3,875 of the 129,547 snapshots (148 in December 2024) have a return flagged `is_return_suspect = 1`.
  - They are left out of AUM-Weighted Alpha, in both the numerator and the denominator.
  - The Client Explorer hides them by default and marks flagged months on the detail chart.
- **Alpha is year-to-date.**
  - It is read on the last month only.
  - The firm figure for a year is that year's alpha, not alpha since 2020.
- **Missing fee records.**
  - 7,350 account-months have no fee row, so Fee Yield (43.15 bps in 2024) sits below the Effective
    Fee Rate (45.53 bps).
  - The data can't tell a waived fee from an unrecorded one.
- **Departed clients.**
  - 175 clients left in 2022–2023.
  - They count in neither Ending Clients nor the client list for later years. That is why 2024 shows
    2,325 clients, not 2,500.
- **Region** is the region of the advisor on each record. It matches the client's listed advisor on
  every snapshot.
"""
)

st.header("2024 summary for the managing director")
st.caption(
    ":material/verified: **AI-assisted and audited.** Drafted by Claude Code from the verified 2024 numbers "
    "only (prompt and unedited draft: `claude/summary_draft.md`), then edited to be shorter and to name the "
    "page where each number appears. Every number is traced below to its metric function and to a test or "
    "reconciliation row. The text is static: it reflects 2024 at the default filters, not the sidebar."
)

# Static text (no live API call). Edited from Claude's 138-word draft; 127 words.
SUMMARY = (
    "**2024 growth came from markets, not new money.** Ending AUM rose \\$2.08B (+19.58%) to \\$12.73B. "
    "Market change supplied \\$2.01B, or 96.3% of the gain; net flows added only \\$77.5M, an organic growth "
    "rate of 0.73% (all on *Growth Overview*). UHNW clients drove 78% of market change, the Northeast led the "
    "regions with \\$703.1M, and Retail brought in the most new money, \\$44.2M (*Growth Overview*, tier and "
    "region charts). On pricing, the firm's effective fee rate was 45.53 bps; 6 of 25 advisors charge more "
    "than 2 bps above it and 2 more than 2 bps below (*Advisor Explorer*). Market change includes fees and "
    "other cash effects, so it is not an investment return (*About*). With growth this dependent on markets, "
    "new money should be the 2025 priority."
)
with st.container(border=True):
    st.markdown(SUMMARY)

st.subheader("Audit: where each number comes from")
st.markdown(
    """
"README row" means the *App check* table in `README.md`, which matches the on-screen number to the
Assignment 6 value and to the Assignment 7 Power BI report.

| Number in the summary | Where on screen | Metric function | Test (`tests/test_metrics.py`) or reconciliation row |
|---|---|---|---|
| \\$12.73B Ending AUM | Growth Overview, card | `ending_aum` | `test_2024_firm_kpis`; README row 1 (A6 and A7: \\$12,729,572,078.86) |
| \\$2.08B AUM gain | Growth Overview, headline | `growth_split` → `aum_change` | `test_2024_growth_split` (Ending AUM − Ending AUM LY \\$10,644,971,737.00) |
| +19.58% | Growth Overview, Ending AUM card delta | `growth_split` → `aum_yoy_pct` | `test_2024_growth_split`; README row 2 |
| \\$2.01B market change | Growth Overview, card and bridge | `growth_split` → `market_change` | `test_2024_growth_split`; README row 4 (\\$2,007,087,286.60) |
| 96.3% of the gain | Growth Overview, Market Change card | `growth_split` → `market_change_share` | `test_2024_growth_split` (0.962816; A7 export) |
| \\$77.5M net flows | Growth Overview, card | `net_flows` | `test_2024_firm_kpis` (\\$77,513,055.26) |
| 0.73% organic growth | Growth Overview, card | `growth_split` → `organic_growth_rate` | `test_2024_growth_split`; README row 3 |
| UHNW 78% of market change | Growth Overview, tier chart title | `growth_split_by(…, "client_tier")` | `test_summary_segment_claims_2024`; UHNW \\$1,572,474,887.34 in `test_segment_uhnw_2024_matches_segment_detail` |
| Northeast \\$703.1M | Growth Overview, region chart | `growth_split_by(…, "region")` | `test_segment_region_northeast_2024` (\\$703,081,496.10) |
| Retail \\$44.2M new money | Growth Overview, tier chart title | `growth_split_by(…, "client_tier")` | `test_summary_segment_claims_2024` (\\$44,184,047.61; A7 export) |
| 45.53 bps effective fee rate | Advisor Explorer, heading | `effective_fee_rate_bps` | `test_2024_firm_kpis` (A6 design question b: 45.5323) |
| 6 above / 2 below, of 25 advisors | Advisor Explorer, heading and scorecard | `advisor_scorecard`, `fee_flag` | `test_summary_segment_claims_2024`; 25 advisors in `test_segments_add_up_to_the_firm` |
"""
)
