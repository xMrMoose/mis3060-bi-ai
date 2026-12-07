# HW8: Wildcat Capital Insights — Multi-Page Streamlit App

MIS3060 Business Intelligence with AI — Weeks 13–14

**App URL:** <https://mis3060-bi-ai-59a7ac4clvwhvgaf8fedov.streamlit.app/>

Assignment brief: [HW08_Streamlit_Multipage_App.md](HW08_Streamlit_Multipage_App.md) · App spec: [spec.md](spec.md)

The Assignment 7 Power BI report (*Where did 2024 growth come from?*) is rebuilt here as a multi-page
Streamlit app, with advisor and client drill-downs added. The KPI logic lives in a tested Python module,
`wildcat/metrics.py`.

**The answer, unchanged from Assignment 7:** almost all of 2024's growth came from markets, not new money.

- AUM rose $2.08B to $12.73B (+19.58%).
- Market change was $2.01B (96.3% of the gain) and net flows were $77.5M (3.7%).
- UHNW drove 78% of the market change.
- Retail brought in the most new money ($44.2M).

## Pages

| Page | What it answers | Assignment 7 page |
|---|---|---|
| **Growth Overview** | Did this year's AUM growth come from markets or new money, and which tiers and regions drove it? It has the KPI cards, a $0-based waterfall (net flows → market change → AUM change), the split by tier and by region, and the AUM trend | **Replaces Page 1, *Growth Drivers*.** Same headline logic, cards, caveat and clustered bars. The waterfall and the trend are new |
| **Advisor Explorer** | Which advisors' fee rates sit above or below the firm, and what does one advisor's book look like? It has a scorecard of all 25 advisors (gap vs. firm, ±2 bps flag) and a drill-down to KPIs, the AUM trend and the top 10 clients | **Extends Page 2, *Segment Detail*.** The drill with *All advisors in the selection* and tier UHNW reproduces Page 2; picking one advisor goes below what Power BI showed |
| **Client Explorer** | Which clients fit a profile, and is a given client beating their benchmark? It has risk profile, AUM band and suspect-return filters, a client list with a CSV download, and the client's YTD return vs. benchmark | **New:** Power BI had no client-level page |
| **About** | How each KPI is defined, the data's limitations, and the audited AI-assisted summary for the managing director | **New** |

**Sidebar filters, shared by every page:**

- **Year:** 2020–2024, default 2024.
- **Client tier:** all three, by default.
- **Region:** all five, by default.

They are stored in `st.session_state` with `key=`, and every page states them in a caption. The full
design, including the Power BI → Streamlit map for every visual, is in [spec.md](spec.md).

## Folder Structure

```
hw08/
├── streamlit_app.py        ← entry point: page config, cached data load, shared sidebar, st.navigation
├── app_pages/              ← growth_overview.py, advisor_explorer.py, client_explorer.py, about.py
├── wildcat/
│   ├── data.py             ← load_tables(), build_monthly() (4,500 rows), client_snapshots()
│   ├── metrics.py          ← KPI functions, no Streamlit
│   └── ui.py               ← shared page helpers: filter caption, empty states, insight titles, Plotly charts
├── tests/test_metrics.py   ← 14 pytest tests against the Assignment 6 / 7 values
├── conftest.py             ← empty: lets pytest import wildcat/
├── data/wildcat/           ← the six Wildcat Capital Clean CSVs (identical to hw06/data/clean/)
├── design/                 ← Assignment 7 page screenshots, side-by-side image, README (points to the map in spec.md)
├── screenshots/            ← one screenshot per app page, 2024 default filters
├── .streamlit/config.toml  ← theme (a copy sits at the repo root for Community Cloud)
├── requirements.txt        ← streamlit>=1.68, pandas>=2.0, plotly>=5.20 (1.68: see review finding 1)
├── .gitignore              ← .venv/, __pycache__/
├── README.md, spec.md
└── claude/                ← Part F: ai_use_log.md, summary_draft.md (summary prompt + unedited draft)
```

