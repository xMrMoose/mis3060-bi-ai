# AI Use Log: HW8

**Tool:** Claude Code (Opus) in VS Code, used for every step the brief gives to Claude Desktop, as in
HW6 and HW7.

**How the prompts work.** My chat prompts were short ("let's move on to Part B"). The five-part context
came from the files Claude Code read before working:

- **Who I am:** the course and the earlier homework folders.
- **Goal:** the brief's Part text.
- **Data:** the Wildcat Clean CSVs, the Assignment 6 measure library and the Assignment 7 report.
- **Business rules:** the brief's "AUM is a balance…" rules and `spec.md`.
- **How to work with me:** one Part at a time, checked before moving on.

Each entry gives:

- the prompt, verbatim;
- what Claude Code worked from;
- what I kept;
- what changed;
- the error Claude made and the check that caught it.

**The error that matters most:** Entry 6, which a test-style sweep caught after the page tests had passed.

---

## 1. Setup before Part A

**Prompt (verbatim):** "We are going to be working on and completing hw08. In the hw08 folder there
is a markdown file with instructions on completing the assignment. Before we proceed with the bul of the
assignment we need to go through the setup. The setup is all th einfo prior to Part A. We are using some
data from hw07 and form the ice13 folder. Inspect the hw08 markdown instructions to complete are the pre
setup before art A, inlcuding ensuring we have all the necessary data and that the hw08 folder has the
required folder structure."

**Claude Code worked from:**

- the brief's *Starting point*, *From ICE 13 to Assignment 8* and *Required structure* sections;
- the `Ice13/`, `hw07/` and `hw06/` folders.

**What I used:**

- **Data:** the six Clean CSVs copied from `Ice13/data/wildcat/` into `data/wildcat/`.
  `dim_benchmark` is the new one; `dim_date` and `dim_security` were left out because the brief doesn't
  use them.
- **Folder structure:** the required folders, plus the empty `conftest.py`, `requirements.txt` and
  `.gitignore`.
- **Design inputs:** the Assignment 7 page screenshots, copied to `design/`.
- **Environment:** a `hw08/.venv` with Streamlit, pandas, Plotly and pytest.

**Checks:**

- **Same data.** The six ICE 13 CSVs are byte-identical (SHA-256) to `hw06/data/clean/`, the files
  behind the Assignment 6 and 7 verified values. So the app is built on the same data as the "truth".
- **Git will track them.** The root `.gitignore` excludes `*.csv` but has an exception for `hw*/**/*.csv`.
- **Baseline numbers reproduce.** The ICE 13 code, pointed at the new folder, gave the 4,500-row monthly
  table and the 2024 Ending AUM of $12,729,572,078.86, matching Assignment 7.

**Error caught:** none in the setup itself. One gap in the starting material was found and reported:
the brief says ICE 13's `app.py` includes the Task 7 Power BI page, but it doesn't. The Growth Overview
(Part C) covers it.

---

## 2. App spec from the Power BI report (Part A)

**Prompt:** "let's move on to Part A"

**Claude Code worked from:**

- the brief, Part A;
- the two Assignment 7 page screenshots;
- `hw07/design_plan.md`;
- `hw06/powerbi/measures.md`;
- a profile of the data. It ran this itself: advisor fee-rate spread, snapshots per client-month, the
  client AUM distribution.

**What I used:** `spec.md` as written. That includes:

- the visual-by-visual Power BI → Streamlit map;
- the balance/flow table;
- the shared vs. page filter plan;
- the ±2 bps fee flag, chosen from the real spread of advisor gaps (−3.4 to +8.2 bps);
- the AUM bands, chosen because client AUM is very skewed (median $0.61M, max $82M).

**What changed later:** three rows of the map were wrong and were corrected once the pages were built.

**Errors Claude made, and what caught them:**

- **"Streamlit has no alt-text property for Plotly charts."** This was wrong. Before writing any page,
  Claude Code checked the installed Streamlit 1.68 API with `inspect.signature`: `st.plotly_chart` and
  `st.dataframe` both take `alt=`. The spec row was changed from *CHANGE* to *Kept*, and every chart and
  table now has alt text.
- **"Plotly `go.Waterfall`, net flows gray, market change accent."** `go.Waterfall` colors bars only
  by direction (up, down, total), so both 2024 steps would have been the same color. It was caught while
  writing the chart. The bridge is now built from `go.Bar` with `base=`, and the spec says why.

## 3. Data layer and metrics module (Part B)

