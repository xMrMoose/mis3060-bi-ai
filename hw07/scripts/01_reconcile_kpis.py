# 01_reconcile_kpis.py
# HW7 Part D: reconcile every dashboard KPI for 2024 against an independent pandas recompute.
# Extends hw06/scripts/01_reconcile_measures.py (Assignment 6): same source CSVs, same measure
# twins, same output columns and tolerances, plus a region dimension and the growth measures
# (Market Change and the two shares of the AUM change shown on the Page 1 cards).
# The pandas side never reads powerbi_values.csv; that file is only compared against.
# Author: Jonah Karst
# Generated: 2026-11-29 (drafted in Claude Code)
#
# Run from the repo root:  python hw07/scripts/01_reconcile_kpis.py
# Exit codes: 0 all rows match, 1 at least one mismatch, 2 bad input (no report written).

import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = HW_DIR.parent / "hw06" / "data" / "clean"   # the files Assignment 6 reads
REPORTS_DIR = HW_DIR / "reports"
POWERBI_VALUES = REPORTS_DIR / "powerbi_values.csv"
OUTPUT = REPORTS_DIR / "kpi_reconciliation.csv"

# Tolerances as in Assignment 6: 0.01 for currency, 0.0001 for ratios, exact for counts and text.
CURRENCY = ["Total Fees", "Net Flows", "Ending AUM", "Ending AUM LY", "Market Change",
            "Avg AUM per Client"]
RATIO = ["AUM YoY %", "Organic Growth Rate", "Net Flows % of AUM Change",
         "Market Change % of AUM Change", "Fee Yield (bps)", "AUM-Weighted Alpha",
         "Top 10 Client Share"]
COUNT = ["Ending Clients"]
TEXT = ["Alpha Signal"]
TOLERANCE = {**{m: 0.01 for m in CURRENCY}, **{m: 0.0001 for m in RATIO}, **{m: 0 for m in COUNT}}
ALL_MEASURES = CURRENCY + RATIO + COUNT + TEXT

# Required coverage (brief, Part D.2), all for 2024:
YEAR = 2024
PAGE1_CARDS = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change",
               "Organic Growth Rate", "Net Flows % of AUM Change", "Market Change % of AUM Change"]
SPLIT = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change"]   # each tier and each region
PAGE2_TIER = "UHNW"                                                     # the tier chosen for Page 2
PAGE2_CARDS = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
               "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]

SIGNAL_THRESHOLD = 0.02   # Alpha Signal: >= +2% Outperforming, <= -2% Lagging
TOP_N = 10


class ReconcileError(Exception):
    pass


# ── Slices ────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Slice:
    """A filter context: an inclusive date window, optionally one client tier and one region."""
    start: pd.Timestamp
    end: pd.Timestamp
    tier: str | None = None
    region: str | None = None

    def shift(self, years=0, months=0):
        """The same slice moved back in time, like SAMEPERIODLASTYEAR / DATEADD.

        A window ending on a month end still ends on one after the shift (Nov 1-30 -> Oct 1-31).
        """
        offset = pd.DateOffset(years=years, months=months)
        end = self.end - offset
        if self.end.is_month_end:
            end += pd.offsets.MonthEnd(0)
        return replace(self, start=self.start - offset, end=end)


def parse_slice(label, tiers, regions):
    """'year=YYYY' with optional '|client_tier=T' and/or '|region=R' -> Slice."""
    parts = dict(p.split("=", 1) for p in label.split("|") if "=" in p)
    if len(parts) != label.count("|") + 1 or set(parts) - {"year", "client_tier", "region"}:
        raise ReconcileError(f"Unrecognized slice label: {label!r}")
    if not parts.get("year", "").isdigit():
        raise ReconcileError(f"Slice needs year=YYYY: {label!r}")
    year = int(parts["year"])
    tier, region = parts.get("client_tier"), parts.get("region")
    if tier is not None and tier not in tiers:
        raise ReconcileError(f"Unknown client_tier in slice {label!r}")
    if region is not None and region not in regions:
        raise ReconcileError(f"Unknown region in slice {label!r}")
    return Slice(pd.Timestamp(year=year, month=1, day=1), pd.Timestamp(year=year, month=12, day=31),
                 tier, region)


