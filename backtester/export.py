"""Package a strategy into a downloadable, self-contained bundle.

exports/<name>_<date>/
    SPEC.md              complete written specification + results + source code
    strategy/            strategy.py, config.yaml, RULES.md
    results/             report.md, metrics.json, trades.csv, equity.csv, equity.svg, ...
    engine/backtester/   exact engine snapshot used, so the result can be reproduced
    data/                the price data used (unless --no-data)
    REPRODUCE.md
and a matching .zip next to it.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .loader import ROOT
from .report import fmt

EXPORTS_DIR = ROOT / "exports"


def build_spec(sdir: Path, metrics: dict, run_info: dict) -> str:
    cfg = run_info["config"]
    m = metrics["metrics"]
    v = metrics["verdict"]
    rules = (sdir / "RULES.md").read_text() if (sdir / "RULES.md").exists() else "_RULES.md missing_"
    code = (sdir / "strategy.py").read_text()
    config_text = (sdir / "config.yaml").read_text() if (sdir / "config.yaml").exists() else ""
    sz, co, ex = cfg["sizing"], cfg["costs"], cfg["execution"]
    L = [f"# Strategy specification — {cfg['name']}", "",
         f"Exported {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · "
         f"verdict at export: **{v['label']}**", "",
         "## 1. Trading rules", "", rules.strip(), "",
         "## 2. Parameters", "", "| Parameter | Value |", "|---|---|"]
    for k, val in run_info["params"].items():
        L.append(f"| {k} | {val} |")
    L += ["", "## 3. Risk & execution model used in the test", "",
          f"- Position sizing: **{sz['mode']} = {sz['value']}**"
          + (" (percent of equity risked per trade between entry and stop)" if sz["mode"] == "risk_percent" else ""),
          f"- Max leverage {sz['max_leverage']}, size step {sz['size_step']}, min size {sz['min_size']}, "
          f"contract multiplier {cfg['contract']['multiplier']}",
          f"- Starting capital {fmt(cfg['capital'], 'money')}",
          ("- Signals evaluated on bar close; market orders executed at the next bar's open."
           if ex.get("market_fill", "next_open") == "next_open"
           else "- Signals evaluated on bar close; market orders (entries and closes) executed at that bar's close."),
          "- One open position at a time per instrument.",
          f"- Costs: spread {co['spread']}, slippage {co['slippage']} + {co['slippage_pct']}% (stops & market), "
          f"commission {co['commission_pct']}% + {co['commission_per_unit']}/unit + {co['commission_per_order']}/fill",
          f"- Same-bar stop/target ambiguity resolved with **{ex['intrabar']}** assumption.", "",
          "## 4. Data tested", "", "| Symbol | Timeframe | From | To | Bars | File sha256 |", "|---|---|---|---|---|---|"]
    for d in run_info["datasets"]:
        L.append(f"| {d['symbol']} | {d['timeframe']} | {d['start']} | {d['end']} | {d['bars']:,} | `{d['sha256'][:16]}` |")
    L += ["", "## 5. Results", "", "| Metric | Value |", "|---|---|"]
    rows = [("Number of trades", "trades", "int"), ("Win rate", "win_rate_pct", "pct"),
            ("Expectancy (R per trade)", "expectancy_r", "r"), ("Expectancy (cash per trade)", "expectancy", "money"),
            ("Profit factor", "profit_factor", "num"), ("Average planned R:R", "avg_rr_planned", "num"),
            ("Average realized R:R", "avg_realized_rr", "num"), ("Average win (R)", "avg_win_r", "r"),
            ("Average loss (R)", "avg_loss_r", "r"), ("Total R", "total_r", "r"),
            ("Net profit", "net_profit", "money"), ("Total return", "total_return_pct", "pct"),
            ("CAGR", "cagr_pct", "pct"), ("Max drawdown", "max_drawdown_pct", "pct"),
            ("Max consecutive losses", "max_consecutive_losses", "int"), ("Sharpe", "sharpe", "num"),
            ("SQN", "sqn", "num"), ("Exposure", "exposure_pct", "pct")]
    for label, key, kind in rows:
        L.append(f"| {label} | {fmt(m.get(key), kind)} |")
    for label, key in (("Average stop distance (pips)", "avg_stop_pips"), ("Average target distance (pips)", "avg_target_pips")):
        if m.get(key) is not None:
            L.append(f"| {label} | {fmt(m.get(key))} |")
    counters = metrics.get("strategy_counters") or {}
    if counters:
        L += ["", "Strategy counters (setups / rejections):", ""]
        L += [f"- {k}: {n:,}" for k, n in sorted(counters.items())]
    mc = metrics.get("monte_carlo") or {}
    if mc:
        L += ["", f"Monte Carlo ({mc['runs']} resamples): 95% worst-case max drawdown "
              f"{fmt(mc['p95_max_dd_pct'], 'pct')}, probability of loss {fmt(mc['prob_loss_pct'], 'pct')}, "
              f"95th pct losing streak {fmt(mc['p95_losing_streak'], 'int')} trades."]
    sp = metrics.get("split") or {}
    if sp:
        a, b = sp["in_sample"], sp["out_of_sample"]
        L += ["", f"Stability split at {sp['cut'][:10]}: first part {a['trades']} trades, "
              f"{fmt(a['expectancy_r'], 'r')} per trade, PF {fmt(a['profit_factor'])} · last part {b['trades']} "
              f"trades, {fmt(b['expectancy_r'], 'r')} per trade, PF {fmt(b['profit_factor'])}."]
    L += ["", "Pass/fail checks:", ""]
    for ch in v["checks"]:
        L.append(f"- {'✅' if ch['passed'] else '❌'} {ch['check']}: {fmt(ch['actual'])} (required {ch['required']})")
    L += ["", "## 6. Reproducibility", "",
          f"- Engine version {run_info['engine_version']}, fingerprint `{run_info['engine_fingerprint']}`, "
          f"git commit `{run_info.get('git_commit')}`",
          f"- strategy.py sha256 `{run_info['strategy_file_sha256'][:16]}`",
          "- See REPRODUCE.md in the bundle to re-run this exact test.", "",
          "## 7. Configuration (config.yaml)", "", "```yaml", config_text.strip(), "```", "",
          "## 8. Source code (strategy.py)", "", "```python", code.rstrip(), "```", "",
          "> Backtest results are not a guarantee of future performance.", ""]
    return "\n".join(L)


def export_strategy(sdir: Path, force: bool = False, include_data: bool = True) -> Path:
    results = sdir / "results"
    mpath, rpath = results / "metrics.json", results / "run_info.json"
    if not mpath.exists() or not rpath.exists() or not (results / "report.md").exists():
        raise FileNotFoundError(f"No results for {sdir.name}. Run it first: python -m backtester run {sdir.name}")
    metrics = json.loads(mpath.read_text())
    run_info = json.loads(rpath.read_text())
    from .runner import engine_fingerprint, file_sha256
    if file_sha256(sdir / "strategy.py") != run_info["strategy_file_sha256"]:
        raise RuntimeError("strategy.py changed since the last run — re-run before exporting so the "
                           "results match the code.")
    if engine_fingerprint() != run_info["engine_fingerprint"]:
        raise RuntimeError("The engine changed since the last run — re-run before exporting.")
    if run_info.get("overrides"):
        raise RuntimeError(f"The last run used overrides {run_info['overrides']} that are not in config.yaml. "
                           "Put them in config.yaml and re-run so the exported files match the results.")
    rules = (sdir / "RULES.md").read_text() if (sdir / "RULES.md").exists() else ""
    if (not rules.strip() or "_Why this should work" in rules) and not force:
        raise RuntimeError("RULES.md is missing or still the template. Write the exact trading rules first — "
                           "they are the core of the exported spec.")
    if not metrics["verdict"]["passed"] and not force:
        raise RuntimeError(f"{sdir.name} did not pass its profitability criteria "
                           f"({metrics['verdict']['label']}). Use --force to export anyway.")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    name = f"{sdir.name}_{stamp}"
    out = EXPORTS_DIR / name
    if out.exists():
        shutil.rmtree(out)
    (out / "strategy").mkdir(parents=True)
    for f in ("strategy.py", "config.yaml", "RULES.md"):
        if (sdir / f).exists():
            shutil.copy2(sdir / f, out / "strategy" / f)
    shutil.copytree(results, out / "results")
    shutil.copytree(ROOT / "backtester", out / "engine" / "backtester",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if include_data:
        for d in run_info["datasets"]:
            src = ROOT / d["path"] if not Path(d["path"]).is_absolute() else Path(d["path"])
            dst = out / "data" / Path(d["path"]).name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    (out / "SPEC.md").write_text(build_spec(sdir, metrics, run_info))
    (out / "REPRODUCE.md").write_text(
        f"# Reproduce {sdir.name}\n\n"
        "1. Copy `engine/backtester` into a folder, and `strategy/` to `strategies/{0}/` next to it.\n"
        "2. Put the files from `data/` where config.yaml points (or pass `--data data/<file>`).\n"
        "3. `pip install pandas numpy pyyaml`\n"
        "4. `python -m backtester run {0}`\n\n"
        "Results should match `results/metrics.json` exactly (same engine fingerprint "
        f"`{run_info['engine_fingerprint']}`).\n".format(sdir.name))
    zip_path = shutil.make_archive(str(out), "zip", root_dir=EXPORTS_DIR, base_dir=name)
    return Path(zip_path)