**Prompt:** "let's move on to Part B"

**Claude Code worked from:**

- the brief, Part B;
- ICE 13 `wildcat_data.py` and the `money()` in `app.py`;
- the Assignment 6 definitions.

**What I used:** `wildcat/data.py` and `wildcat/metrics.py` as drafted, including:

- the parent-folder data path;
- the alpha parts (suspect returns excluded);
- `client_snapshots()`;
- `growth_split()`, which returns NaN for 2020;
- `money()`, which puts the sign first, shows `n/a` and picks its own unit.

**Check:** the functions were run against every value in `hw07/reports/kpi_reconciliation.csv`. **45 of
45 matched** on the first run. The 2024 firm values (ICE 13 Checkpoint 2b) matched too.

**Error caught:** none at this step. That is the honest result: nothing failed. Two extra safety checks
were added anyway:

- every join to a dimension table raises if a key repeats (`validate="many_to_one"`);
- `money()` picks its unit after rounding, so $999,960 shows as "$1.0M", not "$1,000.0K".

## 4. Pages, including screenshot-to-page (Part C)

**Prompt:** "let's move on to Part C"

**Claude Code worked from:**

- `spec.md`;
- the two Assignment 7 screenshots. The Growth Overview was rebuilt from
  `design/a7_page1_growth_drivers.png` and the Advisor drill-down from
  `design/a7_page2_segment_detail.png`, as in ICE 13 Task 7.

**What I used:** all four pages, the shared sidebar, and `wildcat/ui.py` for titles and charts. With
tier = UHNW, the drill-down reproduces Assignment 7 Page 2 exactly: $9.65B, 244 clients, $39.54M,
36.14 bps, 1.41% *In line*, and a top-10 share of 8.13%.

**Checks:**

- **17 filter states in Streamlit's AppTest:** every year, one tier, one region, empty filters, an
  advisor pick, the Client Explorer edge cases, and persistence across pages.
- **The app in a browser.**

**Errors Claude made, and what caught them:**

- **The 2022 card subtitles read "−10.8% / 110.8% of the year's AUM change".** A share of a fall reads
  backwards. AppTest printed every card for 2022. Fixed: a falling year shows the size of the change
  instead.
- **"Top 10 clients hold 100.00% of Amanda Dudley's book".** She has only 7 UHNW clients. Caught by the
  AppTest run that picked one advisor. Fixed: it now reads "All 7 clients…".
- **Bar labels mixed "$1.57B" with "$393.1M" in one chart.** The digits mislead at a glance. Caught in
  the browser check. Fixed: one unit ($M) per chart, as in Assignment 7.
- **Percent columns mixed "7.1%" with "5.15%"**, and the risk-profile filter was cut off. Caught in the
  browser check. Fixed.
- **Avg AUM per Client showed "$39.5M"**, not Power BI's "$39.54M". Caught by comparing with the
  Assignment 7 Page 2 screenshot. `money()` gained a `decimals=` override.

## 5. Tests, screenshots and reconciliation (Part D)

**Prompt:** "ive tested the app and it runs, lets move on to part D"

**Claude Code worked from:**

- the brief, Part D;
- the verified values in `hw06/reports/*.csv` and `hw07/reports/powerbi_values.csv`.

**What I used:**

- `tests/test_metrics.py`, 13 tests;
- the README reconciliation table, with 6 on-screen numbers;
- the screenshots;
- the side-by-side image.

**Check that the tests can fail:** two classic mistakes were injected at test time:

- summing Ending AUM across months fails 7 tests;
- treating the missing prior year as $0 fails exactly the first-year test.

**Errors Claude made, and what caught them:**

- **The top-10 table's "% of AUM" column was clipped.** Claude's first two fixes made it worse:
  - Narrowing the other columns didn't help.
  - Widening the progress bar pushed the column fully off-screen.

  Each attempt was caught by zooming into the new screenshot. The third fix worked: a plain
  2-decimal % column, the same as the Power BI table.
- **The trend axis showed a "Jan 2025" tick**, past the data, and the Organic Growth card subtitle was
  truncated. Both were caught in the full-page screenshot.

## 6. Claude Code review of the whole folder (Part F.2) ★ the error the checks caught

**Prompt:** `/code-review high hw08/`, run after deployment. The brief's focus: balances vs. flows,
caching, empty states, deployment readiness.

**What I used:** all 7 findings, all fixed (README, *Claude Code Review Findings*).

