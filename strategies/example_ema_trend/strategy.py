"""Example: EMA 20/50 crossover, trades only in the direction of the 4h EMA-50 trend.
Stop = 2 x ATR(14) from the fill, target = 2R. Demonstrates indicators + higher_timeframe()."""
from backtester import Strategy
from backtester import indicators as ta


class EmaTrend(Strategy):
    params = {
        "fast": 20,
        "slow": 50,
        "htf": "4h",
        "htf_ema": 50,
        "atr_len": 14,
        "atr_stop": 2.0,
        "rr": 2.0,
    }

    def prepare(self, df):
        p = self.p
        df["ema_fast"] = ta.ema(df["close"], p.fast)
        df["ema_slow"] = ta.ema(df["close"], p.slow)
        df["atr"] = ta.atr(df, p.atr_len)
        htf = ta.higher_timeframe(df, p.htf, lambda h: ta.ema(h["close"], p.htf_ema).rename("ema"))
        df["htf_close"] = htf["htf_close"]
        df["htf_ema"] = htf["htf_ema"]
        df["long_signal"] = ta.crossover(df["ema_fast"], df["ema_slow"]) & (df["htf_close"] > df["htf_ema"])
        df["short_signal"] = ta.crossunder(df["ema_fast"], df["ema_slow"]) & (df["htf_close"] < df["htf_ema"])
        return df

    def on_bar(self, bar, ctx):
        p = self.p
        if not ctx.is_flat or bar.atr != bar.atr:
            return
        stop = p.atr_stop * bar.atr
        if bar.long_signal:
            ctx.buy(sl_distance=stop, rr=p.rr, tag="trend_long")
        elif bar.short_signal:
            ctx.sell(sl_distance=stop, rr=p.rr, tag="trend_short")