# ── Data (validation rules from Assignment 6, plus the advisor -> region join) ────
def read_csv(name, columns):
    path = DATA_DIR / f"{name}.csv"
    if not path.exists():
        raise ReconcileError(f"Missing data file: {path}")
    try:
        return pd.read_csv(path, usecols=columns)
    except ValueError as err:   # a required column is missing
        raise ReconcileError(f"{name}: {err}") from None


def parse_dates(df, col, name):
    dates = pd.to_datetime(df[col], format="%Y-%m-%d", errors="coerce")
    if dates.isna().any():
        raise ReconcileError(f"{name}: {col} has blank or non-ISO dates")
    return dates


def require_numeric(df, cols, name):
    """Every value present and numeric, so a SUM can't silently become 0 or text."""
    for col in cols:
        values = pd.to_numeric(df[col], errors="coerce")
        if values.isna().any():
            raise ReconcileError(f"{name}: {col} has {int(values.isna().sum())} blank or "
                                 f"non-numeric values")
        df[col] = values


def load_data():
    clients = read_csv("dim_client", ["client_id", "client_tier"])
    advisors = read_csv("dim_advisor", ["advisor_id", "region"])
    calendar = read_csv("dim_date", ["date"])
    snapshots = read_csv("fact_portfolio_snapshot", ["client_id", "advisor_id", "snapshot_date",
                                                     "aum", "active_alpha_ytd", "is_return_suspect"])
    fees = read_csv("fact_fees", ["client_id", "advisor_id", "fee_date", "amount"])
    txns = read_csv("fact_transactions", ["client_id", "advisor_id", "txn_date", "txn_type", "amount"])

    if clients.client_id.duplicated().any() or clients.client_tier.isna().any():
        raise ReconcileError("dim_client must have one row and a tier per client_id")
    if advisors.advisor_id.duplicated().any() or advisors.region.isna().any():
        raise ReconcileError("dim_advisor must have one row and a region per advisor_id")
    calendar_dates = parse_dates(calendar, "date", "dim_date")

    require_numeric(snapshots, ["aum", "active_alpha_ytd", "is_return_suspect", "advisor_id"],
                    "snapshots")
    require_numeric(fees, ["amount", "advisor_id"], "fees")
    require_numeric(txns, ["amount", "advisor_id"], "transactions")

    facts = {}
    for name, df, date_col in [("snapshots", snapshots, "snapshot_date"),
                               ("fees", fees, "fee_date"), ("txns", txns, "txn_date")]:
        df[date_col] = parse_dates(df, date_col, name)
        # Power BI reaches dim_date through this date. A fact date outside the calendar would
        # still count in an unfiltered DAX SUM but be dropped by the pandas date window.
        outside = ~df[date_col].isin(calendar_dates)
        if outside.any():
            raise ReconcileError(f"{name}: {int(outside.sum())} {date_col} values not in dim_date")
        # Tier through client_id; region through the fact's own advisor_id, as in the model
        # (there is no dim_client -> dim_advisor relationship).
        df = df.merge(clients, on="client_id", how="left", validate="many_to_one")
        if df.client_tier.isna().any():
            raise ReconcileError(f"{name}: client_id not found in dim_client")
        df = df.merge(advisors, on="advisor_id", how="left", validate="many_to_one")
        if df.region.isna().any():
            raise ReconcileError(f"{name}: advisor_id not found in dim_advisor")
        facts[name] = df.rename(columns={date_col: "date"})

    snaps = facts["snapshots"]
    if not snaps.is_return_suspect.isin([0, 1]).all():
        raise ReconcileError("snapshots: is_return_suspect must be 0 or 1")
    if snaps.duplicated(["client_id", "date"]).any():
        raise ReconcileError("snapshots: more than one row per client per date (grain broken)")
    # DAX compares text without regard to case: txn_type = "Deposit" also matches "deposit".
    txn_type = facts["txns"].txn_type.str.casefold()
    if not {"deposit", "withdrawal"} <= set(txn_type):
        raise ReconcileError("transactions: Deposit or Withdrawal type missing")
    facts["txns"] = facts["txns"].assign(txn_type=txn_type)

    # DAX groups text without regard to case, so 'West' and 'west' would be one member there
    # but two here. The data has none; stop rather than reconcile a split the model doesn't make.
    for name, values in [("client_tier", clients.client_tier), ("region", advisors.region)]:
        distinct = values.unique()
        if len({v.casefold() for v in distinct}) != len(distinct):
            raise ReconcileError(f"{name} has values that differ only by case: {sorted(distinct)}")
    return facts, sorted(clients.client_tier.unique()), sorted(advisors.region.unique())


