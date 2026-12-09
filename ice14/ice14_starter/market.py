"""Final Trades data layer (MIS3060 Week 14).

2025 CNBC Halftime Report "Final Trades" picks + daily prices -> long-term returns on $1,000 per
mention vs SPY, a holding-period curve, and a "follow the picks" portfolio over time.
"""
from pathlib import Path
import os
import pandas as pd

DATA_DIR = Path(os.environ.get("FT_DATA_DIR", Path(__file__).parent / "data"))
TRADES_FILE = "final_trades_2025.csv"     # instructor-provided: episode_date, guest, ticker, company
SNAPSHOT_FILE = "prices_snapshot.csv"     # built by build_market_snapshot.py: date, ticker, close
BENCH = "SPY"
STAKE = 1_000.0
PRICE_START = "2024-12-31"                # prices are needed from just before the first 2025 episode

# Holding periods in trading days (about 21 trading days per month)
HORIZONS = {
    "3 months (63 trading days)": 63,
    "6 months (126 trading days)": 126,
    "12 months (252 trading days)": 252,
    "To latest close": None,
}
CURVE_DAYS = (63, 126, 189, 252)          # 3, 6, 9 and 12 months


def load_trades(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    t = pd.read_csv(Path(data_dir) / TRADES_FILE, parse_dates=["episode_date"])
    t["ticker"] = t["ticker"].str.strip().str.upper()
    t["mention_id"] = range(1, len(t) + 1)
    return t


def load_snapshot(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    p = pd.read_csv(Path(data_dir) / SNAPSHOT_FILE, parse_dates=["date"])
    return p[["date", "ticker", "close"]]


def download_prices(tickers, start, end) -> pd.DataFrame:
    """Live adjusted closes from Yahoo Finance via yfinance, in long format. Raises on failure."""
    import logging
    import yfinance as yf
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)      # silence per-ticker error spam
    tickers = sorted(set(tickers))
    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].rename(columns={"Close": tickers[0]})
    long = close.reset_index().melt(id_vars="Date", var_name="ticker", value_name="close").dropna()
    long = long.rename(columns={"Date": "date"})
    if long.empty:
        raise RuntimeError("yfinance returned no data")
    return long


def get_prices(tickers, start, end, live: bool = False, data_dir: Path = DATA_DIR):
    """Try live data if asked; fall back to the committed snapshot. Returns (prices, source).
    Live is used only if every ticker that is in the snapshot also came back live."""
    snap = load_snapshot(data_dir)
    snap = snap[snap["ticker"].isin(set(tickers))]
    if live:
        try:
            live_prices = download_prices(tickers, start, end)
            if set(snap["ticker"]) <= set(live_prices["ticker"]):
                return live_prices, "live (Yahoo Finance)"
        except Exception:
            pass
    return snap, "snapshot CSV"


def price_table(prices: pd.DataFrame) -> pd.DataFrame:
    """Prices pivoted wide: one row per trading day, one column per ticker."""
    return prices.pivot_table(index="date", columns="ticker", values="close").sort_index()


def mention_returns(trades: pd.DataFrame, prices: pd.DataFrame, horizon_days) -> pd.DataFrame:
    """TODO (ICE 14 Task 3, with Claude): one row per mention with mention_id, episode_date, guest, ticker,
    company, entry_date, exit_date, trading_days, return, spy_return, excess, pnl ($1,000 stake) and beat_spy.
    Entry = close on the episode date or the next trading day; exit = horizon_days trading days later,
    or the latest close when horizon_days is None. SPY over the same two dates is the benchmark.
    Skip mentions whose holding period has not been reached yet or whose prices are missing."""
    columns = ["mention_id", "episode_date", "guest", "ticker", "company", "entry_date", "exit_date",
               "trading_days", "return", "spy_return", "excess", "pnl", "beat_spy"]
    wide = price_table(prices)
    if BENCH not in wide.columns:
        raise ValueError(f"prices must include the benchmark {BENCH}")
    days = wide.index                                  # every trading day in the data, oldest first

    rows = []
    for m in trades.itertuples(index=False):
        # Buy: the first trading day on or after the episode date.
        entry_pos = days.searchsorted(m.episode_date)
        if entry_pos >= len(days):
            continue                                   # episode is after the last price we have
        # Sell: horizon_days trading days (rows) later, or the latest close when horizon_days is None.
        exit_pos = len(days) - 1 if horizon_days is None else entry_pos + horizon_days
        if exit_pos >= len(days):
            continue                                   # selling day has not been reached yet
        entry_date, exit_date = days[entry_pos], days[exit_pos]

        if m.ticker not in wide.columns:
            continue                                   # no prices at all for this ticker
        buy, sell = wide.at[entry_date, m.ticker], wide.at[exit_date, m.ticker]
        spy_buy, spy_sell = wide.at[entry_date, BENCH], wide.at[exit_date, BENCH]
        if pd.isna([buy, sell, spy_buy, spy_sell]).any():
            continue                                   # a price is missing on one of the two dates

        ret = sell / buy - 1
        spy_ret = spy_sell / spy_buy - 1
        rows.append({
            "mention_id": m.mention_id, "episode_date": m.episode_date, "guest": m.guest,
            "ticker": m.ticker, "company": m.company, "entry_date": entry_date, "exit_date": exit_date,
            "trading_days": exit_pos - entry_pos, "return": ret, "spy_return": spy_ret,
            "excess": ret - spy_ret, "pnl": STAKE * ret, "beat_spy": bool(ret > spy_ret),
        })
    return pd.DataFrame(rows, columns=columns)


