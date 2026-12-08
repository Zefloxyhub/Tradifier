"""EMA 9/21 crossover with EMA 200 trend filter, ATR stop, fixed 2R target.
v2 edits: ADX trend-strength filter, 4h trend agreement, stop to breakeven at +1R."""
from backtester import Strategy
from backtester import indicators as ta


class Ema921Trend(Strategy):
    params = {
        "fast": 9,
        "slow": 21,
        "trend": 200,
        "atr_len": 14,
        "atr_stop": 1.5,   # stop distance = 1.5 x ATR(14)
        "rr": 2.0,         # target = 2 x stop distance
        "adx_len": 14,
        "adx_min": 20,     # only trade when ADX(14) > this (0 = filter off)
        "htf": "4h",
        "htf_ema": 50,     # 4h close must be on the trade's side of 4h EMA(50) (0 = filter off)
        "be_at_r": 1.0,    # move stop to entry once price reaches +1R (0 = off)
    }

    def prepare(self, df):
        p = self.p
        df["ema_fast"] = ta.ema(df["close"], p.fast)
        df["ema_slow"] = ta.ema(df["close"], p.slow)
        df["ema_trend"] = ta.ema(df["close"], p.trend)
        df["atr"] = ta.atr(df, p.atr_len)
        df["adx"] = ta.adx(df, p.adx_len)["adx"]
        long_ok = df["close"] > df["ema_trend"]
        short_ok = df["close"] < df["ema_trend"]
        if p.adx_min:
            strong = df["adx"] > p.adx_min
            long_ok &= strong
            short_ok &= strong
        if p.htf_ema:
            htf = ta.higher_timeframe(df, p.htf, lambda h: ta.ema(h["close"], p.htf_ema).rename("ema"))
            df["htf_close"] = htf["htf_close"]
            df["htf_ema"] = htf["htf_ema"]
            long_ok &= df["htf_close"] > df["htf_ema"]
            short_ok &= df["htf_close"] < df["htf_ema"]
        df["long_signal"] = ta.crossover(df["ema_fast"], df["ema_slow"]) & long_ok
        df["short_signal"] = ta.crossunder(df["ema_fast"], df["ema_slow"]) & short_ok
        return df

    def on_bar(self, bar, ctx):
        pos = ctx.position
        if pos is not None:
            if self.p.be_at_r and pos.stop_loss != pos.entry_price:
                risk = abs(pos.entry_price - pos.initial_stop)
                best = bar.high if pos.is_long else bar.low
                if pos.direction * (best - pos.entry_price) >= self.p.be_at_r * risk:
                    ctx.move_stop_to_breakeven()
            return
        if bar.ema_trend != bar.ema_trend or bar.atr != bar.atr:
            return
        stop = self.p.atr_stop * bar.atr
        if bar.long_signal:
            ctx.buy(sl_distance=stop, rr=self.p.rr, tag="ema_cross_long")
        elif bar.short_signal:
            ctx.sell(sl_distance=stop, rr=self.p.rr, tag="ema_cross_short")
