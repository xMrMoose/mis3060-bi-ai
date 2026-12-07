# Part F.3: AI-assisted summary, step 1 (prompt and Claude's draft)

As in HW6 and HW7, Claude Code was used in place of Claude Desktop. The prompt follows the five-part
recipe: who I am, goal, data, business rules, and how to work with me. It gives Claude only numbers
that are already verified. Each one is in `tests/test_metrics.py` or in the README reconciliation
tables.

## Prompt

> **Who I am:** an MIS3060 student acting as an analyst at Wildcat Capital, a wealth manager. I am
> preparing the 2024 year-in-review for the managing director, who reads it in the About page of our
> Streamlit app.
>
> **Goal:** a 120–150-word summary for the managing director. It should cover where 2024 AUM growth
> came from, which segments drove it, and one point on pricing. End with one sentence on what it means
> for 2025.
>
> **Data:** use only these verified 2024 numbers:
>
> - Ending AUM $12.73B, up $2.08B (+19.58%) from $10.64B in December 2023.
> - Market change $2.01B (96.3% of the AUM change); net flows $77.5M (3.7%); Organic Growth Rate 0.73%.
> - UHNW drove 78% of market change ($1.57B); Retail brought in the most new money ($44.2M; HNW $25.2M,
>   UHNW $8.1M).
> - Northeast had the largest regional market change ($703.1M).
> - Effective Fee Rate 45.53 bps (fees on billed assets); Fee Yield 43.15 bps (fees on all managed
>   assets).
> - Of 25 advisors, 6 charge more than 2 bps above the firm rate and 2 more than 2 bps below.
> - AUM-Weighted Alpha 1.45% (*In line*), with 148 suspect returns excluded.
>
> **Business rules:**
>
> - Market Change = AUM change − net flows. It includes performance, fees and other cash effects, so
>   never call it an investment return.
> - Net flows are deposits minus withdrawals.
> - AUM is a year-end balance.
> - Do not compute any new number. If you want one that isn't listed, say so instead of estimating it.
>
> **How to work with me:** one plain-prose paragraph, no headings or bullets, US dollars as written
> above. After the paragraph, list each number you used, so I can audit it.

## Claude's draft (unedited, 138 words)

Wildcat Capital ended 2024 managing $12.73B, up $2.08B (19.58%) from $10.64B a year earlier. Almost all
of that gain came from markets: market change contributed $2.01B (96.3%), while net new money (deposits
minus withdrawals) added only $77.5M (3.7%), an organic growth rate of 0.73%. UHNW clients drove 78% of
the market change, and the Northeast led the regions with $703.1M. Retail clients brought in the most new
money ($44.2M), more than the other two tiers combined. Market change is not a pure investment return:
it also absorbs fees and other cash effects. On pricing, the firm's effective fee rate was 45.53 bps on
billed assets; six of 25 advisors charge more than 2 bps above it and two more than 2 bps below. Because
2024 growth depended on markets, winning new money should be the focus for 2025.

**Numbers used:**

- $12.73B
- $2.08B
- 19.58%
- $10.64B
- $2.01B
- 96.3%
- $77.5M
- 3.7%
- 0.73%
- 78%
- $703.1M
- $44.2M
- "more than the other two tiers combined" ($25.2M + $8.1M = $33.3M < $44.2M)
- 45.53 bps
- 6 and 2 of 25 advisors

## Audit of the draft

| Check | Result |
|---|---|
| Length | 138 words (target 120–150) |
| Every number appears in the verified list | Yes: 0 numbers outside it |
| "More than the other two tiers combined" | True: HNW $25.2M + UHNW $8.1M = $33.3M < $44.2M. A comparison, not a new number shown to the reader |
| Market Change not called an investment return | Yes, and the caveat is stated |
| Left out | Fee Yield, alpha and suspect returns. These are fine to omit for length |
