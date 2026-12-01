# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

MIS3060 Business Intelligence with AI — Weeks 11–12 (data visualization principles, Power BI dashboards)

Assignment brief: [HW07_Dashboard_Growth_Drivers.md](HW07_Dashboard_Growth_Drivers.md)

**Answer:** almost all of 2024's growth came from markets, not new money.

- AUM rose $2.08B to $12.73B (+19.58%).
- Market change was $2.01B (96.3%) and net flows were $77.5M (3.7%), an organic growth rate of 0.73%.
- UHNW drove 78% of the market change.
- Retail brought in the most new money ($44.2M).
- The Northeast led the regions ($703M of market change).

All of these figures are reconciled in `reports/kpi_reconciliation.csv`.

## Folder Structure

```
hw07/
├── README.md                     ← this file: structure, how to run, Claude Code findings, extract check, filter audit
├── HW07_Dashboard_Growth_Drivers.md   ← assignment brief
├── design_plan.md                ← Part A items 1–6 (incl. the formatting-measure section)
├── executive_summary.md          ← Part F: summary + audit table
├── design/
│   ├── wireframe_page1_growth_drivers.png, wireframe_page2_segment_detail.png
│   ├── build_design_images.py    ← draws the wireframes and prototypes from the extract
│   └── prototypes/               ← 5 options for the flows-vs-market split
├── data/
│   ├── growth_extract.csv        ← year × tier × region, 75 rows (Part A item 5)
│   └── README.md                 ← each column labeled balance or flow
├── scripts/
│   ├── 00_make_extract.py        ← builds data/growth_extract.csv with pandas
│   ├── 01_reconcile_kpis.py      ← Part D.2: Power BI vs pandas, 2024
│   ├── 02_extract_check.py       ← Part D.3: extract (summed) vs reconciliation
│   └── 03_filter_audit.py        ← Part D.4: lists every filter/interaction from the saved report
├── dashboard/
│   ├── hw07.pbix                 ← the report (Power BI Desktop file)
│   ├── hw07.pbip, hw07.Report/, hw07.SemanticModel/   ← the same report as a Power BI Project (text source)
│   ├── export_powerbi_values.dax ← the DAX query behind reports/powerbi_values.csv
│   └── page1.png, page2.png      ← screenshots (Page 2 after a drill-through)
├── reports/
│   ├── powerbi_values.csv        ← Part D.1: measure, slice, value (46 rows)
│   ├── kpi_reconciliation.csv    ← Part D.2: one row per measure × slice, with match flag
│   ├── extract_check.csv         ← Part D.3
│   └── filter_audit.csv          ← Part D.4
└── claude/
    ├── design_critique.md, before.png, after.png   ← Part E
    ├── critique_page1_input.png, critique_page2_input.png   ← the screenshots Claude critiqued
    └── executive_summary_draft.md   ← Part F step 1: prompt and Claude's draft
```

## Environment and Model

- **Power BI Desktop on my own computer** (Microsoft Store version 2.160.1151.0), **not Apporto**, as
  in HW6. The brief's Apporto steps don't apply. The files in this repo are the working copies.
- **Starting point:** `ICE12.pbix`, the instructor's star model with a blank page, copied to
  `dashboard/hw07.pbix`. It has the same 8 tables and 13 relationships as HW6. Region reaches each
  fact table through that table's own `advisor_id`; there is no `dim_client → dim_advisor`
  relationship.
- **Don't refresh the model.** Its queries point at the instructor's `E:\OneDrive…` CSV path, so the
  data comes from the saved model cache.
- **Date table:** `dim_date` is marked as the date table (`date` is the key), which removed the auto
  date/time tables.
