# 00_make_extract.py
# HW7 Part A (item 5): build data/growth_extract.csv, one row per year x client tier x region,
# with pandas from the same Wildcat Capital Clean CSVs the Assignment 6 script reads
# (hw06/data/clean/). Nothing here comes from Power BI.
# Author: Jonah Karst
# Generated: 2026-11-29 (drafted in Claude Code)
#
# Run from the repo root:  python hw07/scripts/00_make_extract.py
# Exit codes: 0 extract written, 2 bad input (nothing written; any old extract is deleted first).
#
# Columns (see data/README.md):
#   ending_aum     balance: sum of aum on the year's December snapshot (dated YYYY-12-01)
#   ending_aum_ly  balance: the same cell's ending_aum one year earlier (blank in the first year)
#   net_flows      flow:    deposits minus withdrawals over the calendar year
#   market_change  flow:    ending_aum - ending_aum_ly - net_flows (blank in the first year)
#
# Relationships follow the Power BI model (hw06/claude/model_metadata.md):
#   tier    fact[client_id]  -> dim_client[client_id]   -> dim_client[client_tier]
#   region  fact[advisor_id] -> dim_advisor[advisor_id] -> dim_advisor[region]
# The model has no dim_client -> dim_advisor relationship, so region comes from each fact
# table's own advisor_id, not from dim_client[advisor_id].

import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = HW_DIR.parent
DATA_DIR = REPO_DIR / "hw06" / "data" / "clean"   # the files 01_reconcile_measures.py reads
OUTPUT = HW_DIR / "data" / "growth_extract.csv"

COLUMNS = ["year", "client_tier", "region", "ending_aum", "ending_aum_ly", "net_flows",
           "market_change"]


class ExtractError(Exception):
    pass


def shown(path):
    """A path relative to the repo when it is inside it, for the run log."""
    path = Path(path).resolve()
    return path.relative_to(REPO_DIR) if path.is_relative_to(REPO_DIR) else path


# ── Loading and validation (same rules as hw06/scripts/01_reconcile_measures.py) ──
def read_csv(name, columns):
    path = DATA_DIR / f"{name}.csv"
    if not path.exists():
        raise ExtractError(f"Missing data file: {path}")
    return pd.read_csv(path, usecols=columns)


def parse_dates(df, col, name):
    dates = pd.to_datetime(df[col], format="%Y-%m-%d", errors="coerce")
    if dates.isna().any():
        raise ExtractError(f"{name}: {col} has blank or non-ISO dates")
    return dates


def require_numeric(df, cols, name):
    """Every value present and numeric, so a sum can't silently become 0 or text."""
    for col in cols:
        values = pd.to_numeric(df[col], errors="coerce")
        if values.isna().any():
            raise ExtractError(f"{name}: {col} has {int(values.isna().sum())} blank or "
                               f"non-numeric values")
        df[col] = values


def attach_dimensions(df, clients, advisors, name):
    """Tier through client_id and region through the fact's own advisor_id, as in the model."""
    df = df.merge(clients[["client_id", "client_tier"]], on="client_id", how="left",
                  validate="many_to_one")
    if df.client_tier.isna().any():
        raise ExtractError(f"{name}: client_id not found in dim_client")
    df = df.merge(advisors, on="advisor_id", how="left", validate="many_to_one")
    if df.region.isna().any():
        raise ExtractError(f"{name}: advisor_id not found in dim_advisor")
    return df


