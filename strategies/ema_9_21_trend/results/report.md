# Backtest report — ema_9_21_trend

_EMA 9/21 crossover with EMA 200 trend filter, 1.5 ATR stop, 2R target (H1)_

**Verdict: ❌ NOT PROVEN (fails criteria)**

Period **2026-06-08 14:00 → 2026-12-08 13:00** (0.50 years) · Data: EURUSD (1h), GBPUSD (1h), USDJPY (1h) · Run 2026-12-08 13:46:52 UTC · engine 1.0.0 (35231d287ce086d9)

![equity](equity.svg)

## Key results

| Metric | Value |
|---|---|
| Net profit | -168.29 |
| Total return | -0.56% |
| CAGR | -1.12% |
| Number of trades | 75 |
| Win rate | 25.33% |
| Expectancy per trade (R) | -0.02R |
| Expectancy per trade (cash) | -2.24 |
| Profit factor | 0.95 |
| Average planned R:R | 2.00 |
| Average realized R:R (avg win R / avg loss R) | 2.80 |
| Max drawdown | -3.59% |
| Sharpe (daily, annualised) | -0.22 |

_Multiple datasets: each symbol trades its own sub-account of 10,000.00; combined capital 30,000.00. Equity metrics use the combined curve._

## Pass / fail criteria

| Check | Actual | Required | Result |
|---|---|---|---|
| trades | 75 | >= 30 | ✅ |
| profit_factor | 0.95 | >= 1.2 | ❌ |
| expectancy_r | -0.02 | >= 0.1 | ❌ |
| max_drawdown_pct | -3.59 | <= 30% | ✅ |
| out_of_sample_expectancy_r | 0.25 | >= 0.0 | ✅ |
| net_profit | -168.29 | > 0 | ❌ |

## All statistics

| Metric | Value |
|---|---|
| Wins / losses / breakeven | 19 / 56 / 0 |
| Loss rate | 74.67% |
| Break-even win rate for this payoff | 26.26% |
| Total R | -1.85R |
| Std dev of R | 1.18 |
| SQN (N capped at 100) | -0.18 |
| Kelly fraction | -1.25% |
| Average win | 179.09 |
| Average loss | -63.77 |
| Average win (R) | +1.82R |
| Average loss (R) | -0.65R |
| Payoff ratio (avg win / avg loss, cash) | 2.81 |
| Largest win | 212.14 |
| Largest loss | -113.47 |
| Largest win (R) | +1.98R |
| Largest loss (R) | -1.04R |
| Max consecutive wins | 2 |
| Max consecutive losses | 9 |
| Gross profit | 3,402.72 |
| Gross loss | -3,571.01 |
| Long trades | 34 |
| Short trades | 41 |
| Average bars in trade | 8.55 |
| Average holding time | 0 days 16:13:36 |
| Average MFE (best open profit, R) | +1.05R |
| Average MAE (worst open loss, R) | -0.67R |
| Exposure (time in market) | 17.09% |
| Max drawdown (cash) | -1,081.35 |
| Longest drawdown | 169 days 15:00:00 |
| Recovery factor | -0.16 |
| Calmar ratio | -0.31 |
| Sortino (daily, annualised) | -0.33 |
| Commissions paid | 0.00 |
| Spread + slippage paid | 356.42 |
| Initial capital | 30,000.00 |
| Final equity | 29,831.71 |

## Long vs short

| direction | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| long | 34 | 17.65% | -908.06 | 0.53 | -0.27R | -9.33R |
| short | 41 | 31.71% | 739.77 | 1.45 | +0.18R | +7.48R |


## Exit reasons

| exit_reason | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| breakeven_stop | 21 | 0.00% | -56.10 | 0.00 | -0.03R | -0.58R |
| end_of_data | 2 | 100.00% | 94.73 | ∞ | +0.51R | +1.01R |
| stop_loss | 35 | 0.00% | -3,514.90 | 0.00 | -1.02R | -35.83R |
| take_profit | 17 | 100.00% | 3,307.99 | ∞ | +1.97R | +33.55R |


## By symbol

| symbol | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| EURUSD | 27 | 18.52% | -518.44 | 0.60 | -0.19R | -5.20R |
| GBPUSD | 24 | 37.50% | 945.70 | 2.10 | +0.39R | +9.38R |
| USDJPY | 24 | 20.83% | -595.54 | 0.58 | -0.25R | -6.03R |


## Stability: first part vs last part of the period

Split at 2026-10-14 (last 30% of the period). If the strategy was tuned on this data, the later part is the closest thing to an out-of-sample check — it should look similar to the first part.

| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |
|---|---|---|---|---|---|---|
| First part | 57 | 21.05% | 0.78 | -0.11R | -6.40R | -647.62 |
| Last part | 18 | 38.89% | 1.77 | +0.25R | +4.55R | 479.33 |

## Monte Carlo (trade order reshuffled)

2,000 random resamples of the trade list (compounded R at configured risk %).

| Metric | Value |
|---|---|
| Median return | -2.01% |
| 5th–95th percentile return | -16.90% … 15.28% |
| Median max drawdown | -10.60% |
| 95% worst-case max drawdown | -20.32% |
| Worst max drawdown seen | -31.48% |
| Probability of ending with a loss | 57.55% |
| 95th percentile losing streak | 19 trades |

## Monthly returns (%)

| Year | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|
| 2026 | -0.38 | -0.09 | -2.12 | -0.06 | 0.46 | 1.02 | 0.65 | -0.56 |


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