- **Measures:** 46 were added to `_Measures`, in three display folders (*Growth KPIs*, *Display*,
  *Alt Text*). ICE12's own fee measures are kept.
  - **Growth KPIs:**
    - The brief's 10 ICE12 measures use the HW6 DAX, which was reconciled in Assignment 6. ICE12
      already had `Ending AUM`, `Net Flows` and `Total Fees`, and these now have currency formats.
    - **ICE12's `AUM-Weighted Alpha` was replaced.** It weighted every snapshot and kept suspect
      returns. The replacement is the Assignment 6 version: last snapshot only, suspect returns
      excluded.
    - `Market Change` is the brief's DAX, verbatim. Because `( [Ending AUM] - [Ending AUM LY] )`
      treats a blank LY as 0, Market Change is meaningless for 2020. The year slicer therefore lists
      only 2021–2024 (see Filter Audit).
  - **Growth KPIs (13):** 9 new measures, plus `Total Fees`, `Net Flows`, `Ending AUM` and the replaced
    `AUM-Weighted Alpha`.
  - **Display (21):**
    - insight titles: the Page 1 title, the three chart titles, the Page 2 trend and top-10 titles;
    - the four card subtitles;
    - the Page 2 subtitle;
    - helper labels and shares;
    - the top-10 rank, Ending AUM and share;
    - the table shading measure.
  - **Alt Text (16):** one fx measure for each of the 16 data visuals. Each quotes only numbers that its
    visual shows, in the same units: "$12.73 billion" for a card showing "$12.73bn", and "$1,572M" for
    a bar labeled "$1,572M".
    - **Static alt text:** the two slicers, the caveat box and the back button show no numbers, so
      their alt text is static.
    - **Why the slicers can't use fx:** a slicer's own selection doesn't filter the slicer's own
      query, so an fx measure on the year slicer would report "all years", not the selected year.
      Static text is the accurate choice there.
- **How the report was built.** I saved the report as a Power BI Project (`.pbip`), so it is stored as
  text files:
  - the measures in TMDL (`hw07.SemanticModel/definition/tables/_Measures.tmdl`);
  - the pages in PBIR JSON (`hw07.Report/definition/pages/`).

  Claude Code wrote both pages there. I opened them in Power BI Desktop, set up the drill-through and
  the date table, tested everything and saved. `hw07.pbix` is the same report saved as a single file.
  The `.pbip` folders stay in the repo because the filter audit reads them.

  **Open `hw07.pbix` to view the report.** The project's 21 MB data cache (`.pbi/cache.abf`) isn't
  committed (`dashboard/.gitignore`), so a fresh clone can open the `.pbip` text files but has no
  data for them.
- **File size:** `hw07.pbix` is about 21 MB, under GitHub's 100 MB limit.

## How to Run

From the repository root, with the course virtual environment active:

```
python hw07/scripts/00_make_extract.py       # data/growth_extract.csv (75 rows)
python hw07/scripts/01_reconcile_kpis.py     # reports/kpi_reconciliation.csv (46 rows)
python hw07/scripts/02_extract_check.py      # reports/extract_check.csv (32 rows)
python hw07/scripts/03_filter_audit.py       # reports/filter_audit.csv
python hw07/design/build_design_images.py    # wireframes and prototypes
```

- **Sources:** every pandas script reads `hw06/data/clean/`, the files the Assignment 6 script reads.
  Nothing reads Power BI except as the comparison target.
- **Exit codes** (`00`–`02`): 0 means OK or all rows match, 1 means a mismatch, and 2 means bad
  input. On a failure no output is left behind: the old file is deleted first.

**Refreshing `reports/powerbi_values.csv`:**

1. Open `dashboard/hw07.pbix` (or `hw07.pbip`).
2. In **DAX query view**, run `dashboard/export_powerbi_values.dax`. It returns 46 rows of
   `measure, slice, value`, with values as unrounded text.
3. Save the grid as CSV with the headers `measure,slice,value`.

**How the committed copy was made:**

- I exported it in **DAX query view** from the final model, using exactly the steps above.
- Earlier, the same query had been run against the open model through Power BI Desktop's own query
  client (`Microsoft.PowerBI.AdomdClient.dll`). The two exports are identical on all 46 values.

## Process Note: How AI Was Used

As in HW6, **Claude Code was used for every step the brief gives to Claude Desktop:**

