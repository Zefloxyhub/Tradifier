"""Run a strategy folder end to end: load config + data, backtest, analyse, write the report."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import __version__
from .config import dataset_config, load_config
from .data import load_csv, resolve_data_entries, slice_dates
from .engine import Engine, RunResult
from .loader import ROOT, load_strategy_class, resolve_strategy_dir
from .lookahead import check_lookahead
from .metrics import (breakdown, equity_stats, monte_carlo, monthly_table, period_table, split_stats,
                      trade_stats, trades_frame, verdict)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def engine_fingerprint() -> str:
    h = hashlib.sha256()
    for p in sorted((ROOT / "backtester").glob("*.py")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, timeout=5).stdout.strip() or None
    except Exception:
        return None


@dataclass
class SymbolResult:
    symbol: str
    path: str
    timeframe: str
    result: RunResult
    trades: pd.DataFrame
    metrics: dict
    data_warnings: list
    lookahead: dict | None
    config: dict


@dataclass
class Backtest:
    strategy_dir: Path
    config: dict
    strategy_name: str
    strategy_class: str
    params: dict
    symbols: list[SymbolResult]
    trades: pd.DataFrame
    equity: pd.DataFrame
    metrics: dict
    split: dict
    monte_carlo: dict
    verdict: dict
    monthly: pd.DataFrame
    by_direction: pd.DataFrame
    by_exit: pd.DataFrame
    by_symbol: pd.DataFrame
    by_quarter: pd.DataFrame = None
    counters: dict = field(default_factory=dict)
    run_info: dict = field(default_factory=dict)


def run_backtest(strategy: str | Path, overrides: list[str] | None = None,
                 data_paths: list[str] | None = None, analysis: bool = True,
                 config: dict | None = None) -> Backtest:
    sdir = resolve_strategy_dir(str(strategy))
    cfg = config if config is not None else load_config(sdir, overrides)
    if data_paths:
        cfg["data"] = list(data_paths)
    cls = load_strategy_class(sdir)
    params = cfg.get("params") or {}
    cls(params)  # validates param names early

    def make():
        return cls(params)

    entries = resolve_data_entries(cfg, ROOT)
    symbols: list[SymbolResult] = []
    for entry in entries:
        local = dataset_config(cfg, entry)
        ds = load_csv(entry["path"], entry.get("symbol"), cfg.get("dayfirst", False))
        df = slice_dates(ds.df, cfg.get("start"), cfg.get("end"))
        la = None
        if analysis and cfg["analysis"]["lookahead_check"]:
            la = check_lookahead(make, df, cfg["analysis"]["lookahead_samples"], cfg["analysis"]["seed"])
        res = Engine(make(), local, ds.symbol).run(df)
        tr = trades_frame(res.trades)
        pip = local["contract"].get("pip_size")
        if pip and len(tr):
            tr["stop_pips"] = (tr["entry_price"] - tr["stop_loss"]).abs() / pip
            tr["target_pips"] = (tr["take_profit"] - tr["entry_price"]).abs() / pip
        m = {**equity_stats(res.equity, float(local["capital"])), **trade_stats(tr)}
        symbols.append(SymbolResult(ds.symbol, ds.path, ds.timeframe, res, tr, m, ds.warnings, la, local))

    capital = float(cfg["capital"])
    total_capital = capital * len(symbols)
    trades = pd.concat([s.trades for s in symbols], ignore_index=True) if symbols else trades_frame([])
    if len(trades):
        trades = trades.sort_values(["exit_time", "entry_time", "symbol", "id"]).reset_index(drop=True)
    if len(symbols) == 1:
        equity = symbols[0].result.equity
    else:
        eqs = [s.result.equity["equity"].rename(s.symbol) for s in symbols]
        allx = pd.concat(eqs, axis=1).sort_index().ffill().fillna(capital)
        pos = pd.concat([s.result.equity["in_position"].rename(s.symbol) for s in symbols], axis=1)
        pos = pos.sort_index().astype("float").ffill().fillna(0).astype(bool)
        equity = pd.DataFrame({"equity": allx.sum(axis=1), "cash": float("nan"),
                               "in_position": pos.any(axis=1)})

    metrics = {**equity_stats(equity, total_capital), **trade_stats(trades)}
    start = min(s.result.equity.index[0] for s in symbols)
    end = max(s.result.equity.index[-1] for s in symbols)
    split = split_stats(trades, start, end, cfg["analysis"]["oos_fraction"]) if analysis else {}
    if split:
        metrics["oos_expectancy_r"] = split["out_of_sample"]["expectancy_r"]
        metrics["oos_trades"] = split["out_of_sample"]["trades"]
    mc = monte_carlo(trades, cfg, cfg["analysis"]["monte_carlo_runs"], cfg["analysis"]["seed"]) if analysis else {}
    if mc:
        metrics["mc_p95_max_dd_pct"] = mc["p95_max_dd_pct"]
    v = verdict(metrics, cfg["pass_criteria"])
    la_ok = all(s.lookahead is None or s.lookahead["passed"] for s in symbols)
    if not la_ok:
        v["passed"] = False
        v["label"] = "INVALID (look-ahead bias detected)"
        v["checks"].append({"check": "lookahead", "passed": False, "actual": "leak", "required": "none"})

    bt = Backtest(
        strategy_dir=sdir, config=cfg, strategy_name=cfg["name"], strategy_class=cls.__name__,
        params={**cls.params, **params}, symbols=symbols, trades=trades, equity=equity,
        metrics=metrics, split=split, monte_carlo=mc, verdict=v,
        monthly=monthly_table(equity, total_capital), by_direction=breakdown(trades, "direction"),
        by_exit=breakdown(trades, "exit_reason"), by_symbol=breakdown(trades, "symbol"),
        by_quarter=period_table(trades, "QE"),
    )
    counters: dict = {}
    for s in symbols:
        for k, n in s.result.counters.items():
            counters[k] = counters.get(k, 0) + n
    bt.counters = counters
    bt.run_info = {
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "engine_version": __version__,
        "engine_fingerprint": engine_fingerprint(),
        "git_commit": git_commit(),
        "strategy_file_sha256": file_sha256(sdir / "strategy.py"),
        "strategy_class": cls.__name__,
        "params": bt.params,
        "overrides": list(overrides or []) + [f"--data {d}" for d in (data_paths or [])]
        + (["config passed programmatically"] if config is not None else []),
        "datasets": [{"symbol": s.symbol, "path": str(Path(s.path).resolve().relative_to(ROOT))
                      if Path(s.path).resolve().is_relative_to(ROOT) else s.path,
                      "sha256": file_sha256(Path(s.path)), "timeframe": s.timeframe,
                      "bars": int(len(s.result.equity)), "start": str(s.result.equity.index[0]),
                      "end": str(s.result.equity.index[-1]), "warnings": s.data_warnings,
                      "lookahead_check": s.lookahead} for s in symbols],
    }
    return bt


def append_history(bt: Backtest, results_dir: Path) -> None:
    path = results_dir / "history.csv"
    m = bt.metrics
    row = {
        "run_at_utc": bt.run_info["run_at_utc"],
        "params": json.dumps(bt.params, sort_keys=True, default=str),
        "data": ";".join(d["symbol"] for d in bt.run_info["datasets"]),
        "start": m.get("start"), "end": m.get("end"),
        "trades": m.get("trades"), "win_rate_pct": round(m.get("win_rate_pct") or 0, 2),
        "profit_factor": round(m.get("profit_factor") or 0, 3) if m.get("profit_factor") == m.get("profit_factor") else "",
        "expectancy_r": round(m.get("expectancy_r") or 0, 3) if m.get("expectancy_r") == m.get("expectancy_r") else "",
        "net_profit": round(m.get("net_profit") or 0, 2),
        "max_drawdown_pct": round(m.get("max_drawdown_pct") or 0, 2),
        "verdict": "PASS" if bt.verdict["passed"] else "FAIL",
        "engine": bt.run_info["engine_fingerprint"],
    }
    new = not path.exists()
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
