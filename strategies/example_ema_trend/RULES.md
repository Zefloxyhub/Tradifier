### Idea
Trade fast/slow EMA crossovers only when the higher-timeframe trend agrees. (Engine example — run on synthetic data.)

### Market & timeframe
Any liquid market, 1h chart, 4h trend filter.

### Long entry
1. EMA(20) crosses above EMA(50) on the 1h close.
2. The last completed 4h candle closed above the 4h EMA(50).
3. Buy at market on the next 1h open.

### Short entry
Mirror image: EMA(20) crosses below EMA(50), last completed 4h close below 4h EMA(50); sell at next open.

### Stop loss
2 x ATR(14) (1h, value at the signal bar) from the entry fill.

### Take profit
2R: 2 x the stop distance from the entry fill.

### Trade management
None. One trade at a time; new signals are ignored while in a trade.

### Filters
4h EMA(50) trend filter (completed 4h candles only).

### Position sizing
Risk 1% of current equity per trade.
