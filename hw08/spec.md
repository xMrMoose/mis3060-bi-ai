# HW8 App Spec: Wildcat Capital Insights

The managing director's request: *"Give us one app where we can see how the firm, each advisor and each
client is doing — and trust the numbers."*

This spec rebuilds the two-page Assignment 7 Power BI report (*Where did 2024 growth come from?*) as a
multi-page Streamlit app and extends it with advisor and client drill-downs. It was written before any
app code. The "truth" every number must match is the set of Assignment 6 verified values. They are
reconciled to Power BI in `hw06/reports/measure_reconciliation.csv` and `hw07/reports/kpi_reconciliation.csv`.

## 1. Users and questions

| Page (file) | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** (`app_pages/growth_overview.py`) | Managing director | Did this year's AUM growth come from markets or new money, and which tiers and regions drove it? |
| **Advisor Explorer** (`app_pages/advisor_explorer.py`) | Managing director, regional leads | Which advisors' fee rates sit above or below the firm, and what does one advisor's book look like? |
| **Client Explorer** (`app_pages/client_explorer.py`) | Advisors, client service | Which clients fit a profile, and is a given client beating their benchmark? |
| **About** (`app_pages/about.py`) | Anyone checking a number | How is each KPI defined, what are the data's limits, and what does the year look like in one paragraph? |

The default view is **2024, all tiers, all regions**. The 10-second answer from Assignment 7 must
appear on the Growth Overview with those defaults: AUM rose $2.08B to $12.73B (+19.58%). Market change
was $2.01B (96.3%) and net flows $77.5M (3.7%).

## 2. Design from Power BI

Screenshots of the two Assignment 7 report pages:

| Assignment 7 page | Screenshot | Becomes |
|---|---|---|
| Page 1: Growth Drivers | [`design/a7_page1_growth_drivers.png`](design/a7_page1_growth_drivers.png) | **Growth Overview** |
| Page 2: Segment Detail (drill-through) | [`design/a7_page2_segment_detail.png`](design/a7_page2_segment_detail.png) | **Advisor Explorer** drill-down section |

The visual numbers (P1-1, P2-7 …) are the ones in `hw07/design_plan.md`. **Kept** = same visual and
content. **ADD** = beyond the Power BI report. **CHANGE** = done differently, with the reason.

### Page 1 Growth Drivers → Growth Overview

| # | Power BI visual | Streamlit element | Status |
|---|---|---|---|
| P1-1 | Dynamic title card (`[Page1 Title]`) | `st.subheader` with the title built in Python, using the same three branches as the DAX: markets drove, new money drove, AUM fell | Kept |
| P1-2 | Year slicer (dropdown, single-select, 2021–2024) | Sidebar `st.selectbox`, `key="year"`, 2020–2024, default 2024 | **CHANGE:** 2020 is selectable. Advisor and client views are valid for 2020; only the growth split is not, and it shows `n/a` with an explanation instead of hiding the year |
| P1-3 | Region slicer (dropdown, multi-select) | Sidebar `st.multiselect`, `key="regions"`, default all | Kept, now shared by every page |
| — | *(tier chosen by drill-through only)* | Sidebar `st.multiselect`, `key="tiers"`, default all | **ADD:** the brief requires a shared Client tier filter. It replaces the drill-through (P2 below) |
| P1-4 | Caveat text box (Market Change definition) | `st.caption` directly under the title | Kept |
| P1-5 | Card: Ending AUM, YoY subtitle | `st.metric("Ending AUM", money(...), delta=AUM YoY %)` | Kept; the subtitle becomes the metric delta |
| P1-6 | Card: Net Flows, share of AUM change | `st.metric` with the share as `help=` text | Kept |
| P1-7 | Card: Market Change, share of AUM change (accent color) | `st.metric` with the share as `help=` text | Kept |
| P1-8 | Card: Organic Growth Rate | `st.metric`, formatted as a % | Kept |
| P1-9 | Clustered bar: firm Net Flows vs Market Change | Plotly waterfall: Net Flows → Market Change → **AUM change** total, starting from **$0**. It is built from `go.Bar` with `base=`, because `go.Waterfall` colors bars only by direction (up, down, total). With bars, Net Flows stays gray and Market Change keeps the accent. | **CHANGE:** in Assignment 7 the waterfall was rejected because it floated on a $10.64B base, which made net flows about 1 px tall. Starting the bridge at $0 and ending at the AUM change keeps the brief's flows-vs-market form and keeps net flows visible ($78M of $2,085M). It also handles a negative year, because 2022's −$778M market change steps down. |
| P1-10 | Clustered bar by tier, sorted by Market Change | Plotly horizontal grouped bar, two series from zero, sorted by Market Change | Kept |
| P1-11 | Clustered bar by region, sorted by Market Change | Same chart form as P1-10 | Kept |
| — | Tier/region tooltips (Organic Growth Rate, AUM YoY %) | Plotly `customdata` + `hovertemplate` | Kept |
| — | Edited interactions (tier bars cross-highlight region bars) | None | **CHANGE:** Plotly charts in Streamlit don't cross-filter. The sidebar tier filter answers the same question ("UHNW's part of each region") |
| — | *(no trend on Page 1)* | Plotly line: firm Ending AUM by month, from December of the prior year to December of the selected year (13 points) | **ADD:** the brief requires an AUM trend. Starting at last December makes the line begin at Ending AUM LY and end at Ending AUM, so it ties to the waterfall |
| — | Alt text (fx measures) | `alt=` on every `st.plotly_chart` and `st.dataframe`, built from the same numbers the visual shows | Kept: the alt text follows the filters, as the fx measures did |