# ── Measures (pandas twins of the DAX in the hw07 model) ──────────────────────
def divide(numerator, denominator):
    """DAX DIVIDE: blank when either side is blank or the denominator is 0."""
    if pd.isna(numerator) or pd.isna(denominator) or denominator == 0:
        return np.nan
    return numerator / denominator


def dax_subtract(a, b):
    """DAX a - b: BLANK counts as 0 unless both sides are BLANK."""
    if pd.isna(a) and pd.isna(b):
        return np.nan
    return np.nan_to_num(a) - np.nan_to_num(b)


def rows_in(df, s):
    mask = df.date.between(s.start, s.end)
    if s.tier is not None:
        mask &= df.client_tier.eq(s.tier)
    if s.region is not None:
        mask &= df.region.eq(s.region)
    return df[mask]


def blank_sum(series):
    """SUM over no rows is BLANK in DAX, not 0."""
    return series.sum() if len(series) else np.nan


class Measures:
    def __init__(self, facts):
        self.snaps, self.fees, self.txns = facts["snapshots"], facts["fees"], facts["txns"]
        self.by_name = {
            "Total Fees": self.total_fees, "Net Flows": self.net_flows,
            "Ending AUM": self.ending_aum, "Ending AUM LY": self.ending_aum_ly,
            "AUM YoY %": self.aum_yoy, "Market Change": self.market_change,
            "Organic Growth Rate": self.organic_growth_rate,
            "Net Flows % of AUM Change": self.net_flows_share,
            "Market Change % of AUM Change": self.market_change_share,
            "Ending Clients": self.ending_clients, "Avg AUM per Client": self.avg_aum_per_client,
            "Fee Yield (bps)": self.fee_yield_bps, "AUM-Weighted Alpha": self.aum_weighted_alpha,
            "Alpha Signal": self.alpha_signal, "Top 10 Client Share": self.top10_client_share,
        }
        if set(self.by_name) != set(ALL_MEASURES):
            raise ReconcileError("Measure list and pandas twins are out of step")

    def last_snapshot_rows(self, s):
        """Snapshot rows on the last date that has data in the slice (LASTNONBLANK)."""
        snaps = rows_in(self.snaps, s)
        return snaps[snaps.date.eq(snaps.date.max())] if len(snaps) else snaps

    def total_fees(self, s):
        return blank_sum(rows_in(self.fees, s).amount)

    def net_flows(self, s):
        txns = rows_in(self.txns, s)
        deposits = blank_sum(txns.loc[txns.txn_type.eq("deposit"), "amount"])
        withdrawals = blank_sum(txns.loc[txns.txn_type.eq("withdrawal"), "amount"])
        return dax_subtract(deposits, withdrawals)

    def ending_aum(self, s):
        return blank_sum(self.last_snapshot_rows(s).aum)

    def ending_aum_ly(self, s):
        return self.ending_aum(s.shift(years=1))

    def aum_yoy(self, s):
        ly = self.ending_aum_ly(s)
        return divide(dax_subtract(self.ending_aum(s), ly), ly)

    def market_change(self, s):
        # ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows], with DAX blank arithmetic.
        return dax_subtract(dax_subtract(self.ending_aum(s), self.ending_aum_ly(s)), self.net_flows(s))

    def aum_change(self, s):
        # IF ( NOT ISBLANK ( [Ending AUM LY] ), [Ending AUM] - [Ending AUM LY] )
        ly = self.ending_aum_ly(s)
        return np.nan if pd.isna(ly) else dax_subtract(self.ending_aum(s), ly)

    def net_flows_share(self, s):
        return divide(self.net_flows(s), self.aum_change(s))

    def market_change_share(self, s):
        return divide(self.market_change(s), self.aum_change(s))

    def organic_growth_rate(self, s):
        return divide(self.net_flows(s), self.ending_aum_ly(s))

    def ending_clients(self, s):
        last = self.last_snapshot_rows(s)
        return last.client_id.nunique() if len(last) else np.nan

    def avg_aum_per_client(self, s):
        return divide(self.ending_aum(s), self.ending_clients(s))

    def fee_yield_bps(self, s):
        return divide(self.total_fees(s) * 12 * 10000, blank_sum(rows_in(self.snaps, s).aum))

    def aum_weighted_alpha(self, s):
        # Last date is chosen from all rows, then suspect returns are excluded.
        last = self.last_snapshot_rows(s)
        valid = last[last.is_return_suspect.eq(0)]
        return divide(blank_sum(valid.aum * valid.active_alpha_ytd), blank_sum(valid.aum))

    def alpha_signal(self, s):
        alpha = self.aum_weighted_alpha(s)
        if pd.isna(alpha):
            return ""
        if alpha >= SIGNAL_THRESHOLD:
            return "Outperforming"
        if alpha <= -SIGNAL_THRESHOLD:
            return "Lagging"
        return "In line"

    def top10_client_share(self, s):
        last = self.last_snapshot_rows(s)
        by_client = last.groupby("client_id").aum.sum()
        # DAX TOPN keeps every row tied at the cutoff, so a tie at rank 10 returns 11 clients.
        return divide(by_client.nlargest(TOP_N, keep="all").sum(), blank_sum(by_client))

    def compute(self, measure, s):
        return self.by_name[measure](s)


