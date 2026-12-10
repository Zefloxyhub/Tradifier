"""London open range breakout: trade the break of the Asian-session range (00:00-07:00 London)
with OCO stop orders at the London open, stop at the opposite side of the range, 1R target,
pending orders cancelled at 12:00 and open trades closed at 16:00 London time.
Times follow Europe/London daylight saving automatically (data is UTC)."""
import pandas as pd

from backtester import Strategy


class LondonRangeBreakout(Strategy):
    params = {
        "tz": "Europe/London",
        "range_start": "00:00",   # Asian range window (London time), start inclusive
        "range_end": "07:00",     # range window end = London open, orders placed at this time
        "cancel_at": "12:00",     # unfilled breakout orders cancelled at this time
        "exit_at": "16:00",       # any open trade closed at this time
        "rr": 1.0,                # target = rr x range height (stop = opposite side of the range)
    }

    @staticmethod
    def _minutes(hhmm):
        if isinstance(hhmm, int):      # YAML reads unquoted 20:00 as 1200 (= minutes since midnight)
            return hhmm
        h, m = str(hhmm).split(":")
        return int(h) * 60 + int(m)

    def prepare(self, df):
        p = self.p
        step = pd.Series(df.index).diff().median()
        self.step_min = int(step.total_seconds() // 60)
        local_open = df.index.tz_localize("UTC").tz_convert(p.tz)
        local_close = local_open + step
        open_min = local_open.hour * 60 + local_open.minute
        close_min = local_close.hour * 60 + local_close.minute
        day = pd.Series(local_open.date, index=df.index)
        rs, re = self._minutes(p.range_start), self._minutes(p.range_end)
        in_range = pd.Series((open_min >= rs) & (open_min < re), index=df.index)
        # running high/low of today's range bars only (uses bars up to now: no look-ahead)
        hi = df["high"].where(in_range).groupby(day).cummax()
        lo = df["low"].where(in_range).groupby(day).cummin()
        df["range_high"] = hi.groupby(day).ffill()
        df["range_low"] = lo.groupby(day).ffill()
        df["range_bars"] = in_range.astype(int).groupby(day).cumsum()
        df["is_range_end"] = close_min == re          # bar that closes exactly at the London open
        df["is_exit_bar"] = close_min == self._minutes(p.exit_at)
        return df

    def on_bar(self, bar, ctx):
        p = self.p
        if ctx.position is not None and bar.is_exit_bar:
            ctx.close(reason="time_exit")
            return
        if not bar.is_range_end or not ctx.is_flat:
            return
        expected = (self._minutes(p.range_end) - self._minutes(p.range_start)) // self.step_min
        if bar.range_bars < expected:          # incomplete range (holiday / missing data): skip day
            return
        hi, lo = bar.range_high, bar.range_low
        if not hi > lo:
            return
        window = (self._minutes(p.cancel_at) - self._minutes(p.range_end)) // self.step_min
        ctx.cancel_orders()
        ctx.buy(type="stop", price=hi, stop_loss=lo, rr=p.rr, expiry_bars=window, tag="range_break_long")
        ctx.sell(type="stop", price=lo, stop_loss=hi, rr=p.rr, expiry_bars=window, tag="range_break_short")
