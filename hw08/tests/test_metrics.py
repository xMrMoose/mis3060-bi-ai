"""Tests for wildcat/metrics.py against the Assignment 6 verified values and the Assignment 7 Power BI report.

Run from the hw08/ folder:  pytest -q

Where the expected values come from:
- "A6": hw06/reports/measure_reconciliation.csv and design_questions.csv. These are Assignment 6
  values, the same in Power BI and pandas.
- "A7": hw07/reports/powerbi_values.csv. These are exported from the Assignment 7 Power BI report.
- "ICE 13": the Checkpoint 2b firm values for 2024.

Tolerances follow Assignment 6: $0.01 for currency, 1e-4 for rates and bps, exact for counts and labels.
"""

import math
from pathlib import Path

import pytest

from wildcat import metrics as m
from wildcat.data import build_monthly, client_snapshots, load_tables

CENT = 0.01
RATE = 1e-4


@pytest.fixture(scope="module")
def tables():
    """The six CSVs, read once for the whole test module."""
    return load_tables()


@pytest.fixture(scope="module")
def monthly(tables):
    """The month x client tier x advisor table every metric reads."""
    return build_monthly(tables)


@pytest.fixture(scope="module")
def clients(tables):
    """The client x month table for the client-level metrics."""
    return client_snapshots(tables)


def year_rows(df, year):
    """The rows of one calendar year, as the app filters them."""
    return df[df["year"] == year]


def test_monthly_table_shape(monthly):
    """The ICE 13 grain: 60 months x 3 tiers x 25 advisors = 4,500 rows, one per key, no gaps."""
    assert len(monthly) == 4_500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()
    assert monthly.isna().sum().sum() == 0


def test_2024_firm_kpis(monthly):
    """ICE 13 Checkpoint 2b and A6: Ending AUM, Total Fees, Net Flows and Effective Fee Rate for 2024."""
    df = year_rows(monthly, 2024)
    assert m.ending_aum(df) == pytest.approx(12_729_572_078.86, abs=CENT)       # A6, ICE 13
    assert m.total_fees(df) == pytest.approx(48_714_005.93, abs=CENT)           # ICE 13
    assert m.net_flows(df) == pytest.approx(77_513_055.26, abs=CENT)            # A7, ICE 13
    assert m.effective_fee_rate_bps(df) == pytest.approx(45.532319907364425, abs=RATE)  # A6 (b)
    assert m.ending_clients(df) == 2_325                                        # A6


def test_2024_growth_split(monthly):
    """A6/A7: the 2024 split of the AUM change into Net Flows and Market Change, and Organic Growth."""
    g = m.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)     # A6, A7
    assert g["aum_yoy_pct"] == pytest.approx(0.19582957976434, abs=RATE)        # A6, A7
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)      # A7
    assert g["organic_growth_rate"] == pytest.approx(0.00728165909455434, abs=RATE)  # A6, A7
    assert g["market_change_share"] == pytest.approx(0.962816347237649, abs=RATE)    # A7
    # The split adds back up: Net Flows + Market Change = Ending AUM − Ending AUM LY.
    assert g["net_flows"] + g["market_change"] == pytest.approx(g["ending_aum"] - g["ending_aum_ly"], abs=CENT)


def test_segment_uhnw_2024_matches_segment_detail(monthly, clients):
    """A6/A7 Page 2 (Segment Detail, UHNW 2024): every card and the top-10 share."""
    uhnw = monthly[monthly["client_tier"] == "UHNW"]
    df = year_rows(uhnw, 2024)
    assert m.ending_aum(df) == pytest.approx(9_647_598_426.64, abs=CENT)        # A6, A7
    assert m.ending_clients(df) == 244                                          # A7
    assert m.avg_aum_per_client(df) == pytest.approx(39_539_337.8140984, abs=CENT)  # A6, A7
    assert m.fee_yield_bps(df) == pytest.approx(36.142212849272, abs=RATE)      # A7
    alpha = m.weighted_alpha(df)
    assert alpha == pytest.approx(0.0140966252527279, abs=RATE)                 # A6, A7
    assert m.alpha_signal(alpha) == "In line"                                   # A6, A7

    g = m.growth_split(uhnw, 2024)
    assert g["market_change"] == pytest.approx(1_572_474_887.34, abs=CENT)      # A7
    assert g["net_flows"] == pytest.approx(8_101_601.39, abs=CENT)              # A7

    uhnw_clients = year_rows(clients[clients["client_tier"] == "UHNW"], 2024)
    assert m.top_client_share(uhnw_clients) == pytest.approx(0.0812642675222799, abs=RATE)  # A6, A7


def test_segment_region_northeast_2024(monthly):
    """A7: the Northeast region's 2024 split, the largest bar on the region chart."""
    northeast = monthly[monthly["region"] == "Northeast"]
    g = m.growth_split(northeast, 2024)
    assert g["ending_aum"] == pytest.approx(4_530_738_631.38, abs=CENT)
    assert g["market_change"] == pytest.approx(703_081_496.10, abs=CENT)
    assert g["net_flows"] == pytest.approx(32_200_393.44, abs=CENT)