# ── Power BI values and comparison ────────────────────────────────────────────
def required_rows(tiers, regions):
    base = f"year={YEAR}"
    rows = {(m, base) for m in PAGE1_CARDS}
    rows |= {(m, f"{base}|client_tier={t}") for t in tiers for m in SPLIT}
    rows |= {(m, f"{base}|region={r}") for r in regions for m in SPLIT}
    rows |= {(m, f"{base}|client_tier={PAGE2_TIER}") for m in PAGE2_CARDS}
    return rows


def load_powerbi_values(tiers, regions):
    if not POWERBI_VALUES.exists():
        raise ReconcileError(f"Missing {POWERBI_VALUES}")
    try:
        pbi = pd.read_csv(POWERBI_VALUES, dtype=str, keep_default_na=False)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as err:
        raise ReconcileError(f"{POWERBI_VALUES.name} can't be read: {err}") from None
    if list(pbi.columns) != ["measure", "slice", "value"]:
        raise ReconcileError(f"{POWERBI_VALUES.name} must have columns measure, slice, value; "
                             f"found {list(pbi.columns)}")
    pbi = pbi.apply(lambda col: col.str.strip())

    unknown = sorted(set(pbi.measure) - set(ALL_MEASURES))
    if unknown:
        raise ReconcileError(f"Measures with no pandas twin: {unknown}")
    dupes = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
    if len(dupes):
        raise ReconcileError(f"Duplicate measure+slice rows: {dupes.values.tolist()}")
    missing = sorted(required_rows(tiers, regions) - set(zip(pbi.measure, pbi.slice)))
    if missing:
        raise ReconcileError(f"{len(missing)} required measure/slice rows missing: {missing}")
    return pbi


