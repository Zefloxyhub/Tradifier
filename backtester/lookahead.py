"""Look-ahead (future data leak) detection for Strategy.prepare().

Idea: a causal indicator's value at bar t must be identical whether it is computed on the full
history or on history truncated at t. We recompute prepare() on truncated copies at sampled bars
and compare. Any column that differs is using future data (e.g. shift(-1), centered windows,
normalising by full-series statistics, un-shifted higher-timeframe resamples).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _equal(a, b) -> bool:
    if isinstance(a, (float, np.floating)) or isinstance(b, (float, np.floating)):
        try:
            fa, fb = float(a), float(b)
        except (TypeError, ValueError):
            return a == b
        if np.isnan(fa) and np.isnan(fb):
            return True
        return bool(np.isclose(fa, fb, rtol=1e-7, atol=1e-10))
    if pd.isna(a) and pd.isna(b):
        return True
    return bool(a == b)


def check_lookahead(make_strategy, df: pd.DataFrame, samples: int = 25, seed: int = 42) -> dict:
    base = df[["open", "high", "low", "close", "volume"]]
    full = make_strategy().prepare(base.copy())
    cols = list(full.columns)
    n = len(base)
    if n < 10:
        return {"passed": True, "checked_bars": 0, "leaky_columns": {}, "note": "too little data"}
    lo = min(max(20, n // 10), n - 2)
    cuts = np.unique(np.linspace(lo, n - 2, num=min(samples, n - 1 - lo)).astype(int))
    rng = np.random.default_rng(seed)
    extra = rng.integers(lo, n - 1, size=min(5, len(cuts)))
    cuts = np.unique(np.concatenate([cuts, extra]))
    leaky: dict[str, str] = {}
    for cut in cuts:
        part = make_strategy().prepare(base.iloc[: cut + 1].copy())
        last = part.iloc[-1]
        ref = full.iloc[cut]
        for c in cols:
            if c in leaky:
                continue
            if c not in part.columns:
                leaky[c] = f"column missing when data is truncated at {full.index[cut]}"
                continue
            if not _equal(last[c], ref[c]):
                leaky[c] = (f"at {full.index[cut]}: value with full data = {ref[c]!r}, "
                            f"with data only up to that bar = {last[c]!r}")
    return {"passed": not leaky, "checked_bars": int(len(cuts)), "leaky_columns": leaky}