`wildcat/ui.py` is an addition to the brief's structure. It keeps the shared Streamlit code (captions,
titles and charts) out of the pages and out of `metrics.py`, so each page reads the filters and draws
its charts the same way.

## How to Run Locally and Test

From the `hw08/` folder (Windows; on macOS/Linux use `source .venv/bin/activate`):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py      # opens http://localhost:8501
pip install pytest                  # once, for the tests only
pytest -q                           # 14 passed
```

Run from `hw08/` so Streamlit picks up `hw08/.streamlit/config.toml`. Run from the repo root, the copy
at `.streamlit/config.toml` gives the same theme. Every file path in the code is built from the code
file's own location (`Path(__file__)`), so the app also runs from the repo root with
`streamlit run hw08/streamlit_app.py`, which is how Community Cloud starts it.

## Deployment (Part E)

The app is on **Streamlit Community Cloud**, deployed from this public repository with these settings:

| Setting | Value |
|---|---|
| Repository / branch | `xMrMoose/mis3060-bi-ai` / `main` |
| Main file path | `hw08/streamlit_app.py` |
| Python version | 3.13 (the version tested locally) |
| Dependencies | `hw08/requirements.txt`. Community Cloud looks in the main file's folder first, so the course-wide `requirements.txt` at the repo root (which has no Streamlit) is not used |
| Theme | `.streamlit/config.toml` at the **repo root**, a copy of `hw08/.streamlit/config.toml`. Community Cloud reads only the root copy |
| Sharing | Public. The repository is public, so the app is public by default |
| App URL | <https://mis3060-bi-ai-59a7ac4clvwhvgaf8fedov.streamlit.app/> |

**After deployment:** the app opened in an incognito window. A headless Chrome with a new, empty
profile (no Streamlit or GitHub sign-in) also loaded the Growth Overview with the 2024 defaults: $12.73B,
$77.5M, $2.01B, 0.73%, and the theme from the root `config.toml`. Community Cloud apps sleep after a
period without visitors; the first visit wakes the app.

**Pre-deployment checks:**

- **A clean environment.** I rehearsed the deployment in a new virtual environment built only from
  `hw08/requirements.txt`. All four pages ran from the repo root with no exceptions, so no import is
  missing from the requirements.
- **What git commits.** `git add --dry-run` lists every required file, including the six CSVs (34 MB
  in all; the largest is 17 MB, under GitHub's 100 MB limit), and nothing from `.venv/` or
  `__pycache__/`.

## Tests (Part D.1–2)

`tests/test_metrics.py` has 14 `pytest` tests. They call `wildcat/metrics.py` directly, not the app,
and assert the values against:

- **Assignment 6:** the verified values in `hw06/reports/measure_reconciliation.csv` and
  `design_questions.csv`;
- **Assignment 7:** the Power BI report export, `hw07/reports/powerbi_values.csv`;
- **ICE 13:** the Checkpoint 2b firm values.

Tolerances are the same as in Assignment 6: $0.01 for currency, 1e-4 for rates and bps, and exact for
counts and labels.

| Test | What it checks |
|---|---|
| `test_monthly_table_shape` | The ICE 13 grain: 4,500 rows (60 months × 3 tiers × 25 advisors), unique keys, no blanks |
| `test_2024_firm_kpis` | **ICE 13 Checkpoint 2b:** Ending AUM $12,729,572,078.86, Total Fees $48,714,005.93, Net Flows $77,513,055.26, Effective Fee Rate 45.53 bps. Also Ending Clients 2,325 |
| `test_2024_growth_split` | **Growth split:** Ending AUM LY $10,644,971,737.00, AUM YoY 19.58%, **Market Change $2,007,087,286.60**, **Organic Growth 0.73%**, and Net Flows + Market Change = the AUM change |
| `test_segment_uhnw_2024_matches_segment_detail` | **Segment (tier):** every card on Assignment 7 Page 2 for UHNW: $9.65B, 244 clients, $39.54M per client, 36.14 bps, alpha 1.41% (*In line*), Top 10 share 8.13%. Also its split: $1.57B market change and $8.1M net flows |
| `test_segment_region_northeast_2024` | **Segment (region):** Northeast: $4.53B Ending AUM, $703.1M market change, $32.2M net flows |
| `test_summary_segment_claims_2024` | The About-page summary's segment claims: UHNW 78% of market change, Retail the most new money ($44,184,047.61), and 6 advisors above / 2 below the firm's fee rate. Added in Part F.3 so that every number in the summary traces to a test |
| `test_segments_add_up_to_the_firm` | The tier splits and the advisor scorecard add back to the firm within one year |
| `test_trap_ending_aum_is_not_the_sum_of_monthly_aum` | **Trap:** the 12 monthly balances of 2024 add up to $135.46B, the Assignment 6 "AUM (naive SUM)". Ending AUM must be $12.73B instead |
| `test_trap_alpha_excludes_suspect_returns` | **Trap:** firm alpha is 1.45% with suspect returns excluded. Including them gives a different number |
| `test_first_year_has_no_prior_year` | **First year:** in 2020, Ending AUM LY, AUM YoY %, Market Change and Organic Growth are NaN, never 0. `money()` shows them as `n/a` |
| `test_negative_year_2022` | 2022's negative Market Change is shown sign-first: `-$777.7M` |
| `test_money_formats` | `money()`: automatic unit, sign first, NaN → `n/a`, the ICE 13 call form still works |
| `test_signal_and_flag_thresholds` | The Alpha Signal (±2.00%) and advisor fee flag (±2 bps) thresholds, at their edges |
| `test_metrics_module_has_no_streamlit` | `metrics.py` never imports Streamlit |

Run from the `hw08/` folder:

```
pytest -q
```

```
.............                                                            [100%]
14 passed in 1.93s
```

**The tests can fail.** Before trusting a suite that passed on its first run, I injected two classic
mistakes into `metrics.py` at test time, using a pytest plugin that patched the functions without
editing the file:

| Injected mistake | Result |
|---|---|
| Ending AUM sums every month's balance instead of reading the last month | **7 failed**, including the trap test |
| A missing prior year counts as $0 instead of NaN | **1 failed**: exactly the first-year test |

## App check (Part D.3)

**Screenshots** were taken at the default filters (2024, all tiers, all regions), in `screenshots/`:

| Page | Screenshot |
|---|---|
| Growth Overview | [`screenshots/1_growth_overview.png`](screenshots/1_growth_overview.png) |
| Advisor Explorer | [`screenshots/2_advisor_explorer.png`](screenshots/2_advisor_explorer.png) |
| Client Explorer | [`screenshots/3_client_explorer.png`](screenshots/3_client_explorer.png) |
| About | [`screenshots/4_about.png`](screenshots/4_about.png) |

**Side-by-side:** [`design/side_by_side_growth.png`](design/side_by_side_growth.png) puts Assignment 7
Page 1 next to the Growth Overview, both for 2024 with every region.

**On-screen numbers vs. Assignment 6 and the Assignment 7 report, under the same filters.** The
Assignment 6 and Power BI columns are the unrounded values from the files named above.

| # | On screen (app) | Filters | Metric function | Assignment 6 verified value | Assignment 7 Power BI (on screen · exported value) | Test |
|---|---|---|---|---|---|---|
| 1 | Growth Overview · Ending AUM **$12.73B** | 2024, all | `ending_aum` | $12,729,572,078.86 | $12.73bn · 12729572078.86 | `test_2024_firm_kpis` |
| 2 | Growth Overview · Ending AUM delta **19.58%** | 2024, all | `growth_split` → `aum_yoy_pct` | 0.19582957976434 | 19.58% · 0.19582957976434 | `test_2024_growth_split` |
| 3 | Growth Overview · Organic Growth Rate **0.73%** | 2024, all | `growth_split` → `organic_growth_rate` | 0.00728165909455434 | 0.73% · 0.00728165909455434 | `test_2024_growth_split` |
| 4 | Growth Overview · Market Change **$2.01B** | 2024, all | `growth_split` → `market_change` | $2,007,087,286.60, derived from the A6 Ending AUM − Ending AUM LY − (Organic Growth Rate × Ending AUM LY)¹ | $2.01bn · 2007087286.59999 | `test_2024_growth_split` |
| 5 | Advisor Explorer drill · AUM-Weighted Alpha **1.41%** (*In line*) | 2024, tier UHNW, all advisors | `weighted_alpha`, `alpha_signal` | 0.0140966252527279 · In line | 1.41% (*In line*) · 0.0140966252527278 | `test_segment_uhnw_2024_matches_segment_detail` |
| 6 | Advisor Explorer drill · Avg AUM per Client **$39.54M** | 2024, tier UHNW, all advisors | `avg_aum_per_client` | $39,539,337.81 | $39.54M · 39539337.8140984 | `test_segment_uhnw_2024_matches_segment_detail` |

¹ Market Change is an Assignment 7 measure, so it has no Assignment 6 row of its own. It is built only
from Assignment 6 verified measures: Organic Growth Rate × Ending AUM LY gives Net Flows
($77,513,055.26).

On the Power BI side, rows 5–6 are Page 2 (*Segment Detail*), reached by drilling through on UHNW.
In the app, the same view is the Advisor Explorer drill with the sidebar tier set to UHNW and *All
advisors in the selection*. All six numbers match to the cent or to 1e-4.

## Process Note: How AI Was Used

As in HW6 and HW7, **Claude Code was used for the steps the brief gives to Claude Desktop:**

- drafting `spec.md` from the Assignment 7 screenshots;
- the data layer, the metrics module, the pages and the tests.

**Every step followed describe → run → check:**

- **Data layer and metrics** were checked against the Assignment 7 reconciliation: 45 of 45 values
  matched.
- **Each page** was run in Streamlit's test harness under 17 filter states, then inspected in a browser.
- **The tests** were proven able to fail by injecting mistakes.

The prompts, what I kept and changed, and the errors Claude made that the checks caught are in
[`claude/ai_use_log.md`](claude/ai_use_log.md) (Part F).

## Claude Code Review Findings

**The review:** Claude Code's `/code-review` (high effort) on the whole `hw08/` folder, after
deployment. It covered:

- correctness of balances vs. flows;
- caching;
- empty states;
- deployment readiness.

To check its claims, the reviewer ran the title functions over every year × tier × region combination
and drove the pages with Streamlit's AppTest. It also downloaded the Streamlit 1.50 wheel to see which
arguments that version has.

**What it confirmed is sound:**

- No balance is summed across months.
- Rates are recomputed from sums.
- The data loads once through `@st.cache_data`.
- Every empty filter stops with a warning.

It reported 7 findings: 4 important and 3 nits.

| # | Finding | Severity | Decision | What I did |
|---|---|---|---|---|
| 1 | **Deployment:** `streamlit>=1.50` allows versions without `st.metric(delta_arrow=, delta_description=)` or `alt=` on charts and tables. On 1.50 every page would crash with `TypeError` | Important | **Fix** | Raised the minimum to `streamlit>=1.68`, the version tested locally and running on Community Cloud |
| 2 | **State:** the Client Explorer's risk-profile options came from the current selection. Narrowing the sidebar (e.g. UHNW + Midwest) dropped profiles, and widening it never brought them back: 1,164 clients instead of 2,177 | Important | **Fix** | Options now come from every profile in the data. Re-tested in AppTest: narrow, then widen, and it is back to 6 profiles and 2,177 clients |
| 3 | **Headline:** a gain that one part pulled against was worded as a share, giving "net flows were 9112% of the $63.0K AUM gain" (2022, Retail, Midwest + West) | Important | **Fix** | Shares only when both parts are ≥ 0. Otherwise the headline is in dollars: "net flows of $5.7M outweighed market change of −$5.7M" |
| 4 | **Segment titles:** "UHNW drove 135% of market change" when another segment's market change was negative | Important | **Fix** | Shares only when no segment is negative. Otherwise "UHNW led market change ($35.0M)" |
| 5 | **Segment titles:** the same segment was named twice ("Northeast lost the most…; Northeast brought in the most new money"), and "brought in the most new money" appeared even when every segment's net flows were negative | Nit | **Fix** | The clauses are merged when it is one segment; all-negative flows now read "net flows were negative in every region" |
| 6 | **Bridge title:** whole-number rounding gave "Market change was 1x net flows" for ratios up to 1.5 | Nit | **Fix** | One decimal below 10x ("1.4x"), and "about equal" when the two are within 10% |
| 7 | **Client detail:** a client with exactly zero alpha (4 snapshots) "beat the benchmark by 0.00%" | Nit | **Fix** | Reads "matched the benchmark" at 0 |
| **Outcome** | 7 fixed, 0 won't fix | | | All four title functions were re-run over all **1,085** filter states (5 years × 7 tier sets × 31 region sets): 0 shares outside 0–100%, 0 doubled segment names, 0 "1x" ratios. All tests and all 17 page states still pass; the 2024 default titles are unchanged |

**Why findings 3–6 matter:** they are the same kind of error as the 2022 card subtitles I fixed in
Part C ("110.8% of the year's AUM change"). That fix covered the cards but not the titles, which build
the same shares in a different function. The page tests didn't catch it because they ran 17
hand-picked filter states, and none of them had a gain that one part pulled against. A sweep over every
filter state did.

## Known Limitations

**Data:**

- **Synthetic data.** Wildcat Capital is fictional. The CSVs are a fixed snapshot committed with the
  app, so the app shows January 2020 – December 2024 and does not refresh.
- **Market Change is a residual**, not an investment return. It is AUM change − net flows, so it
  includes performance, fees and other cash effects. It has no value for 2020, the first year: the
  cards show *n/a* and the growth charts are replaced by a note.
- **Suspect returns:**
  - 3,875 snapshots (148 in December 2024) have a return flagged as suspect.
  - They are excluded from AUM-Weighted Alpha.
  - The Client Explorer hides them by default and marks flagged months on the detail chart.
  - Their AUM still counts in every balance.
- **Missing fee records.** 7,350 account-months have no fee row. That is why Fee Yield (43.15 bps in
  2024) sits below the Effective Fee Rate (45.53 bps); the data can't tell a waived fee from an
  unrecorded one.
- **Departed clients** (175, in 2022–2023) are not in Ending Clients or the client list for later
  years.

**App:**

- **No cross-filtering.** Clicking a bar does not filter the other charts, as it did in Power BI. The
  sidebar Client tier filter answers the same question.
- **Page-specific filters reset when you leave the page.** These are the risk profile, AUM band,
  suspect toggle, advisor pick and client pick. Only the sidebar filters (Year, Client tier, Region)
  carry across pages. This was tested: a risk profile chosen on the Client Explorer is back to "all"
  after a visit to the Growth Overview, while the year stays as set. That is how Streamlit treats
  widgets that are not on the current page.
- **Rank shading is gone from the top-10 table.** Power BI shaded the top-10 table by rank; here the
  table is sorted by rank and states the Top 10 share in its title (see `spec.md`).
- **Cold start.** Community Cloud puts the app to sleep after a period without visitors. The first
  visit wakes it and reads the 34 MB of CSVs, which takes several seconds. Later visits use the cache.
