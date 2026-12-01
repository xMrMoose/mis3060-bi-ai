# Part F step 1: Claude's executive summary draft

Claude Code drafted this in place of Claude Desktop (README, Process Note). It was given only the
verified numbers below, pasted from `reports/kpi_reconciliation.csv` (all 46 rows match Power BI),
with no screenshot. Step 2, the edit into my own voice, is in `executive_summary.md`.

## Prompt

> Write a 150–200-word executive summary for Wildcat Capital's managing director answering: "Where
> did 2024 growth come from — markets or new money — and which client segments and regions drove
> it?" Use only these verified 2024 values, rounded sensibly, and do not introduce any other number.
> End with one sentence stating a limitation of the Market Change measure: it is
> (Ending AUM − Ending AUM LY) − Net Flows, so it includes investment performance plus fees and
> other cash effects.
>
> Firm: Ending AUM 12,729,572,078.86; Ending AUM LY 10,644,971,737.00; AUM YoY % 0.19583;
> Net Flows 77,513,055.26; Market Change 2,007,087,286.60; Organic Growth Rate 0.0072817;
> Net Flows % of AUM Change 0.037184; Market Change % of AUM Change 0.962816.
> By tier (Net Flows / Market Change): UHNW 8,101,601.39 / 1,572,474,887.34;
> HNW 25,227,406.26 / 393,139,597.65; Retail 44,184,047.61 / 41,472,801.61.
> By region (Ending AUM / Ending AUM LY / Net Flows / Market Change):
> Northeast 4,530,738,631.38 / 3,795,456,741.84 / 32,200,393.44 / 703,081,496.10;
> Mid-Atlantic 3,763,923,872.00 / 3,142,940,677.46 / 22,187,226.96 / 598,795,967.58;
> Southeast 3,064,446,334.69 / 2,568,402,938.22 / 16,770,096.18 / 479,273,300.29;
> West 1,014,663,659.95 / 842,832,649.95 / 4,556,108.98 / 167,274,901.02;
> Midwest 355,799,580.84 / 295,338,729.53 / 1,799,229.70 / 58,661,621.61.

## Claude's draft (176 words)

> Wildcat's assets under management grew 19.6% in 2024, from $10.64 billion to $12.73 billion. Almost
> all of that $2.08 billion gain came from markets: market change contributed $2.01 billion (96.3%),
> while net new money added only $77.5 million (3.7%), an organic growth rate of 0.73%.
>
> By client tier, UHNW clients drove the result, with $1.57 billion of market change (78% of the firm
> total) on just $8.1 million of net flows. HNW added $393 million from markets and $25.2 million of
> new money. Retail was the only tier where new money mattered: its $44.2 million of net flows was
> the largest of any tier and exceeded its $41.5 million market change.
>
> By region, the Northeast led with $703 million of market change, followed by the Mid-Atlantic
> ($599 million) and the Southeast ($479 million). Net flows were less than 5% of every region's AUM
> gain.
>
> One limitation: Market Change is a residual, not an investment return. It is whatever part of the
> AUM change net flows don't explain, so it also includes fees and other cash effects.
