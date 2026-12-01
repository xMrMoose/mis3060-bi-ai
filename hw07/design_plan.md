# HW7 Design Plan: Where Did 2024 Growth Come From?

Wildcat Capital two-page Power BI report (`dashboard/hw07.pbix`). The plan covers Part A, items 1–6.
Every number quoted here is from `reports/kpi_reconciliation.csv` (Power BI and pandas agree on all
46 rows) or from `data/growth_extract.csv`.

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, who reviews firm results and decides where to
  put sales and service effort.
- **Question:** Did 2024 AUM growth come from markets or from new money, and which client segments
  and regions drove it?
- **The 10-second conclusion:** almost all of 2024's growth came from markets, not new money.
  - AUM rose $2.08B to $12.73B (+19.58%).
  - Market change was $2.01B (96.3%) and net flows were $77.5M (3.7%).
  - UHNW clients drove 78% of the market change.
  - Net new money is a small, steady stream. Retail brought in the most of it ($44.2M), more than
    UHNW and HNW combined.

## 2. Wireframes

Both pages are 1920 × 1080. Each box gives the visual, its fields and measures, and the question it
answers. The boxes match the built pages' positions exactly.

![Page 1 wireframe](design/wireframe_page1_growth_drivers.png)

![Page 2 wireframe](design/wireframe_page2_segment_detail.png)

The images are drawn by `design/build_design_images.py`, which also draws the prototypes.

## 3. Visual choices (Week 11 reasoning)

Two terms used in the table:

- **Flow:** a measure summed over the year: Net Flows and Market Change.
- **Balance:** a point-in-time snapshot, such as Ending AUM. Balances cannot be added across years.

| # | Visual | Data types | Measures | Analysis type | Why this form |
|---|---|---|---|---|---|
| P1-1 | Card, dynamic title text | Text | 1 (text) | Headline | The answer in one sentence, recomputed for the selected year and region |
| P1-2, 3 | Slicers (dropdown) | Year: ordinal integer; region: nominal | 0 | Filter | Year is single-select, because Market Change only means something for one year. The year slicer lists only 2021–2024: 2020 has no prior year. Dropdowns save space for the cards. |
| P1-4 | Text box | Text | 0 | Caveat | The brief requires the Market Change caveat to be visible. It sits directly above the numbers it qualifies. |
| P1-5 to 8 | Cards with a subtitle | 1 quantitative value each | 1 + context | Single value, with a comparison | A single KPI needs a big number, not a chart. Each subtitle gives its comparison: YoY % for Ending AUM, and the share of the AUM change for Net Flows and Market Change. |
| P1-9 | Clustered bar | 2 quantitative flows, no category | 2 | Comparison of magnitude | Two bars from a shared zero show at a glance that market change ($2,007M) is 26× net flows ($78M) |
| P1-10 | Clustered bar | Nominal (3 tiers) × 2 flows | 2 | Comparison across categories | Each measure starts at zero, so tiers compare on either measure. Bars are sorted by market change. |
| P1-11 | Clustered bar | Nominal (5 regions) × 2 flows | 2 | Comparison across categories | Same encoding as P1-10, so the reader learns it once. Sorted by market change. |
| P2-1 | Card, dynamic subtitle | Text | 1 (text) | Context | Names the segment, year and regions carried in by the drill-through |
| P2-2 to 6 | Cards | 1 quantitative value each (alpha also has a text signal) | 5 | Single value | The required segment KPIs. Alpha Signal is the subtitle under AUM-Weighted Alpha. |
| P2-7 | Line chart | Ordinal months × 1 balance | 1 | Change over time | Month-end AUM is a balance over time. A line shows the path: flat in January–May, then rising. Its title, `[Segment Trend Title]`, carries the segment's markets-vs-new-money split (added after the Part E critique). |
| P2-8 | Table, top 10 | Nominal clients × 1 balance + 1 ratio | 2 | Ranking | Exact values and names are needed, so a table fits better than a chart. Shading by rank (1–3, 4–6, 7–10) makes the order scannable. The title, `[Top 10 Title]`, states the concentration ("Top 10 UHNW clients hold 8.13% of the segment's AUM"; added after the Part E critique). |

**Week 11 principles, as applied:**

- **Sorting:** bars are sorted by market change, descending. The top-10 table is sorted by rank.
- **One accent:** market change is the only saturated color (blue `#1F5FA8`), on the chart series and
  the Market Change card value. Net flows are gray `#7A8591`.
  - The palette validator (dataviz skill) passes the pair on colorblind separation (ΔE 14.7),
    normal-vision separation (16.8) and contrast (≥ 3:1).
  - It flags the gray as "reads gray" (chroma floor). That is the intent: gray is the de-emphasized
    series. Identity never relies on color alone: every chart has a legend and a data label on
    every bar.
