# 02_extract_check.py
# HW7 Part D.3: confirm that the 2024 rows of data/growth_extract.csv, summed to client tier and
# to region, match the tier and region rows of reports/kpi_reconciliation.csv (both its Power BI
# and its pandas values). Writes reports/extract_check.csv.
# Author: Jonah Karst
# Generated: 2026-11-29 (drafted in Claude Code)
#
# Run from the repo root, after 00_make_extract.py and 01_reconcile_kpis.py:
#     python hw07/scripts/02_extract_check.py
# Exit codes: 0 every row matches, 1 at least one mismatch, 2 bad input (no report written).

import sys
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parent.parent
EXTRACT = HW_DIR / "data" / "growth_extract.csv"
RECONCILIATION = HW_DIR / "reports" / "kpi_reconciliation.csv"
OUTPUT = HW_DIR / "reports" / "extract_check.csv"

YEAR = 2024
TOLERANCE = 0.01   # currency, as in Assignment 6
COLUMNS = {"ending_aum": "Ending AUM", "ending_aum_ly": "Ending AUM LY",
           "net_flows": "Net Flows", "market_change": "Market Change"}
DIMENSIONS = {"client_tier": "client_tier", "region": "region"}   # extract column -> slice key


class CheckError(Exception):
    pass


def load():
    for path in [EXTRACT, RECONCILIATION]:
        if not path.exists():
            raise CheckError(f"Missing {path} (run 00_make_extract.py and 01_reconcile_kpis.py first)")
    try:
        extract = pd.read_csv(EXTRACT)
        recon = pd.read_csv(RECONCILIATION)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as err:
        raise CheckError(f"Can't read the inputs: {err}") from None
    for name, df, needed in [(EXTRACT.name, extract, ["year", *DIMENSIONS, *COLUMNS]),
                             (RECONCILIATION.name, recon, ["measure", "slice", "powerbi_value",
                                                           "pandas_value"])]:
        missing = sorted(set(needed) - set(df.columns))
        if missing:
            raise CheckError(f"{name} is missing columns {missing}")
    year_rows = extract[extract.year.eq(YEAR)]
    if len(year_rows) == 0:
        raise CheckError(f"No {YEAR} rows in {EXTRACT.name}")
    if year_rows[list(COLUMNS)].isna().any(axis=None):
        raise CheckError(f"A {YEAR} row in {EXTRACT.name} has a blank balance or flow")
    return year_rows, recon


def check(year_rows, recon):
    recon = recon.set_index(["measure", "slice"])
    rows = []
    for dim, key in DIMENSIONS.items():
        sums = year_rows.groupby(dim)[list(COLUMNS)].sum()
        for member, values in sums.iterrows():
            label = f"year={YEAR}|{key}={member}"
            for col, measure in COLUMNS.items():
                if (measure, label) not in recon.index:
                    raise CheckError(f"{measure} / {label} is not in {RECONCILIATION.name}")
                ref = recon.loc[(measure, label)]
                pbi, pdv = float(ref.powerbi_value), float(ref.pandas_value)
                if pd.isna(pbi) or pd.isna(pdv):
                    # A blank on either side is never a match (max() would skip a NaN).
                    rows.append((measure, label, values[col], pbi, pdv, float("nan"), False))
                    continue
                diff = max(abs(values[col] - pbi), abs(values[col] - pdv))
                rows.append((measure, label, values[col], pbi, pdv, diff, diff <= TOLERANCE))
        # Every member of the dimension in the reconciliation must appear in the extract.
        in_recon = {s.split(f"|{key}=")[1] for _, s in recon.index if f"|{key}=" in s}
        missing = in_recon - set(sums.index)
        if missing:
            raise CheckError(f"{dim} members in the reconciliation but not the extract: {missing}")
    return pd.DataFrame(rows, columns=["measure", "slice", "extract_sum", "powerbi_value",
                                       "pandas_value", "max_abs_diff", "match"])


def main():
    OUTPUT.unlink(missing_ok=True)
    try:
        year_rows, recon = load()
        result = check(year_rows, recon)
    except CheckError as err:
        print(f"CheckError: {err}")
        return 2
    result.to_csv(OUTPUT, index=False)
    print(f"HW7 Part D.3 extract check - {EXTRACT.name} ({YEAR} rows) vs {RECONCILIATION.name}")
    print(f"   rows checked: {len(result)}  (tier and region slices x {len(COLUMNS)} columns)")
    print(f"   rows matched: {int(result.match.sum())}")
    print(f"   largest difference: {result.max_abs_diff.max():.3g} (tolerance {TOLERANCE})")
    print(f"   wrote {OUTPUT}")
    if not result.match.all():
        print(result[~result.match].to_string(index=False))
        return 1
    print("   all rows match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