- drafting the scripts;
- the visual prototypes;
- the formatting measure and the alt text;
- the design critique;
- the executive summary draft.

Each script got a **separate Claude Code review pass** (`/code-review`) after it was written and run.
The findings and what I did about them are below. The Part E critique was done by a **fresh Claude
agent** that saw only the two page screenshots, the audience and the question, not the model or the
code. That way any wrong claim it made was genuine.

**Order of work:** the brief asks for `design_plan.md` before opening Power BI. The design (audience,
question, visuals, interactions, the clustered-bar choice) was settled before the pages were built.
The written plan, wireframe images and prototype images were produced in the same session, after the
first build.

## Claude Code Review Findings

### `00_make_extract.py` (Part A)

| What Claude Code flagged | What I did about it |
|---|---|
| The "cells add up to the firm" check used `np.isclose` with its default relative tolerance. At $12.7B that lets about $127k through, not $0.005 | `rtol=0` on both checks. Fault test: $100k misplaced in one cell now fails (exit 2, nothing written) |
| A missing column (`ValueError`) or a duplicated dimension key (`MergeError`) crashed with exit 1, the code for a mismatch, not the documented exit 2 | Both are caught and give exit 2. Fault test: renaming `txn_type` exits 2 and leaves no stale file |
| `data/README.md` said the script *checks* that each fact row's advisor matches the client's listed advisor, but it only prints the count | README reworded. The count (0 for snapshots and transactions) is reported, not enforced, because the fact row's advisor is the one the model uses either way |
| Deleting or writing the extract while it's open in Excel raised `PermissionError` outside the error path | The delete and the write moved inside the `try`; `OSError` gives exit 2 with a message |
| The net-flow tie-out uses the same deposit/withdrawal matching as the extract, so it can't catch a type-matching mistake | **Adapted:** the script now prints the raw `txn_type` values counted as deposits and withdrawals (`['Deposit']`, `['Withdrawal']`), and the docstring says the tie-out checks grouping only |
| An empty tier × region cell stops the run instead of writing a blank row | **Kept by choice:** every cell has data in every year. If one didn't, I'd want to investigate, not pass a blank into the reconciliation. Documented in `data/README.md` |
| **Outcome** | 4 fixed, 1 adapted, 1 kept. The output is byte-identical before and after. 3 fault tests pass |

### `01_reconcile_kpis.py` and `02_extract_check.py` (Part D)

| What Claude Code flagged | What I did about it |
|---|---|
| In `02`, `max(diff_pbi, diff_pd)` ignores a NaN second argument, so a blank pandas value could still count as a match | A blank on either side is never a match. Fault test: a blank `pandas_value` for West Net Flows now gives 31 of 32 rows and exit 1 |
| `AUM YoY %` in pandas used plain subtraction. DAX treats a blank Ending AUM as 0 (−100%), so a segment with no 2024 data would show a false mismatch | `divide(dax_subtract(ending, ly), ly)`, the same blank arithmetic as Market Change |
| The "split adds up to the firm" check only printed its result. It never failed the run, and it summed pandas values only | It now sums both tools' values and exits 1 if either doesn't add up. Fault test: +$5 on West Market Change in Power BI exits 1 with "SPLIT DOES NOT ADD UP" |
| A malformed or empty CSV, or a missing column, crashed with exit 1 instead of exit 2 | Required columns are checked after reading, and parse errors raise the script's own error (exit 2). Fault tests: a missing `pandas_value` column and an empty `powerbi_values.csv` both exit 2 |
| Tier and region were compared case-sensitively, but DAX groups `West` and `west` together | **Adapted:** the script stops (exit 2) if two tiers or regions differ only by case. The data has none |
| The script headers say "drafted in Claude Code", but the brief says Claude Desktop drafts | **No change:** deliberate (see the Process Note) |
| **Outcome** | 4 fixed, 1 adapted, 1 kept. 46 of 46 and 32 of 32 rows still match. 4 fault tests pass |

## Reconciliation (Part D.1–2)

