"""TEMPLATE — copy with:  python -m backtester new <name>

Rules of the road:
  * prepare(): add indicator columns with backtester.indicators (or any CAUSAL pandas code).
    Never use shift(-n), centered windows, or statistics of the whole series — the engine's
    look-ahead check will flag it and mark the run INVALID.
  * on_bar(): runs after each bar closes. Read values with bar.<column> / ctx.get(col, ago).
    Orders execute from the next bar (market orders at the next open).
  * Keep everything this strategy needs inside this file.
"""
from backtester import Strategy
from backtester import indicators as ta


class TemplateStrategy(Strategy):
    params = {
        "fast": 20,
        "slow": 50,
        "atr_len": 14,
        "atr_stop": 2.0,     # stop distance in ATRs
        "rr": 2.0,           # take profit as a multiple of the stop distance
    }

    def prepare(self, df):
        p = self.p
        df["ema_fast"] = ta.ema(df["close"], p.fast)
        df["ema_slow"] = ta.ema(df["close"], p.slow)
        df["atr"] = ta.atr(df, p.atr_len)
        df["long_signal"] = ta.crossover(df["ema_fast"], df["ema_slow"])
        df["short_signal"] = ta.crossunder(df["ema_fast"], df["ema_slow"])
        return df

    def on_bar(self, bar, ctx):
        p = self.p
        if not ctx.is_flat or bar.atr != bar.atr:  # in a trade, or ATR not ready (NaN)
            return
        stop = p.atr_stop * bar.atr
        if bar.long_signal:
            ctx.buy(sl_distance=stop, rr=p.rr, tag="ema_cross_long")
        elif bar.short_signal:
            ctx.sell(sl_distance=stop, rr=p.rr, tag="ema_cross_short")
