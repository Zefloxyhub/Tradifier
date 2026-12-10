# Backtest report — example_ema_trend

_EMA 20/50 cross with ATR stop and 2R target, filtered by the 4h trend (example)_

**Verdict: ❌ NOT PROVEN (fails criteria)**

Period **2020-01-01 00:00 → 2021-12-30 23:00** (2.00 years) · Data: SYNTH (1h) · Run 2026-12-10 18:02:32 UTC · engine 1.0.0 (1c9648853b174563)

![equity](equity.svg)

## Key results

| Metric | Value |
|---|---|
| Net profit | 883.98 |
| Total return | 8.84% |
| CAGR | 4.33% |
| Number of trades | 149 |
| Win rate | 35.57% |
| Expectancy per trade (R) | +0.07R |
| Expectancy per trade (cash) | 5.93 |
| Profit factor | 1.09 |
| Average planned R:R | 2.00 |
| Average realized R:R (avg win R / avg loss R) | 2.00 |
| Max drawdown | -12.61% |
| Sharpe (daily, annualised) | 0.43 |

## Pass / fail criteria

| Check | Actual | Required | Result |
|---|---|---|---|
| trades | 149 | >= 30 | ✅ |
| profit_factor | 1.09 | >= 1.2 | ❌ |
| expectancy_r | 0.07 | >= 0.1 | ❌ |
| max_drawdown_pct | -12.61 | <= 30% | ✅ |
| out_of_sample_expectancy_r | 0.18 | >= 0.0 | ✅ |
| net_profit | 883.98 | > 0 | ✅ |

## All statistics

| Metric | Value |
|---|---|
| Wins / losses / breakeven | 53 / 96 / 0 |
| Loss rate | 64.43% |
| Break-even win rate for this payoff | 33.53% |
| Total R | +10.00R |
| Std dev of R | 1.44 |
| SQN (N capped at 100) | 0.47 |
| Kelly fraction | 3.07% |
| Average win | 193.36 |
| Average loss | -97.54 |
| Average win (R) | +2.00R |
| Average loss (R) | -1.00R |
| Payoff ratio (avg win / avg loss, cash) | 1.98 |
| Largest win | 215.57 |
| Largest loss | -109.94 |
| Largest win (R) | +2.00R |
| Largest loss (R) | -1.00R |
| Max consecutive wins | 4 |
| Max consecutive losses | 11 |
| Gross profit | 10,248.23 |
| Gross loss | -9,364.24 |
| Long trades | 70 |
| Short trades | 79 |
| Average stop distance (pips) | – |
| Average target distance (pips) | – |
| Average bars in trade | 22.83 |
| Average holding time | 0 days 22:49:56 |
| Average MFE (best open profit, R) | +1.08R |
| Average MAE (worst open loss, R) | -0.82R |
| Exposure (time in market) | 19.42% |
| Max drawdown (cash) | -1,288.64 |
| Longest drawdown | 491 days 03:00:00 |
| Recovery factor | 0.69 |
| Calmar ratio | 0.34 |
| Sortino (daily, annualised) | 0.65 |
| Commissions paid | 0.00 |
| Spread + slippage paid | 0.00 |
| Initial capital | 10,000.00 |
| Final equity | 10,883.98 |

## Long vs short

| direction | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| long | 70 | 37.14% | 750.70 | 1.17 | +0.11R | +8.00R |
| short | 79 | 34.18% | 133.28 | 1.03 | +0.03R | +2.00R |


## Exit reasons

| exit_reason | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| stop_loss | 96 | 0.00% | -9,364.24 | 0.00 | -1.00R | -96.00R |
| take_profit | 53 | 100.00% | 10,248.23 | ∞ | +2.00R | +106.00R |


## By quarter (sequential periods — walk-forward view with fixed rules)

| period | trades | win_rate_pct | profit_factor | expectancy_r | total_r | net_profit |
|---|---|---|---|---|---|---|
| 2020Q1 | 21 | 19.05% | 0.47 | -0.43R | -9.00R | -875.71 |
| 2020Q2 | 16 | 50.00% | 1.97 | +0.50R | +8.00R | 740.37 |
| 2020Q3 | 19 | 26.32% | 0.70 | -0.21R | -4.00R | -402.82 |
| 2020Q4 | 21 | 42.86% | 1.48 | +0.29R | +6.00R | 561.20 |
| 2021Q1 | 23 | 30.43% | 0.85 | -0.09R | -2.00R | -219.93 |
| 2021Q2 | 20 | 30.00% | 0.85 | -0.10R | -2.00R | -212.25 |
| 2021Q3 | 12 | 41.67% | 1.41 | +0.25R | +3.00R | 278.86 |
| 2021Q4 | 17 | 52.94% | 2.20 | +0.59R | +10.00R | 1,014.26 |


## Stability: first part vs last part of the period

Split at 2021-05-25 (last 30% of the period). If the strategy was tuned on this data, the later part is the closest thing to an out-of-sample check — it should look similar to the first part.

| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |
|---|---|---|---|---|---|---|
| First part | 111 | 34.23% | 1.03 | +0.03R | +3.00R | 190.04 |
| Last part | 38 | 39.47% | 1.30 | +0.18R | +7.00R | 693.94 |

## Monte Carlo (trade order reshuffled)

2,000 random resamples of the trade list (compounded R at configured risk %).

| Metric | Value |
|---|---|
| Median return | 8.84% |
| 5th–95th percentile return | -16.93% … 42.60% |
| Median max drawdown | -14.87% |
| 95% worst-case max drawdown | -27.23% |
| Worst max drawdown seen | -42.21% |
| Probability of ending with a loss | 33.70% |
| 95th percentile losing streak | 15 trades |

## Monthly returns (%)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020 | -3.00 | 1.94 | -7.73 | 4.19 | 1.77 | 2.55 | -6.42 | 2.97 | -1.03 | 2.94 | 0.92 | 1.97 | 0.23 |
| 2021 | -8.68 | 3.98 | 3.00 | 1.94 | 0.95 | -4.93 | -0.38 | 3.34 | -0.03 | 3.00 | 6.09 | 0.92 | 8.59 |


## Parameters

| Parameter | Value |
|---|---|
| fast | 20 |
| slow | 50 |
| htf | 4h |
| htf_ema | 50 |
| atr_len | 14 |
| atr_stop | 2.0 |
| rr | 2.0 |

## Assumptions (how fills were simulated)

- Signals are computed on a bar's close; market orders fill at the **next bar's open**.
- Stop losses / stop entries fill at their price (or the open if price gapped through) plus slippage 0.0 + 0.0%; take profits / limit entries fill at their price (or a better open), no slippage.
- Spread 0.0 (half paid on each fill). Commission 0.0% of notional + 0.0 per unit + 0.0 per fill.
- Intrabar path: **worst** (both possible high/low orders are simulated and the worse outcome is kept).
- Sizing: risk_percent = 1.0, max leverage 10, contract multiplier 1, starting capital 10,000.00.
- One position at a time per symbol. R = net PnL ÷ cash at risk between entry fill and initial stop.

## Data & integrity checks

- **SYNTH** `data/sample/SYNTH_1h.csv` — 17,520 bars, 1h, 2020-01-01 00:00:00 → 2021-12-30 23:00:00, sha256 f29a15948c1f…
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)

## Files

- `trades.csv` — every trade with entry/exit, R, MFE/MAE
- `equity.csv` — equity curve
- `metrics.json` — all numbers above, machine-readable
- `events.csv` — engine log (fills, rejections, cancellations)
- `run_info.json` — reproducibility info (engine fingerprint, data hashes, params)
