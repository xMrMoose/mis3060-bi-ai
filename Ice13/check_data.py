"""Quick check of the monthly table built by wildcat_data.py."""

import pandas as pd

from wildcat_data import build_monthly, load_tables

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

monthly = build_monthly(load_tables())
rows, columns = monthly.shape
duplicates = monthly.duplicated(["month", "client_tier", "advisor_id"], keep=False).sum()

print(f"(1) Rows and columns: {rows} rows, {columns} columns")
print(f"(2) Column names: {', '.join(monthly.columns)}")
print("(3) First five rows:")
print(monthly.head())
print(f"(4) First month: {monthly['month'].min():%Y-%m-%d}   Last month: {monthly['month'].max():%Y-%m-%d}")
print(f"(5) Rows sharing month, client_tier and advisor_id with another row: {duplicates}")
print(f"(6) Empty (missing) values: {monthly.isna().sum().sum()}")
