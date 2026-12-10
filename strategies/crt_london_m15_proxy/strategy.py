"""GBPUSD London Candle Range Theory (CRT) — implementation of the user's specification.

Anchor: the 08:00-09:00 UTC H1 candle, built from the M5 bars of the same feed (CRH / CRL).
During 09:00-11:55 UTC on M5: sweep beyond one boundary -> close back inside (reclaim) ->
close through the most recent confirmed 5-candle pivot (MSS) -> market entry at that close.
Stop = sweep extreme -/+ 4 pips, target = opposite anchor boundary, min 2R, forced exit 12:00 UTC.
All times fixed UTC (no daylight-saving adjustment). One trade per UTC day.

Interpretations of points the spec leaves open (documented in RULES.md):
  * the sweep candle itself may be the reclaim candle if it closes back inside the range;
  * the MSS candle must be strictly later than the reclaim candle;
  * the MSS pivot must have formed on/after the sweep candle and been confirmed on an earlier
    candle than the breakout candle;
  * the last candle that can trigger an entry closes at 11:55 UTC;
  * if the first MSS signal is rejected (2R / spread / news filter) the day is over.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from backtester import Strategy
from backtester import indicators as ta

ROOT = Path(__file__).resolve().parents[2]


class GbpusdLondonCrt(Strategy):
    params = {
        "anchor_start": 8 * 60,        # 08:00 UTC (minutes since midnight)
        "anchor_end": 9 * 60,          # 09:00 UTC
        "entry_last_close": 11 * 60 + 55,   # entries only at candle closes <= 11:55 UTC
        "exit_at": 12 * 60,            # forced market close at 12:00 UTC
        "bar_minutes": 5,              # M5 only
        "pivot_left": 2,
        "pivot_right": 2,
        "stop_buffer": 0.0004,         # 4 pips
        "min_rr": 2.0,
        "pip": 0.0001,
        "point": 0.00001,              # unit of the data's `spread` column (MT5 points)
        "max_spread_pips": 1.0,
        "news_file": None,             # CSV of historical high-impact GBP/USD events (UTC). None = no filter
        "news_window_min": 15,
    }

    # ------------------------------------------------------------------ data
    def prepare(self, df):
        p = self.p
        step = pd.Series(df.index).diff().median()
        if step != pd.Timedelta(minutes=p.bar_minutes):
            raise ValueError(f"gbpusd_london_crt requires M{p.bar_minutes} data; got bars of {step}. "
                             "Substituting another timeframe would change the pivot definition.")
        t = df.index
        minute = t.hour * 60 + t.minute
        day = pd.Series(t.normalize(), index=df.index)
        in_anchor = pd.Series((minute >= p.anchor_start) & (minute < p.anchor_end), index=df.index)
        df["crh"] = df["high"].where(in_anchor).groupby(day).cummax().groupby(day).ffill()
        df["crl"] = df["low"].where(in_anchor).groupby(day).cummin().groupby(day).ffill()
        df["anchor_bars"] = in_anchor.astype(int).groupby(day).cumsum()
        # confirmed pivots, reported on the candle that confirms them (pivot candle + 2)
        df["pivot_high"] = ta.swing_highs(df["high"], p.pivot_left, p.pivot_right)
        df["pivot_low"] = ta.swing_lows(df["low"], p.pivot_left, p.pivot_right)
        return df

    def on_start(self, ctx):
        self.day = None
        self.ph = None   # (price, pivot candle index) of the latest confirmed swing high
        self.pl = None
        self.news = None
        if self.p.news_file:
            path = Path(self.p.news_file)
            path = path if path.is_absolute() else ROOT / path
            ev = pd.read_csv(path)
            tcol = "time" if "time" in ev.columns else ev.columns[0]
            times = pd.to_datetime(ev[tcol], utc=True).dt.tz_localize(None)
            if "currency" in ev.columns:
                times = times[ev["currency"].astype(str).str.upper().isin(["GBP", "USD"]).to_numpy()]
            if "impact" in ev.columns:
                times = times[ev.loc[times.index, "impact"].astype(str).str.lower().str.startswith("high").to_numpy()]
            self.news = np.sort(times.to_numpy(dtype="datetime64[ns]"))

    def _new_day(self, d):
        self.day = d
        self.done = False          # setup finished for the day (traded, rejected or invalidated)
        self.side = None           # "long" / "short" once a sweep has started a setup
        self.swept_high = self.swept_low = False
        self.sweep_idx = None
        self.extreme = None
        self.reclaim_idx = None
        self.checked_anchor = False

    # ------------------------------------------------------------------ logic
    def on_bar(self, bar, ctx):
        try:
            self._step(bar, ctx)
        finally:
            # pivots confirmed on this candle become usable from the NEXT candle on
            if bar.pivot_high == bar.pivot_high:
                self.ph = (bar.pivot_high, bar.i - self.p.pivot_right)
            if bar.pivot_low == bar.pivot_low:
                self.pl = (bar.pivot_low, bar.i - self.p.pivot_right)

    def _end(self, ctx, reason):
        self.done = True
        ctx.count(reason)

    def _step(self, bar, ctx):
        p = self.p
        t = bar.time
        d = t.normalize()
        if d != self.day:
            self._new_day(d)
        open_min = t.hour * 60 + t.minute
        close_min = open_min + p.bar_minutes

        # forced exit: the candle closing at 12:00 UTC (stop/target were checked inside it first)
        if ctx.position is not None:
            if close_min >= p.exit_at:
                ctx.close(reason="time_exit_12utc")
            return
        if self.done or open_min < p.anchor_end or close_min > p.exit_at:
            return

        if not self.checked_anchor:
            self.checked_anchor = True
            n_anchor = (p.anchor_end - p.anchor_start) // p.bar_minutes
            if bar.anchor_bars < n_anchor or not bar.crh > bar.crl:
                self._end(ctx, "day_skipped_incomplete_anchor")
                return
            ctx.count("days_evaluated")
            if self.news is None:
                ctx.count("days_without_news_filter")

        if close_min > p.entry_last_close:
            if self.side is not None:
                self._end(ctx, "invalidated_window_ended")
            else:
                self._end(ctx, "no_sweep_in_window")
            return

        crh, crl = bar.crh, bar.crl
        # --- sweeps and invalidation (evaluated before any entry on this candle)
        if bar.high > crh:
            self.swept_high = True
        if bar.low < crl:
            self.swept_low = True
        if self.swept_high and self.swept_low:
            self._end(ctx, "invalidated_both_sides_swept")
            return
        if self.side is None:
            if self.swept_low:
                self.side, self.sweep_idx, self.extreme = "long", bar.i, bar.low
                ctx.count("setups_long_sweep")
            elif self.swept_high:
                self.side, self.sweep_idx, self.extreme = "short", bar.i, bar.high
                ctx.count("setups_short_sweep")
            else:
                return
        else:
            self.extreme = min(self.extreme, bar.low) if self.side == "long" else max(self.extreme, bar.high)

        long_ = self.side == "long"
        if (long_ and bar.high >= crh) or (not long_ and bar.low <= crl):
            self._end(ctx, "invalidated_opposite_boundary_reached")
            return

        # --- reclaim: candle CLOSE back inside the range
        if self.reclaim_idx is None:
            if (long_ and bar.close > crl) or (not long_ and bar.close < crh):
                self.reclaim_idx = bar.i
            return                      # the MSS candle must be later than the reclaim candle

        # --- market structure shift through the latest confirmed pivot formed after the sweep
        piv = self.ph if long_ else self.pl
        if piv is None or piv[1] < self.sweep_idx:
            return
        level = piv[0]
        if not ((long_ and bar.close > level) or (not long_ and bar.close < level)):
            return

        # --- entry checks at the MSS candle close
        entry = bar.close
        stop = self.extreme - p.stop_buffer if long_ else self.extreme + p.stop_buffer
        target = crh if long_ else crl
        risk = abs(entry - stop)
        reward = (target - entry) if long_ else (entry - target)
        rr = reward / risk if risk > 0 else -1
        if rr < p.min_rr:
            self._end(ctx, "rejected_rr_below_2")
            return
        try:
            spread = bar["spread"]
        except KeyError:
            spread = None
        if spread is None or spread != spread:
            ctx.count("entries_without_spread_data")
        elif spread * p.point / p.pip > p.max_spread_pips:
            self._end(ctx, "rejected_spread_above_1pip")
            return
        if self.news is not None and len(self.news):
            when = np.datetime64(t + pd.Timedelta(minutes=p.bar_minutes), "ns")
            w = np.timedelta64(int(p.news_window_min), "m")
            k = np.searchsorted(self.news, when - w)
            if k < len(self.news) and self.news[k] <= when + w:
                self._end(ctx, "rejected_news_window")
                return
        if long_:
            ctx.buy(stop_loss=stop, take_profit=target, tag="crt_long")
        else:
            ctx.sell(stop_loss=stop, take_profit=target, tag="crt_short")
        self._end(ctx, f"entries_{self.side}")