def summary(r: pd.DataFrame) -> dict:
    """TODO (Task 3): dictionary with mentions, avg_return, avg_spy_return, avg_excess,
    hit_rate (share that beat SPY) and pnl (sum). Handle an empty table."""
    if r.empty:
        nan = float("nan")                             # "no answer": averages of zero mentions don't exist
        return {"mentions": 0, "avg_return": nan, "avg_spy_return": nan, "avg_excess": nan,
                "hit_rate": nan, "pnl": 0.0}
    return {
        "mentions": len(r),
        "avg_return": float(r["return"].mean()),
        "avg_spy_return": float(r["spy_return"].mean()),
        "avg_excess": float(r["excess"].mean()),
        "hit_rate": float(r["beat_spy"].mean()),       # True counts as 1, False as 0
        "pnl": float(r["pnl"].sum()),
    }


def holding_curve(trades: pd.DataFrame, prices: pd.DataFrame, days=CURVE_DAYS) -> pd.DataFrame:
    """TODO (Task 4): average return, SPY return, excess and hit rate after each holding period in
    `days` (3, 6, 9, 12 months), using the SAME mentions at every point: only those that have reached the
    longest period. One row per period with months, trading_days and the summary() values."""
    results = {d: mention_returns(trades, prices, d) for d in days}
    # Keep only mentions that have a result at EVERY holding period (in practice: those that reached the longest).
    same_ids = set(trades["mention_id"])
    for r in results.values():
        same_ids &= set(r["mention_id"])

    rows = []
    for d in days:
        r = results[d]
        r = r[r["mention_id"].isin(same_ids)]
        rows.append({"months": round(d / 21), "trading_days": d, **summary(r)})
    return pd.DataFrame(rows)


def portfolio_curve(trades: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """TODO (Task 4): 'follow the picks'. $1,000 invested in every mention at its entry close and never
    sold, vs the same dollars put into SPY on the same dates. One row per trading day from the first
    entry: date, invested, picks_value, spy_value. An entry needs a real price that day; a ticker that
    stops trading later is carried at its last price."""
    # A 0-day holding period gives each mention's entry day, and keeps only mentions with a real
    # price (for the ticker and SPY) on that day.
    entries = mention_returns(trades, prices, 0)
    if entries.empty:
        return pd.DataFrame(columns=["date", "invested", "picks_value", "spy_value"])

    wide = price_table(prices).ffill()                 # a ticker that stops trading keeps its last price
    # $1,000 buys this many shares at the entry close.
    entries["shares"] = [STAKE / wide.at[d, t] for d, t in zip(entries["entry_date"], entries["ticker"])]
    entries["spy_shares"] = [STAKE / wide.at[d, BENCH] for d in entries["entry_date"]]

    days = wide.index[wide.index >= entries["entry_date"].min()]
    # Shares bought on each day (per ticker), then a running total = shares owned on each day.
    bought = entries.pivot_table(index="entry_date", columns="ticker", values="shares", aggfunc="sum")
    owned = bought.reindex(days).fillna(0).cumsum()
    picks_value = (owned * wide.loc[days, owned.columns]).fillna(0).sum(axis=1)

    spy_owned = entries.groupby("entry_date")["spy_shares"].sum().reindex(days).fillna(0).cumsum()
    invested = entries.groupby("entry_date").size().reindex(days).fillna(0).cumsum() * STAKE

    return pd.DataFrame({
        "date": days,
        "invested": invested.to_numpy(),
        "picks_value": picks_value.to_numpy(),
        "spy_value": (spy_owned * wide.loc[days, BENCH]).to_numpy(),
    })


def portfolio_gain(curve: pd.DataFrame) -> pd.DataFrame:
    """% gain on the dollars invested so far, for the picks and for SPY, and the picks' lead over SPY
    (picks gain minus SPY gain). One row per day of portfolio_curve(): date, picks_gain, spy_gain, lead."""
    picks_gain = curve["picks_value"] / curve["invested"] - 1
    spy_gain = curve["spy_value"] / curve["invested"] - 1
    return pd.DataFrame({"date": curve["date"], "picks_gain": picks_gain, "spy_gain": spy_gain,
                         "lead": picks_gain - spy_gain})


def growth_index(curve: pd.DataFrame) -> pd.DataFrame:
    """Growth of $1 for the picks and for SPY, like a fund's unit price: each day's new $1,000 purchases
    are taken out before measuring the day's change, so fresh money never counts as a gain or a loss.
    One row per day of portfolio_curve(): date, picks_index, spy_index (both start at 1.0)."""
    out = pd.DataFrame({"date": curve["date"]})
    if curve.empty:
        return out.assign(picks_index=[], spy_index=[])
    new_money = curve["invested"].diff().fillna(curve["invested"].iloc[0])   # dollars bought that day
    for value_col, index_col in [("picks_value", "picks_index"), ("spy_value", "spy_index")]:
        value = curve[value_col]
        day_change = (value - new_money) / value.shift(1)    # yesterday's holdings, valued today
        day_change.iloc[0] = 1.0
        out[index_col] = day_change.cumprod().to_numpy()
    return out


def drawdown(index: pd.Series) -> pd.Series:
    """How far below its highest point so far a series is on each day: 0 at a new high, -0.10 when 10% below."""
    return index / index.cummax() - 1