- **Bars from zero:** every bar chart uses a zero baseline. The axis is not fixed, so a negative year
  such as 2022 (−$778M market change) still draws to the left of zero.
- **Insight titles:** every chart title is a measure that states the finding. Examples: "UHNW drove
  78% of market change; Retail brought in the most new money" and "Market change was 26x net flows
  in 2024".
- **Alt text:** every visual has alt text. The data visuals' alt text is a measure (fx), so its
  numbers follow the slicers.

## 4. Interaction plan

- **Slicers:**
  - `dim_date[year]`: single-select dropdown, saved with **2024** selected. A visual-level filter
    limits it to 2021–2024. 2020 has no prior year, and `dim_date[year]` also has a blank member
    from pre-2020 `client_since` dates.
  - `dim_advisor[region]`: multi-select dropdown, saved on All.
- **Edited interactions:** clicking a bar in the tier or region chart does **not** filter the title,
  the four KPI cards or the firm split (12 edits, all *None*). The headline numbers always describe
  the slicer selection. The tier and region charts still cross-highlight each other, so selecting
  UHNW shows UHNW's part of each region.
- **Drill-through:** right-click a tier bar → *Drill through* → **Segment Detail**.
  - The page's drill-through field is `dim_client[client_tier]`, with **Keep all filters on**. The
    year and region slicer selections therefore carry over.
  - The back button (top left) returns to Growth Drivers.
- **Tooltips:** the tier and region bars add `Organic Growth Rate` and `AUM YoY %` to the default
  tooltip. Hovering shows how fast each segment grew in total and from new money alone.

## 5. Prototypes with Claude (before building)

`scripts/00_make_extract.py` builds `data/growth_extract.csv`: 75 rows, one per year × tier × region.
Its column guide, labelling each column a balance or a flow, is in `data/README.md`. From that CSV
alone, Claude drew five options for the flows-vs-market split, each a visual Power BI Desktop has
(`design/prototypes/`):

| Option | Power BI visual | Strengths | Weaknesses (Week 11 terms) |
|---|---|---|---|
| [1 Waterfall bridge](design/prototypes/option1_waterfall_firm.png) | Waterfall chart | The classic "start → +flows → +market → end" story. It ties the change back to the two balances. | The bars float on a $10.64B base, so net flows ($78M) is about 1 px tall and the comparison is lost. Needs a helper "bridge step" table and a SWITCH measure. Firm level only. |
| [2 Stacked bar by tier](design/prototypes/option2_stacked_bar_by_tier.png) | Stacked bar chart | Shows each tier's total AUM change ($1,581M / $418M / $86M) | Only the first segment sits on the baseline, so market change can't be compared across tiers. A negative component (2022) stacks confusingly. |
| [3 Clustered bars by tier and by region](design/prototypes/option3_clustered_bar_by_tier_region.png) | Clustered bar chart | Both measures start from zero, so each compares across segments. Sortable; handles negative years. The same form works at firm, tier and region level. | The total AUM change isn't drawn. It's on the cards and in the alt text. |
| [4 100% stacked by tier](design/prototypes/option4_100pct_stacked_by_tier.png) | 100% stacked bar chart | Answers "what share was new money?" directly: Retail 52%, HNW 6%, UHNW 1% | Hides size: Retail's $86M change looks as big as UHNW's $1.58B. Breaks when a component is negative. |
| [5 Columns by year](design/prototypes/option5_clustered_column_by_year.png) | Clustered column chart | Puts 2024 in context: market change swings (−$778M in 2022) while net flows hold at $50–78M | Answers a different question (trend), and conflicts with the year slicer saved on 2024 |

**Choice: Option 3 (clustered bars).** It is used three times on Page 1: firm, by tier and by region.

- **The data:** a nominal category with two flow measures that need comparing in magnitude. Common
  baselines are the most accurate encoding for that.
- **The ratios:** the 26× ratio and the "Retail brings the most new money" finding are only visible
  when net flows have their own zero baseline.
- **The other options:**
  - **Option 4's share** is in the Net Flows and Market Change card subtitles (3.7% / 96.3%) instead
    of a chart.
  - **Option 1** was rejected because its floating base hides the very comparison the question asks
    about.
  - **Option 5** is a good candidate for a future trend page, not this year-focused page.

**What Claude got wrong in the prototypes (and what was checked):**

- **Mistakes in the first draft, all fixed before saving:**
  - Option 4's note rendered "$86M … $1.58B" as garbled math text: two `$` signs are math markup in
    matplotlib.
  - The legend covered the Retail bar in Option 4, and the "By advisor region" heading in Option 3.
  - Option 2's "$1,581M total" label was clipped at the edge.
  - Option 5 labeled the 2022 value "$-778M" instead of "−$778M".
