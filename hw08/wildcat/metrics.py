"""KPI functions for the Wildcat Capital Insights app, mirroring the Assignment 6 measures.

Each function takes a DataFrame shaped like `build_monthly()` (or, for the client functions, like
`client_snapshots()`), already filtered by the caller, and returns one number. Business rules:
- AUM, clients and the alpha parts are balances: read at the last month in the frame, never summed
  across months.
- Fees and net flows are flows: summed.
- Rates are recomputed from sums, never averaged.
- A missing prior year gives NaN, not zero.

No Streamlit code here, so pytest can import and test it directly.
"""

import pandas as pd

NAN = float("nan")

# Alpha Signal thresholds from Assignment 6: alpha is stored as a decimal, so 0.02 = 2 percentage points.
ALPHA_THRESHOLD = 0.02

# Advisor fee-rate flag: an advisor more than 2 bps from the selection's Effective Fee Rate is flagged.
# In 2024 the advisors' gaps range from −3.4 to +8.2 bps around the firm's 45.53 bps.
FEE_FLAG_BPS = 2.0

# money() picks the largest unit whose rounded value is at least 1.
_MONEY_SCALES = [(1e9, "B", 2), (1e6, "M", 1), (1e3, "K", 1), (1, "", 0)]


def _ratio(numerator, denominator):
    """numerator ÷ denominator, or NaN when the denominator is 0 or missing (like DAX DIVIDE)."""
    if pd.isna(denominator) or denominator == 0:
        return NAN
    return float(numerator / denominator)


def _last_month(df):
    """The rows of the last month in df: the date every balance is read on."""
    return df[df["month"] == df["month"].max()]


def ending_aum(df):
    """Ending AUM: sum of AUM on the last month in df, never summed across months (NaN if df is empty)."""
    if df.empty:
        return NAN
    return float(_last_month(df)["ending_aum"].sum())


def ending_clients(df):
    """Ending Clients: number of clients with a snapshot on the last month in df (0 if df is empty)."""
    if df.empty:
        return 0
    return int(_last_month(df)["clients"].sum())


def avg_aum_per_client(df):
    """Avg AUM per Client: Ending AUM ÷ Ending Clients, both read on the last month."""
    return _ratio(ending_aum(df), ending_clients(df))


def total_fees(df):
    """Total Fees: sum of monthly fees charged."""
    return float(df["fees"].sum())


def net_flows(df):
    """Net Flows: sum of deposits minus withdrawals."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Effective Fee Rate (bps): total fees × 12 × 10,000 ÷ sum of the AUM basis on the fee rows."""
    return _ratio(df["fees"].sum() * 12 * 10_000, df["fee_basis"].sum())


def fee_yield_bps(df):
    """Fee Yield (bps): total fees × 12 × 10,000 ÷ sum of monthly AUM (all managed months, billed or not)."""
    return _ratio(df["fees"].sum() * 12 * 10_000, df["ending_aum"].sum())


def growth_split(df, year):
    """Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change = AUM change − Net Flows, Organic Growth = Net Flows ÷ Ending AUM LY."""
    this_year = df[df["year"] == year]
    prior_year = df[df["year"] == year - 1]

    end = ending_aum(this_year)
    end_ly = ending_aum(prior_year)  # NaN for the first year: there is no prior December
    flows = net_flows(this_year)
    change = end - end_ly
    market = change - flows

    return {
        "ending_aum": end,
        "ending_aum_ly": end_ly,
        "aum_change": change,
        "aum_yoy_pct": _ratio(change, end_ly),
        "net_flows": flows,
        "market_change": market,
        "organic_growth_rate": _ratio(flows, end_ly),
        "net_flows_share": _ratio(flows, change),
        "market_change_share": _ratio(market, change),
    }


def growth_split_by(df, year, by):
    """growth_split for each value of column `by` (e.g. client_tier or region): one row per segment."""
    rows = [{by: segment, **growth_split(group, year)} for segment, group in df.groupby(by)]
    return pd.DataFrame(rows)


