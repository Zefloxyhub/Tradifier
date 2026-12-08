# Exness MT5 data (demo account, Standard "m" symbols, server time GMT+0 = UTC)

| Symbol (broker) | Files | Period | Digits | Typical spread | Contract |
|---|---|---|---|---|---|
| EURUSD (EURUSDm) | M15, H1, H4 | 2024-12-08 → 2026-12-08 | 5 | 8 pts = 0.8 pip | 100,000 |
| GBPUSD (GBPUSDm) | M15, H1, H4 | same | 5 | 10 pts = 1.0 pip | 100,000 |
| USDJPY (USDJPYm) | M15, H1, H4 | same | 3 | 10 pts = 1.0 pip | 100,000 |

`symbols.json` holds the broker's contract specs at export time. The `spread` column in each CSV is in points.

## config.yaml block (sizes in lots, no commission on Exness Standard)

```yaml
data:
  - path: data/mt5/EURUSD_H1.csv      # change H1 -> M15 / H4 as needed
    symbol: EURUSD
    costs: {spread: 0.00008}
    contract: {multiplier: 100000}
  - path: data/mt5/GBPUSD_H1.csv
    symbol: GBPUSD
    costs: {spread: 0.00010}
    contract: {multiplier: 100000}
  - path: data/mt5/USDJPY_H1.csv
    symbol: USDJPY
    costs: {spread: 0.010}
    contract: {multiplier: 649.54}    # USD per 1.000 move per lot at the 2-year average price 153.96

sizing:
  mode: risk_percent
  value: 1.0
  max_leverage: 100
  size_step: 0.01
  min_size: 0.01
```

USDJPY note: profit is earned in JPY, so its USD value per pip changes with the price.
A fixed multiplier is used here; with USDJPY between 140 and 164 in this period, cash PnL on
USDJPY can be off by about -9% to +6.5%. R-based numbers (win rate, R, R:R, expectancy in R) are exact.
