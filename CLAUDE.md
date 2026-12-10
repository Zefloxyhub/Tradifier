# Tradifier — instructions for Claude

This repo is a backtesting engine. The user describes trading strategies in chat; you turn each
one into its own folder under `strategies/`, run it, and report results. There's no UI: the CLI and
the generated reports are the interface.

## Hard rules

1. **One idea per folder, and never edit another strategy.** For a new strategy, or a variant of an
   existing one, always create a NEW folder:
   - new idea: `python -m backtester new <name>`
   - variant: `python -m backtester new <name>_v2 --from <existing>`

   Don't touch any other `strategies/*/` folder unless the user explicitly asks you to change that
   strategy.
2. **Don't change `backtester/` (the engine) as part of strategy work.** An engine change changes
   every past result. Only change it when the user asks for an engine feature or fix, then run
   `python -m pytest -q` and re-run the strategies that are affected.
3. **No look-ahead.** In `prepare()`, use only causal operations: `backtester.indicators`,
   `rolling`, `ewm`, and `shift(+n)`. Never use `shift(-n)`, `center=True`, or statistics of the
   whole series. For higher-timeframe data, use `ta.higher_timeframe(...)`, never a raw
   `resample`. Every run checks for leaks, and a leaky strategy is marked INVALID. If the check
   fails, fix the strategy. Don't disable the check.
4. **Write `RULES.md` precisely.** Fill in every section as exact, unambiguous trading rules that
   match the code. RULES.md is the heart of the exported spec, and export refuses a template
   RULES.md.
5. **Keep a strategy in one file.** Everything a strategy needs goes in its `strategy.py`. Don't
   create shared helper modules inside strategy folders.
6. **Be honest about data.** `data/sample/` is synthetic, randomly generated data. Never present
   results on it as real market performance. Ask the user for real data when they want real
   conclusions.

## Workflow when the user describes a strategy

1. Pick a `snake_case` name and run `python -m backtester new <name>`.
2. Edit `strategies/<name>/strategy.py`: set `params`, compute indicators in `prepare()`, and
   place orders in `on_bar()`.
3. Fill in `strategies/<name>/RULES.md`.
4. Edit `strategies/<name>/config.yaml`: set the data files, capital, sizing, costs (spread,
   commission, slippage), and the contract multiplier for the market.
5. Run `python -m backtester run <name>`.
6. Summarize for the user: verdict, trades, win rate, expectancy (R and cash), profit factor,
   average R:R, max drawdown, the stability split and Monte Carlo. Point them to
   `strategies/<name>/results/report.md`.
7. When asked for the spec or download, run `python -m backtester export <name>`. It only
   exports strategies that pass, unless the user wants `--force`. Then send the user the zip and
   SPEC.md, and commit and push so they can download the files from GitHub.

## Strategy API (cheat sheet)

```python
from backtester import Strategy
from backtester import indicators as ta   # sma ema rma wma atr rsi bollinger macd stochastic adx
                                          # highest lowest donchian crossover crossunder
                                          # swing_highs swing_lows session_vwap higher_timeframe
class MyStrategy(Strategy):
    params = {"len": 20, "rr": 2.0}
    def prepare(self, df):                  # df: open high low close volume, DatetimeIndex
        df["ema"] = ta.ema(df["close"], self.p.len)
        return df                           # same rows; add columns only
    def on_bar(self, bar, ctx):             # called after each bar CLOSES
        bar.close, bar.ema, bar.time, bar.i # current bar values
        ctx.get("ema", ago=1)               # previous values; ctx.history(n) -> DataFrame
        ctx.is_flat / ctx.is_long / ctx.is_short / ctx.position (.entry_price .stop_loss .bars_held .unrealized_r)
        ctx.buy(stop_loss=price | sl_distance=d, take_profit=price | tp_distance=d | rr=2,
                type="market"|"limit"|"stop", price=..., expiry_bars=n, size=units, risk_pct=1, tag="setup")
        ctx.sell(...)                       # same arguments, short
        ctx.close(fraction=1.0)             # exit at next open (partial if < 1)
        ctx.set_stop(p); ctx.set_target(p); ctx.move_stop_to_breakeven(); ctx.cancel_orders()
        ctx.count("rejected_reason")        # named counters, shown in the report (setups / rejections)
        bar.spread                          # extra numeric data columns (e.g. MT5 spread in points) pass through
    # optional hooks: on_start(ctx), on_trade_closed(trade, ctx), on_end(ctx)
```

Execution facts:
- Orders act from the next bar. Market orders fill at the next open, unless the config sets
  `execution.market_fill: signal_close`: then market entries and `ctx.close()` fill at the close of
  the bar that placed them, and that fill is timestamped at the bar's close time.
- Set `contract.pip_size` (for example 0.0001, or 0.01 for JPY pairs) to report stop and target
  distances in pips.
- There's one position per symbol. Entries while in a position are ignored, so for a reversal,
  call `ctx.close()` and then `ctx.buy()`/`ctx.sell()` in the same bar.
- `ctx.time` and `bar.time` are the bar's open time.
- R = net PnL ÷ (|entry − initial stop| × size × multiplier).
- Exiting a position always needs the stop, target, or an explicit `ctx.close()`. With
  `close_at_end: true`, an open trade is closed at the end of the data.

## Commands

```
python -m backtester new <name> [--from <existing>]
python -m backtester run <name> [--set param=value] [--set costs.spread=0.0001] [--data file.csv]
python -m backtester list
python -m backtester optimize <name> --grid p1=1,2,3 --grid p2=10,20 [--metric expectancy_r]
python -m backtester export <name> [--force] [--no-data]
python -m backtester data <file.csv>      # inspect / validate a price file
python -m pytest -q                       # engine tests
```

`--set` and `--data` are for quick experiments only. Export refuses results that were produced
with overrides, so put the final values in `config.yaml` and re-run before exporting.

## Typical market settings for config.yaml

| Market | multiplier | size_step | spread example | notes |
|---|---|---|---|---|
| FX, sized in lots | 100000 | 0.01 | 0.00010 (1 pip EURUSD) | for JPY pairs, spread ≈ 0.010 |
| Gold XAUUSD (lots) | 100 | 0.01 | 0.20 | |
| Crypto spot (coins) | 1 | 0 | 0 | commission_pct ≈ 0.1, max_leverage 1 |
| Stocks (shares) | 1 | 1 | 0.01 | max_leverage 1–4 |
| Index futures | per contract, e.g. ES = 50 | 1 | 0.25 | commission_per_unit ≈ 2 |
