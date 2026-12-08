### Idea
Classic trend-following EMA crossover: trade the 9/21 EMA cross only in the direction of the long-term trend (EMA 200), only when the market is trending (ADX) and the 4h chart agrees, with a volatility-based stop, a fixed 2:1 reward-to-risk target and a breakeven stop at +1R.

### Market & timeframe
EURUSD, GBPUSD, USDJPY on the H1 chart, with a 4h trend filter. All sessions, 24/5.

### Long entry
1. On a closed H1 candle, EMA(9) crosses above EMA(21): EMA9 > EMA21 on this candle and EMA9 <= EMA21 on the previous candle.
2. That candle closed above EMA(200) (H1).
3. ADX(14) on that candle is above 20.
4. The last completed 4h candle closed above the 4h EMA(50).
5. No trade currently open on this pair.
6. Buy at market at the open of the next H1 candle.

### Short entry
1. On a closed H1 candle, EMA(9) crosses below EMA(21).
2. That candle closed below EMA(200) (H1).
3. ADX(14) on that candle is above 20.
4. The last completed 4h candle closed below the 4h EMA(50).
5. No trade currently open on this pair.
6. Sell at market at the open of the next H1 candle.

### Stop loss
1.5 x ATR(14) (H1, value on the signal candle) from the entry price.

### Take profit
2R: 2 x the stop distance from the entry price (risk:reward 1:2).

### Trade management
Breakeven: when an H1 candle closes after price has reached +1R in the trade's favour (candle high for longs / low for shorts), move the stop loss to the entry price. Nothing else; crossover signals while a trade is open are ignored.

### Filters
- Trend: longs only above H1 EMA(200), shorts only below.
- Trend strength: ADX(14) > 20.
- Higher timeframe: last completed 4h close above (long) / below (short) the 4h EMA(50).

### Position sizing
Risk 1% of current account equity per trade, lot size rounded down to 0.01 lots, minimum 0.01.