def weighted_alpha(df):
    """AUM-Weighted Alpha: Σ(aum × active_alpha_ytd) ÷ Σ aum on the last month, suspect returns excluded."""
    if df.empty:
        return NAN
    last = _last_month(df)
    return _ratio(last["alpha_num"].sum(), last["alpha_den"].sum())


def advisor_scorecard(df):
    """One row per advisor: Ending AUM, Ending Clients, Effective Fee Rate, gap vs. the whole frame's rate, and a ±2 bps flag."""
    firm_rate = effective_fee_rate_bps(df)
    rows = []
    for (advisor_id, advisor, region), book in df.groupby(["advisor_id", "advisor", "region"]):
        rate = effective_fee_rate_bps(book)
        rows.append({
            "advisor_id": advisor_id,
            "advisor": advisor,
            "region": region,
            "ending_aum": ending_aum(book),
            "ending_clients": ending_clients(book),
            "fee_rate_bps": rate,
            "gap_bps": rate - firm_rate,
        })
    card = pd.DataFrame(rows)
    card["flag"] = card["gap_bps"].map(fee_flag)
    return card.sort_values("ending_aum", ascending=False, ignore_index=True)


def fee_flag(gap_bps):
    """Fee-rate flag: 'Above firm' if the gap is > +2 bps, 'Below firm' if < −2 bps, otherwise 'In line'."""
    if pd.isna(gap_bps):
        return "n/a"
    if gap_bps > FEE_FLAG_BPS:
        return "Above firm"
    if gap_bps < -FEE_FLAG_BPS:
        return "Below firm"
    return "In line"


def aum_by_month(df):
    """Ending AUM for each month: AUM added across tiers and advisors within a month, never across months."""
    return df.groupby("month", as_index=False)["ending_aum"].sum()


def top_clients(snapshots, n=10):
    """The n largest clients by AUM on the last month of a client_snapshots() frame, with each one's share of that month's AUM."""
    last = _last_month(snapshots)
    top = last.nlargest(n, "aum").reset_index(drop=True)
    top.insert(0, "rank", range(1, len(top) + 1))
    top["share"] = top["aum"] / last["aum"].sum()
    return top


def top_client_share(snapshots, n=10):
    """Top 10 Client Share: AUM of the n largest clients ÷ all AUM, both on the last month."""
    if snapshots.empty:
        return NAN
    last = _last_month(snapshots)
    return _ratio(last["aum"].nlargest(n).sum(), last["aum"].sum())


def alpha_signal(alpha):
    """Alpha Signal: 'Outperforming' if alpha ≥ +2.00%, 'Lagging' if ≤ −2.00%, otherwise 'In line' ('n/a' if missing)."""
    if pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_THRESHOLD:
        return "Outperforming"
    if alpha <= -ALPHA_THRESHOLD:
        return "Lagging"
    return "In line"


def money(value, scale=None, unit=None, decimals=None):
    """Dollar text with the sign first and an automatic unit: 12.7e9 → '$12.73B', -1.2e6 → '-$1.2M', NaN → 'n/a'."""
    if value is None or pd.isna(value):
        return "n/a"
    if scale is None:
        # Pick the largest unit that still shows at least 1 after rounding (999,960 → '$1.0M', not '$1,000.0K').
        for scale, unit, default_decimals in _MONEY_SCALES:
            if round(abs(value) / scale, default_decimals) >= 1:
                break
        decimals = default_decimals if decimals is None else decimals
    text = f"{abs(value) / scale:,.{decimals}f}"
    sign = "-" if value < 0 and float(text.replace(",", "")) != 0 else ""
    return f"{sign}${text}{unit}"


def pct(value, decimals=2):
    """Percent text from a fraction: 0.19583 → '19.58%', NaN → 'n/a'."""
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:.{decimals}%}"


def bps(value, decimals=2):
    """Basis-point text: 45.534 → '45.53 bps', NaN → 'n/a'."""
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:,.{decimals}f} bps"
