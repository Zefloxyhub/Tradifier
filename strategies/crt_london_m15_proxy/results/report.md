# Backtest report — crt_london_m15_proxy

_PROXY of gbpusd_london_crt on M15 (spec requires M5) - EURUSD + GBPUSD, same rules, 15-minute candles_

**Verdict: ❌ NOT PROVEN (fails criteria)**

Period **2024-12-08 22:00 → 2026-12-08 14:00** (2.00 years) · Data: EURUSD (15m), GBPUSD (15m) · Run 2026-12-10 18:05:45 UTC · engine 1.0.0 (1c9648853b174563)

![equity](equity.svg)

## Key results

| Metric | Value |
|---|---|
| Net profit | -17.48 |
| Total return | -0.09% |
| CAGR | -0.04% |
| Number of trades | 2 |
| Win rate | 0.00% |
| Expectancy per trade (R) | -0.36R |
| Expectancy per trade (cash) | -8.74 |
| Profit factor | 0.00 |
| Average planned R:R | 2.02 |
| Average realized R:R (avg win R / avg loss R) | – |
| Max drawdown | -0.09% |
| Sharpe (daily, annualised) | -0.88 |

_Multiple datasets: each symbol trades its own sub-account of 10,000.00; combined capital 20,000.00. Equity metrics use the combined curve._

## Pass / fail criteria

| Check | Actual | Required | Result |
|---|---|---|---|
| trades | 2 | >= 30 | ❌ |
| profit_factor | 0.00 | >= 1.2 | ❌ |
| expectancy_r | -0.36 | >= 0.1 | ❌ |
| max_drawdown_pct | -0.09 | <= 30% | ✅ |
| out_of_sample_expectancy_r | -0.17 | >= 0.0 | ❌ |
| net_profit | -17.48 | > 0 | ❌ |

## All statistics

| Metric | Value |
|---|---|
| Wins / losses / breakeven | 0 / 2 / 0 |
| Loss rate | 100.00% |
| Break-even win rate for this payoff | – |
| Total R | -0.71R |
| Std dev of R | 0.27 |
| SQN (N capped at 100) | -1.88 |
| Kelly fraction | – |
| Average win | 0.00 |
| Average loss | -8.74 |
| Average win (R) | – |
| Average loss (R) | -0.36R |
| Payoff ratio (avg win / avg loss, cash) | 0.00 |
| Largest win | -4.05 |
| Largest loss | -13.43 |
| Largest win (R) | -0.17R |
| Largest loss (R) | -0.54R |
| Max consecutive wins | 0 |
| Max consecutive losses | 2 |
| Gross profit | 0.00 |
| Gross loss | -17.48 |
| Long trades | 0 |
| Short trades | 2 |
| Average stop distance (pips) | 15.35 |
| Average target distance (pips) | 31.05 |
| Average bars in trade | 3.50 |
| Average holding time | 0 days 00:52:30 |
| Average MFE (best open profit, R) | +0.45R |
| Average MAE (worst open loss, R) | -0.52R |
| Exposure (time in market) | 0.01% |
| Max drawdown (cash) | -17.48 |
| Longest drawdown | 407 days 02:45:00 |
| Recovery factor | -1.00 |
| Calmar ratio | -0.50 |
| Sortino (daily, annualised) | -0.88 |
| Commissions paid | 1.28 |
| Spread + slippage paid | 2.56 |
| Initial capital | 20,000.00 |
| Final equity | 19,982.52 |

## Long vs short

| direction | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| short | 2 | 0.00% | -17.48 | 0.00 | -0.36R | -0.71R |


## Exit reasons

| exit_reason | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| time_exit_12utc | 2 | 0.00% | -17.48 | 0.00 | -0.36R | -0.71R |


## By symbol

| symbol | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| GBPUSD | 2 | 0.00% | -17.48 | 0.00 | -0.36R | -0.71R |


## By quarter (sequential periods — walk-forward view with fixed rules)

| period | trades | win_rate_pct | profit_factor | expectancy_r | total_r | net_profit |
|---|---|---|---|---|---|---|
| 2025Q4 | 1 | 0.00% | 0.00 | -0.54R | -0.54R | -13.43 |
| 2026Q2 | 1 | 0.00% | 0.00 | -0.17R | -0.17R | -4.05 |


## Strategy counters (setups, rejections)

| Counter | Count |
|---|---|
| days_evaluated | 1,036 |
| days_without_news_filter | 1,036 |
| entries_short | 2 |
| invalidated_both_sides_swept | 218 |
| invalidated_opposite_boundary_reached | 7 |
| invalidated_window_ended | 677 |
| no_sweep_in_window | 41 |
| rejected_rr_below_2 | 91 |
| setups_long_sweep | 474 |
| setups_short_sweep | 516 |

## Stability: first part vs last part of the period

Split at 2026-05-03 (last 30% of the period). If the strategy was tuned on this data, the later part is the closest thing to an out-of-sample check — it should look similar to the first part.

| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |
|---|---|---|---|---|---|---|
| First part | 1 | 0.00% | 0.00 | -0.54R | -0.54R | -13.43 |
| Last part | 1 | 0.00% | 0.00 | -0.17R | -0.17R | -4.05 |

## Monthly returns (%)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024 | – | – | – | – | – | – | – | – | – | – | – | 0.00 | 0.00 |
| 2025 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | -0.07 | 0.00 | 0.00 | -0.07 |
| 2026 | 0.00 | 0.00 | 0.00 | 0.00 | -0.02 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | -0.02 |


## Parameters

| Parameter | Value |
|---|---|
| anchor_start | 480 |
| anchor_end | 540 |
| entry_last_close | 715 |
| exit_at | 720 |
| bar_minutes | 15 |
| pivot_left | 2 |
| pivot_right | 2 |
| stop_buffer | 0.0004 |
| min_rr | 2.0 |
| pip | 0.0001 |
| point | 1e-05 |
| max_spread_pips | 1.0 |
| news_file | None |
| news_window_min | 15 |

## Assumptions (how fills were simulated)

- Signals are computed on a bar's close; market orders (entries and closes) fill at **that bar's close**.
- Stop losses / stop entries fill at their price (or the open if price gapped through) plus slippage 0.0 + 0.0%; take profits / limit entries fill at their price (or a better open), no slippage.
- Spread 8e-05 (half paid on each fill). Commission 0.0% of notional + 2.0 per unit + 0.0 per fill.
- Intrabar path: **worst** (both possible high/low orders are simulated and the worse outcome is kept).
- Sizing: risk_percent = 0.25, max leverage 100, contract multiplier 100000, starting capital 10,000.00.
- One position at a time per symbol. R = net PnL ÷ cash at risk between entry fill and initial stop.

## Data & integrity checks

- **EURUSD** `data/mt5/EURUSD_M15.csv` — 49,690 bars, 15m, 2024-12-08 22:00:00 → 2026-12-08 13:45:00, sha256 d61d6b81c4af…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 01:15:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- **GBPUSD** `data/mt5/GBPUSD_M15.csv` — 49,691 bars, 15m, 2024-12-08 22:00:00 → 2026-12-08 14:00:00, sha256 5266055b69c0…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 01:15:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)

## Files

- `trades.csv` — every trade with entry/exit, R, MFE/MAE
- `equity.csv` — equity curve
- `metrics.json` — all numbers above, machine-readable
- `events.csv` — engine log (fills, rejections, cancellations)
- `run_info.json` — reproducibility info (engine fingerprint, data hashes, params)
