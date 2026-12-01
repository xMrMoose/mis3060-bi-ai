# build_design_images.py
# HW7 Part A: draws the Page 1 / Page 2 wireframes (design/) and the visual prototypes for the
# net flows vs. market change split (design/prototypes/), from data/growth_extract.csv only.
# Each prototype is a chart type that exists in Power BI Desktop.
# Author: Jonah Karst
# Generated: 2026-11-30 (drafted in Claude Code)
#
# Run from the repo root:  python hw07/design/build_design_images.py

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

HW_DIR = Path(__file__).resolve().parent.parent
EXTRACT = HW_DIR / "data" / "growth_extract.csv"
DESIGN = HW_DIR / "design"
PROTO = DESIGN / "prototypes"

ACCENT, MUTED, INK, GRID = "#1F5FA8", "#7A8591", "#252423", "#E1DFDD"
TIER_ORDER = ["UHNW", "HNW", "Retail"]

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "text.parse_math": False})   # "$86M ... $1.58B" is money, not math


def money_m(v):
    return f"{'-' if v < 0 else ''}${abs(v) / 1e6:,.0f}M"


def money_b(v):
    return f"${v / 1e9:,.2f}B"


def load():
    d = pd.read_csv(EXTRACT)
    y24 = d[d.year.eq(2024)]
    # Balances are added only within one year (the 15 cells split the same December snapshot);
    # flows may be added across cells and years.
    firm = y24[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]].sum()
    tier = y24.groupby("client_tier")[["net_flows", "market_change"]].sum().loc[TIER_ORDER]
    region = (y24.groupby("region")[["net_flows", "market_change"]].sum()
              .sort_values("market_change", ascending=False))
    years = (d[d.year.ge(2021)].groupby("year")[["net_flows", "market_change"]].sum())
    return firm, tier, region, years


def finish(fig, ax_list, title, subtitle, note, path):
    fig.suptitle(title, x=0.02, y=0.98, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.text(0.02, 0.915, subtitle, ha="left", fontsize=10, color="#605E5C")
    fig.text(0.02, 0.015, note, ha="left", fontsize=8.5, color="#605E5C", wrap=True)
    for ax in ax_list:
        ax.grid(axis="x", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def legend(ax):
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=MUTED, label="Net flows"),
                       plt.Rectangle((0, 0), 1, 1, color=ACCENT, label="Market change")],
              loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, ncol=2)


# ── Prototypes ────────────────────────────────────────────────────────────────
def option1_waterfall(firm):
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(top=0.82, bottom=0.2, left=0.08, right=0.97)
    steps = [("Dec 2023 AUM", 0, firm.ending_aum_ly, "#C8C6C4"),
             ("Net flows", firm.ending_aum_ly, firm.net_flows, MUTED),
             ("Market change", firm.ending_aum_ly + firm.net_flows, firm.market_change, ACCENT),
             ("Dec 2024 AUM", 0, firm.ending_aum, "#C8C6C4")]
    for i, (label, base, h, c) in enumerate(steps):
        ax.bar(i, h / 1e9, bottom=base / 1e9, color=c, width=0.6)
        ax.text(i, (base + h) / 1e9 + 0.15, money_b(h) if i in (0, 3) else "+" + money_b(h),
                ha="center", fontsize=10, color=INK)
    ax.set_xticks(range(4), [s[0] for s in steps])
    ax.set_ylabel("AUM ($B)")
    ax.set_ylim(0, 14)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    finish(fig, [], "Option 1 - Waterfall chart (firm AUM bridge, 2024)",
           "Power BI: Waterfall chart. Needs a 4-row 'bridge step' table; Category = step, Y = a SWITCH measure.",
           "Bars must start at the $10.64B opening balance, so net flows ($78M) is a sliver ~1 px tall "
           "next to the $2.01B market change.", PROTO / "option1_waterfall_firm.png")