### Page 2 Segment Detail → Advisor Explorer (drill-down section)

In Power BI the user right-clicks a tier bar and drills to Segment Detail. In the app the segment is set
by the **sidebar** filters. The drill is a `selectbox` whose first option is **"All advisors in the
selection"**. With *tier = UHNW* and that option, the section reproduces the Assignment 7 Segment Detail
page exactly. Choosing one advisor narrows the same visuals to that advisor's book.

| # | Power BI visual | Streamlit element | Status |
|---|---|---|---|
| P2-1 | Subtitle card ("Segment detail: UHNW clients · 2024 · all regions") | `st.subheader` built from the active filters and the chosen advisor | Kept |
| — | Back button | None needed: `st.navigation` menu | **CHANGE:** Streamlit page navigation replaces drill-through/back |
| P2-2 | Card: Ending AUM | `st.metric` | Kept |
| P2-3 | Card: Ending Clients | `st.metric` (`ending_clients`) | Kept |
| P2-4 | Card: Avg AUM per Client | `st.metric` (Ending AUM ÷ Ending Clients, recomputed) | Kept |
| P2-5 | Card: Fee Yield (bps) | `st.metric` (`fee_yield_bps`) | Kept |
| P2-6 | Card: AUM-Weighted Alpha, Alpha Signal subtitle | `st.metric` with the signal as the delta label (`weighted_alpha`, `alpha_signal`) | Kept |
| P2-7 | Line: segment Ending AUM by month, insight title | Plotly line (same function as the Growth Overview trend) | Kept |
| P2-8 | Table: Top 10 clients, rank shading, concentration title | `st.dataframe` with `st.column_config`: rank, client ID, client, tier, Ending AUM (`$…M`), % of AUM (2 decimals, as in Power BI); insight title with the Top 10 Client Share | **CHANGE:** the rank shading is dropped. The brief rules out pandas Styler, and a `ProgressColumn` did not fit in the half-width table (it pushed the % column off-screen), so the table is already sorted by rank and states the share in its title |

### Added beyond Power BI (the explorers, downloads, tests)

| Addition | Where | Why |
|---|---|---|
| **Advisor scorecard**: all advisors with Ending AUM, share of AUM (`ProgressColumn`), Ending Clients, Effective Fee Rate (bps), **gap vs. firm** (bps) and a flag | Advisor Explorer, top | Power BI showed segments, never individual advisors |
| **Client list** with page filters and a **CSV download** (`st.download_button`) | Client Explorer | Advisors need names and numbers they can take away |
| **Client detail**: YTD return vs. benchmark YTD return by month | Client Explorer | Answers "is this client beating their benchmark?" |
| **Active filter caption** on every page | All pages | One screenshot is self-describing |
| **Empty states** (`st.warning` + `st.stop`) | All pages | A filter combination with no data never shows a traceback or an empty chart |
| **pytest tests** against the Assignment 6 values | `tests/test_metrics.py` | The KPI logic is tested outside the app, which Power BI couldn't do |

## 3. Data plan

### Tables

