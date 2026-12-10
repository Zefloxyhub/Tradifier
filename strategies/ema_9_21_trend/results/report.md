# Backtest report — ema_9_21_trend

_EMA 9/21 crossover with EMA 200 trend filter, 1.5 ATR stop, 2R target (H1)_

**Verdict: ❌ NOT PROVEN (fails criteria)**

Period **2024-12-08 22:00 → 2026-12-08 14:00** (2.00 years) · Data: EURUSD (1h), GBPUSD (1h), USDJPY (1h) · Run 2026-12-10 18:02:35 UTC · engine 1.0.0 (1c9648853b174563)

![equity](equity.svg)

## Key results

| Metric | Value |
|---|---|
| Net profit | -2,642.19 |
| Total return | -8.81% |
| CAGR | -4.51% |
| Number of trades | 228 |
| Win rate | 21.49% |
| Expectancy per trade (R) | -0.12R |
| Expectancy per trade (cash) | -11.59 |
| Profit factor | 0.77 |
| Average planned R:R | 2.00 |
| Average realized R:R (avg win R / avg loss R) | 2.84 |
| Max drawdown | -11.04% |
| Sharpe (daily, annualised) | -1.06 |

_Multiple datasets: each symbol trades its own sub-account of 10,000.00; combined capital 30,000.00. Equity metrics use the combined curve._

## Pass / fail criteria

| Check | Actual | Required | Result |
|---|---|---|---|
| trades | 228 | >= 30 | ✅ |
| profit_factor | 0.77 | >= 1.2 | ❌ |
| expectancy_r | -0.12 | >= 0.1 | ❌ |
| max_drawdown_pct | -11.04 | <= 30% | ✅ |
| out_of_sample_expectancy_r | -0.07 | >= 0.0 | ❌ |
| net_profit | -2,642.19 | > 0 | ❌ |

## All statistics

| Metric | Value |
|---|---|
| Wins / losses / breakeven | 49 / 179 / 0 |
| Loss rate | 78.51% |
| Break-even win rate for this payoff | 26.32% |
| Total R | -26.91R |
| Std dev of R | 1.16 |
| SQN (N capped at 100) | -1.01 |
| Kelly fraction | -6.56% |
| Average win | 176.73 |
| Average loss | -63.14 |
| Average win (R) | +1.91R |
| Average loss (R) | -0.67R |
| Payoff ratio (avg win / avg loss, cash) | 2.80 |
| Largest win | 200.64 |
| Largest loss | -253.11 |
| Largest win (R) | +1.99R |
| Largest loss (R) | -2.77R |
| Max consecutive wins | 3 |
| Max consecutive losses | 15 |
| Gross profit | 8,660.01 |
| Gross loss | -11,302.20 |
| Long trades | 124 |
| Short trades | 104 |
| Average stop distance (pips) | – |
| Average target distance (pips) | – |
| Average bars in trade | 8.98 |
| Average holding time | 0 days 14:08:25 |
| Average MFE (best open profit, R) | +1.01R |
| Average MAE (worst open loss, R) | -0.72R |
| Exposure (time in market) | 14.47% |
| Max drawdown (cash) | -3,317.70 |
| Longest drawdown | 714 days 22:00:00 |
| Recovery factor | -0.80 |
| Calmar ratio | -0.41 |
| Sortino (daily, annualised) | -1.48 |
| Commissions paid | 0.00 |
| Spread + slippage paid | 846.80 |
| Initial capital | 30,000.00 |
| Final equity | 27,357.81 |

## Long vs short

| direction | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| long | 124 | 17.74% | -3,239.53 | 0.55 | -0.27R | -34.00R |
| short | 104 | 25.96% | 597.34 | 1.14 | +0.07R | +7.10R |


## Exit reasons

| exit_reason | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| breakeven_stop | 64 | 0.00% | -127.70 | 0.00 | -0.02R | -1.39R |
| end_of_data | 2 | 100.00% | 41.37 | ∞ | +0.24R | +0.47R |
| stop_loss | 115 | 0.00% | -11,174.50 | 0.00 | -1.03R | -119.01R |
| take_profit | 47 | 100.00% | 8,618.64 | ∞ | +1.98R | +93.02R |


## By symbol

| symbol | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| EURUSD | 75 | 18.67% | -1,368.19 | 0.63 | -0.19R | -14.45R |
| GBPUSD | 74 | 24.32% | -476.74 | 0.87 | -0.06R | -4.33R |
| USDJPY | 79 | 21.52% | -797.26 | 0.80 | -0.10R | -8.12R |


## By quarter (sequential periods — walk-forward view with fixed rules)

| period | trades | win_rate_pct | profit_factor | expectancy_r | total_r | net_profit |
|---|---|---|---|---|---|---|
| 2024Q4 | 4 | 0.00% | 0.00 | -1.02R | -4.09R | -401.87 |
| 2025Q1 | 23 | 17.39% | 0.59 | -0.23R | -5.36R | -541.08 |
| 2025Q2 | 26 | 23.08% | 0.98 | -0.01R | -0.34R | -20.19 |
| 2025Q3 | 26 | 23.08% | 1.13 | +0.06R | +1.52R | 130.35 |
| 2025Q4 | 23 | 21.74% | 0.79 | -0.11R | -2.43R | -247.81 |
| 2026Q1 | 25 | 12.00% | 0.36 | -0.42R | -10.46R | -975.18 |
| 2026Q2 | 32 | 21.88% | 0.76 | -0.14R | -4.52R | -401.90 |
| 2026Q3 | 38 | 18.42% | 0.65 | -0.18R | -6.97R | -668.61 |
| 2026Q4 | 31 | 35.48% | 1.43 | +0.19R | +5.74R | 484.10 |


## Stability: first part vs last part of the period

Split at 2026-06-09 (last 25% of the period). If the strategy was tuned on this data, the later part is the closest thing to an out-of-sample check — it should look similar to the first part.

| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |
|---|---|---|---|---|---|---|
| First part | 149 | 20.13% | 0.73 | -0.14R | -21.41R | -2,087.39 |
| Last part | 79 | 24.05% | 0.85 | -0.07R | -5.49R | -554.80 |

## Monte Carlo (trade order reshuffled)

2,000 random resamples of the trade list (compounded R at configured risk %).

| Metric | Value |
|---|---|
| Median return | -24.81% |
| 5th–95th percentile return | -43.60% … 0.15% |
| Median max drawdown | -30.64% |
| 95% worst-case max drawdown | -46.12% |
| Worst max drawdown seen | -58.61% |
| Probability of ending with a loss | 94.75% |
| 95th percentile losing streak | 27 trades |

## Monthly returns (%)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024 | – | – | – | – | – | – | – | – | – | – | – | -1.46 | -1.46 |
| 2025 | 0.07 | 0.25 | -1.99 | -1.01 | -0.71 | 1.64 | -0.45 | 0.29 | 0.61 | 0.59 | -1.67 | 0.25 | -2.17 |
| 2026 | -0.40 | -1.33 | -1.67 | 2.91 | -2.66 | -1.61 | -0.12 | -2.19 | -0.13 | 0.44 | 0.89 | 0.46 | -5.40 |


## Parameters

| Parameter | Value |
|---|---|
| fast | 9 |
| slow | 21 |
| trend | 200 |
| atr_len | 14 |
| atr_stop | 1.5 |
| rr | 2.0 |
| adx_len | 14 |
| adx_min | 20 |
| htf | 4h |
| htf_ema | 50 |
| be_at_r | 1.0 |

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
