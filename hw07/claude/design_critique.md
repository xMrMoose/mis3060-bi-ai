# Part E: Design Critique with Claude

## Setup

- **Critic:** a fresh Claude agent, run from Claude Code in place of Claude Desktop (README, Process
  Note). It hadn't built the report, and it was told to open nothing but the two screenshots.
- **Inputs:**
  - Page 1, Growth Drivers: [critique_page1_input.png](critique_page1_input.png)
  - Page 2, Segment Detail, after drilling through on UHNW: [critique_page2_input.png](critique_page2_input.png)
  - the audience (the managing director) and the business question;
  - the Market Change definition.
- **The ask:** critique both pages against the Week 11 checklist (10-second answer and insight titles;
  chart fits the data; sorting; one accent; bars from zero; accessible color; clutter; layout and
  consistent units; visible caveats). Give at least 8 suggestions, the top three changes, and a list
  of every factual claim made, so each could be checked.
- **Result:** 15 suggestions, a top three, and 34 checkable claims. I checked the claims against the
  model (DAX queries), `reports/kpi_reconciliation.csv` and the saved report files.

## Claude's top three changes

1. Replace the firm-level bar chart with a waterfall (Dec 2023 AUM → net flows → market change → Dec
   2024 AUM).
2. Make net flows comparable in the tier and region charts, and put both charts on one axis scale.
3. Give Page 2 an insight title and segment-level net flows / market change.

## Suggestions and decisions

