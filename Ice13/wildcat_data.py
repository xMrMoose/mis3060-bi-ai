"""Data layer for the Wildcat Streamlit dashboard.

This file loads the Wildcat CSV files and builds one monthly table that the
dashboard's KPI functions will read from.
"""

from pathlib import Path

import pandas as pd

# The data folder sits next to this file: <this folder>/data/wildcat
DATA_DIR = Path(__file__).resolve().parent / "data" / "wildcat"

# The five files we use, and which of their columns hold dates.
TABLES = {
    "dim_client": [],
    "dim_advisor": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the five CSV files and return them in a dictionary keyed by file name."""
    tables = {}
    for name, date_columns in TABLES.items():
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=date_columns)

    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    return tables


def build_monthly(tables):
    """Return one row per month x client_tier x advisor_id."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots: AUM and client count.
    # AUM is a balance, so we add it across clients within one month only.
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    aum = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
    )

    # b. Fees: fees charged and the AUM they were charged on.
    fees = tables["fact_fees"].merge(tiers, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_totals = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions: net flows = deposits minus withdrawals.
    txns = tables["fact_transactions"]
    txns = txns[txns["txn_type"].isin(["Deposit", "Withdrawal"])]
    txns = txns.merge(tiers, on="client_id", how="left")
    # Move each date to the first day of its month, stored in the same
    # date format as snapshot_date so the three tables line up when joined.
    month_start = txns["txn_date"].dt.to_period("M").dt.to_timestamp()
    txns["month"] = month_start.astype(snap["month"].dtype)
    sign = txns["txn_type"].map({"Deposit": 1, "Withdrawal": -1})
    txns["signed_amount"] = sign * txns["amount"]
    flows = txns.groupby(KEYS, as_index=False).agg(net_flows=("signed_amount", "sum"))

    # d. Join a, b and c, keeping rows that appear in any of them.
    monthly = aum.merge(fee_totals, on=KEYS, how="outer").merge(flows, on=KEYS, how="outer")
    numbers = ["ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    monthly[numbers] = monthly[numbers].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
               "ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def _year_kpis(monthly, year):
    """The four headline KPIs for one calendar year, or None if the year has no rows."""
    rows = monthly[monthly["year"] == year]
    if rows.empty:
        return None
    last_month = rows["month"].max()

    # Ending AUM is a balance: take the last month of the year, never a sum of months.
    ending_aum = rows.loc[rows["month"] == last_month, "ending_aum"].sum()
    fees = rows["fees"].sum()
    net_flows = rows["net_flows"].sum()

    return {
        "ending_aum": ending_aum,
        "total_fees": fees,
        "net_flows": net_flows,
        "fee_rate_bps": fee_rate_bps(fees, rows["fee_basis"].sum()),
    }


def fee_rate_bps(fees, fee_basis):
    """Effective fee rate in basis points, from summed fees and summed fee basis.

    Fees are monthly charges, so x 12 annualizes them; x 10,000 turns a rate into bps.
    Works on single numbers or on whole columns.
    """
    return fees * 12 * 10_000 / fee_basis


def fees_by_tier(monthly, year):
    """Total fees per client tier for one year, largest first."""
    rows = monthly[monthly["year"] == year]
    return (rows.groupby("client_tier", as_index=False)["fees"].sum()
            .sort_values("fees", ascending=False, ignore_index=True))


def top_advisors(monthly, year, n=10):
    """The n advisors with the most fees in one year, largest first.

    Columns: advisor, region, fees, fee_rate_bps. The fee rate is recomputed
    from each advisor's summed fees and summed fee basis, never averaged.
    """
    rows = monthly[monthly["year"] == year]
    table = rows.groupby(["advisor_id", "advisor", "region"], as_index=False)[["fees", "fee_basis"]].sum()
    table["fee_rate_bps"] = fee_rate_bps(table["fees"], table["fee_basis"])
    top = table.nlargest(n, "fees").reset_index(drop=True)
    return top[["advisor", "region", "fees", "fee_rate_bps"]]


def aum_by_month(monthly):
    """Firm-wide Ending AUM for every month: one row per month.

    AUM is a balance, so it is added across tiers and advisors within one
    month only, never across months.
    """
    return monthly.groupby("month", as_index=False)["ending_aum"].sum()


def kpi_summary(monthly, year):
    """Return each KPI for `year`, plus its % change vs the year before.

    Result: {"ending_aum": {"value": ..., "pct_change": ...}, ...}
    pct_change is a fraction (0.196 means +19.6%). It is None when the year
    before has no data (the first year), or its value was 0.
    Returns None if `year` itself has no data.
    """
    current = _year_kpis(monthly, year)
    if current is None:
        return None
    previous = _year_kpis(monthly, year - 1)
    summary = {}
    for name, value in current.items():
        before = previous[name] if previous else None
        summary[name] = {
            "value": value,
            "pct_change": (value - before) / abs(before) if before else None,
        }
    return summary