def option2_stacked(tier):
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(top=0.82, bottom=0.2, left=0.1, right=0.97)
    y = range(len(tier))
    ax.barh(y, tier.net_flows / 1e6, color=MUTED, height=0.55)
    ax.barh(y, tier.market_change / 1e6, left=tier.net_flows / 1e6, color=ACCENT, height=0.55)
    for i, (nf, mc) in enumerate(zip(tier.net_flows, tier.market_change)):
        ax.text((nf + mc) / 1e6 + 15, i, f"{money_m(nf + mc)} total", va="center", fontsize=9)
    ax.set_yticks(list(y), tier.index)
    ax.invert_yaxis()
    ax.set_xlim(0, (tier.net_flows + tier.market_change).max() / 1e6 * 1.18)
    ax.set_xlabel("$M")
    legend(ax)
    finish(fig, [ax], "Option 2 - Stacked bar chart by client tier (2024)",
           "Power BI: Stacked bar chart. Category = client tier, Y = Net Flows + Market Change.",
           "Shows each tier's total AUM change. Net flows sit at the base of each bar, but only the "
           "first segment shares a baseline, so the market segments are hard to compare across tiers.",
           PROTO / "option2_stacked_bar_by_tier.png")


def option3_clustered(tier, region):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.4))
    fig.subplots_adjust(top=0.82, bottom=0.2, left=0.08, right=0.98, wspace=0.35)
    for ax, data in zip(axes, [tier, region]):
        y = pd.Series(range(len(data)), dtype=float)
        ax.barh(y - 0.2, data.net_flows / 1e6, color=MUTED, height=0.36)
        ax.barh(y + 0.2, data.market_change / 1e6, color=ACCENT, height=0.36)
        for i, (nf, mc) in enumerate(zip(data.net_flows, data.market_change)):
            ax.text(nf / 1e6 + 10, i - 0.2, money_m(nf), va="center", fontsize=8.5)
            ax.text(mc / 1e6 + 10, i + 0.2, money_m(mc), va="center", fontsize=8.5)
        ax.set_yticks(list(y), data.index)
        ax.invert_yaxis()
        ax.set_xlabel("$M")
    axes[0].set_title("By client tier", loc="left", fontsize=10)
    axes[1].set_title("By advisor region", loc="left", fontsize=10)
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=MUTED, label="Net flows"),
                        plt.Rectangle((0, 0), 1, 1, color=ACCENT, label="Market change")],
               loc="upper right", bbox_to_anchor=(0.98, 0.9), frameon=False, ncol=2)
    finish(fig, list(axes), "Option 3 - Clustered bar charts by tier and by region (2024)",
           "Power BI: Clustered bar chart. Category = tier or region, Y = Net Flows and Market Change, "
           "sorted by Market Change.",
           "Both measures start from zero, so each can be compared across segments, and negative years "
           "(2022) still draw correctly.", PROTO / "option3_clustered_bar_by_tier_region.png")


def option4_100pct(tier):
    share = tier.div(tier.sum(axis=1), axis=0)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(top=0.82, bottom=0.2, left=0.1, right=0.97)
    y = range(len(share))
    ax.barh(y, share.net_flows * 100, color=MUTED, height=0.55)
    ax.barh(y, share.market_change * 100, left=share.net_flows * 100, color=ACCENT, height=0.55)
    for i, (nf, mc) in enumerate(zip(share.net_flows, share.market_change)):
        ax.text(1, i, f"{nf:.0%}", va="center", fontsize=9, color="white")
        ax.text(99, i, f"{mc:.0%}", va="center", ha="right", fontsize=9, color="white")
    ax.set_yticks(list(y), share.index)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of the tier's 2024 AUM change")
    legend(ax)
    finish(fig, [ax], "Option 4 - 100% stacked bar chart by client tier (2024)",
           "Power BI: 100% stacked bar chart. Category = client tier, Y = Net Flows + Market Change.",
           "Answers 'what share came from new money' directly (Retail ~52%), but hides size: Retail's "
           "$86M change looks as big as UHNW's $1.58B. Breaks when a component is negative.",
           PROTO / "option4_100pct_stacked_by_tier.png")


