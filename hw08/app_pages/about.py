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

st.header("Summary for the managing director")
st.info("The audited, AI-assisted 2024 summary is added in Part F.", icon=":material/edit_note:")
