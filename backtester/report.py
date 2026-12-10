"""Write backtest results: report.md, metrics.json, trades.csv, equity.csv, equity.svg, events.csv."""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from .metrics import drawdown
from .runner import Backtest, append_history


def fmt(x, kind: str = "num", nd: int = 2) -> str:
    if x is None:
        return "–"
    if isinstance(x, str):
        return x
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return str(x)
    if math.isnan(xf):
        return "–"
    if math.isinf(xf):
        return "∞"
    if kind == "pct":
        return f"{xf:,.{nd}f}%"
    if kind == "money":
        return f"{xf:,.{nd}f}"
    if kind == "r":
        return f"{xf:+.{nd}f}R"
    if kind == "int":
        return f"{int(round(xf)):,}"
    return f"{xf:,.{nd}f}"


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp, pd.Timedelta)):
        return str(o)
    if isinstance(o, Path):
        return str(o)
    return str(o)


def _clean(o):
    """Replace NaN/inf with None/strings so the JSON is strictly valid."""
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (float, np.floating)):
        f = float(o)
        if math.isnan(f):
            return None
        if math.isinf(f):
            return "inf" if f > 0 else "-inf"
        return f
    return o


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(_clean(json.loads(json.dumps(obj, default=_json_default))), indent=2))


def md_table(df: pd.DataFrame, formats: dict | None = None, index: bool = False) -> str:
    if df is None or df.empty:
        return "_none_\n"
    formats = formats or {}
    d = df.reset_index() if index else df
    cols = list(d.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for _, row in d.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            cells.append(fmt(v, formats.get(c, "num")) if not isinstance(v, str) else v)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def equity_svg(eq: pd.Series, title: str, width: int = 960, height: int = 460) -> str:
    e = eq.dropna()
    dd = drawdown(e)["dd_pct"]
    true_min_dd = float(dd.min())
    if len(e) > 1500:
        # keep each chunk's extreme points so peaks and troughs survive the downsampling
        step = int(math.ceil(len(e) / 1500))
        groups = np.arange(len(e)) // step
        keep = set(e.groupby(groups).idxmax()) | set(e.groupby(groups).idxmin()) | set(dd.groupby(groups).idxmin())
        keep |= {e.index[0], e.index[-1]}
        sel = e.index.isin(list(keep))
        e, dd = e[sel], dd[sel]
    pad_l, pad_r, pad_t = 80, 20, 36
    eq_h, gap, dd_h = 270, 40, 90
    w = width - pad_l - pad_r
    x = np.linspace(0, w, len(e)) + pad_l
    lo, hi = float(e.min()), float(e.max())
    if hi == lo:
        hi = lo + 1
    y = pad_t + eq_h - (e.to_numpy() - lo) / (hi - lo) * eq_h
    dmin = min(true_min_dd, -0.01)
    dd_top = pad_t + eq_h + gap
    yd = dd_top + (dd.to_numpy() / dmin) * dd_h
    pts = " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(x, y))
    dpts = f"{pad_l:.1f},{dd_top:.1f} " + " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(x, yd)) + \
        f" {x[-1]:.1f},{dd_top:.1f}"
    start_eq = float(e.iloc[0])
    y0 = pad_t + eq_h - (start_eq - lo) / (hi - lo) * eq_h
    t0, t1 = str(e.index[0])[:10], str(e.index[-1])[:10]
    color = "#1a7f37" if e.iloc[-1] >= start_eq else "#cf222e"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="Helvetica,Arial,sans-serif" font-size="12">
<rect width="100%" height="100%" fill="#ffffff"/>
<text x="{pad_l}" y="22" font-size="15" font-weight="bold" fill="#24292f">{title}</text>
<line x1="{pad_l}" y1="{y0:.1f}" x2="{pad_l + w}" y2="{y0:.1f}" stroke="#8c959f" stroke-dasharray="4 4"/>
<polyline fill="none" stroke="{color}" stroke-width="1.6" points="{pts}"/>
<text x="{pad_l - 6}" y="{pad_t + 4}" text-anchor="end" fill="#57606a">{hi:,.0f}</text>
<text x="{pad_l - 6}" y="{pad_t + eq_h}" text-anchor="end" fill="#57606a">{lo:,.0f}</text>
<text x="{pad_l - 6}" y="{y0 + 4:.1f}" text-anchor="end" fill="#57606a">{start_eq:,.0f}</text>
<text x="{pad_l}" y="{dd_top - 8}" fill="#24292f" font-weight="bold">Drawdown %</text>
<polygon fill="#cf222e" fill-opacity="0.35" stroke="#cf222e" stroke-width="0.8" points="{dpts}"/>
<text x="{pad_l - 6}" y="{dd_top + 4}" text-anchor="end" fill="#57606a">0%</text>
<text x="{pad_l - 6}" y="{dd_top + dd_h}" text-anchor="end" fill="#57606a">{dmin:.1f}%</text>
<text x="{pad_l}" y="{height - 8}" fill="#57606a">{t0}</text>
<text x="{pad_l + w}" y="{height - 8}" text-anchor="end" fill="#57606a">{t1}</text>
</svg>
"""


SUMMARY_ROWS = [
    ("Net profit", "net_profit", "money"), ("Total return", "total_return_pct", "pct"),
    ("CAGR", "cagr_pct", "pct"), ("Number of trades", "trades", "int"),
    ("Win rate", "win_rate_pct", "pct"), ("Expectancy per trade (R)", "expectancy_r", "r"),
    ("Expectancy per trade (cash)", "expectancy", "money"), ("Profit factor", "profit_factor", "num"),
    ("Average planned R:R", "avg_rr_planned", "num"), ("Average realized R:R (avg win R / avg loss R)", "avg_realized_rr", "num"),
    ("Max drawdown", "max_drawdown_pct", "pct"), ("Sharpe (daily, annualised)", "sharpe", "num"),
]

DETAIL_ROWS = [
    ("Wins / losses / breakeven", None, None),
    ("Loss rate", "loss_rate_pct", "pct"),
    ("Break-even win rate for this payoff", "breakeven_win_rate_pct", "pct"),
    ("Total R", "total_r", "r"), ("Std dev of R", "std_r", "num"),
    ("SQN (N capped at 100)", "sqn", "num"), ("Kelly fraction", "kelly_pct", "pct"),
    ("Average win", "avg_win", "money"), ("Average loss", "avg_loss", "money"),
    ("Average win (R)", "avg_win_r", "r"), ("Average loss (R)", "avg_loss_r", "r"),
    ("Payoff ratio (avg win / avg loss, cash)", "payoff_ratio", "num"),
    ("Largest win", "largest_win", "money"), ("Largest loss", "largest_loss", "money"),
    ("Largest win (R)", "largest_win_r", "r"), ("Largest loss (R)", "largest_loss_r", "r"),
    ("Max consecutive wins", "max_consecutive_wins", "int"),
    ("Max consecutive losses", "max_consecutive_losses", "int"),
    ("Gross profit", "gross_profit", "money"), ("Gross loss", "gross_loss", "money"),
    ("Long trades", "long_trades", "int"), ("Short trades", "short_trades", "int"),
    ("Average stop distance (pips)", "avg_stop_pips", "num"), ("Average target distance (pips)", "avg_target_pips", "num"),
    ("Average bars in trade", "avg_bars_held", "num"), ("Average holding time", "avg_holding_time", None),
    ("Average MFE (best open profit, R)", "avg_mfe_r", "r"), ("Average MAE (worst open loss, R)", "avg_mae_r", "r"),
    ("Exposure (time in market)", "exposure_pct", "pct"),
    ("Max drawdown (cash)", "max_drawdown", "money"), ("Longest drawdown", "longest_drawdown", None),
    ("Recovery factor", "recovery_factor", "num"), ("Calmar ratio", "calmar", "num"),
    ("Sortino (daily, annualised)", "sortino", "num"),
    ("Commissions paid", "total_commission", "money"), ("Spread + slippage paid", "total_friction_cost", "money"),
    ("Initial capital", "initial_capital", "money"), ("Final equity", "final_equity", "money"),
]


def _kv_table(m: dict, rows) -> str:
    out = ["| Metric | Value |", "|---|---|"]
    for label, key, kind in rows:
        if key is None:
            out.append(f"| {label} | {m.get('wins', 0)} / {m.get('losses', 0)} / {m.get('breakeven', 0)} |")
        else:
            out.append(f"| {label} | {fmt(m.get(key), kind) if kind else (m.get(key) or '–')} |")
    return "\n".join(out) + "\n"


def render_markdown(bt: Backtest) -> str:
    m, cfg = bt.metrics, bt.config
    v = bt.verdict
    icon = "✅" if v["passed"] else "❌"
    L = [f"# Backtest report — {bt.strategy_name}", ""]
    if cfg.get("description"):
        L += [f"_{cfg['description']}_", ""]
    L += [f"**Verdict: {icon} {v['label']}**", "",
          f"Period **{m['start'][:16]} → {m['end'][:16]}** ({m['years']:.2f} years) · "
          f"Data: {', '.join(f'{s.symbol} ({s.timeframe})' for s in bt.symbols)} · "
          f"Run {bt.run_info['run_at_utc']} UTC · engine {bt.run_info['engine_version']} "
          f"({bt.run_info['engine_fingerprint']})", "",
          "![equity](equity.svg)", "", "## Key results", "", _kv_table(m, SUMMARY_ROWS)]
    if len(bt.symbols) > 1:
        L += [f"_Multiple datasets: each symbol trades its own sub-account of {fmt(cfg['capital'], 'money')}; "
              f"combined capital {fmt(m['initial_capital'], 'money')}. Equity metrics use the combined curve._", ""]
    L += ["## Pass / fail criteria", "", "| Check | Actual | Required | Result |", "|---|---|---|---|"]
    for ch in v["checks"]:
        actual = fmt(ch["actual"], "int") if isinstance(ch["actual"], int) else fmt(ch["actual"])
        L.append(f"| {ch['check']} | {actual} | {ch['required']} | {'✅' if ch['passed'] else '❌'} |")
    L += ["", "## All statistics", "", _kv_table(m, DETAIL_ROWS)]

    L += ["## Long vs short", "", md_table(bt.by_direction, {"trades": "int", "win_rate_pct": "pct",
                                                            "expectancy_r": "r", "total_r": "r"}), ""]
    L += ["## Exit reasons", "", md_table(bt.by_exit, {"trades": "int", "win_rate_pct": "pct",
                                                      "expectancy_r": "r", "total_r": "r"}), ""]
    if len(bt.symbols) > 1:
        L += ["## By symbol", "", md_table(bt.by_symbol, {"trades": "int", "win_rate_pct": "pct",
                                                         "expectancy_r": "r", "total_r": "r"}), ""]
    if bt.by_quarter is not None and not bt.by_quarter.empty:
        L += ["## By quarter (sequential periods — walk-forward view with fixed rules)", "",
              md_table(bt.by_quarter, {"trades": "int", "win_rate_pct": "pct", "expectancy_r": "r", "total_r": "r",
                                       "net_profit": "money"}), ""]
    if bt.counters:
        L += ["## Strategy counters (setups, rejections)", "", "| Counter | Count |", "|---|---|"]
        for k, n in sorted(bt.counters.items()):
            L.append(f"| {k} | {n:,} |")
        L.append("")
    if bt.split:
        s = bt.split
        L += ["## Stability: first part vs last part of the period", "",
              f"Split at {s['cut'][:10]} (last {cfg['analysis']['oos_fraction']:.0%} of the period). "
              "If the strategy was tuned on this data, the later part is the closest thing to an "
              "out-of-sample check — it should look similar to the first part.", "",
              "| | Trades | Win rate | Profit factor | Expectancy | Total R | Net profit |",
              "|---|---|---|---|---|---|---|"]
        for name, key in (("First part", "in_sample"), ("Last part", "out_of_sample")):
            x = s[key]
            L.append(f"| {name} | {fmt(x['trades'], 'int')} | {fmt(x['win_rate_pct'], 'pct')} | "
                     f"{fmt(x['profit_factor'])} | {fmt(x['expectancy_r'], 'r')} | {fmt(x['total_r'], 'r')} | "
                     f"{fmt(x['net_profit'], 'money')} |")
        L.append("")
    if bt.monte_carlo:
        mc = bt.monte_carlo
        L += ["## Monte Carlo (trade order reshuffled)", "",
              f"{mc['runs']:,} random resamples of the trade list ({mc['method']}).", "",
              "| Metric | Value |", "|---|---|",
              f"| Median return | {fmt(mc['median_return_pct'], 'pct')} |",
              f"| 5th–95th percentile return | {fmt(mc['p5_return_pct'], 'pct')} … {fmt(mc['p95_return_pct'], 'pct')} |",
              f"| Median max drawdown | {fmt(mc['median_max_dd_pct'], 'pct')} |",
              f"| 95% worst-case max drawdown | {fmt(mc['p95_max_dd_pct'], 'pct')} |",
              f"| Worst max drawdown seen | {fmt(mc['worst_max_dd_pct'], 'pct')} |",
              f"| Probability of ending with a loss | {fmt(mc['prob_loss_pct'], 'pct')} |",
              f"| 95th percentile losing streak | {fmt(mc['p95_losing_streak'], 'int')} trades |", ""]
    if bt.monthly is not None and not bt.monthly.empty:
        mt = bt.monthly.round(2)
        mt.index = [str(y) for y in mt.index]
        mt.index.name = "Year"
        L += ["## Monthly returns (%)", "", md_table(mt, index=True), ""]

    L += ["## Parameters", "", "| Parameter | Value |", "|---|---|"]
    for k, val in bt.params.items():
        L.append(f"| {k} | {val} |")
    sz, co, ex = cfg["sizing"], cfg["costs"], cfg["execution"]
    L += ["", "## Assumptions (how fills were simulated)", "",
          ("- Signals are computed on a bar's close; market orders fill at the **next bar's open**."
           if ex.get("market_fill", "next_open") == "next_open" else
           "- Signals are computed on a bar's close; market orders (entries and closes) fill at **that bar's close**."),
          f"- Stop losses / stop entries fill at their price (or the open if price gapped through) "
          f"plus slippage {co['slippage']} + {co['slippage_pct']}%; take profits / limit entries fill at their price "
          f"(or a better open), no slippage.",
          f"- Spread {co['spread']} (half paid on each fill). Commission {co['commission_pct']}% of notional + "
          f"{co['commission_per_unit']} per unit + {co['commission_per_order']} per fill.",
          f"- Intrabar path: **{ex['intrabar']}** "
          + {"worst": "(both possible high/low orders are simulated and the worse outcome is kept).",
             "best": "(both possible high/low orders are simulated and the better outcome is kept — optimistic).",
             "ohlc": "(bullish bars assumed open→low→high→close, bearish open→high→low→close)."}[ex["intrabar"]],
          f"- Sizing: {sz['mode']} = {sz['value']}, max leverage {sz['max_leverage']}, contract multiplier "
          f"{cfg['contract']['multiplier']}, starting capital {fmt(cfg['capital'], 'money')}.",
          "- One position at a time per symbol. R = net PnL ÷ cash at risk between entry fill and initial stop.", ""]

    L += ["## Data & integrity checks", ""]
    for s, d in zip(bt.symbols, bt.run_info["datasets"]):
        L.append(f"- **{s.symbol}** `{d['path']}` — {d['bars']:,} bars, {d['timeframe']}, {d['start']} → {d['end']}, "
                 f"sha256 {d['sha256'][:12]}…")
        for w in s.data_warnings:
            L.append(f"  - data warning: {w}")
        la = s.lookahead
        if la is None:
            L.append("  - look-ahead check: skipped")
        elif la["passed"]:
            L.append(f"  - look-ahead check: ✅ passed ({la['checked_bars']} bars re-computed on truncated data)")
        else:
            L.append("  - look-ahead check: ❌ **FAILED** — these indicator columns use future data:")
            for col, why in la["leaky_columns"].items():
                L.append(f"    - `{col}`: {why}")
    ev = pd.DataFrame([e for s in bt.symbols for e in s.result.events])
    if not ev.empty:
        counts = ev["type"].value_counts()
        interesting = {k: int(counts[k]) for k in ("reject", "cap", "expire", "cancel") if k in counts}
        if interesting:
            L.append(f"- Engine notes: {', '.join(f'{v} {k}' for k, v in interesting.items())} "
                     "(details in events.csv)")
    L += ["", "## Files", "", "- `trades.csv` — every trade with entry/exit, R, MFE/MAE",
          "- `equity.csv` — equity curve", "- `metrics.json` — all numbers above, machine-readable",
          "- `events.csv` — engine log (fills, rejections, cancellations)",
          "- `run_info.json` — reproducibility info (engine fingerprint, data hashes, params)", ""]
    return "\n".join(L)


def write_results(bt: Backtest, out_dir: Path | None = None) -> Path:
    out = Path(out_dir) if out_dir else bt.strategy_dir / "results"
    # build everything in memory first so a failure never leaves a half-written results folder
    markdown = render_markdown(bt)
    svg = equity_svg(bt.equity["equity"], f"{bt.strategy_name} — equity")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("report.md", "metrics.json", "trades.csv", "equity.csv", "equity.svg", "events.csv",
                 "run_info.json"):
        p = out / name
        if p.exists():
            p.unlink()
    tr = bt.trades.copy()
    tr.to_csv(out / "trades.csv", index=False, float_format="%.10g")
    eq = bt.equity[["equity", "in_position"]].copy()
    if len(eq) > 5000:
        eq = eq.resample("1D").last().dropna()
    eq.to_csv(out / "equity.csv", float_format="%.6f")
    (out / "equity.svg").write_text(svg)
    events = pd.DataFrame([dict(e, symbol=s.symbol) for s in bt.symbols for e in s.result.events])
    events.to_csv(out / "events.csv", index=False)
    write_json(out / "metrics.json", {
        "strategy": bt.strategy_name, "verdict": bt.verdict, "metrics": bt.metrics,
        "split": bt.split, "monte_carlo": bt.monte_carlo,
        "per_symbol": {s.symbol: s.metrics for s in bt.symbols},
        "by_direction": bt.by_direction.to_dict(orient="records"),
        "by_exit_reason": bt.by_exit.to_dict(orient="records"),
        "by_quarter": bt.by_quarter.to_dict(orient="records") if bt.by_quarter is not None else [],
        "strategy_counters": bt.counters,
    })
    write_json(out / "run_info.json", {**bt.run_info, "config": bt.config})
    (out / "report.md").write_text(markdown)
    append_history(bt, out)
    return out


def console_summary(bt: Backtest, out: Path | None = None) -> str:
    m = bt.metrics
    lines = [
        f"Strategy: {bt.strategy_name}   [{bt.verdict['label']}]",
        f"Period:   {m['start'][:16]} -> {m['end'][:16]}  ({', '.join(s.symbol for s in bt.symbols)})",
        f"Trades: {m['trades']}   Win rate: {fmt(m.get('win_rate_pct'), 'pct')}   "
        f"Expectancy: {fmt(m.get('expectancy_r'), 'r')} ({fmt(m.get('expectancy'), 'money')}/trade)",
        f"Profit factor: {fmt(m.get('profit_factor'))}   Avg planned RR: {fmt(m.get('avg_rr_planned'))}   "
        f"Realized RR: {fmt(m.get('avg_realized_rr'))}",
        f"Net profit: {fmt(m.get('net_profit'), 'money')} ({fmt(m.get('total_return_pct'), 'pct')})   "
        f"Max DD: {fmt(m.get('max_drawdown_pct'), 'pct')}   Sharpe: {fmt(m.get('sharpe'))}",
    ]
    for ch in bt.verdict["checks"]:
        if not ch["passed"]:
            lines.append(f"  x {ch['check']}: {fmt(ch['actual'])} (needs {ch['required']})")
    if out:
        lines.append(f"Report: {out / 'report.md'}")
    return "\n".join(lines)