**The error Claude made:** Claude's Part C fix for impossible shares was **incomplete**.

- **The fix covered only the cards.** In Part C, Claude fixed the 2022 card subtitles that read
  "110.8%" (Entry 4) with a guard in the cards. The headline and the segment chart titles build the same
  shares in a different function, `wildcat/ui.py`, and got no guard.
- **What a user could see:**
  - "New money drove 2022 growth for Retail clients in 2 regions: net flows were 9112% of the $63.0K
    AUM gain"
  - "UHNW drove 135% of market change"
- **Why the page tests passed:** they ran 17 hand-picked filter states, and none had a gain that one
  part pulled against.

**What caught it:** the review ran the title functions over every filter combination. After the fix,
Claude Code re-ran all four title functions over all **1,085** filter states (5 years × 7 tier sets ×
31 region sets). Result: 0 shares outside 0–100%, 0 doubled segment names, 0 "1x" ratios.

**What changed:**

- Shares are shown only when no part is negative. Otherwise titles are in dollars ("net flows of $5.7M
  outweighed market change of −$5.7M").
- `streamlit>=1.50` was raised to `>=1.68`. On 1.50, `delta_arrow`, `delta_description` and `alt=`
  don't exist, so every page would crash.
- The risk-profile options no longer shrink with the sidebar.

## 7. Audited summary for the managing director (Part F.3)

**Prompt:** the five-part prompt in [`summary_draft.md`](summary_draft.md). It gives Claude only
verified 2024 numbers.

**Claude's draft:** 138 words, saved unedited in `summary_draft.md`.

**My edit instructions:** "make sure it is concisce and stragith to the point, it could also be helpful
to include the pages each number can be found on"

**What changed (final: 127 words, in `app_pages/about.py`):**

- **Shorter and direct.** The answer comes first as a bold sentence ("2024 growth came from markets, not
  new money"). Short sentences, and "net new money (deposits minus withdrawals)" became "net flows".
- **Removed** "more than the other two tiers combined" and the restated "from $10.64B a year earlier":
  true, but not needed for the point.
- **Added** the page each number is on: *Growth Overview*, its tier and region charts, *Advisor
  Explorer*, *About*.
- **Kept** the Market Change caveat and the 2025 point, reworded: "new money should be the 2025
  priority".

**Audit:**

- **Each number is on the page cited.** An AppTest run at the 2024 defaults found every Growth Overview
  number on that page, and the Advisor Explorer heading reads "6 of 25 … 45.53 bps … 2 … below".
- **Each number traces to a test.** Three summary claims had no test yet: UHNW's 78%, Retail's $44.2M
  and the 6 / 2 advisor counts. A new test, `test_summary_segment_claims_2024`, covers them (14 tests,
  all pass).
- **The audit table** (number → where on screen → metric function → test or reconciliation row) is on
  the About page under the summary.

## 8. Self-grade against the rubric

**Prompt (mine, verbatim):** "go ahead and grade the steamlit app against the rubric, if it is under a
98 fix the issue than regrade, then fix the issue if under 98, keep repeating this cycle until the
grade against the rubric is 98 or higher."

**First grade: about 98.5 / 100.** Claude checked every rubric line against the code, the tests and
the live app. It found four small gaps against the brief's own rules:

| Gap | Rule in the brief | Fix |
|---|---|---|
| `bridge_chart` had a multi-line docstring | One-line docstring on every function | One line; the reason it uses `base` bars moved to a comment |
| Green Ending AUM delta arrow; red suspect-return marker | One accent color | `delta_color="off"`; dark text-color marker |
| Client list showed Ending AUM to the cent ($82,386,637.25) | Readable formats ($ B/M) | `format="compact"` (82M, 2.9M, 485K) under an "Ending AUM ($)" header; the CSV download keeps full values |
| `spec.md` metrics table and README folder tree were missing items | Spec maps every metric; structure documented | Added `advisor_scorecard`, `fee_flag`, `aum_by_month`, `top_clients`; listed `summary_draft.md` |

**What the checks caught.** Claude's color fix put a comment before a comma in `wildcat/ui.py`, which
is a syntax error. pytest still passed, because the tests import only `metrics.py` and `data.py`. The
AppTest run caught it on the first page load. Claude fixed it and reran everything: 14 tests and 17
page scenarios pass, with no exceptions. Screenshots 1 and 3 were retaken.

**Second grade: 100 / 100** (Claude's estimate against the rubric, not the instructor's grade).
