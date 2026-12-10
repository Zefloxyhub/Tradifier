"""Performance statistics."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

TRADE_COLUMNS = ["id", "symbol", "direction", "entry_time", "entry_price", "exit_time", "exit_price",
                 "size", "stop_loss", "take_profit", "exit_reason", "entry_type", "gross_pnl",
                 "commission", "friction_cost", "net_pnl", "risk_cash", "r_multiple", "planned_rr",
                 "return_pct", "bars_held", "mfe_r", "mae_r", "partial_exits", "tag"]


def trades_frame(trades) -> pd.DataFrame:
    if not trades:
        return pd.DataFrame(columns=TRADE_COLUMNS)
    df = pd.DataFrame([t.to_dict() for t in trades])[TRADE_COLUMNS]
    return df.sort_values(["exit_time", "entry_time", "id"]).reset_index(drop=True)


def _f(x) -> float:
    """float with inf/nan kept (JSON writer handles them)."""
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


def _streaks(mask: np.ndarray) -> int:
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        best = max(best, cur)
    return best


def trade_stats(tr: pd.DataFrame, zero_tol: float = 1e-9) -> dict:
    n = len(tr)
    out: dict = {"trades": n}
    if n == 0:
        out.update({k: math.nan for k in (
            "win_rate_pct", "loss_rate_pct", "expectancy", "expectancy_r", "profit_factor",
            "avg_rr_planned", "avg_realized_rr", "payoff_ratio")})
        out.update({"wins": 0, "losses": 0, "breakeven": 0, "net_profit": 0.0, "total_r": 0.0})
        return out
    pnl = tr["net_pnl"].to_numpy(float)
    wins = pnl > zero_tol
    losses = pnl < -zero_tol
    r = tr["r_multiple"].to_numpy(float)
    rv = r[~np.isnan(r)]
    gross_profit = pnl[wins].sum()
    gross_loss = pnl[losses].sum()
    avg_win = pnl[wins].mean() if wins.any() else 0.0
    avg_loss = pnl[losses].mean() if losses.any() else 0.0
    win_rate = wins.mean()
    loss_rate = losses.mean()
    r_wins = r[(~np.isnan(r)) & wins]
    r_losses = r[(~np.isnan(r)) & losses]
    avg_win_r = r_wins.mean() if len(r_wins) else math.nan
    avg_loss_r = r_losses.mean() if len(r_losses) else math.nan
    payoff = avg_win / abs(avg_loss) if avg_loss else math.inf if avg_win else math.nan
    std_r = rv.std(ddof=1) if len(rv) > 1 else math.nan
    sqn = math.sqrt(min(len(rv), 100)) * rv.mean() / std_r if len(rv) > 1 and std_r > 0 else math.nan
    kelly = win_rate - (1 - win_rate) / payoff if payoff and payoff not in (math.inf,) and not math.isnan(payoff) else math.nan
    out.update({
        "wins": int(wins.sum()),
        "losses": int(losses.sum()),
        "breakeven": int(n - wins.sum() - losses.sum()),
        "win_rate_pct": win_rate * 100,
        "loss_rate_pct": loss_rate * 100,
        "net_profit": float(pnl.sum()),
        "gross_profit": float(gross_profit),
        "gross_loss": float(gross_loss),
        "profit_factor": gross_profit / abs(gross_loss) if gross_loss else (math.inf if gross_profit else math.nan),
        "expectancy": float(pnl.mean()),
        "expectancy_r": float(rv.mean()) if len(rv) else math.nan,
        "total_r": float(rv.sum()) if len(rv) else math.nan,
        "std_r": _f(std_r),
        "sqn": _f(sqn),
        "avg_win": float(avg_win),
        "avg_loss": float(avg_loss),
        "avg_win_r": _f(avg_win_r),
        "avg_loss_r": _f(avg_loss_r),
        "payoff_ratio": _f(payoff),
        "avg_realized_rr": _f(avg_win_r / abs(avg_loss_r)) if avg_loss_r and not math.isnan(avg_loss_r) else math.nan,
        "avg_rr_planned": _f(np.nanmean(tr["planned_rr"])) if tr["planned_rr"].notna().any() else math.nan,
        "breakeven_win_rate_pct": _f(100 / (1 + payoff)) if payoff and not math.isnan(payoff) and payoff != math.inf else math.nan,
        "kelly_pct": _f(kelly * 100),
        "largest_win": float(pnl.max()),
        "largest_loss": float(pnl.min()),
        "largest_win_r": _f(np.nanmax(r)) if len(rv) else math.nan,
        "largest_loss_r": _f(np.nanmin(r)) if len(rv) else math.nan,
        "max_consecutive_wins": _streaks(wins),
        "max_consecutive_losses": _streaks(losses),
        "avg_bars_held": float(tr["bars_held"].mean()),
        "avg_mfe_r": _f(tr["mfe_r"].mean()),
        "avg_mae_r": _f(tr["mae_r"].mean()),
        "total_commission": float(tr["commission"].sum()),
        "total_friction_cost": float(tr["friction_cost"].sum()),
        "long_trades": int((tr["direction"] == "long").sum()),
        "short_trades": int((tr["direction"] == "short").sum()),
    })
    for col, key in (("stop_pips", "avg_stop_pips"), ("target_pips", "avg_target_pips")):
        if col in tr and tr[col].notna().any():
            out[key] = float(tr[col].mean())
    hold = (pd.to_datetime(tr["exit_time"]) - pd.to_datetime(tr["entry_time"]))
    out["avg_holding_time"] = str(hold.mean().round("s")) if n else ""
    return out


def drawdown(equity: pd.Series) -> pd.DataFrame:
    peak = equity.cummax()
    dd = equity - peak
    return pd.DataFrame({"equity": equity, "peak": peak, "dd": dd, "dd_pct": dd / peak * 100})


def equity_stats(eq: pd.DataFrame, capital: float) -> dict:
    e = eq["equity"]
    final = float(e.iloc[-1])
    dd = drawdown(e)
    max_dd = float(dd["dd"].min())
    max_dd_pct = float(dd["dd_pct"].min())
    # longest time below a previous peak
    underwater = dd["dd"] < -1e-9
    longest = pd.Timedelta(0)
    longest_bars = 0
    start = None
    start_i = 0
    idx = e.index
    for k, flag in enumerate(underwater.to_numpy()):
        if flag and start is None:
            start, start_i = idx[k], k
        elif not flag and start is not None:
            if idx[k] - start > longest:
                longest, longest_bars = idx[k] - start, k - start_i
            start = None
    if start is not None and idx[-1] - start > longest:
        longest, longest_bars = idx[-1] - start, len(idx) - 1 - start_i
    years = (idx[-1] - idx[0]).total_seconds() / (365.25 * 86400)
    total_ret = final / capital - 1
    cagr = (final / capital) ** (1 / years) - 1 if years > 0 and final > 0 else math.nan
    # risk-adjusted returns from daily equity
    daily = e.resample("1D").last().dropna()
    rets = daily.pct_change().dropna()
    per_year = len(daily) / years if years > 0 else 252
    sharpe = sortino = math.nan
    if len(rets) > 2 and rets.std() > 0:
        sharpe = rets.mean() / rets.std() * math.sqrt(per_year)
        downside = np.sqrt((np.minimum(rets, 0) ** 2).mean())
        sortino = rets.mean() / downside * math.sqrt(per_year) if downside > 0 else math.nan
    net = final - capital
    return {
        "start": str(idx[0]),
        "end": str(idx[-1]),
        "years": years,
        "bars": len(e),
        "initial_capital": capital,
        "final_equity": final,
        "net_profit_equity": net,
        "total_return_pct": total_ret * 100,
        "cagr_pct": _f(cagr * 100),
        "max_drawdown": max_dd,
        "max_drawdown_pct": max_dd_pct,
        "longest_drawdown": str(longest),
        "longest_drawdown_bars": int(longest_bars),
        "recovery_factor": _f(net / abs(max_dd)) if max_dd < 0 else math.nan,
        "calmar": _f(cagr * 100 / abs(max_dd_pct)) if max_dd_pct < 0 and not math.isnan(cagr) else math.nan,
        "sharpe": _f(sharpe),
        "sortino": _f(sortino),
        "exposure_pct": float(eq["in_position"].mean() * 100) if "in_position" in eq else math.nan,
    }


def period_returns(eq: pd.DataFrame, capital: float, freq: str) -> pd.Series:
    e = eq["equity"].resample(freq).last().dropna()
    prev = e.shift(1)
    prev.iloc[0] = capital
    return (e / prev - 1) * 100


def monthly_table(eq: pd.DataFrame, capital: float) -> pd.DataFrame:
    m = period_returns(eq, capital, "ME")
    tbl = pd.DataFrame({"year": m.index.year, "month": m.index.month, "ret": m.to_numpy()})
    pivot = tbl.pivot(index="year", columns="month", values="ret")
    pivot.columns = [pd.Timestamp(2000, c, 1).strftime("%b") for c in pivot.columns]
    yearly = period_returns(eq, capital, "YE")
    pivot["Total"] = yearly.to_numpy()[: len(pivot)]
    return pivot


def breakdown(tr: pd.DataFrame, by: str) -> pd.DataFrame:
    if tr.empty:
        return pd.DataFrame()
    rows = []
    for key, g in tr.groupby(by):
        s = trade_stats(g)
        rows.append({by: key, "trades": s["trades"], "win_rate_pct": s["win_rate_pct"],
                     "net_profit": s["net_profit"], "profit_factor": s["profit_factor"],
                     "expectancy_r": s["expectancy_r"], "total_r": s["total_r"]})
    return pd.DataFrame(rows)


def period_table(tr: pd.DataFrame, freq: str = "QE") -> pd.DataFrame:
    """Trade stats per calendar period (by exit time): each period is unseen by the others,
    so with fixed rules this is the walk-forward view of consistency."""
    if tr.empty:
        return pd.DataFrame()
    t = tr.copy()
    t["_p"] = pd.to_datetime(t["exit_time"]).dt.to_period(freq.replace("E", ""))
    rows = []
    for p, g in t.groupby("_p"):
        s = trade_stats(g)
        rows.append({"period": str(p), "trades": s["trades"], "win_rate_pct": s["win_rate_pct"],
                     "profit_factor": s["profit_factor"], "expectancy_r": s["expectancy_r"],
                     "total_r": s["total_r"], "net_profit": s["net_profit"]})
    return pd.DataFrame(rows)


def split_stats(tr: pd.DataFrame, start, end, oos_fraction: float) -> dict:
    """In-sample vs out-of-sample (by entry time) trade stats."""
    if not oos_fraction or oos_fraction <= 0 or tr.empty:
        return {}
    cut = pd.Timestamp(start) + (pd.Timestamp(end) - pd.Timestamp(start)) * (1 - oos_fraction)
    et = pd.to_datetime(tr["entry_time"])
    keys = ["trades", "win_rate_pct", "profit_factor", "expectancy_r", "total_r", "net_profit"]
    ins = trade_stats(tr[et < cut])
    oos = trade_stats(tr[et >= cut])
    return {"cut": str(cut), "in_sample": {k: ins.get(k) for k in keys},
            "out_of_sample": {k: oos.get(k) for k in keys}}


def monte_carlo(tr: pd.DataFrame, cfg: dict, runs: int, seed: int) -> dict:
    """Bootstrap the trade sequence to see how bad drawdowns/outcomes could plausibly be."""
    if len(tr) < 5 or runs <= 0:
        return {}
    rng = np.random.default_rng(seed)
    n = len(tr)
    capital = float(cfg["capital"])
    r = tr["r_multiple"].to_numpy(float)
    use_r = cfg["sizing"]["mode"] == "risk_percent" and not np.isnan(r).any()
    if use_r:
        risk = float(cfg["sizing"]["value"]) / 100
        steps = 1 + r * risk
    pnl = tr["net_pnl"].to_numpy(float)
    finals = np.empty(runs)
    dds = np.empty(runs)
    losing_streak = np.empty(runs)
    for k in range(runs):
        idx = rng.integers(0, n, n)
        if use_r:
            curve = capital * np.cumprod(steps[idx])
        else:
            curve = capital + np.cumsum(pnl[idx])
        curve = np.concatenate([[capital], curve])
        peak = np.maximum.accumulate(curve)
        dds[k] = ((curve - peak) / peak).min() * 100
        finals[k] = curve[-1]
        losing_streak[k] = _streaks(pnl[idx] < 0)
    return {
        "runs": runs,
        "method": "compounded R at configured risk %" if use_r else "additive trade PnL",
        "median_return_pct": float(np.median(finals / capital - 1) * 100),
        "p5_return_pct": float(np.percentile(finals / capital - 1, 5) * 100),
        "p95_return_pct": float(np.percentile(finals / capital - 1, 95) * 100),
        "median_max_dd_pct": float(np.median(dds)),
        "p95_max_dd_pct": float(np.percentile(dds, 5)),
        "worst_max_dd_pct": float(dds.min()),
        "prob_loss_pct": float((finals < capital).mean() * 100),
        "p95_losing_streak": float(np.percentile(losing_streak, 95)),
    }


def verdict(m: dict, criteria: dict) -> dict:
    checks = []

    def add(name, ok, actual, need):
        checks.append({"check": name, "passed": bool(ok), "actual": actual, "required": need})

    def ok_num(x):
        return x is not None and not (isinstance(x, float) and math.isnan(x))

    c = criteria
    if c.get("min_trades") is not None:
        add("trades", m.get("trades", 0) >= c["min_trades"], m.get("trades", 0), f">= {c['min_trades']}")
    if c.get("min_profit_factor") is not None:
        pf = m.get("profit_factor")
        add("profit_factor", ok_num(pf) and pf >= c["min_profit_factor"], pf, f">= {c['min_profit_factor']}")
    if c.get("min_expectancy_r") is not None:
        er = m.get("expectancy_r")
        add("expectancy_r", ok_num(er) and er >= c["min_expectancy_r"], er, f">= {c['min_expectancy_r']}")
    if c.get("max_drawdown_pct") is not None:
        dd = m.get("max_drawdown_pct")
        add("max_drawdown_pct", ok_num(dd) and abs(dd) <= c["max_drawdown_pct"], dd, f"<= {c['max_drawdown_pct']}%")
    if c.get("min_oos_expectancy_r") is not None and m.get("oos_expectancy_r") is not None:
        oe = m.get("oos_expectancy_r")
        add("out_of_sample_expectancy_r", ok_num(oe) and oe >= c["min_oos_expectancy_r"], oe,
            f">= {c['min_oos_expectancy_r']}")
    add("net_profit", m.get("net_profit", 0) > 0, m.get("net_profit", 0), "> 0")
    passed = all(ch["passed"] for ch in checks)
    return {"passed": passed, "label": "PROFITABLE (passes all criteria)" if passed else "NOT PROVEN (fails criteria)",
            "checks": checks}
