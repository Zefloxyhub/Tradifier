> **PROXY VERSION — not the specified test.** Same rules as `gbpusd_london_crt`, run on **M15** candles (the spec requires M5) and on **EURUSD as well as GBPUSD**. Wherever the rules say M5, read M15: the anchor is built from 4 M15 candles, pivots are 5 M15 candles (75 minutes instead of 25), the last entry is the candle closing at 11:45 and the forced exit is at the close of the 11:45 candle (12:00).

### Idea
London Candle Range Theory: the 08:00-09:00 UTC H1 candle defines a range. During the following London morning, a sweep of one side that is reclaimed and followed by a market-structure shift often travels to the opposite side of the range.

### Market & timeframe
GBPUSD only. Signals and execution on M5; anchor = the H1 candle 08:00-09:00 UTC built from the same M5 feed (12 M5 candles 08:00-08:55). All times fixed UTC; no daylight-saving adjustment. Trading day = UTC calendar day.

### Anchor levels (set at 09:00 UTC, never changed that day)
- CRH = high of the 08:00-09:00 UTC candle; CRL = low; EQ = (CRH + CRL) / 2 (informational).
- If any of the 12 M5 anchor candles is missing, the day is skipped.

### Swing points
Strict 5-candle pivots on M5: swing high at candle i if High[i] is strictly greater than the highs of the 2 candles before and the 2 after; swing low mirrored. A pivot is usable only after candle i+2 has closed, and only on a candle after that confirmation candle.

### Long entry (all in order, on closed M5 candles closing between 09:05 and 11:55 UTC)
1. Sweep: a candle trades strictly below CRL (Low < CRL). This starts the long setup; the sweep extreme is the lowest low from this candle until entry.
2. Reclaim: a candle closes strictly above CRL (Close > CRL). The sweep candle itself counts if it closes above CRL.
3. MSS: a candle strictly later than the reclaim candle closes strictly above the most recent confirmed M5 swing high, where that swing high's candle is the sweep candle or later and it was confirmed on an earlier candle than the breakout. If no such pivot exists yet, wait.
4. Filters at the MSS candle close: reward-to-risk >= 2.0 using entry = MSS close, stop and target below (before costs); spread on that candle <= 1.0 pip; no high-impact GBP/USD event within 15 minutes of the entry time (if a calendar is supplied).
5. Buy at market at the close of the MSS candle. If the first MSS signal fails a filter, no trade that day.

### Short entry
Exact mirror: sweep = High > CRH (extreme = highest high), reclaim = Close < CRH, MSS = close strictly below the most recent confirmed swing low formed on/after the sweep candle; sell at the MSS candle close.

### Invalidation (before entry; once invalidated, no trade that day)
- Both CRH and CRL traded through (strictly) during the window.
- Opposite boundary reached (touch counts): long setup and High >= CRH; short setup and Low <= CRL.
- No entry by the candle closing at 11:55 UTC.

### Stop loss
Long: sweep low - 4 pips (0.00040). Short: sweep high + 4 pips. Never moved: no breakeven, no trailing.

### Take profit
Long: CRH. Short: CRL. No partials.

### Trade management
Exit at the first of stop loss, take profit, or 12:00 UTC (market close of the 11:55 candle). If stop and target are touched within the same M5 candle, the stop is assumed first. Maximum one trade per UTC day, win or lose; no re-entry.

### Filters
- Minimum 2.0 planned reward-to-risk.
- Maximum spread 1.0 pip at entry, from the data's per-candle spread column (MT5 bar spread, in points).
- News: high-impact GBP/USD events within +/-15 minutes of entry. NOT APPLIED unless a historical calendar file is supplied (params.news_file).

### Position sizing
Risk 0.25% of current equity: lots = risk amount / (stop distance in pips x $10), stop distance measured from the actual fill (close + half spread). Rounded DOWN to 0.01 lots; skipped if below 0.01 lots.

### Costs (baseline)
Spread 0.8 pip round trip (0.4 pip per side, in the fill prices). Slippage 0.2 pip per order on every fill including take profits, modelled as $2 per lot per fill. No commission (Exness Standard).