- **No balances were added across years.**
  - The firm balances in Option 1 are the 15 cells of one December snapshot each ($10.64B and
    $12.73B). They match `Ending AUM LY` and `Ending AUM` in the reconciliation.
  - Option 5 adds only flows across cells.
  - The 2020 rows (blank `ending_aum_ly` / `market_change`) are left out instead of being treated
    as zero.

## 6. Claude-assisted formatting measure: dynamic insight title (Part B)

The Page 1 title card shows `[Page1 Title]`. It states the answer for whatever year and region the
slicers select.

**Claude's draft** (drafted in Claude Code):

```DAX
Page1 Title =
VAR y = [Selected Year Label]
VAR scope = [Region Scope Label]
VAR chg = [AUM Change]
VAR mc = [Market Change]
VAR nf = [Net Flows]
VAR mShare = [Market Change % of AUM Change]
RETURN
    SWITCH (
        TRUE (),
        NOT ( HASONEVALUE ( dim_date[year] ) ) || ISBLANK ( chg ),
            "Select one year (2021-2024) to see where AUM growth came from",
        chg >= 0 && mShare >= 0.5,
            "Markets, not new money, drove " & y & " growth for " & scope & ": market change was "
                & FORMAT ( mShare, "0%" ) & " of the " & FORMAT ( chg / 1e9, "$#,0.00" ) & "B AUM gain",
        chg >= 0,
            "New money drove " & y & " growth for " & scope & ": net flows were "
                & FORMAT ( [Net Flows % of AUM Change], "0%" ) & " of the " & FORMAT ( chg / 1e9, "$#,0.00" ) & "B AUM gain",
        "AUM fell " & FORMAT ( -chg / 1e9, "$#,0.00" ) & "B for " & scope & " in " & y & ": market change of "
            & FORMAT ( mc / 1e9, "$#,0.00" ) & "B outweighed net flows of " & FORMAT ( nf / 1e6, "$#,0.0" ) & "M"
    )
```

**Final DAX** (in the model):

```DAX
Page1 Title =
VAR y = [Selected Year Label]
VAR regionScope = [Region Scope Label]
VAR chg = [AUM Change]
VAR mc = [Market Change]
VAR nf = [Net Flows]
VAR mShare = [Market Change % of AUM Change]
RETURN
    SWITCH (
        TRUE (),
        NOT ( HASONEVALUE ( dim_date[year] ) ) || ISBLANK ( chg ),
            "Select one year (2021-2024) to see where AUM growth came from",
        chg >= 0 && mShare >= 0.5,
            "Markets, not new money, drove " & y & " growth for " & regionScope & ": market change was "
                & FORMAT ( mShare, "0%" ) & " of the " & FORMAT ( chg / 1e9, "$#,0.00" ) & "B AUM gain",
        chg >= 0,
            "New money drove " & y & " growth for " & regionScope & ": net flows were "
                & FORMAT ( [Net Flows % of AUM Change], "0%" ) & " of the " & FORMAT ( chg / 1e9, "$#,0.00" ) & "B AUM gain",
        "AUM fell " & FORMAT ( -chg / 1e9, "$#,0.00" ) & "B for " & regionScope & " in " & y & ": market change of "
            & FORMAT ( mc / 1e9, "$#,0.00" ) & "B outweighed net flows of " & FORMAT ( nf / 1e6, "$#,0.0" ) & "M"
    )
```

The helper measures it uses:

- `AUM Change = IF ( NOT ISBLANK ( [Ending AUM LY] ), [Ending AUM] - [Ending AUM LY] )`
- `Market Change % of AUM Change = DIVIDE ( [Market Change], [AUM Change] )`
- `Region Scope Label`: "the firm", "the Midwest region" or "the selected regions".

**What changed and why:**

- **The variable `scope` was renamed `regionScope`.** `SCOPE` is a reserved word in DAX. The draft
  broke the title card on first open: "The syntax for 'scope' is incorrect". The error cascaded to
  `Alt Page1 Title`, which reads the title. The same lesson caught `firstDate`/`lastDate` in the
  trend alt text: a variable can't share a name with a DAX function.
- **Kept:** the blank guard. With all years selected, or 2020, Market Change mixes several years'
  flows with one balance change and would be meaningless, so the title asks for one year instead.
- **Kept:** the "AUM fell" branch. Without it a negative year would read "market change was 111% of
  the gain".
- **Tested in 9 filter contexts** through a DAX query against the open model:
  - **2021:** "…97% of the $1.88B AUM gain".
  - **2022:** "AUM fell $0.70B for the firm in 2022: market change of −$0.78B outweighed net flows of
    $75.6M".
  - **2023:** "…94% of the $1.34B AUM gain".
  - **2024:** "…96% of the $2.08B AUM gain".
  - **Midwest only:** "…for the Midwest region…97% of the $0.06B AUM gain".
  - **Northeast + West:** "…for the selected regions…".
  - **2020, the blank year and no year:** "Select one year (2021-2024)…".
