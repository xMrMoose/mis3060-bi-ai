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