| Table (from `wildcat/data.py`) | Grain | Rows | Built from | Used by |
|---|---|---:|---|---|
| `monthly` = `build_monthly()` | month × client tier × advisor | 4,500 (60 × 3 × 25) | snapshots, fees, transactions, `dim_client`, `dim_advisor` | Growth Overview; Advisor Explorer (scorecard, KPIs, trend) |
| `clients` = `client_snapshots()` | client × month | 129,547 | snapshots, `dim_client`, `dim_advisor`, `dim_benchmark` | Advisor Explorer (top 10); Client Explorer |

Both are built once, through `@st.cache_data` wrappers in `streamlit_app.py`. Pages never read a CSV.

- **Tier** comes from `dim_client`. **Region** comes from `dim_advisor`, through the fact row's own
  `advisor_id`, as in the Power BI model. The fact rows' advisor matches the client's listed advisor on
  all 129,547 snapshots (checked), so neither route changes any number.
- There is exactly **one snapshot per client per month** (0 duplicates), so `clients` adds up across
  tiers and advisors within one month.

### `monthly` columns: balance or flow

| Column | Kind | How it aggregates |
|---|---|---|
| `ending_aum` | **Balance** | Add across tiers and advisors **within one month**. Across months, take the **last month** in the selection, never a sum |
| `clients` | **Balance** | Same as `ending_aum` |
| `alpha_num` = Σ `aum × active_alpha_ytd`, `alpha_den` = Σ `aum` (both only where `is_return_suspect = 0`) | **Balance** (period-to-date) | Last month only, because `active_alpha_ytd` is year-to-date. Then `alpha_num ÷ alpha_den` |
| `fees` | **Flow** | Sum over any months, tiers, advisors |
| `fee_basis` (Σ `aum_basis` on fee rows) | **Flow-style weight** | Summed, used only as the denominator of the Effective Fee Rate |
| `net_flows` (Deposits − Withdrawals only) | **Flow** | Sum over any months, tiers, advisors |

### `client_snapshots()` columns

`month`, `year`, `client_id`, `client` (first + last name), `client_tier`, `risk_profile`, `advisor`,
`region`, `benchmark` (name), `aum` (**balance**), `return_ytd`, `benchmark_return_ytd`,
`active_alpha_ytd` (**year-to-date**: read at the last month), `is_return_suspect`.

### Metrics: Assignment 6 measure → function → 2024 firm value

| Assignment 6 / ICE measure | `wildcat/metrics.py` | Kind | 2024 firm value |
|---|---|---|---:|
| Ending AUM | `ending_aum(df)` | Balance, last month | $12,729,572,078.86 |
| Ending Clients | `ending_clients(df)` | Balance, last month | 2,325 |
| Total Fees | `total_fees(df)` | Flow | $48,714,005.93 |
| Net Flows | `net_flows(df)` | Flow | $77,513,055.26 |
| Effective Fee Rate (bps) | `effective_fee_rate_bps(df)` = fees × 12 × 10,000 ÷ Σ fee basis | Rate from sums | 45.53 |
| Fee Yield (bps) | `fee_yield_bps(df)` = fees × 12 × 10,000 ÷ Σ monthly AUM | Rate from sums | 43.15 |
| Ending AUM LY, AUM YoY %, Market Change, Organic Growth Rate | `growth_split(df, year)` | Balances + flows | $10,644,971,737.00 · 19.58% · $2,007,087,286.60 · 0.73% |
| AUM-Weighted Alpha | `weighted_alpha(df)` | Last month, suspect excluded | 1.45% (UHNW: 1.41%) |
| Alpha Signal | `alpha_signal(alpha)`: ≥ +2.00% "Outperforming", ≤ −2.00% "Lagging", else "In line" (Assignment 6 thresholds) | Label | UHNW: In line |
| Advisor scorecard (P2 matrix) | `advisor_scorecard(df)`: ending AUM, clients, fee rate, gap vs. selection, flag; sorted by AUM | Balances + rate from sums | 25 advisors; top: Jeffery Wagner $903.5M, 42.13 bps |
| Fee flag | `fee_flag(gap_bps)`: ≥ +2 bps "Above firm", ≤ −2 bps "Below firm", else "In line" | Label | 6 above · 17 in line · 2 below |
| AUM trend (P1 line) | `aum_by_month(df)`: month-end AUM per month, never summed across months | Balance per month | 60 months; Dec 2024 $12.73B |
| Top-10 client share | `top_clients(snapshots, n)`, `top_client_share(snapshots, n)` | Last month | 6.16% of firm AUM |
| *(display)* | `money(x)`: `$12.73B`, `$77.5M`, `-$1.2M`, `n/a` for NaN | — | — |

