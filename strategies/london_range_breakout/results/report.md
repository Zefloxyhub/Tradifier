# Backtest report — london_range_breakout

_London open breakout of the Asian range (00:00-07:00 London), OCO stops, stop at opposite side, 1R target, 16:00 exit (M15)_

**Verdict: ❌ NOT PROVEN (fails criteria)**

Period **2024-12-08 22:00 → 2026-12-08 14:00** (2.00 years) · Data: EURUSD (15m), GBPUSD (15m), USDJPY (15m) · Run 2026-12-10 18:02:38 UTC · engine 1.0.0 (1c9648853b174563)

![equity](equity.svg)

## Key results

| Metric | Value |
|---|---|
| Net profit | 577.93 |
| Total return | 1.93% |
| CAGR | 0.96% |
| Number of trades | 1,406 |
| Win rate | 50.50% |
| Expectancy per trade (R) | +0.00R |
| Expectancy per trade (cash) | 0.41 |
| Profit factor | 1.01 |
| Average planned R:R | 1.00 |
| Average realized R:R (avg win R / avg loss R) | 0.99 |
| Max drawdown | -15.07% |
| Sharpe (daily, annualised) | 0.15 |

_Multiple datasets: each symbol trades its own sub-account of 10,000.00; combined capital 30,000.00. Equity metrics use the combined curve._

## Pass / fail criteria

| Check | Actual | Required | Result |
|---|---|---|---|
| trades | 1,406 | >= 30 | ✅ |
| profit_factor | 1.01 | >= 1.2 | ❌ |
| expectancy_r | 0.00 | >= 0.1 | ❌ |
| max_drawdown_pct | -15.07 | <= 30% | ✅ |
| out_of_sample_expectancy_r | 0.02 | >= 0.0 | ✅ |
| net_profit | 577.93 | > 0 | ✅ |

## All statistics

| Metric | Value |
|---|---|
| Wins / losses / breakeven | 710 / 695 / 1 |
| Loss rate | 49.43% |
| Break-even win rate for this payoff | 50.27% |
| Total R | +5.39R |
| Std dev of R | 0.87 |
| SQN (N capped at 100) | 0.04 |
| Kelly fraction | 0.46% |
| Average win | 77.31 |
| Average loss | -78.15 |
| Average win (R) | +0.80R |
| Average loss (R) | -0.81R |
| Payoff ratio (avg win / avg loss, cash) | 0.99 |
| Largest win | 125.76 |
| Largest loss | -132.90 |
| Largest win (R) | +1.00R |
| Largest loss (R) | -1.05R |
| Max consecutive wins | 9 |
| Max consecutive losses | 16 |
| Gross profit | 54,893.36 |
| Gross loss | -54,315.43 |
| Long trades | 731 |
| Short trades | 675 |
| Average stop distance (pips) | – |
| Average target distance (pips) | – |
| Average bars in trade | 19.88 |
| Average holding time | 0 days 04:58:14 |
| Average MFE (best open profit, R) | +0.61R |
| Average MAE (worst open loss, R) | -0.60R |
| Exposure (time in market) | 30.08% |
| Max drawdown (cash) | -4,873.70 |
| Longest drawdown | 547 days 04:45:00 |
| Recovery factor | 0.12 |
| Calmar ratio | 0.06 |
| Sortino (daily, annualised) | 0.22 |
| Commissions paid | 0.00 |
| Spread + slippage paid | 4,457.59 |
| Initial capital | 30,000.00 |
| Final equity | 30,577.93 |

## Long vs short

| direction | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| long | 731 | 51.71% | 1,302.94 | 1.05 | +0.02R | +11.94R |
| short | 675 | 49.19% | -725.01 | 0.97 | -0.01R | -6.55R |


## Exit reasons

| exit_reason | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| end_of_data | 2 | 0.00% | -33.53 | 0.00 | -0.18R | -0.35R |
| stop_loss | 479 | 0.00% | -46,787.50 | 0.00 | -1.02R | -487.95R |
| take_profit | 499 | 100.00% | 46,997.16 | ∞ | +0.98R | +489.64R |
| time_exit | 426 | 49.53% | 401.80 | 1.05 | +0.01R | +4.05R |


## By symbol

| symbol | trades | win_rate_pct | net_profit | profit_factor | expectancy_r | total_r |
|---|---|---|---|---|---|---|
| EURUSD | 480 | 49.58% | -737.77 | 0.96 | -0.01R | -6.16R |
| GBPUSD | 498 | 48.80% | -1,545.42 | 0.92 | -0.03R | -15.03R |
| USDJPY | 428 | 53.50% | 2,861.12 | 1.20 | +0.06R | +26.58R |


## By quarter (sequential periods — walk-forward view with fixed rules)

