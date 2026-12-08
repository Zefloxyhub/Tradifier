# Backtest report — ema_9_21_trend

_EMA 9/21 crossover with EMA 200 trend filter, 1.5 ATR stop, 2R target (H1)_

**Verdict: ❌ NOT PROVEN (fails criteria)**

Period **2026-06-08 14:00 → 2026-12-08 13:00** (0.50 years) · Data: EURUSD (1h), GBPUSD (1h), USDJPY (1h) · Run 2026-12-08 13:43:36 UTC · engine 1.0.0 (35231d287ce086d9)

![equity](equity.svg)

## Key results

| Metric | Value |
|---|---|
| Net profit | 1,038.72 |
| Total return | 3.46% |
| CAGR | 7.03% |
| Number of trades | 200 |
| Win rate | 36.00% |
| Expectancy per trade (R) | +0.04R |
| Expectancy per trade (cash) | 5.19 |
| Profit factor | 1.08 |
| Average planned R:R | 2.00 |
| Average realized R:R (avg win R / avg loss R) | 1.88 |
| Max drawdown | -6.35% |
| Sharpe (daily, annualised) | 0.70 |

_Multiple datasets: each symbol trades its own sub-account of 10,000.00; combined capital 30,000.00. Equity metrics use the combined curve._

## Pass / fail criteria

| Check | Actual | Required | Result |
|---|---|---|---|
| trades | 200 | >= 30 | ✅ |
| profit_factor | 1.08 | >= 1.2 | ❌ |
| expectancy_r | 0.04 | >= 0.1 | ❌ |
| max_drawdown_pct | -6.35 | <= 30% | ✅ |
| out_of_sample_expectancy_r | -0.02 | >= 0.0 | ❌ |
| net_profit | 1,038.72 | > 0 | ✅ |

## All statistics

| Metric | Value |
|---|---|
| Wins / losses / breakeven | 72 / 128 / 0 |
| Loss rate | 64.00% |
| Break-even win rate for this payoff | 34.23% |
| Total R | +7.52R |
| Std dev of R | 1.43 |
| SQN (N capped at 100) | 0.26 |
| Kelly fraction | 2.70% |
| Average win | 192.70 |
| Average loss | -100.28 |
| Average win (R) | +1.93R |
| Average loss (R) | -1.03R |
| Payoff ratio (avg win / avg loss, cash) | 1.92 |
| Largest win | 239.64 |
| Largest loss | -149.46 |
| Largest win (R) | +1.99R |
| Largest loss (R) | -1.50R |
| Max consecutive wins | 5 |
| Max consecutive losses | 12 |
| Gross profit | 13,874.22 |
| Gross loss | -12,835.50 |
| Long trades | 98 |
| Short trades | 102 |
| Average bars in trade | 9.55 |
| Average holding time | 0 days 13:52:30 |
| Average MFE (best open profit, R) | +1.07R |
| Average MAE (worst open loss, R) | -0.78R |
| Exposure (time in market) | 45.34% |
| Max drawdown (cash) | -1,958.18 |
| Longest drawdown | 68 days 15:00:00 |
| Recovery factor | 0.53 |
| Calmar ratio | 1.11 |
| Sortino (daily, annualised) | 1.03 |
| Commissions paid | 0.00 |
| Spread + slippage paid | 988.19 |
| Initial capital | 30,000.00 |
| Final equity | 31,038.72 |

## Long vs short

| direction | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| long | 98 | 32.65% | -570.48 | 0.91 | -0.07R | -6.54R |
| short | 102 | 39.22% | 1,609.20 | 1.26 | +0.14R | +14.07R |


## Exit reasons

| exit_reason | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| end_of_data | 2 | 100.00% | 96.06 | ∞ | +0.51R | +1.01R |
| stop_loss | 128 | 0.00% | -12,835.50 | 0.00 | -1.03R | -131.63R |
| take_profit | 70 | 100.00% | 13,778.16 | ∞ | +1.97R | +138.15R |


## By symbol

| symbol | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| EURUSD | 69 | 39.13% | 774.18 | 1.18 | +0.12R | +8.23R |
| GBPUSD | 61 | 45.90% | 2,266.60 | 1.66 | +0.35R | +21.31R |
| USDJPY | 70 | 24.29% | -2,002.06 | 0.60 | -0.31R | -22.02R |


## Stability: first part vs last part of the period

Split at 2026-10-14 (last 30% of the period). If the strategy was tuned on this data, the later part is the closest thing to an out-of-sample check — it should look similar to the first part.

| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |
|---|---|---|---|---|---|---|
| First part | 131 | 36.64% | 1.09 | +0.07R | +9.07R | 803.82 |
| Last part | 69 | 34.78% | 1.05 | -0.02R | -1.55R | 234.90 |

## Monte Carlo (trade order reshuffled)

2,000 random resamples of the trade list (compounded R at configured risk %).

| Metric | Value |
|---|---|
| Median return | 5.03% |
| 5th–95th percentile return | -23.88% … 48.16% |
| Median max drawdown | -17.76% |
| 95% worst-case max drawdown | -32.27% |
| Worst max drawdown seen | -49.49% |
| Probability of ending with a loss | 39.60% |
| 95th percentile losing streak | 16 trades |

## Monthly returns (%)

| Year | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|
| 2026 | -0.78 | 0.72 | -3.01 | 4.11 | -2.91 | 5.03 | 0.55 | 3.46 |


## Parameters

| Parameter | Value |
|---|---|
| fast | 9 |
| slow | 21 |
| trend | 200 |
| atr_len | 14 |
| atr_stop | 1.5 |
| rr | 2.0 |

## Assumptions (how fills were simulated)

- Signals are computed on a bar's close; market orders fill at the **next bar's open**.
- Stop losses / stop entries fill at their price (or the open if price gapped through) plus slippage 0.0 + 0.0%; take profits / limit entries fill at their price (or a better open), no slippage.
- Spread 0.0 (half paid on each fill). Commission 0.0% of notional + 0.0 per unit + 0.0 per fill.
- Intrabar path: **worst** (both possible high/low orders are simulated and the worse outcome is kept).
- Sizing: risk_percent = 1.0, max leverage 100, contract multiplier 1, starting capital 10,000.00.
- One position at a time per symbol. R = net PnL ÷ cash at risk between entry fill and initial stop.

## Data & integrity checks

- **EURUSD** `data/mt5/EURUSD_H1.csv` — 3,143 bars, 1h, 2026-06-08 14:00:00 → 2026-12-08 13:00:00, sha256 134c3f89d521…
  - data warning: 26 gaps longer than 20x the normal bar spacing (largest 2 days 02:00:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- **GBPUSD** `data/mt5/GBPUSD_H1.csv` — 3,143 bars, 1h, 2026-06-08 14:00:00 → 2026-12-08 13:00:00, sha256 6f765eda1def…
  - data warning: 26 gaps longer than 20x the normal bar spacing (largest 2 days 02:00:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- **USDJPY** `data/mt5/USDJPY_H1.csv` — 3,143 bars, 1h, 2026-06-08 14:00:00 → 2026-12-08 13:00:00, sha256 165d3b779296…
  - data warning: 26 gaps longer than 20x the normal bar spacing (largest 2 days 02:00:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)

## Files

- `trades.csv` — every trade with entry/exit, R, MFE/MAE
- `equity.csv` — equity curve
- `metrics.json` — all numbers above, machine-readable
- `events.csv` — engine log (fills, rejections, cancellations)
- `run_info.json` — reproducibility info (engine fingerprint, data hashes, params)
