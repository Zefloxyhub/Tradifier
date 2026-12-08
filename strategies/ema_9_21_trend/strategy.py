"""EMA 9/21 crossover with EMA 200 trend filter, ATR stop, fixed 2R target."""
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
    }

    def prepare(self, df):
        p = self.p
        df["ema_fast"] = ta.ema(df["close"], p.fast)
        df["ema_slow"] = ta.ema(df["close"], p.slow)
        df["ema_trend"] = ta.ema(df["close"], p.trend)
        df["atr"] = ta.atr(df, p.atr_len)
        up = df["close"] > df["ema_trend"]
        down = df["close"] < df["ema_trend"]
        df["long_signal"] = ta.crossover(df["ema_fast"], df["ema_slow"]) & up
        df["short_signal"] = ta.crossunder(df["ema_fast"], df["ema_slow"]) & down
        return df

    def on_bar(self, bar, ctx):
        if not ctx.is_flat or bar.ema_trend != bar.ema_trend or bar.atr != bar.atr:
            return
        stop = self.p.atr_stop * bar.atr
        if bar.long_signal:
            ctx.buy(sl_distance=stop, rr=self.p.rr, tag="ema_cross_long")
        elif bar.short_signal:
            ctx.sell(sl_distance=stop, rr=self.p.rr, tag="ema_cross_short")