Rules every function follows:

- **Rates are recomputed from sums, never averaged.** This covers both fee rates, Organic Growth Rate,
  AUM YoY % and alpha.
- **`growth_split(df, year)` takes the frame filtered by tier and region but not by year.** It needs the
  prior year's December for Ending AUM LY. For the first year (2020) it returns **NaN** for Ending AUM
  LY, AUM YoY %, Market Change and Organic Growth Rate, never 0.
- **Market Change** = (Ending AUM − Ending AUM LY) − Net Flows. It includes performance, fees and
  other cash effects, so it is not a pure investment return. It can be negative (2022).
- `metrics.py` imports pandas only, with no Streamlit, so pytest can test it directly.

## 4. Shared state

### Sidebar: all pages

These are defined once in `streamlit_app.py`, before `st.navigation(...).run()`. Each is stored with
`key=` in `st.session_state`, so a choice made on one page is still set on the next.

| Widget | Key | Values | Default | Notes |
|---|---|---|---|---|
| `st.selectbox` Year | `year` | 2020–2024 | 2024 | Single-select: a balance needs one "last month" |
| `st.multiselect` Client tier | `tiers` | HNW, Retail, UHNW | all | Empty selection → `st.warning` + `st.stop` |
| `st.multiselect` Region | `regions` | Mid-Atlantic, Midwest, Northeast, Southeast, West | all | Empty selection → `st.warning` + `st.stop` |

- **Caption:** every page starts with a caption of the active filters, e.g. *"Showing 2024 · Tiers:
  all · Regions: all"*.
- **How pages filter:** pages filter `monthly` and `clients` by tier and region, then by year inside
  each calculation. Growth needs the prior year too (see `growth_split` above).

### Page-specific filters

| Page | Widget | Key | Purpose |
|---|---|---|---|
| Advisor Explorer | `st.selectbox` Advisor | `advisor_pick` | "All advisors in the selection" (reproduces Segment Detail), then each advisor in the filtered data, sorted by name |
| Client Explorer | `st.multiselect` Risk profile | `risk_profiles` | Default all six, including "Unknown" (75 clients) |
| Client Explorer | `st.select_slider` Ending AUM band | `aum_band` | Bands: $0 · $250K · $500K · $1M · $5M · $25M · $100M. Client AUM is very skewed (median $0.61M, max $82M), so a linear slider would cram most clients into its first few pixels |
| Client Explorer | `st.checkbox` Exclude suspect returns | `exclude_suspect` | Default **on**. It hides clients whose last-month return is flagged (148 in December 2024) from the list and the detail picker |
| Client Explorer | `st.selectbox` Client | `client_pick` | Detail view for one client from the filtered list |

### Definitions on the explorers

- **Gap vs. firm** = advisor Effective Fee Rate − the Effective Fee Rate of **all advisors in the
  current sidebar selection**. With the defaults, that is the firm's 45.53 bps. **Flag:** "Above firm"
  if the gap is > +2 bps, "Below firm" if it is < −2 bps, otherwise "In line". In 2024 the advisors'
  gaps range from −3.4 to +8.2 bps.
- **Client list** = clients with a snapshot on the selection's last month. This is the same population
  as Ending Clients (2,325 in 2024), so a client who left during the year is not listed for that year.
  This rule avoids the Assignment 6 (a) mistake of mixing balances from different dates.

### Empty states

These show `st.warning(...)` and then call `st.stop()`:

- no tier or no region selected;
- an advisor with no clients in the selected tiers (the picker lists only advisors present in the
  filtered data, so this is a fallback);
- Client Explorer filters that match no clients.

The 2020 growth split is **not** an empty state. The cards show `n/a` and an `st.info` explains that
2020 has no prior year, while the trend and the explorers still work.

## 5. Look and feel (Week 11)

- **Accent color:** one accent, Market Change blue `#1F5FA8`, carried over from Assignment 7. Net
  flows are gray `#7A8591`. The theme lives in `.streamlit/config.toml` (`primaryColor = "#1F5FA8"`),
  and a copy goes at the repo root for Community Cloud.
- **Titles and bars:** insight titles state the finding. Bars are sorted and start from zero.
- **Number formats:** `$B` and `$M` via `money()`, bps to 2 dp, % to 2 dp.
- **Tables:** formatted with `st.column_config`, never pandas Styler. Charts use `width="stretch"`.