def compare(measure, powerbi_text, pandas_value):
    """Return (powerbi_value, pandas_value, abs_diff, match) for one row."""
    if measure in TEXT:
        pandas_text = pandas_value or ""
        return powerbi_text, pandas_text, np.nan, powerbi_text == pandas_text
    try:
        powerbi_value = float(powerbi_text) if powerbi_text else np.nan
    except ValueError:
        raise ReconcileError(f"{measure}: Power BI value {powerbi_text!r} is not a number") from None
    pandas_value = float(pandas_value) if not pd.isna(pandas_value) else np.nan
    if pd.isna(powerbi_value) or pd.isna(pandas_value):
        # Blank vs blank matches; blank vs a number does not.
        return powerbi_value, pandas_value, np.nan, pd.isna(powerbi_value) and pd.isna(pandas_value)
    diff = abs(powerbi_value - pandas_value)
    return powerbi_value, pandas_value, diff, bool(diff <= TOLERANCE[measure])


def main():
    # A failed run must not leave the previous run's all-matched report looking current.
    OUTPUT.unlink(missing_ok=True)

    facts, tiers, regions = load_data()
    pbi = load_powerbi_values(tiers, regions)
    measures = Measures(facts)

    rows, alpha_margins = [], []
    for measure, label, powerbi_text in pbi.itertuples(index=False):
        s = parse_slice(label, tiers, regions)
        rows.append((measure, label, *compare(measure, powerbi_text, measures.compute(measure, s))))
        if measure == "Alpha Signal":
            alpha = measures.aum_weighted_alpha(s)
            if not pd.isna(alpha):
                alpha_margins.append(abs(abs(alpha) - SIGNAL_THRESHOLD))
    result = pd.DataFrame(rows, columns=["measure", "slice", "powerbi_value", "pandas_value",
                                         "abs_diff", "match"])

    REPORTS_DIR.mkdir(exist_ok=True)
    result.to_csv(OUTPUT, index=False)

    print(f"HW7 Part D reconciliation - {POWERBI_VALUES.name} vs pandas ({YEAR})")
    print(f"   rows checked: {len(result)}  (slices: {result.slice.nunique()}, "
          f"measures: {result.measure.nunique()})")
    print(f"   rows matched: {int(result.match.sum())}")
    largest = result.dropna(subset=["abs_diff"]).groupby("measure").abs_diff.max()
    print("   largest abs_diff by measure:")
    for measure, diff in largest.items():
        print(f"      {measure:<30} {diff:.3g}  (tolerance {TOLERANCE[measure]})")
    if alpha_margins:
        closest = min(alpha_margins)
        print(f"   closest AUM-Weighted Alpha to the +/-2% Alpha Signal threshold: {closest:.4f} "
              f"({'safe' if closest > TOLERANCE['AUM-Weighted Alpha'] else 'BORDERLINE'})")
    # The split must add up: tiers and regions each partition the firm, in both tools.
    firm = result[result.slice.eq(f"year={YEAR}")].set_index("measure")
    not_adding_up = []
    for dim in ["client_tier", "region"]:
        part = result[result.slice.str.contains(f"|{dim}=", regex=False)]
        for m in ["Net Flows", "Market Change"]:
            for side in ["pandas_value", "powerbi_value"]:
                total = part.loc[part.measure.eq(m), side].astype(float).sum()
                ok = abs(total - float(firm.loc[m, side])) <= TOLERANCE[m]
                if not ok:
                    not_adding_up.append(f"{m} over {dim} ({side})")
            print(f"   {m} summed over {dim}: {total:,.2f} vs firm {float(firm.loc[m, 'powerbi_value']):,.2f}")
    print(f"   wrote {OUTPUT}")
    if not_adding_up:
        print(f"\n   SPLIT DOES NOT ADD UP TO THE FIRM: {not_adding_up}")
        sys.exit(1)
    print("   tier and region splits add up to the firm in both tools")
    mismatches = result[~result.match]
    if len(mismatches):
        print(f"\n   {len(mismatches)} MISMATCH(ES):")
        print(mismatches.to_string(index=False))
        sys.exit(1)
    print("   all rows match")


if __name__ == "__main__":
    try:
        main()
    except (ReconcileError, pd.errors.MergeError) as err:
        print(f"ReconcileError: {err}")
        OUTPUT.unlink(missing_ok=True)
        sys.exit(2)