| period | trades | win_rate_pct | profit_factor | expectancy_r | total_r | net_profit |
|---|---|---|---|---|---|---|
| 2024Q4 | 42 | 64.29% | 1.75 | +0.25R | +10.50R | 1,048.72 |
| 2025Q1 | 167 | 50.30% | 0.98 | -0.01R | -1.13R | -162.40 |
| 2025Q2 | 171 | 49.12% | 1.05 | +0.02R | +3.23R | 314.43 |
| 2025Q3 | 184 | 48.91% | 0.92 | -0.04R | -7.02R | -665.03 |
| 2025Q4 | 179 | 46.93% | 0.92 | -0.04R | -6.57R | -597.69 |
| 2026Q1 | 170 | 47.06% | 0.74 | -0.13R | -21.56R | -1,920.28 |
| 2026Q2 | 175 | 54.86% | 1.15 | +0.07R | +12.20R | 910.09 |
| 2026Q3 | 186 | 54.30% | 1.30 | +0.10R | +18.28R | 1,899.57 |
| 2026Q4 | 132 | 48.48% | 0.95 | -0.02R | -2.53R | -249.50 |


## Stability: first part vs last part of the period

Split at 2026-06-09 (last 25% of the period). If the strategy was tuned on this data, the later part is the closest thing to an out-of-sample check — it should look similar to the first part.

| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |
|---|---|---|---|---|---|---|
| First part | 1,045 | 50.43% | 0.99 | -0.00R | -2.39R | -227.14 |
| Last part | 361 | 50.69% | 1.06 | +0.02R | +7.79R | 805.07 |

## Monte Carlo (trade order reshuffled)

2,000 random resamples of the trade list (compounded R at configured risk %).

| Metric | Value |
|---|---|
| Median return | 0.94% |
| 5th–95th percentile return | -39.24% … 73.82% |
| Median max drawdown | -30.22% |
| 95% worst-case max drawdown | -50.78% |
| Worst max drawdown seen | -67.67% |
| Probability of ending with a loss | 48.90% |
| 95th percentile losing streak | 13 trades |

## Monthly returns (%)

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024 | – | – | – | – | – | – | – | – | – | – | – | 3.50 | 3.50 |
| 2025 | -2.22 | 2.42 | -0.67 | -2.15 | 3.28 | -0.04 | -1.52 | -2.86 | 2.31 | -1.25 | -0.63 | -0.08 | -3.58 |
| 2026 | -4.45 | -2.94 | 0.91 | 2.09 | 3.32 | -2.11 | -2.90 | 3.21 | 6.34 | 0.02 | -1.18 | 0.36 | 2.14 |


## Parameters

| Parameter | Value |
|---|---|
| tz | Europe/London |
| range_start | 00:00 |
| range_end | 07:00 |
| cancel_at | 12:00 |
| exit_at | 16:00 |
| rr | 1.0 |

## Assumptions (how fills were simulated)

- Signals are computed on a bar's close; market orders fill at the **next bar's open**.
- Stop losses / stop entries fill at their price (or the open if price gapped through) plus slippage 0.0 + 0.0%; take profits / limit entries fill at their price (or a better open), no slippage.
- Spread 0.0 (half paid on each fill). Commission 0.0% of notional + 0.0 per unit + 0.0 per fill.
- Intrabar path: **worst** (both possible high/low orders are simulated and the worse outcome is kept).
- Sizing: risk_percent = 1.0, max leverage 100, contract multiplier 1, starting capital 10,000.00.
- One position at a time per symbol. R = net PnL ÷ cash at risk between entry fill and initial stop.

## Data & integrity checks

- **EURUSD** `data/mt5/EURUSD_M15.csv` — 49,690 bars, 15m, 2024-12-08 22:00:00 → 2026-12-08 13:45:00, sha256 d61d6b81c4af…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 01:15:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- **GBPUSD** `data/mt5/GBPUSD_M15.csv` — 49,691 bars, 15m, 2024-12-08 22:00:00 → 2026-12-08 14:00:00, sha256 5266055b69c0…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 01:15:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- **USDJPY** `data/mt5/USDJPY_M15.csv` — 49,692 bars, 15m, 2024-12-08 22:00:00 → 2026-12-08 14:00:00, sha256 678578e16e75…
  - data warning: 108 gaps longer than 20x the normal bar spacing (largest 2 days 01:15:00)
  - look-ahead check: ✅ passed (30 bars re-computed on truncated data)
- Engine notes: 296 expire, 1406 cancel (details in events.csv)

## Files

- `trades.csv` — every trade with entry/exit, R, MFE/MAE
- `equity.csv` — equity curve
- `metrics.json` — all numbers above, machine-readable
- `events.csv` — engine log (fills, rejections, cancellations)
- `run_info.json` — reproducibility info (engine fingerprint, data hashes, params)
