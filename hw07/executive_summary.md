# Executive Summary: Where Did 2024 Growth Come From?

*To: Managing Director, Wildcat Capital. Source: the HW7 Growth Drivers dashboard. Every figure is
reconciled to pandas in `reports/kpi_reconciliation.csv`.*

Wildcat ended 2024 with $12.73 billion under management, which is up 19.6% from $10.64 billion one year earlier.
This was primarily led by markets. Of the $2.08 billion increase, $2.01 billion (96.3%) was market
change and only $77.5 million (3.7%) was net new money, an organic growth rate of 0.73%.

The growth was concentrated in the largest clients. UHNW accounts produced $1.57 billion of the market
change, 78% of the firm's total, while bringing in just $8.1 million of new money. HNW added
$393 million from markets and $25.2 million in net flows. Retail is the exception: its $44.2 million of
net flows was the most of any tier and made up just over half (51.6%) of its gain.

Every region followed the same pattern. The Northeast led with $703 million of market change, which was ahead of
the Mid-Atlantic ($599 million) and the Southeast ($479 million), and net flows were under 5% of each
region's gain.

Keep in mind that Market Change is a residual, not an investment return: it is the part of the AUM
change that net flows don't explain, so it also includes fees and other cash effects.

*(192 words. Claude's first draft, and the prompt with the pasted numbers, are in
`claude/executive_summary_draft.md`.)*

## Audit table

This table traces every number and claim in the summary to its source:

- **Reconciled rows:** all are `year=2024…` slices in `reports/kpi_reconciliation.csv`, where Power BI
  and pandas match on all 46 rows.
- **"Derived":** arithmetic on reconciled rows, recomputed from the Power BI values.
- **"Corrected":** the claim was changed from Claude's draft.

| # | Number or claim in the summary | Measure | Reconciliation row(s) (`measure` @ `slice`) | Exact value | Status |
|---|---|---|---|---|---|
| 1 | $12.73 billion under management | Ending AUM | Ending AUM @ year=2024 | 12,729,572,078.86 | Correct |
| 2 | up 19.6% | AUM YoY % | AUM YoY % @ year=2024 | 0.195830 | Correct (19.58%, rounded) |
| 3 | from $10.64 billion a year earlier | Ending AUM LY | Ending AUM LY @ year=2024 | 10,644,971,737.00 | Correct |
| 4 | "This was primarily led by markets" | Market Change % of AUM Change | Row 6 (96.3%) | | Correct |
| 5 | the $2.08 billion increase | AUM Change (= Ending AUM − Ending AUM LY) | Derived: rows 1 − 3 | 2,084,600,341.86 | Correct |
| 6 | $2.01 billion (96.3%) was market change | Market Change; Market Change % of AUM Change | Market Change @ year=2024; Market Change % of AUM Change @ year=2024 | 2,007,087,286.60; 0.962816 | Correct |
| 7 | only $77.5 million (3.7%) was net new money | Net Flows; Net Flows % of AUM Change | Net Flows @ year=2024; Net Flows % of AUM Change @ year=2024 | 77,513,055.26; 0.037184 | Correct |
| 8 | an organic growth rate of 0.73% | Organic Growth Rate | Organic Growth Rate @ year=2024 | 0.007282 | Correct |
| 9 | UHNW: $1.57 billion of market change | Market Change | Market Change @ year=2024\|client_tier=UHNW | 1,572,474,887.34 | Correct |
| 10 | 78% of the firm's total | Market Change | Derived: row 9 ÷ Market Change @ year=2024 | 0.7835 | Correct |
| 11 | UHNW: just $8.1 million of new money | Net Flows | Net Flows @ year=2024\|client_tier=UHNW | 8,101,601.39 | Correct |
| 12 | HNW added $393 million from markets | Market Change | Market Change @ year=2024\|client_tier=HNW | 393,139,597.65 | Correct |
| 13 | and $25.2 million in net flows | Net Flows | Net Flows @ year=2024\|client_tier=HNW | 25,227,406.26 | Correct |
| 14 | Retail: $44.2 million of net flows, the most of any tier | Net Flows | Net Flows @ year=2024\|client_tier=Retail, vs rows 11 and 13 | 44,184,047.61 > 25,227,406.26 > 8,101,601.39 | Correct |
| 15 | Retail's net flows made up just over half (51.6%) of its gain | Net Flows % of AUM Change (Retail) | Derived: Net Flows ÷ (Ending AUM − Ending AUM LY) @ year=2024\|client_tier=Retail = 44,184,047.61 ÷ 85,656,849.22 | 0.5158 | **Corrected.** Claude's draft said Retail was "the only tier where new money mattered", a vague judgment, and that its net flows "exceeded its $41.5 million market change". The edit states the measured share instead. For comparison, HNW is 6.0% and UHNW is 0.5% |
| 16 | "The growth was concentrated in our largest clients" | Market Change (by tier) | Rows 9, 10 (UHNW 78% of market change) | | Correct |
| 17 | The Northeast led with $703 million of market change | Market Change | Market Change @ year=2024\|region=Northeast, the largest of the 5 regions | 703,081,496.10 | Correct |
| 18 | ahead of the Mid-Atlantic ($599 million) | Market Change | Market Change @ year=2024\|region=Mid-Atlantic | 598,795,967.58 | Correct |
| 19 | and the Southeast ($479 million) | Market Change | Market Change @ year=2024\|region=Southeast | 479,273,300.29 | Correct |
| 20 | "Every region followed the same pattern"; net flows were under 5% of each region's gain | Net Flows, Ending AUM, Ending AUM LY (by region) | Derived: Net Flows ÷ (Ending AUM − Ending AUM LY) per region: Northeast 4.38%, Mid-Atlantic 3.57%, Southeast 3.38%, Midwest 2.98%, West 2.65% | max 0.0438 | Correct |
| 21 | **Limitation:** Market Change is a residual, not an investment return; it includes fees and other cash effects | Market Change = ( [Ending AUM] − [Ending AUM LY] ) − [Net Flows] | The definition (brief, *Starting point*); the Page 1 caveat; `data/README.md` | | Correct. This is the required limitation sentence |
