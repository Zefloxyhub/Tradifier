# Backtest report — ema_9_21_basic

_EMA 9/21 crossover with EMA 200 trend filter, 1.5 ATR stop, 2R target (H1) - original version, no extra filters_

**Verdict: ❌ NOT PROVEN (fails criteria)**

Period **2024-12-08 22:00 → 2026-12-08 14:00** (2.00 years) · Data: EURUSD (1h), GBPUSD (1h), USDJPY (1h) · Run 2026-12-10 18:02:33 UTC · engine 1.0.0 (1c9648853b174563)

![equity](equity.svg)

## Key results

| Metric | Value |
|---|---|
| Net profit | -6,162.38 |
| Total return | -20.54% |
| CAGR | -10.87% |
| Number of trades | 739 |
| Win rate | 31.53% |
| Expectancy per trade (R) | -0.09R |
| Expectancy per trade (cash) | -8.34 |
| Profit factor | 0.86 |
| Average planned R:R | 2.00 |
| Average realized R:R (avg win R / avg loss R) | 1.90 |
| Max drawdown | -25.23% |
| Sharpe (daily, annualised) | -1.13 |

_Multiple datasets: each symbol trades its own sub-account of 10,000.00; combined capital 30,000.00. Equity metrics use the combined curve._

## Pass / fail criteria

| Check | Actual | Required | Result |
|---|---|---|---|
| trades | 739 | >= 30 | ✅ |
| profit_factor | 0.86 | >= 1.2 | ❌ |
| expectancy_r | -0.09 | >= 0.1 | ❌ |
| max_drawdown_pct | -25.23 | <= 30% | ✅ |
| out_of_sample_expectancy_r | 0.01 | >= 0.0 | ✅ |
| net_profit | -6,162.38 | > 0 | ❌ |

## All statistics

| Metric | Value |
|---|---|
| Wins / losses / breakeven | 233 / 506 / 0 |
| Loss rate | 68.47% |
| Break-even win rate for this payoff | 34.86% |
| Total R | -64.96R |
| Std dev of R | 1.40 |
| SQN (N capped at 100) | -0.63 |
| Kelly fraction | -5.11% |
| Average win | 163.08 |
| Average loss | -87.27 |
| Average win (R) | +1.97R |
| Average loss (R) | -1.03R |
| Payoff ratio (avg win / avg loss, cash) | 1.87 |
| Largest win | 219.60 |
| Largest loss | -225.72 |
| Largest win (R) | +2.37R |
| Largest loss (R) | -2.93R |
| Max consecutive wins | 6 |
| Max consecutive losses | 12 |
| Gross profit | 37,998.14 |
| Gross loss | -44,160.52 |
| Long trades | 390 |
| Short trades | 349 |
| Average stop distance (pips) | – |
| Average target distance (pips) | – |
| Average bars in trade | 10.70 |
| Average holding time | 0 days 16:05:46 |
| Average MFE (best open profit, R) | +1.06R |
| Average MAE (worst open loss, R) | -0.83R |
| Exposure (time in market) | 45.31% |
| Max drawdown (cash) | -7,603.42 |
| Longest drawdown | 714 days 22:00:00 |
| Recovery factor | -0.81 |
| Calmar ratio | -0.43 |
| Sortino (daily, annualised) | -1.53 |
| Commissions paid | 0.00 |
| Spread + slippage paid | 2,474.32 |
| Initial capital | 30,000.00 |
| Final equity | 23,837.62 |

## Long vs short

| direction | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| long | 390 | 30.77% | -4,038.90 | 0.83 | -0.12R | -46.77R |
| short | 349 | 32.38% | -2,123.49 | 0.90 | -0.05R | -18.20R |


## Exit reasons

| exit_reason | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| end_of_data | 2 | 100.00% | 35.97 | ∞ | +0.24R | +0.47R |
| stop_loss | 506 | 0.00% | -44,160.52 | 0.00 | -1.03R | -522.94R |
| take_profit | 231 | 100.00% | 37,962.16 | ∞ | +1.98R | +457.50R |


