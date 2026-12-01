# `growth_extract.csv`

Built by `scripts/00_make_extract.py` with pandas from the Wildcat Capital Clean CSVs in
`hw06/data/clean/`, the same files the Assignment 6 reconciliation script reads. Nothing in it comes
from Power BI.

**Grain:** one row per **year × client tier × region**. That is 5 years (2020–2024) × 3 tiers (HNW, Retail,
UHNW) × 5 regions (Mid-Atlantic, Midwest, Northeast, Southeast, West), 75 rows. Every combination has
a row.

- **Client tier** comes from `dim_client[client_tier]`, through each fact row's `client_id`.
- **Region** comes from `dim_advisor[region]`, through each fact row's own `advisor_id`. This is the
  relationship the Power BI model uses: there is no `dim_client → dim_advisor` relationship. The
  script prints how many fact rows have an advisor other than the client's listed advisor
  (`dim_client[advisor_id]`). Today that is 0 for both snapshots and transactions, so the two routes
  give the same regions. The count is reported, not enforced: if it were above 0, the fact row's
  advisor would still be the right one, because that is what the model uses.
- **Empty cells stop the script.** Every tier × region cell has a December snapshot and transactions
  in every year. If one didn't, the script stops with an error instead of writing a blank row, so the
  gap gets investigated rather than passed into the reconciliation.

## Columns

| Column | Kind | Meaning |
|---|---|---|
| `year` | key | Calendar year (`dim_date[year]`) |
| `client_tier` | key | `dim_client[client_tier]` |
| `region` | key | `dim_advisor[region]` of the advisor on the fact row |
| `ending_aum` | **balance** | Sum of `aum` on the year's December snapshot. Snapshots are dated the 1st of each month, so this is the `YYYY-12-01` row. It is the date `Ending AUM`'s `LASTNONBLANK` picks, and the script checks that every cell's last snapshot is that date. |
| `ending_aum_ly` | **balance** | The same cell's `ending_aum` one year earlier (December of the prior year). **Blank for 2020**, the first year in the data; the row is kept. |
| `net_flows` | **flow** | Deposits minus withdrawals over the calendar year (`fact_transactions[amount]`, `txn_type` compared without regard to case), the same definition as the `Net Flows` measure |
| `market_change` | **flow** | `ending_aum − ending_aum_ly − net_flows`: the part of the year's AUM change not explained by net new money. It includes investment performance, plus fees and other cash effects. **Blank for 2020.** |

## How to add them up

- **Balances** (`ending_aum`, `ending_aum_ly`) are point-in-time snapshots. They **can** be added
  across tiers and regions within one year: the cells split the same December snapshot. They
  **cannot** be added across years. Adding 2023 and 2024 counts the same money twice. The firm's
  2024 AUM is the sum of the 15 rows for 2024 ($12,729,572,078.86), not the sum of the column.
- **Flows** (`net_flows`, `market_change`) are totals over a year. They add across tiers, regions
  *and* years.
- The 2020 blanks are empty, not zero. Leave them out of any sum; don't fill them with 0.

All amounts are in US dollars and rounded to cents. Every source amount is already in cents, so the
rounding only removes float noise.