| # | Claude's suggestion (short) | Decision | Reason |
|---|---|---|---|
| 1 | Replace the firm split bars with a waterfall from opening to closing AUM | **Reject** | I prototyped this exact chart ([option 1](../design/prototypes/option1_waterfall_firm.png)). Its bars float on the $10.64bn opening balance, so net flows ($78M) is about 1 px tall. The waterfall hides the comparison the question asks for. Two bars from zero show the 26× gap directly. |
| 2 | Net flows are slivers next to market change; plot them separately or as "% of gain from net flows" | **Reject** | Every bar has a data label, so "Retail brought in the most new money" can be read ($44M vs $25M vs $8M). The share of each tier's gain is in the tooltip (Organic Growth Rate) and on the cards. A second chart per dimension would double the visuals on the page. |
| 3 | The three charts have different axis maxima; fix one scale | **Reject** | Each chart answers its own ranking question, and a fixed maximum would break when the year slicer changes (2022's market change is −$778M). The values are labeled, so cross-panel comparisons don't rely on bar length. |
| 4 | The region title "net flows were at most 4% of any region's AUM gain" looks false: Northeast is about 4.35% | **Accept** | **Claude was right.** Northeast's net flows are 4.38% of its gain ($32.2M of $735.3M), and the title's `"0%"` format rounded that to "4%", which made "at most" false. The title now formats the share as `0.0%` and reads "…net flows were at most 4.4% of any region's gain". This is the change shown in the before/after images below. |
| 5 | The chart subtitles are auto-generated and list tooltip measures that aren't drawn | **Accept** | The subtitles are turned off on the firm and region charts and on the Page 2 trend line. |
| 6 | Mixed units: "$2.08B", "$10.64B", "$12.73bn", "$2,007M" | **Adapt** | Billions now read "bn" everywhere, matching the cards (title "$2.08bn", the Ending AUM subtitle "($10.64bn)"). The charts stay in $M on purpose: on one axis, net flows ($2M–$44M) would show as "$0.00bn". |
| 7 | The drill-through isn't discoverable | **Accept** | The tier chart's subtitle is now "Right-click a tier, then Drill through > Segment Detail". |
| 8 | The caveat is long, small, "grey-on-grey" text that's easy to skip | **Adapt** | The contrast claim was wrong (see below), so the text color is unchanged. Separately, I found that the caveat's example "balances of clients who left" doesn't apply to 2024. The same 2,325 clients are in both the December 2023 and December 2024 snapshots, so the example now reads "fee debits". |
| 9 | "total growth 19.58%" appears on two cards | **Accept** | The Organic Growth Rate subtitle now says what the ratio is: "New money as a share of Dec 2023 AUM". The 19.58% stays on the Ending AUM card only. |
| 10 | The headline is centered while other titles are left-aligned; the region title wraps | **Adapt** | The shorter region title ("…any region's gain") wraps less. The headline is a card value, which Power BI's card always centers, so it stays centered. |
| 11 | Page 2 has no insight title and no segment-level flows / market change | **Adapt** | The trend chart's title is now a measure, `Segment Trend Title`: "UHNW AUM rose $1.58bn in 2024: $1.57bn from markets, $8.1M net flows". It is built only from reconciled measures, and it gives Page 2 the same markets-vs-money answer. The five required cards are unchanged. |
| 12 | Line chart: smoothed line, every point labeled, a non-zero axis, a redundant subtitle | **Adapt** | Subtitle removed. Labels kept: the managing director reads monthly values off this chart, and the alt text quotes them. A non-zero axis is acceptable for a line, as Claude itself noted. |
| 13 | The line is a different, lighter blue than the Page 1 accent | **Accept** | **Claude was right, and it was a bug of mine.** The saved fill had no series selector, so Power BI ignored it and used the theme default (`#118DFF`). The fill now targets `_Measures.Ending AUM`, so the line is the accent `#1F5FA8`. |
| 14 | Table: show "$82.4M", drop the gradient and Client ID, add a total row, retitle with the concentration takeaway | **Adapt** | Taken: the insight title. The table's title is now `[Top 10 Title]`: "Top 10 UHNW clients hold 8.13% of the segment's AUM", from the reconciled `Top 10 Client Share`. Not taken: the brief requires conditional formatting on the top-10 table, so the shading stays. Client ID stays because names repeat: HNW's 2024 top 10 has two clients named Lee (2008 and 2360). No total row, because on a measure-filtered table it would add the segment total, not the top 10. |
| 15 | A "stray filter/header icon" floats over the Alpha card; the back button has no label | **Reject** | The icon isn't on the page (see below). The back button is Power BI's standard back-arrow button, and it has alt text. |

**Tally:** 5 accepted, 6 adapted, 4 rejected.

## Claims Claude made that were wrong

1. **"The caveat is … grey-on-grey text" (suggestion 8, checklist item 6, contrast).** It isn't. The
   caveat's text color is not overridden in `p1_caveat/visual.json`, so it uses the theme foreground
   `#242424` (Fluent2 theme, `textClasses.label.color`) on the `#F3F2F1` band. That is a **13.9:1**
   contrast ratio, above the WCAG AAA level of 7:1. Claude judged a small, light-looking screenshot
   and treated it as low contrast.
2. **"A filter/visual-header icon floats over the top-right corner of the AUM-Weighted Alpha card,
   partly clipped" (suggestion 15).** That icon is Power BI's **hover visual header**. It appears
   only while the mouse is over a visual, and it was captured because the cursor was there when the
   screenshot was taken. It isn't part of the page layout.

The other numeric claims check out against the model, for example 78.3% UHNW, 4.35% Northeast, Retail
$44M / $41M, and the top-10 rows. Claims 8 and 14 add up rounded labels ($2,007M / $78M ≈ 25.7, tier
market change ≈ $2,006M); the unrounded values give 25.9× (the title's "26x") and $2,007.1M.

## Before and after (suggestion 4, accepted)

**Before:**

- the region title claimed net flows were "at most 4%" of any region's gain; Northeast is 4.38%;
- auto subtitles listed tooltip measures;
- there was no drill-through hint;
- the caveat's example didn't apply to 2024.

![Page 1 before](before.png)

**After:**

- the region title reads "at most 4.4% of any region's gain";
- subtitles are removed, and the tier chart carries the drill-through hint;
- billions read "bn" throughout;
- the Organic Growth card has its own subtitle;
- the caveat's example is fee debits.

![Page 1 after](after.png)
