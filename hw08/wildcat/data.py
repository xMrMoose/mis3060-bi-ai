"""Data layer for the Wildcat Capital Insights app: load the CSVs and build the tables the pages read.

Extended from ICE 13 `wildcat_data.py`. No Streamlit code here: `streamlit_app.py` wraps these
functions in `@st.cache_data`, so the raw facts are read once.
"""

from pathlib import Path

import pandas as pd

# This file sits in hw08/wildcat/, one folder below hw08/, so the data folder is found from the
# folder above: hw08/data/wildcat (not hw08/wildcat/data/wildcat, which does not exist).
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# The six files the app uses, and which of their columns hold dates.
TABLES = {
    "dim_client": [],
    "dim_advisor": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the six CSV files into a dict of DataFrames keyed by file name, with an `advisor` full-name column."""
    tables = {}
    for name, date_columns in TABLES.items():
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=date_columns)

    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id: balances (AUM, clients, alpha parts) and flows (fees, net flows)."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots: balances. Added across clients within one month only, never across months.
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id", how="left", validate="many_to_one")
    snap["month"] = snap["snapshot_date"]
    # Alpha parts count only rows whose return is not flagged as suspect (is_return_suspect = 0),
    # in both the numerator and the denominator, as the Assignment 6 AUM-Weighted Alpha does.
    clean = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)
    aum = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # b. Fees: fees charged and the AUM they were charged on.
    fees = tables["fact_fees"].merge(tiers, on="client_id", how="left", validate="many_to_one")
    fees["month"] = fees["fee_date"]
    fee_totals = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions: net flows = deposits minus withdrawals (other types are not client money in or out).
    txns = tables["fact_transactions"]
    txns = txns[txns["txn_type"].isin(["Deposit", "Withdrawal"])]
    txns = txns.merge(tiers, on="client_id", how="left", validate="many_to_one")
    # Move each date to the first day of its month, in the same date type as snapshot_date,
    # so the three tables line up when joined.
    month_start = txns["txn_date"].dt.to_period("M").dt.to_timestamp()
    txns["month"] = month_start.astype(snap["month"].dtype)
    sign = txns["txn_type"].map({"Deposit": 1, "Withdrawal": -1})
    txns["signed_amount"] = sign * txns["amount"]
    flows = txns.groupby(KEYS, as_index=False).agg(net_flows=("signed_amount", "sum"))

    # d. Join a, b and c, keeping rows that appear in any of them.
    monthly = aum.merge(fee_totals, on=KEYS, how="outer").merge(flows, on=KEYS, how="outer")
    numbers = ["ending_aum", "clients", "alpha_num", "alpha_den", "fees", "fee_basis", "net_flows"]
    monthly[numbers] = monthly[numbers].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left", validate="many_to_one")
    monthly["year"] = monthly["month"].dt.year

    columns = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
               "ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den"]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """One row per client x month: the snapshot's balance and YTD returns, with client, advisor, region and benchmark names."""
    clients = tables["dim_client"][["client_id", "first_name", "last_name", "client_tier", "risk_profile"]]
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    benchmarks = tables["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark"})

    snap = tables["fact_portfolio_snapshot"]
    rows = (snap.merge(clients, on="client_id", how="left", validate="many_to_one")
                .merge(advisors, on="advisor_id", how="left", validate="many_to_one")
                .merge(benchmarks, on="benchmark_id", how="left", validate="many_to_one"))
    rows["month"] = rows["snapshot_date"]
    rows["year"] = rows["month"].dt.year
    rows["client"] = rows["first_name"] + " " + rows["last_name"]

    columns = ["month", "year", "client_id", "client", "client_tier", "risk_profile", "advisor_id",
               "advisor", "region", "benchmark", "aum", "return_ytd", "benchmark_return_ytd",
               "active_alpha_ytd", "is_return_suspect"]
    return rows[columns].sort_values(["client_id", "month"]).reset_index(drop=True)