def load_data():
    clients = read_csv("dim_client", ["client_id", "client_tier", "advisor_id"])
    advisors = read_csv("dim_advisor", ["advisor_id", "region"])
    calendar = read_csv("dim_date", ["date"])
    snaps = read_csv("fact_portfolio_snapshot", ["client_id", "advisor_id", "snapshot_date", "aum"])
    txns = read_csv("fact_transactions", ["client_id", "advisor_id", "txn_date", "txn_type",
                                          "amount"])

    if clients.client_id.duplicated().any() or clients.client_tier.isna().any():
        raise ExtractError("dim_client must have one row and a tier per client_id")
    if advisors.advisor_id.duplicated().any() or advisors.region.isna().any():
        raise ExtractError("dim_advisor must have one row and a region per advisor_id")
    calendar_dates = parse_dates(calendar, "date", "dim_date")

    require_numeric(snaps, ["aum", "advisor_id"], "snapshots")
    require_numeric(txns, ["amount", "advisor_id"], "transactions")

    for name, df, date_col in [("snapshots", snaps, "snapshot_date"),
                               ("transactions", txns, "txn_date")]:
        df[date_col] = parse_dates(df, date_col, name)
        # Power BI reaches dim_date through this date; a fact date outside the calendar
        # would drop out of every year slicer.
        outside = ~df[date_col].isin(calendar_dates)
        if outside.any():
            raise ExtractError(f"{name}: {int(outside.sum())} {date_col} values not in dim_date")

    if snaps.duplicated(["client_id", "snapshot_date"]).any():
        raise ExtractError("snapshots: more than one row per client per date (grain broken)")

    # Informational: where a fact row's advisor differs from the client's listed advisor,
    # the model (and this script) use the fact row's advisor.
    for name, df in [("snapshots", snaps), ("transactions", txns)]:
        listed = df.client_id.map(clients.set_index("client_id").advisor_id)
        print(f"  {name}: {int((df.advisor_id != listed).sum())} rows whose advisor differs "
              f"from dim_client[advisor_id]")

    snaps = attach_dimensions(snaps, clients, advisors, "snapshots")
    txns = attach_dimensions(txns, clients, advisors, "transactions")
    snaps["year"] = snaps.snapshot_date.dt.year
    txns["year"] = txns.txn_date.dt.year

    # DAX compares text without regard to case: txn_type = "Deposit" also matches "deposit".
    txns["raw_txn_type"] = txns.txn_type
    txns["txn_type"] = txns.txn_type.str.casefold()
    if not {"deposit", "withdrawal"} <= set(txns.txn_type):
        raise ExtractError("transactions: Deposit or Withdrawal type missing")

    years = sorted(calendar_dates.dt.year.unique())
    tiers = sorted(clients.client_tier.unique())
    regions = sorted(advisors.region.unique())
    return snaps, txns, years, tiers, regions


# ── Extract ───────────────────────────────────────────────────────────────────
KEYS = ["year", "client_tier", "region"]


def ending_balances(snaps, years):
    """Sum of aum on each year's December snapshot, per tier x region.

    Ending AUM in Power BI takes the last date in the filter that has snapshot rows
    (LASTNONBLANK). The script requires that date to be the firm's December snapshot in every
    year and in every cell that has data, so 'December snapshot' and the DAX agree.
    """
    last_date = snaps.groupby("year").snapshot_date.max()
    for year in years:
        if year not in last_date.index or last_date[year].month != 12:
            raise ExtractError(f"{year}: no December snapshot")
    cell_last = snaps.groupby(KEYS).snapshot_date.max()
    year_last = cell_last.index.get_level_values("year").map(last_date)
    early = cell_last[cell_last.values != year_last.values]
    if len(early):
        raise ExtractError(f"Cells whose last snapshot is before December (Ending AUM would use "
                           f"an earlier date): {early.to_dict()}")
    december = snaps[snaps.snapshot_date.eq(snaps.year.map(last_date))]
    return december.groupby(KEYS).aum.sum()


def annual_net_flows(txns):
    """Net Flows: deposits minus withdrawals, as in the Net Flows measure."""
    signed = np.select([txns.txn_type.eq("deposit"), txns.txn_type.eq("withdrawal")],
                       [txns.amount, -txns.amount], default=np.nan)
    flows = txns.assign(signed=signed).dropna(subset=["signed"])
    return flows.groupby(KEYS).signed.sum()


