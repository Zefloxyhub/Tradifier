"""Price data loading.

Accepts almost any OHLC(V) CSV: TradingView exports, MetaTrader 4/5 exports (with or without
header, `<DATE>` `<TIME>` style columns, tab separated), Binance/crypto exports with epoch
timestamps, Yahoo-style `Date,Open,High,Low,Close,Adj Close,Volume`, and separate date + time
columns. Data is normalised to a DatetimeIndex (naive UTC) with columns
open, high, low, close, volume, then validated.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

ALIASES = {
    "time": ["time", "timestamp", "datetime", "date_time", "open_time", "opentime", "gmt_time",
             "local_time", "time_utc", "utc", "date"],
    "open": ["open", "o", "open_price", "openprice", "first"],
    "high": ["high", "h", "high_price", "highprice", "max"],
    "low": ["low", "l", "low_price", "lowprice", "min"],
    "close": ["close", "c", "close_price", "closeprice", "last", "price"],
    "volume": ["volume", "vol", "v", "tickvol", "tick_volume", "tickvolume", "real_volume",
               "base_volume", "volume_from"],
}


@dataclass
class Dataset:
    df: pd.DataFrame
    symbol: str
    path: str
    timeframe: str
    warnings: list[str] = field(default_factory=list)

    @property
    def start(self):
        return self.df.index[0]

    @property
    def end(self):
        return self.df.index[-1]


def _norm(name: str) -> str:
    name = str(name).strip().strip("<>").strip().lower()
    return re.sub(r"[\s\-/.]+", "_", name)


def _sniff_sep(first_line: str) -> str:
    counts = {sep: first_line.count(sep) for sep in [",", "\t", ";", "|"]}
    sep, n = max(counts.items(), key=lambda kv: kv[1])
    if n == 0:
        return r"\s+"
    return sep


def _looks_like_header(fields: list[str]) -> bool:
    # A header has at least one field containing letters that is not a date/number.
    for f in fields:
        f = f.strip().strip('"')
        if re.search(r"[A-Za-z_<>]", f) and not re.fullmatch(r"[\d\-/.:TZ+ ]+", f):
            return True
    return False


def _parse_time(series: pd.Series, dayfirst: bool) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        values = series.astype("float64")
        mx = np.nanmax(values.to_numpy())
        unit = "ns" if mx > 1e17 else "us" if mx > 1e14 else "ms" if mx > 1e11 else "s"
        out = pd.to_datetime(values.astype("int64"), unit=unit, utc=True)
    else:
        text = series.astype(str).str.strip()
        try:
            out = pd.to_datetime(text, dayfirst=dayfirst, utc=True)
        except (ValueError, TypeError):
            out = pd.to_datetime(text, dayfirst=dayfirst, utc=True, format="mixed")
    return out.dt.tz_convert("UTC").dt.tz_localize(None)


def infer_timeframe(index: pd.DatetimeIndex) -> str:
    if len(index) < 3:
        return "unknown"
    delta = pd.Series(index).diff().dropna().median()
    secs = int(delta.total_seconds())
    if secs <= 0:
        return "unknown"
    for unit, size in (("W", 604800), ("D", 86400), ("h", 3600), ("min", 60), ("s", 1)):
        if secs % size == 0 and secs >= size:
            n = secs // size
            label = {"W": "w", "D": "d", "h": "h", "min": "m", "s": "s"}[unit]
            return f"{n}{label}"
    return f"{secs}s"


def load_csv(path: str | Path, symbol: str | None = None, dayfirst: bool = False) -> Dataset:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    warnings: list[str] = []

    if path.suffix.lower() == ".parquet":
        raw = pd.read_parquet(path)
        if isinstance(raw.index, pd.DatetimeIndex):
            raw = raw.reset_index()
    else:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
            first = fh.readline()
        sep = _sniff_sep(first)
        fields = re.split(sep, first.strip()) if sep == r"\s+" else first.strip().split(sep)
        has_header = _looks_like_header(fields)
        raw = pd.read_csv(path, sep=sep, header=0 if has_header else None,
                          engine="python" if sep == r"\s+" else "c", encoding="utf-8-sig")
        if not has_header:
            n = raw.shape[1]
            names = {
                5: ["time", "open", "high", "low", "close"],
                6: ["time", "open", "high", "low", "close", "volume"],
                7: ["date", "time", "open", "high", "low", "close", "volume"],
                8: ["date", "time", "open", "high", "low", "close", "volume", "spread"],
                9: ["date", "time", "open", "high", "low", "close", "volume", "real_volume", "spread"],
            }.get(n)
            if names is None:
                raise ValueError(f"{path}: no header and {n} columns; cannot guess layout. Add a header row.")
            raw.columns = names
            warnings.append(f"No header row: assumed columns {names}")

    raw.columns = [_norm(c) for c in raw.columns]
    cols = list(raw.columns)

    def find(key):
        for alias in ALIASES[key]:
            if alias in cols:
                return alias
        return None

    # time: separate date + time columns (MetaTrader) or a single column
    if "date" in cols and "time" in cols:
        tseries = raw["date"].astype(str).str.strip() + " " + raw["time"].astype(str).str.strip()
    else:
        tcol = find("time") or cols[0]
        tseries = raw[tcol]
    out = pd.DataFrame(index=pd.DatetimeIndex(_parse_time(tseries, dayfirst), name="time"))

    for key in ("open", "high", "low", "close"):
        c = find(key)
        if c is None:
            raise ValueError(f"{path}: could not find a '{key}' column in {cols}")
        out[key] = pd.to_numeric(raw[c], errors="coerce").to_numpy()
    # volume: prefer the first volume-like column that actually has data (MT5 <VOL> is often all 0)
    vol = None
    for alias in ALIASES["volume"]:
        if alias in cols:
            v = pd.to_numeric(raw[alias], errors="coerce").fillna(0)
            if vol is None or (not (vol != 0).any() and (v != 0).any()):
                vol = v
    out["volume"] = vol.to_numpy() if vol is not None else 0.0
    # any other numeric columns (e.g. MT5 "spread" in points) are passed through to strategies
    used = {find(k) for k in ("open", "high", "low", "close")} | set(ALIASES["volume"]) | set(ALIASES["time"])
    for c in cols:
        if c not in used and c not in out.columns and pd.api.types.is_numeric_dtype(raw[c]):
            out[c] = raw[c].to_numpy(dtype="float64")

    out, more = validate(out)
    warnings.extend(more)
    sym = symbol or re.split(r"[_\-. ]", path.stem)[0].upper()
    return Dataset(out, sym, str(path), infer_timeframe(out.index), warnings)


def validate(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    warnings = []
    n0 = len(df)
    bad_time = df.index.isna()
    if bad_time.any():
        warnings.append(f"Dropped {int(bad_time.sum())} rows with unparseable timestamps")
        df = df[~bad_time]
    nan_rows = df[["open", "high", "low", "close"]].isna().any(axis=1)
    if nan_rows.any():
        warnings.append(f"Dropped {int(nan_rows.sum())} rows with missing prices")
        df = df[~nan_rows]
    if not df.index.is_monotonic_increasing:
        warnings.append("Rows were not in time order: sorted ascending")
        df = df.sort_index(kind="mergesort")
    dup = df.index.duplicated(keep="last")
    if dup.any():
        warnings.append(f"Dropped {int(dup.sum())} duplicate timestamps (kept last)")
        df = df[~dup]
    nonpos = (df[["open", "high", "low", "close"]] <= 0).any(axis=1)
    if nonpos.any():
        warnings.append(f"{int(nonpos.sum())} rows have zero/negative prices (kept; check the data)")
    hi = df[["open", "high", "low", "close"]].max(axis=1)
    lo = df[["open", "high", "low", "close"]].min(axis=1)
    broken = (df["high"] < hi) | (df["low"] > lo)
    if broken.any():
        warnings.append(f"Fixed {int(broken.sum())} bars where high/low did not contain open/close")
        df = df.copy()
        df["high"] = hi
        df["low"] = lo
    if len(df) < 2:
        raise ValueError(f"Not enough valid rows ({len(df)} of {n0})")
    # gaps much larger than the usual bar spacing (weekends are normal for FX/stocks)
    diffs = pd.Series(df.index).diff().dropna()
    if len(diffs) > 10:
        med = diffs.median()
        big = diffs[diffs > med * 20]
        if len(big) > 0:
            warnings.append(f"{len(big)} gaps longer than 20x the normal bar spacing (largest {big.max()})")
    return df.astype({"open": "float64", "high": "float64", "low": "float64",
                      "close": "float64", "volume": "float64"}), warnings


def resolve_data_entries(cfg: dict, root: Path) -> list[dict]:
    """Expand config `data:` entries (strings, mappings, glob patterns) into mappings with paths."""
    entries = []
    for item in cfg.get("data") or []:
        entry = {"path": item} if isinstance(item, str) else dict(item)
        p = entry["path"]
        full = Path(p) if Path(p).is_absolute() else root / p
        if any(ch in str(p) for ch in "*?["):
            matches = sorted(full.parent.glob(full.name))
            if not matches:
                raise FileNotFoundError(f"No data files match {p}")
            for m in matches:
                e = dict(entry, path=str(m))
                e.pop("symbol", None)
                entries.append(e)
        else:
            entry["path"] = str(full)
            entries.append(entry)
    if not entries:
        raise ValueError("No data configured. Add `data:` to the strategy's config.yaml or pass --data.")
    return entries


def slice_dates(df: pd.DataFrame, start, end) -> pd.DataFrame:
    if start:
        df = df[df.index >= pd.Timestamp(start)]
    if end:
        df = df[df.index <= pd.Timestamp(end)]
    if len(df) < 2:
        raise ValueError(f"No data left after applying start={start} end={end}")
    return df


def generate_synthetic(n: int, freq: str, start: str = "2020-01-01", seed: int = 7,
                       price: float = 100.0) -> pd.DataFrame:
    """Random-walk OHLCV with volatility and drift regimes. FOR TESTING ONLY — not real market data."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq=freq)
    regime_len = max(n // 12, 10)
    drift = np.repeat(rng.normal(0, 0.0006, n // regime_len + 1), regime_len)[:n]
    vol = np.repeat(rng.uniform(0.004, 0.012, n // regime_len + 1), regime_len)[:n]
    rets = drift + vol * rng.standard_t(5, n) / np.sqrt(5 / 3)
    close = price * np.exp(np.cumsum(rets))
    open_ = np.empty(n)
    open_[0] = price
    open_[1:] = close[:-1] * np.exp(rng.normal(0, 0.0005, n - 1))
    wick = np.abs(rng.normal(0, 1, (n, 2))) * vol[:, None] * close[:, None] * 0.6
    high = np.maximum(open_, close) + wick[:, 0]
    low = np.minimum(open_, close) - wick[:, 1]
    volume = rng.integers(100, 5000, n).astype(float)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume},
                        index=pd.DatetimeIndex(idx, name="time")).round(5)