`reports/kpi_reconciliation.csv` has **46 rows, all matching**, with the same columns and tolerances
as Assignment 6: $0.01 for currency, 0.0001 for ratios, exact for counts and text.

| Slice (2024) | Measures |
|---|---|
| Firm (8 rows) | Every Page 1 card: Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change, Organic Growth Rate, and the card subtitles' Net Flows % / Market Change % of AUM Change |
| Each tier (3 × 4) and each region (5 × 4) | Ending AUM, Ending AUM LY, Net Flows, Market Change: the flows/market split |
| UHNW, Page 2 (6 more) | Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal, Top 10 Client Share (UHNW's Ending AUM is in the tier rows) |

- **Largest difference:** $0.00001 on Market Change, which is float noise.
- **Alpha Signal:** the nearest alpha is 0.0059 from the ±2% threshold.
- **Splits:** the tier and region rows add back up to the firm's Net Flows and Market Change in both
  tools.
- **Top-10 table:** its ranking was also checked separately. HNW 2024's top 10, in order, and their
  3.14% share match pandas.

## Extract Check (Part D.3)

`scripts/02_extract_check.py` sums the 15 rows of `data/growth_extract.csv` for 2024 to each tier and
to each region. It compares `ending_aum`, `ending_aum_ly`, `net_flows` and `market_change` with the
matching rows in `kpi_reconciliation.csv`, checking both the Power BI and the pandas value.

**Result: 32 of 32 rows match** (3 tiers + 5 regions × 4 columns). The largest difference is $0.000008.
The extract, built independently with pandas, agrees with Power BI on every tier and region split.

## Filter Audit (Part D.4)

Read from the saved report files by `scripts/03_filter_audit.py` (`reports/filter_audit.csv`).

**Report level:** no filters.

**Page 1: Growth Drivers**

| Item | Where | What it does | Can it change a number silently? |
|---|---|---|---|
| Year slicer selection | `p1_slicer_year` | `dim_date[year]` = **2024**, single-select | No: it's on the page, and the title and the alt text name the year |
| Visual-level filter on the year slicer | `p1_slicer_year` | Lists only 2021–2024 | No: it limits the choices, not any total. It hides 2020 (no prior year, so Market Change is meaningless) and a blank year member that comes from pre-2020 `client_since` dates on the inactive relationship |
| Region slicer | `p1_slicer_region` | `dim_advisor[region]`, saved on **All** | No: on the page, and a region selection is named in the title ("for the Midwest region") |
| Automatic filters on the tier chart | `p1_split_tier` | One per field (tier, Net Flows, Market Change, two tooltips), **no condition** | No: they show all values. Power BI saved them when the filter pane was opened |
| Page-level filters | none | | |
| 12 edited interactions | `p1_split_tier` and `p1_split_region` → title, 4 KPI cards, firm split | **None** (`NoFilter`): clicking a tier or region bar doesn't filter them | No, and this is by design: the headline numbers always describe the slicer selection, so a click can't change them unnoticed. The tier and region charts still cross-highlight each other (default) |

**Page 2: Segment Detail**

| Item | Where | What it does | Can it change a number silently? |
|---|---|---|---|
| Drill-through filter | page, `dim_client[client_tier]` | Set by the drill, e.g. UHNW. The file is saved after a drill on UHNW, so opening the page from its tab shows UHNW | No: the subtitle names the tier ("UHNW clients · 2024 · all regions") |
| Keep all filters | page binding | **On**: the year and region from Page 1 carry over | No: the subtitle names the year and the regions |
| Top 10 clients | `p2_top10` | **Not a filter.** `Top 10 Client Rank` is blank outside ranks 1–10, so those rows don't show | No: the title says "Top 10", the rank column shows 1–10, and the share is checked against `Top 10 Client Share` |
| Visual-level filters and edited interactions | none | | |

**Conclusion:** there are 6 filter items and 12 edited interactions, and each one is visible on the
page or named by a dynamic title, subtitle or alt text. None changes a number without the reader
seeing why.
