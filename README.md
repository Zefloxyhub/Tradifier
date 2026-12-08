# Tradifier — backtesting engine

A strict, bar-by-bar backtesting engine. Each strategy lives in its own folder, and you can plug
in price data from almost any CSV export. Every run writes a full report: win rate, number of
trades, R:R, expectancy, profit factor, drawdown, Monte Carlo, stability split and more. A
strategy that passes its criteria can be exported as a complete, reproducible spec bundle.

No UI. Ask Claude in chat (see `CLAUDE.md`), or use the CLI directly.

## Quick start

```bash
pip install -r requirements.txt
python -m backtester run example_ema_trend        # example on synthetic data
python -m backtester new my_idea                  # new strategy folder from the template
python -m backtester new my_idea_v2 --from my_idea   # variant; the original stays untouched
python -m backtester list                         # all strategies + latest verdicts
python -m backtester export my_idea               # exports/my_idea_<date>.zip + SPEC.md
```

## Layout

```
backtester/          the engine (data loading, execution, metrics, reports, export)
strategies/
  _template/         copied by `new`
  <name>/
    strategy.py      the code
    RULES.md         the exact rules in plain English (goes into the exported spec)
    config.yaml      data, capital, sizing, costs, execution model, params, pass criteria
    results/         report.md, trades.csv, equity.csv/.svg, metrics.json, events.csv,
                     run_info.json, history.csv (every run), optimize_*.csv
data/                put your price CSVs here (data/sample = synthetic test data, NOT real prices)
exports/             downloadable bundles
tests/               engine tests (python -m pytest -q)
```

## Price data

Drop CSV files in `data/` and list them in the strategy's `config.yaml`. The loader detects these
formats automatically:

- TradingView, Yahoo, and generic `time,open,high,low,close,volume` files
- MetaTrader 4/5 exports: headerless, or `<DATE>\t<TIME>\t<OPEN>…`, comma or tab separated
- crypto exchange exports with epoch timestamps in seconds, ms or µs
- separate date and time columns, plus `;` or `|` separators and `.parquet` (needs pyarrow)

Data is validated on load. Unsorted rows are sorted, duplicate timestamps are dropped, and bars
with impossible high/low values are fixed; each of these is reported as a warning. Timestamps are
bar open times, converted to UTC. Check a file with `python -m backtester data data/MYFILE.csv`.

## How fills are simulated (why results are trustworthy)

- **No look-ahead by construction.** `on_bar` runs after a bar closes and only sees data up to
  that bar, and orders take effect from the next bar. Indicator code in `prepare()` is also
  re-computed on truncated history at sampled bars. Any column that changes is flagged, and the
  run is marked **INVALID**.
- **Order types.** Market orders fill at the next open. Stop and limit entries fill at their
  price, or at the open if price gapped through. A stop loss that gaps fills at the open, which is
  a worse price. A take profit that gaps also fills at the open, which is a better price.
- **Same-bar ambiguity.** When one bar touches both your stop and your target, the default
  `intrabar: worst` simulates both possible paths (high first or low first) and keeps the worse
  outcome. `best` and `ohlc` are also available.
- **Costs.** Spread is applied as half on each side. Commission can be a percentage, per unit and
  per order. Slippage applies to market and stop fills, as a fixed amount or a percentage.
- **Sizing.** Choose risk % of equity, fixed cash risk, fixed size or % of equity, with a
  leverage cap, lot-step rounding and a minimum size.
- **Accounting.** The engine supports partial closes, breakeven and trailing stops, OCO entry
  orders and order expiry. Tests check that final equity equals capital plus the sum of trade
  PnL, and every rejected or capped order is logged in `events.csv`.

## Report contents

The report covers:

- **Headline results:** verdict (pass/fail criteria from config), net profit, return, CAGR,
  number of trades, win rate, and expectancy in R and in cash.
- **Trade quality:** profit factor, planned and realized R:R, average win and loss (cash and R),
  payoff ratio, break-even win rate, SQN, Kelly, largest win and loss, streaks, MFE/MAE.
- **Risk:** max drawdown (% and cash), longest drawdown, Sharpe, Sortino, Calmar, recovery
  factor, exposure, and costs paid.
- **Breakdowns:** long vs short, exit reasons, per symbol, and monthly/yearly returns.
- **Robustness:** a first-part vs last-part stability split, and a Monte Carlo reshuffle of the
  trades (95% worst-case drawdown, probability of loss, losing streaks).
- **Reproducibility:** engine fingerprint, SHA-256 hashes of the data files, and the parameters.

## Export bundle

`python -m backtester export <name>` builds `exports/<name>_<date>.zip`, containing:

- **`SPEC.md`:** the rules, parameters, risk/execution model, data tested, full results,
  config.yaml and source code.
- **`results/`, `strategy/`, `data/`:** the reports, the strategy files and the price data.
- **`engine/backtester/`:** a snapshot of the exact engine, so the result can be reproduced.

The export refuses in these cases, so a bundle always matches its numbers:

- the strategy hasn't passed its criteria (`--force` overrides this)
- RULES.md is missing or still the template
- the code or engine changed since the last run
- the last run used command-line overrides