## By symbol

| symbol | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| EURUSD | 253 | 32.81% | -1,542.57 | 0.90 | -0.06R | -14.67R |
| GBPUSD | 241 | 32.37% | -1,440.66 | 0.90 | -0.06R | -13.64R |
| USDJPY | 245 | 29.39% | -3,179.16 | 0.79 | -0.15R | -36.65R |


## By quarter (sequential periods — walk-forward view with fixed rules)

| period | trades | win_rate_pct | profit_factor | expectancy_r | total_r | net_profit |
|---|---|---|---|---|---|---|
| 2024Q4 | 12 | 16.67% | 0.38 | -0.52R | -6.27R | -616.46 |
| 2025Q1 | 103 | 27.18% | 0.73 | -0.20R | -20.26R | -1,973.98 |
| 2025Q2 | 89 | 33.71% | 0.96 | -0.02R | -1.69R | -223.69 |
| 2025Q3 | 77 | 33.77% | 0.96 | -0.01R | -0.94R | -168.42 |
| 2025Q4 | 91 | 27.47% | 0.73 | -0.20R | -17.93R | -1,580.42 |
| 2026Q1 | 89 | 26.97% | 0.70 | -0.23R | -20.45R | -1,668.53 |
| 2026Q2 | 92 | 32.61% | 0.90 | -0.07R | -6.76R | -506.66 |
| 2026Q3 | 94 | 36.17% | 1.05 | +0.05R | +4.93R | 219.11 |
| 2026Q4 | 92 | 36.96% | 1.08 | +0.05R | +4.40R | 356.66 |


## Stability: first part vs last part of the period

Split at 2026-06-09 (last 25% of the period). If the strategy was tuned on this data, the later part is the closest thing to an out-of-sample check — it should look similar to the first part.

| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |
|---|---|---|---|---|---|---|
| First part | 531 | 30.13% | 0.81 | -0.13R | -66.74R | -6,220.79 |
| Last part | 208 | 35.10% | 1.01 | +0.01R | +1.78R | 58.40 |

## Monte Carlo (trade order reshuffled)

2,000 random resamples of the trade list (compounded R at configured risk %).

| Metric | Value |
|---|---|
| Median return | -52.61% |
| 5th–95th percentile return | -73.35% … -10.07% |
| Median max drawdown | -59.28% |
| 95% worst-case max drawdown | -75.91% |
| Worst max drawdown seen | -85.71% |
| Probability of ending with a loss | 97.90% |
| 95th percentile losing streak | 22 trades |

## Monthly returns (%)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024 | – | – | – | – | – | – | – | – | – | – | – | -2.18 | -2.18 |
| 2025 | -1.50 | -2.74 | -2.61 | -1.31 | -1.50 | 2.64 | -0.29 | -1.53 | 0.72 | -1.86 | -2.47 | -1.64 | -13.32 |
| 2026 | -1.39 | -3.96 | -1.33 | 4.39 | -3.72 | -2.63 | 0.62 | -3.16 | 3.99 | -3.33 | 4.33 | 0.28 | -6.29 |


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

- **EURUSD** `data/mt5/EURUSD_H1.csv` — 12,424 bars, 1h, 2024-12-08 22:00:00 → 2026-12-08 13:00:00, sha256 eaa6c98b7379…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 02:00:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- **GBPUSD** `data/mt5/GBPUSD_H1.csv` — 12,424 bars, 1h, 2024-12-08 22:00:00 → 2026-12-08 13:00:00, sha256 33b49a737321…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 02:00:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- **USDJPY** `data/mt5/USDJPY_H1.csv` — 12,425 bars, 1h, 2024-12-08 22:00:00 → 2026-12-08 14:00:00, sha256 ebb360b38ee7…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 02:00:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)

## Files

- `trades.csv` — every trade with entry/exit, R, MFE/MAE
- `equity.csv` — equity curve
- `metrics.json` — all numbers above, machine-readable
- `events.csv` — engine log (fills, rejections, cancellations)
- `run_info.json` — reproducibility info (engine fingerprint, data hashes, params)
