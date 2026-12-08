"""Look-ahead-safe indicators. Every value at row t uses only rows <= t.

Use these inside Strategy.prepare(). All functions take/return pandas Series or DataFrames
aligned to the input index.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n, min_periods=n).mean()


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def rma(s: pd.Series, n: int) -> pd.Series:
    """Wilder's moving average (used by RSI / ATR / ADX)."""
    return s.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def wma(s: pd.Series, n: int) -> pd.Series:
    w = np.arange(1, n + 1, dtype=float)
    return s.rolling(n, min_periods=n).apply(lambda x: np.dot(x, w) / w.sum(), raw=True)


def true_range(df: pd.DataFrame) -> pd.Series:
    prev = df["close"].shift(1)
    return pd.concat([df["high"] - df["low"], (df["high"] - prev).abs(), (df["low"] - prev).abs()],
                     axis=1).max(axis=1)


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    return rma(true_range(df), n)


def rsi(s: pd.Series, n: int = 14) -> pd.Series:
    delta = s.diff()
    up = rma(delta.clip(lower=0), n)
    down = rma(-delta.clip(upper=0), n)
    rs = up / down
    out = 100 - 100 / (1 + rs)
    return out.where(down != 0, 100.0).where(up.notna())


def bollinger(s: pd.Series, n: int = 20, k: float = 2.0) -> pd.DataFrame:
    mid = sma(s, n)
    sd = s.rolling(n, min_periods=n).std(ddof=0)
    return pd.DataFrame({"bb_mid": mid, "bb_upper": mid + k * sd, "bb_lower": mid - k * sd})


def macd(s: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    line = ema(s, fast) - ema(s, slow)
    sig = line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    return pd.DataFrame({"macd": line, "macd_signal": sig, "macd_hist": line - sig})


def stochastic(df: pd.DataFrame, k: int = 14, d: int = 3) -> pd.DataFrame:
    ll = df["low"].rolling(k, min_periods=k).min()
    hh = df["high"].rolling(k, min_periods=k).max()
    pk = 100 * (df["close"] - ll) / (hh - ll)
    return pd.DataFrame({"stoch_k": pk, "stoch_d": pk.rolling(d, min_periods=d).mean()})


def adx(df: pd.DataFrame, n: int = 14) -> pd.DataFrame:
    up = df["high"].diff()
    down = -df["low"].diff()
    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=df.index)
    tr = rma(true_range(df), n)
    plus_di = 100 * rma(plus_dm, n) / tr
    minus_di = 100 * rma(minus_dm, n) / tr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
    return pd.DataFrame({"plus_di": plus_di, "minus_di": minus_di, "adx": rma(dx, n)})


def highest(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n, min_periods=n).max()


def lowest(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n, min_periods=n).min()


def donchian(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """Channel of the PREVIOUS n bars (excludes the current bar, so a breakout can be tested)."""
    return pd.DataFrame({"dc_upper": df["high"].rolling(n, min_periods=n).max().shift(1),
                         "dc_lower": df["low"].rolling(n, min_periods=n).min().shift(1)})


def crossover(a: pd.Series, b) -> pd.Series:
    """True on the bar where a crosses above b."""
    b = b if isinstance(b, pd.Series) else pd.Series(b, index=a.index)
    return (a > b) & (a.shift(1) <= b.shift(1))


def crossunder(a: pd.Series, b) -> pd.Series:
    b = b if isinstance(b, pd.Series) else pd.Series(b, index=a.index)
    return (a < b) & (a.shift(1) >= b.shift(1))


def swing_highs(high: pd.Series, left: int = 2, right: int = 2) -> pd.Series:
    """Confirmed swing-high price, reported on the bar where it becomes KNOWN (right bars later),
    NaN elsewhere. Using the pivot's own bar would be look-ahead."""
    win = left + right + 1
    is_pivot = high.rolling(win, min_periods=win).apply(
        lambda x: float(x[left] == x.max() and (x[left] > np.delete(x, left)).all()), raw=True)
    pivot_val = high.shift(right)
    return pivot_val.where(is_pivot == 1.0)


def swing_lows(low: pd.Series, left: int = 2, right: int = 2) -> pd.Series:
    win = left + right + 1
    is_pivot = low.rolling(win, min_periods=win).apply(
        lambda x: float(x[left] == x.min() and (x[left] < np.delete(x, left)).all()), raw=True)
    pivot_val = low.shift(right)
    return pivot_val.where(is_pivot == 1.0)


def session_vwap(df: pd.DataFrame, freq: str = "D") -> pd.Series:
    """VWAP reset every `freq` period (default daily)."""
    typical = (df["high"] + df["low"] + df["close"]) / 3
    vol = df["volume"].replace(0, np.nan).fillna(1.0)
    key = df.index.floor(freq)
    pv = (typical * vol).groupby(key).cumsum()
    return pv / vol.groupby(key).cumsum()


def higher_timeframe(df: pd.DataFrame, rule: str, func=None, prefix: str = "htf_") -> pd.DataFrame:
    """Build higher-timeframe bars and indicators WITHOUT look-ahead.

    rule : pandas offset like "4h", "1D", "W" (week starting Monday), "MS" (month).
    func : optional function(htf_ohlc_df) -> DataFrame/Series of indicator columns.
    Each HTF value becomes visible on the first lower-timeframe bar that closes at or after the
    HTF bar's close. Returns columns prefixed with `prefix`, aligned to df.index.
    """
    if rule.upper() in ("W", "1W"):
        rule = "W-MON"
    offset = pd.tseries.frequencies.to_offset(rule)
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    htf = df[list(agg)].resample(rule, label="left", closed="left").agg(agg).dropna(subset=["close"])
    cols = htf.copy()
    if func is not None:
        extra = func(htf)
        if isinstance(extra, pd.Series):
            extra = extra.to_frame(extra.name or "value")
        cols = pd.concat([cols, extra], axis=1)
    cols.columns = [f"{prefix}{c}" for c in cols.columns]
    # time at which each HTF bar is complete
    cols["_avail"] = htf.index + offset
    # time at which each LTF bar is complete
    ltf_step = pd.Series(df.index).diff().median()
    ltf_close = pd.DataFrame({"_t": df.index + ltf_step}, index=df.index)
    merged = pd.merge_asof(ltf_close.reset_index(), cols.sort_values("_avail"),
                           left_on="_t", right_on="_avail", direction="backward")
    merged.index = df.index
    return merged.drop(columns=["_t", "_avail", df.index.name or "index"], errors="ignore")
