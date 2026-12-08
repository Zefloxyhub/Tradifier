### Idea
Classic trend-following EMA crossover: trade the 9/21 EMA cross only in the direction of the long-term trend (EMA 200), with a volatility-based stop and a fixed 2:1 reward-to-risk target.

### Market & timeframe
EURUSD, GBPUSD, USDJPY on the H1 chart. All sessions, 24/5.

### Long entry
1. On a closed H1 candle, EMA(9) crosses above EMA(21): EMA9 > EMA21 on this candle and EMA9 <= EMA21 on the previous candle.
2. That candle closed above EMA(200).
3. No trade currently open on this pair.
4. Buy at market at the open of the next H1 candle.

### Short entry
1. On a closed H1 candle, EMA(9) crosses below EMA(21).
2. That candle closed below EMA(200).
3. No trade currently open on this pair.
4. Sell at market at the open of the next H1 candle.

### Stop loss
1.5 x ATR(14) (H1, value on the signal candle) from the entry price. Fixed; never moved.

### Take profit
2R: 2 x the stop distance from the entry price (risk:reward 1:2).

### Trade management
None. The trade ends only at the stop loss or take profit. Crossover signals while a trade is open are ignored.

### Filters
Trend filter: longs only above EMA(200), shorts only below EMA(200) (signal-candle close).

### Position sizing
Risk 1% of current account equity per trade, lot size rounded down to 0.01 lots, minimum 0.01.
