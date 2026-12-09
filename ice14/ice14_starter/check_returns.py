"""Check mention_returns() and summary() from market.py against the snapshot prices."""
import pandas as pd
import market as m

trades = m.load_trades()
tickers = list(trades["ticker"]) + [m.BENCH]                  # the picks plus SPY
prices, source = m.get_prices(tickers, m.PRICE_START, None)   # live=False -> snapshot CSV
print(f"{len(trades)} mentions, prices from: {source}\n")

for label, horizon in m.HORIZONS.items():
    r = m.mention_returns(trades, prices, horizon)
    s = m.summary(r)
    print(label)
    print(f"  mentions used {s['mentions']}, skipped {len(trades) - s['mentions']}")
    print(f"  avg return {s['avg_return']:.2%} | avg SPY return {s['avg_spy_return']:.2%} | "
          f"avg excess {s['avg_excess']:.2%}")
    print(f"  hit rate (beat SPY) {s['hit_rate']:.1%} | total P&L ${s['pnl']:,.0f}\n")

print("126-trading-day rows for two mentions:")
r126 = m.mention_returns(trades, prices, 126)
wanted = [("HOOD", "2025-01-03"), ("AMZN", "2025-07-01")]
for ticker, date in wanted:
    row = r126[(r126["ticker"] == ticker) & (r126["episode_date"] == pd.Timestamp(date))]
    if row.empty:
        print(f"\n{ticker} {date}: not in the 126-day results (skipped)")
    else:
        print()
        print(row.T.to_string(header=False))                   # .T turns the row sideways to read easily

print("\nHolding-period curve (same mentions at every point):")
curve = m.holding_curve(trades, prices)
print(curve.to_string(index=False, formatters={
    "avg_return": "{:.2%}".format, "avg_spy_return": "{:.2%}".format, "avg_excess": "{:.2%}".format,
    "hit_rate": "{:.1%}".format, "pnl": "${:,.0f}".format}))

print("\nFollow-the-picks portfolio, first and last day:")
port = m.portfolio_curve(trades, prices)
money = "${:,.0f}".format
print(port.iloc[[0, -1]].to_string(index=False, formatters={
    "invested": money, "picks_value": money, "spy_value": money}))

print("\nRisk: growth of $1 and the worst drop from a peak (new purchases taken out):")
idx = m.growth_index(port)
for col, name in [("picks_index", "Picks"), ("spy_index", "SPY")]:
    dd = m.drawdown(idx[col])
    worst = dd.idxmin()
    print(f"  {name}: $1 grew to ${idx[col].iloc[-1]:.3f}; worst drop {dd.min():.1%} "
          f"(on {idx['date'].iloc[worst]:%Y-%m-%d})")

# Check 1: with a single mention, growth of $1 must equal that stock's own return to the latest close.
hood = trades[(trades["ticker"] == "HOOD") & (trades["episode_date"] == pd.Timestamp("2025-01-03"))]
one = m.growth_index(m.portfolio_curve(hood, prices))["picks_index"].iloc[-1] - 1
own = m.mention_returns(hood, prices, None)["return"].iloc[0]
print(f"  check, HOOD 1/3/2025 alone: growth index {one:.4%} vs its own return {own:.4%} -> "
      f"{'OK' if abs(one - own) < 1e-9 else 'MISMATCH'}")

# Check 2: the picks' final lead over SPY must equal the average excess to the latest close
# (every mention has the same $1,000 and is held to the same last day).
lead = m.portfolio_gain(port)["lead"].iloc[-1]
avg_excess = m.summary(m.mention_returns(trades, prices, None))["avg_excess"]
print(f"  check, final lead {lead:.4%} vs average excess to latest close {avg_excess:.4%} -> "
      f"{'OK' if abs(lead - avg_excess) < 1e-9 else 'MISMATCH'}")