def test_summary_segment_claims_2024(monthly):
    """The About-page summary's segment claims: UHNW 78% of market change, Retail most new money, 6 / 2 flagged advisors."""
    by_tier = m.growth_split_by(monthly, 2024, "client_tier").set_index("client_tier")
    uhnw_share = by_tier.loc["UHNW", "market_change"] / by_tier["market_change"].sum()
    assert round(uhnw_share, 2) == 0.78                                                  # A7 tier chart title
    assert by_tier["net_flows"].idxmax() == "Retail"
    assert by_tier.loc["Retail", "net_flows"] == pytest.approx(44_184_047.61, abs=CENT)  # A7
    card = m.advisor_scorecard(year_rows(monthly, 2024))
    assert (card["flag"] == "Above firm").sum() == 6    # pinned: the Advisor Explorer heading for 2024
    assert (card["flag"] == "Below firm").sum() == 2


def test_segments_add_up_to_the_firm(monthly):
    """Balances and flows split by tier add back to the firm within one year; so do the advisor scorecard's balances."""
    by_tier = m.growth_split_by(monthly, 2024, "client_tier")
    firm = m.growth_split(monthly, 2024)
    for column in ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]:
        assert by_tier[column].sum() == pytest.approx(firm[column], abs=CENT)
    card = m.advisor_scorecard(year_rows(monthly, 2024))
    assert len(card) == 25
    assert card["ending_aum"].sum() == pytest.approx(firm["ending_aum"], abs=CENT)
    assert card["ending_clients"].sum() == 2_325


def test_trap_ending_aum_is_not_the_sum_of_monthly_aum(monthly):
    """Trap: AUM is a balance. Adding the 12 monthly balances of 2024 counts the same money about 11 times."""
    df = year_rows(monthly, 2024)
    naive_sum = df["ending_aum"].sum()
    assert naive_sum == pytest.approx(135_459_843_783.73, abs=CENT)   # A6 "AUM (naive SUM)" for 2024: the wrong answer
    assert m.ending_aum(df) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert m.ending_aum(df) != pytest.approx(naive_sum)
    assert naive_sum / m.ending_aum(df) > 10


def test_trap_alpha_excludes_suspect_returns(clients, monthly):
    """Trap: weighting every last-month row, suspect returns included, gives a different (wrong) firm alpha."""
    last = clients[clients["month"] == clients["month"].max()]
    with_suspect = (last["aum"] * last["active_alpha_ytd"]).sum() / last["aum"].sum()
    alpha = m.weighted_alpha(year_rows(monthly, 2024))
    assert alpha == pytest.approx(0.0144799468005643, abs=RATE)   # A6: 148 suspect accounts excluded
    assert abs(with_suspect - alpha) > RATE


def test_first_year_has_no_prior_year(monthly):
    """2020 is the first year: Ending AUM LY and everything built on it are NaN (no prior year), never 0."""
    g = m.growth_split(monthly, 2020)
    for key in ["ending_aum_ly", "aum_change", "aum_yoy_pct", "market_change", "organic_growth_rate"]:
        assert math.isnan(g[key]), key
    # The year's own numbers still exist.
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)   # A6
    assert g["net_flows"] > 0
    assert m.money(g["market_change"]) == "n/a"


def test_negative_year_2022(monthly):
    """2022: AUM fell, so Market Change is negative and is shown with the sign first."""
    g = m.growth_split(monthly, 2022)
    assert g["aum_change"] < 0
    assert g["market_change"] < 0
    assert m.money(g["market_change"]) == "-$777.7M"


def test_money_formats():
    """money(): automatic unit, sign first, NaN as n/a, no '$1,000.0K' at a unit boundary."""
    assert m.money(12_729_572_078.86) == "$12.73B"
    assert m.money(77_513_055.26) == "$77.5M"
    assert m.money(-1_200_000) == "-$1.2M"
    assert m.money(float("nan")) == "n/a"
    assert m.money(None) == "n/a"
    assert m.money(999_960) == "$1.0M"
    assert m.money(-512_000, 1e6, "M", 1) == "-$0.5M"   # the ICE 13 call still works
    assert m.money(39_539_337.81, decimals=2) == "$39.54M"


def test_signal_and_flag_thresholds():
    """Alpha Signal at ±2.00% (A6) and the advisor fee flag at ±2 bps (spec), including the edges."""
    assert m.alpha_signal(0.02) == "Outperforming"
    assert m.alpha_signal(0.0199) == "In line"
    assert m.alpha_signal(-0.02) == "Lagging"
    assert m.alpha_signal(float("nan")) == "n/a"
    assert m.fee_flag(2.01) == "Above firm"
    assert m.fee_flag(2.0) == "In line"
    assert m.fee_flag(-2.01) == "Below firm"


def test_metrics_module_has_no_streamlit():
    """metrics.py stays free of Streamlit, so it can be tested (and reused) without the app."""
    source = (Path(m.__file__)).read_text(encoding="utf-8")
    assert "import streamlit" not in source
    assert "from streamlit" not in source