def build_extract(snaps, txns, years, tiers, regions):
    # Every year x tier x region, so an empty cell still gets a row.
    grid = pd.DataFrame(list(product(years, tiers, regions)), columns=KEYS)
    extract = grid.merge(ending_balances(snaps, years).rename("ending_aum").reset_index(),
                         on=KEYS, how="left")
    extract = extract.merge(annual_net_flows(txns).rename("net_flows").reset_index(),
                            on=KEYS, how="left")

    # Same cell, one year earlier. The first year has no prior year: left blank, row kept.
    prior = extract[KEYS + ["ending_aum"]].assign(year=lambda d: d.year + 1)
    extract = extract.merge(prior.rename(columns={"ending_aum": "ending_aum_ly"}), on=KEYS,
                            how="left")
    extract["market_change"] = extract.ending_aum - extract.ending_aum_ly - extract.net_flows

    expected_rows = len(years) * len(tiers) * len(regions)
    if len(extract) != expected_rows or extract.duplicated(KEYS).any():
        raise ExtractError(f"Expected {expected_rows} unique rows, got {len(extract)}")
    first = extract.year.eq(years[0])
    if extract.loc[first, ["ending_aum_ly", "market_change"]].notna().any(axis=None):
        raise ExtractError("First-year rows must leave ending_aum_ly and market_change blank")
    if extract.loc[~first, ["ending_aum", "ending_aum_ly", "net_flows"]].isna().any(axis=None):
        raise ExtractError("A cell after the first year is missing a balance or a flow")
    return extract[COLUMNS]


def print_summary(extract, snaps, txns, years):
    """Firm totals per year, recomputed straight from the facts, so the cells add back up.

    This checks the grouping only: the flow total uses the same type matching as
    annual_net_flows, so the raw txn_type values counted are printed for a visual check.
    """
    raw_types = txns.groupby("txn_type").raw_txn_type.unique()
    for kind in ["deposit", "withdrawal"]:
        print(f"  {kind} rows match txn_type values: {sorted(raw_types.get(kind, []))}")
    print(f"\n  {'year':>4}  {'ending_aum':>20}  {'net_flows':>17}  {'market_change':>17}")
    for year in years:
        cells = extract[extract.year.eq(year)]
        dec = snaps[snaps.snapshot_date.eq(snaps.loc[snaps.year.eq(year), "snapshot_date"].max())]
        # rtol=0: at $12.7B np.isclose's default relative tolerance would let ~$127k through.
        if not np.isclose(cells.ending_aum.sum(), dec.aum.sum(), rtol=0, atol=0.005):
            raise ExtractError(f"{year}: cells don't add up to the firm's December AUM")
        yr_txns = txns[txns.year.eq(year)]
        firm_flows = (yr_txns.loc[yr_txns.txn_type.eq("deposit"), "amount"].sum()
                      - yr_txns.loc[yr_txns.txn_type.eq("withdrawal"), "amount"].sum())
        if not np.isclose(cells.net_flows.sum(), firm_flows, rtol=0, atol=0.005):
            raise ExtractError(f"{year}: cells don't add up to the firm's net flows")
        mc = cells.market_change.sum(min_count=1)
        mc_text = "" if pd.isna(mc) else f"{mc:,.2f}"
        print(f"  {year:>4}  {cells.ending_aum.sum():>20,.2f}  {cells.net_flows.sum():>17,.2f}  "
              f"{mc_text:>17}")


def main():
    try:
        # A failed run must not leave an older extract looking current.
        OUTPUT.unlink(missing_ok=True)
        print(f"Reading {shown(DATA_DIR)}")
        snaps, txns, years, tiers, regions = load_data()
        extract = build_extract(snaps, txns, years, tiers, regions)
        print_summary(extract, snaps, txns, years)
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        # Every source amount is in cents, so rounding to cents only removes float noise.
        extract.round(2).to_csv(OUTPUT, index=False)
    # ValueError: a missing column (read_csv usecols); MergeError: a duplicated dimension key;
    # OSError: the extract is open in Excel/Power BI and can't be replaced.
    except (ExtractError, ValueError, pd.errors.MergeError, OSError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 2
    print(f"\nWrote {len(extract)} rows ({len(years)} years x {len(tiers)} tiers x "
          f"{len(regions)} regions) to {shown(OUTPUT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