def option5_by_year(years):
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(top=0.82, bottom=0.2, left=0.1, right=0.97)
    x = pd.Series(range(len(years)), dtype=float)
    ax.bar(x - 0.2, years.net_flows / 1e6, width=0.38, color=MUTED)
    ax.bar(x + 0.2, years.market_change / 1e6, width=0.38, color=ACCENT)
    for i, (nf, mc) in enumerate(zip(years.net_flows, years.market_change)):
        ax.text(i - 0.2, max(nf, 0) / 1e6 + 40, money_m(nf), ha="center", fontsize=8.5)
        ax.text(i + 0.2, (mc / 1e6 + 40) if mc > 0 else mc / 1e6 - 120, money_m(mc), ha="center",
                fontsize=8.5)
    ax.axhline(0, color=INK, linewidth=0.8)
    ax.set_xticks(list(x), years.index.astype(str))
    ax.set_ylabel("$M")
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    legend(ax)
    finish(fig, [], "Option 5 - Clustered column chart by year (2021-2024)",
           "Power BI: Clustered column chart. X = dim_date[year], Y = Net Flows and Market Change "
           "(both are flows, so a column per year is valid).",
           "Puts 2024 in context: market change swings (-$778M in 2022) while net flows stay at "
           "$50-78M a year. Conflicts with a year slicer saved on 2024.",
           PROTO / "option5_clustered_column_by_year.png")


# ── Wireframes ────────────────────────────────────────────────────────────────
def box(ax, x, y, w, h, title, lines, fill="#FFFFFF", edge=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=2", linewidth=1.1,
                                edgecolor=edge, facecolor=fill))
    # The y axis is inverted (Power BI's origin is top-left), so the box's top edge is at y.
    ax.text(x + 8, y + 8, title, fontsize=8.6, fontweight="bold", va="top", color=INK)
    ax.text(x + 8, y + 32,"\n".join(lines), fontsize=7.1, va="top", color="#323130",
            linespacing=1.35)


def wireframe(path, title, boxes):
    fig, ax = plt.subplots(figsize=(16, 9.3))
    fig.subplots_adjust(0.01, 0.01, 0.99, 0.95)
    ax.set_xlim(0, 1920)
    ax.set_ylim(1080, 0)
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 1920, 1080, facecolor="#F3F2F1", edgecolor=GRID))
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, fontweight="bold", color=INK)
    for (x, y, w, h), title_text, lines in boxes:
        box(ax, x, y, w, h, title_text, lines)
    fig.savefig(path, dpi=110)
    plt.close(fig)


