"""Command line interface.

  python -m backtester new <name> [--from <existing_strategy>]
  python -m backtester run <name> [--set key=value ...] [--data file.csv ...]
  python -m backtester list
  python -m backtester optimize <name> --grid fast=10,20,30 --grid slow=50,100 [--metric expectancy_r]
  python -m backtester export <name> [--force] [--no-data]
  python -m backtester data <file.csv>            # inspect / validate a price file
  python -m backtester sample-data                # (re)generate synthetic test data
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .config import load_config, parse_value
from .loader import ROOT, STRATEGIES_DIR, list_strategy_dirs, resolve_strategy_dir


def cmd_new(args) -> int:
    name = args.name
    if not re.fullmatch(r"[a-z0-9][a-z0-9_]*", name):
        print("Strategy names: lowercase letters, digits and underscores (e.g. london_breakout_v2)")
        return 2
    dest = STRATEGIES_DIR / name
    if dest.exists():
        print(f"strategies/{name} already exists — pick a new name (existing strategies are never overwritten).")
        return 2
    src = resolve_strategy_dir(args.source) if args.source else STRATEGIES_DIR / "_template"
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("results", "__pycache__", "*.pyc"))
    cfg_path = dest / "config.yaml"
    text = cfg_path.read_text()
    text = re.sub(r"^name:.*$", f"name: {name}", text, count=1, flags=re.M)
    if args.source:
        text = re.sub(r"^(description:.*)$", rf"\1  # forked from {src.name}", text, count=1, flags=re.M)
    cfg_path.write_text(text)
    print(f"Created strategies/{name} (from {'template' if not args.source else src.name})")
    print(f"Edit strategies/{name}/strategy.py, RULES.md and config.yaml, then: python -m backtester run {name}")
    return 0


def cmd_run(args) -> int:
    from .report import console_summary, write_results
    from .runner import run_backtest
    bt = run_backtest(args.strategy, args.set, args.data)
    out = write_results(bt)
    print(console_summary(bt, out.relative_to(ROOT) if out.is_relative_to(ROOT) else out))
    return 0


def cmd_list(args) -> int:
    rows = []
    for d in list_strategy_dirs():
        mp = d / "results" / "metrics.json"
        if mp.exists():
            m = json.loads(mp.read_text())
            mm = m["metrics"]
            rows.append({"strategy": d.name, "verdict": "PASS" if m["verdict"]["passed"] else "FAIL",
                         "trades": mm.get("trades"), "win%": mm.get("win_rate_pct"),
                         "exp_R": mm.get("expectancy_r"), "PF": mm.get("profit_factor"),
                         "maxDD%": mm.get("max_drawdown_pct"), "return%": mm.get("total_return_pct")})
        else:
            rows.append({"strategy": d.name, "verdict": "not run"})
    if not rows:
        print("No strategies yet. Create one: python -m backtester new my_strategy")
        return 0
    with pd.option_context("display.width", 200, "display.max_columns", 20, "display.float_format", "{:.2f}".format):
        print(pd.DataFrame(rows).to_string(index=False))
    return 0


def cmd_optimize(args) -> int:
    from .runner import run_backtest
    sdir = resolve_strategy_dir(args.strategy)
    base = load_config(sdir, args.set)
    grid = {}
    for g in args.grid:
        key, vals = g.split("=", 1)
        grid[key.strip()] = [parse_value(v) for v in vals.split(",")]
    combos = list(itertools.product(*grid.values()))
    print(f"Optimizing {sdir.name}: {len(combos)} combinations")
    rows = []
    for k, combo in enumerate(combos, 1):
        cfg = copy.deepcopy(base)
        cfg["params"] = {**cfg.get("params", {}), **dict(zip(grid, combo))}
        cfg["analysis"]["lookahead_check"] = False
        cfg["analysis"]["monte_carlo_runs"] = 0
        bt = run_backtest(sdir, config=cfg)
        m = bt.metrics
        row = dict(zip(grid, combo))
        row.update({"trades": m["trades"], "win_rate_pct": m.get("win_rate_pct"), "profit_factor": m.get("profit_factor"),
                    "expectancy_r": m.get("expectancy_r"), "total_r": m.get("total_r"),
                    "net_profit": m.get("net_profit"), "max_drawdown_pct": m.get("max_drawdown_pct"),
                    "sharpe": m.get("sharpe"), "first_part_exp_r": (bt.split or {}).get("in_sample", {}).get("expectancy_r"),
                    "last_part_exp_r": m.get("oos_expectancy_r"), "pass": bt.verdict["passed"]})
        rows.append(row)
        print(f"  [{k}/{len(combos)}] {dict(zip(grid, combo))} -> trades {m['trades']}, "
              f"exp {m.get('expectancy_r', float('nan')):.3f}R, PF {m.get('profit_factor', float('nan')):.2f}")
    df = pd.DataFrame(rows).sort_values(args.metric, ascending=False, na_position="last")
    out_dir = sdir / "results"
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"optimize_{stamp}.csv"
    df.to_csv(path, index=False, float_format="%.6g")
    with pd.option_context("display.width", 220, "display.max_columns", 30, "display.float_format", "{:.3f}".format):
        print(df.head(15).to_string(index=False))
    print(f"\nSaved {path.relative_to(ROOT)}")
    print("Warning: the best row on past data is usually over-fitted. Prefer parameter regions where neighbours "
          "are also good and the last part of the period holds up. config.yaml was NOT changed.")
    return 0


def cmd_export(args) -> int:
    from .export import export_strategy
    sdir = resolve_strategy_dir(args.strategy)
    path = export_strategy(sdir, force=args.force, include_data=not args.no_data)
    print(f"Exported: {path.relative_to(ROOT)}")
    print(f"Spec:     {(path.with_suffix('') / 'SPEC.md').relative_to(ROOT)}")
    return 0


def cmd_data(args) -> int:
    from .data import load_csv
    ds = load_csv(args.path, args.symbol, args.dayfirst)
    df = ds.df
    print(f"File:      {ds.path}\nSymbol:    {ds.symbol}\nTimeframe: {ds.timeframe}\n"
          f"Bars:      {len(df):,}\nFrom:      {ds.start}\nTo:        {ds.end}")
    for w in ds.warnings:
        print(f"Warning:   {w}")
    print(df.head(3).to_string())
    print("...")
    print(df.tail(3).to_string())
    return 0


def cmd_sample(args) -> int:
    from .data import generate_synthetic
    out = ROOT / "data" / "sample"
    out.mkdir(parents=True, exist_ok=True)
    generate_synthetic(24 * 365 * 2, "h", seed=7, price=100).to_csv(out / "SYNTH_1h.csv", float_format="%.5f")
    generate_synthetic(2600, "D", start="2015-01-01", seed=11, price=50).to_csv(out / "SYNTHB_1d.csv", float_format="%.5f")
    print(f"Wrote synthetic (fake) data to {out.relative_to(ROOT)} — for testing the engine only.")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m backtester", description="Tradifier backtesting engine")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("new", help="create a new strategy folder from the template or another strategy")
    s.add_argument("name")
    s.add_argument("--from", dest="source", help="copy an existing strategy instead of the template")
    s.set_defaults(func=cmd_new)

    s = sub.add_parser("run", help="backtest a strategy and write its report")
    s.add_argument("strategy")
    s.add_argument("--set", action="append", default=[], help="override: param=value or section.key=value")
    s.add_argument("--data", action="append", help="price file(s) to use instead of config data")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("list", help="list strategies and their latest results")
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("optimize", help="grid-search parameters (does not modify config)")
    s.add_argument("strategy")
    s.add_argument("--grid", action="append", required=True, help="param=v1,v2,v3")
    s.add_argument("--metric", default="expectancy_r")
    s.add_argument("--set", action="append", default=[])
    s.set_defaults(func=cmd_optimize)

    s = sub.add_parser("export", help="bundle spec + code + results into exports/<name>_<date>.zip")
    s.add_argument("strategy")
    s.add_argument("--force", action="store_true", help="export even if it did not pass the criteria")
    s.add_argument("--no-data", action="store_true", help="do not include the price data in the bundle")
    s.set_defaults(func=cmd_export)

    s = sub.add_parser("data", help="inspect and validate a price data file")
    s.add_argument("path")
    s.add_argument("--symbol")
    s.add_argument("--dayfirst", action="store_true")
    s.set_defaults(func=cmd_data)

    s = sub.add_parser("sample-data", help="generate synthetic data for testing")
    s.set_defaults(func=cmd_sample)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError, RuntimeError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