def wireframes():
    p1 = [
        ((24, 16, 1400, 72), "1  Dynamic insight title (card)",
         ["Measure: [Page1 Title]  - Q: what is the 10-second answer for the selected year/region?"]),
        ((1440, 16, 220, 72), "2  Slicer: year", ["dim_date[year], dropdown, single", "2021-2024, saved = 2024"]),
        ((1676, 16, 220, 72), "3  Slicer: region", ["dim_advisor[region]", "dropdown, multi-select"]),
        ((24, 96, 1872, 48), "4  Market Change caveat (text box)",
         ["Market Change = AUM change - net flows: performance plus fees and other cash effects; not a pure return"]),
        ((24, 156, 456, 150), "5  Card: Ending AUM",
         ["[Ending AUM] ($bn)", "subtitle: [AUM YoY %] vs Dec of prior year", "Q: how big is the book now?"]),
        ((496, 156, 456, 150), "6  Card: Net Flows",
         ["[Net Flows] ($M)", "subtitle: [Net Flows % of AUM Change]", "Q: how much new money?"]),
        ((968, 156, 456, 150), "7  Card: Market Change (accent)",
         ["[Market Change] ($bn)", "subtitle: [Market Change % of AUM Change]", "Q: how much did markets add?"]),
        ((1440, 156, 456, 150), "8  Card: Organic Growth Rate",
         ["[Organic Growth Rate] (%)", "subtitle: [Organic Growth Comparison]", "Q: growth from clients alone?"]),
        ((24, 322, 520, 734), "9  Clustered bar: firm split",
         ["Y: [Net Flows], [Market Change]", "title: [Firm Split Title]", "data labels $M, from zero",
          "", "Q: markets or new money?"]),
        ((560, 322, 660, 734), "10  Clustered bar: split by client tier",
         ["Category: dim_client[client_tier]", "Y: [Net Flows], [Market Change]",
          "sorted by Market Change desc", "tooltips: [Organic Growth Rate], [AUM YoY %]",
          "title: [Tier Split Title]", "subtitle: right-click a tier -> Drill through hint", "",
          "Q: which client segments drove it?"]),
        ((1236, 322, 660, 734), "11  Clustered bar: split by advisor region",
         ["Category: dim_advisor[region]", "Y: [Net Flows], [Market Change]",
          "sorted by Market Change desc", "tooltips: [Organic Growth Rate], [AUM YoY %]",
          "title: [Region Split Title]", "", "Q: which regions drove it?"]),
    ]
    p2 = [
        ((24, 26, 56, 52), "<-", ["Back"]),
        ((96, 16, 1800, 72), "1  Dynamic subtitle (card)",
         ["[Segment Subtitle]: SELECTEDVALUE(tier) · SELECTEDVALUE(year) · regions  - Q: which segment am I looking at?"]),
        ((24, 104, 360, 150), "2  Card: Ending AUM", ["[Ending AUM] ($bn)", "Q: segment size"]),
        ((400, 104, 360, 150), "3  Card: Ending Clients", ["[Ending Clients] (#,0)", "Q: how many clients?"]),
        ((776, 104, 360, 150), "4  Card: Avg AUM per Client", ["[Avg AUM per Client] ($M)", "Q: typical relationship"]),
        ((1152, 104, 360, 150), "5  Card: Fee Yield (bps)", ["[Fee Yield (bps)]", "Q: what do we earn on it?"]),
        ((1528, 104, 368, 150), "6  Card: AUM-Weighted Alpha",
         ["[AUM-Weighted Alpha] (%)", "subtitle: [Alpha Signal Label]", "Q: beating the benchmark?"]),
        ((24, 270, 900, 786), "7  Line chart: AUM trend",
         ["X: dim_date[month_name] (sorted by month)", "Y: [Ending AUM] (month-end, $bn labels), accent blue", "title: [Segment Trend Title] (markets vs net flows)", "",
          "Q: how did the segment's AUM move through the year?"]),
        ((940, 270, 956, 786), "8  Table: top 10 clients",
         ["[Top 10 Client Rank], client_id, last_name, first_name,", "[Top 10 Ending AUM], [Top 10 % of Segment]",
          "only ranks 1-10 show (other rows are blank)", "conditional formatting: background = [Top 10 AUM Shade]", "title: [Top 10 Title] (share of segment AUM)",
          "", "Q: who are the biggest clients and how concentrated is the segment?"]),
    ]
    wireframe(DESIGN / "wireframe_page1_growth_drivers.png",
              "Wireframe - Page 1: Growth Drivers (1920 x 1080). Filters: year slicer (2024), region slicer. "
              "Bars 10/11 do not filter 1, 5-9.", p1)
    wireframe(DESIGN / "wireframe_page2_segment_detail.png",
              "Wireframe - Page 2: Segment Detail, drill-through on dim_client[client_tier], Keep all filters ON", p2)


def main():
    PROTO.mkdir(parents=True, exist_ok=True)
    firm, tier, region, years = load()
    option1_waterfall(firm)
    option2_stacked(tier)
    option3_clustered(tier, region)
    option4_100pct(tier)
    option5_by_year(years)
    wireframes()
    print("wrote", sorted(p.name for p in DESIGN.rglob("*.png")))


if __name__ == "__main__":
    main()
