"""Configuration loading: engine defaults < strategy config.yaml < command-line overrides."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

DEFAULTS: dict[str, Any] = {
    "name": None,
    "description": "",
    # List of datasets. Each item is either a path string or a mapping:
    #   {path: data/EURUSD_1h.csv, symbol: EURUSD, costs: {...}, contract: {...}}
    "data": [],
    "start": None,          # optional "YYYY-MM-DD" filter
    "end": None,
    "dayfirst": False,      # date parsing hint for ambiguous dates like 03/04/2020
    "capital": 10_000.0,
    "sizing": {
        # risk_percent  -> value = % of equity risked between entry and stop loss
        # risk_cash     -> value = fixed cash amount risked per trade
        # fixed_size    -> value = units (shares / coins / contracts / lots)
        # percent_equity-> value = % of equity used as position notional
        "mode": "risk_percent",
        "value": 1.0,
        "max_leverage": 10.0,   # notional cap = equity * max_leverage (null = no cap)
        "size_step": 0.0,       # round size down to this step (e.g. 0.01 lots). 0 = no rounding
        "min_size": 0.0,        # orders smaller than this are rejected
    },
    "costs": {
        "commission_pct": 0.0,        # % of notional, charged on every fill (entry and exit)
        "commission_per_unit": 0.0,   # cash per unit per fill (e.g. per lot / per share)
        "commission_per_order": 0.0,  # fixed cash per fill
        "spread": 0.0,                # full spread in price units; half is paid on each fill
        "slippage": 0.0,              # price units, adverse, on market & stop fills
        "slippage_pct": 0.0,          # % of price, adverse, on market & stop fills
    },
    "contract": {
        "multiplier": 1.0,   # cash PnL per 1.0 price move per unit (e.g. 100000 for 1 FX lot)
        "pip_size": None,    # optional, e.g. 0.0001 (EURUSD) / 0.01 (USDJPY): reports distances in pips
    },
    "execution": {
        # How the unknown path inside a bar is resolved when it matters:
        #   worst -> simulate both O-L-H-C and O-H-L-C, keep the worse outcome (default, honest)
        #   best  -> keep the better outcome (optimistic bound)
        #   ohlc  -> bullish bar O-L-H-C, bearish bar O-H-L-C (common heuristic)
        "intrabar": "worst",
        "close_at_end": True,   # close any open trade at the final bar's close
        "oco": True,            # when one entry order fills, cancel the other pending entries
        # When market orders (entries and ctx.close) fill:
        #   next_open    -> at the next bar's open (default)
        #   signal_close -> at the close of the bar on which the strategy placed them
        "market_fill": "next_open",
    },
    "params": {},
    "analysis": {
        "oos_fraction": 0.3,        # last 30% of the period reported separately (out-of-sample view)
        "monte_carlo_runs": 2000,
        "lookahead_check": True,
        "lookahead_samples": 25,
        "seed": 42,
    },
    "pass_criteria": {
        "min_trades": 30,
        "min_profit_factor": 1.2,
        "min_expectancy_r": 0.1,
        "max_drawdown_pct": 30.0,
        "min_oos_expectancy_r": 0.0,
    },
}


def deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def _check_keys(cfg: dict, defaults: dict, path: str = "") -> None:
    """Reject unknown keys so a typo in config.yaml never silently does nothing."""
    for key, value in cfg.items():
        if key not in defaults:
            raise ValueError(f"Unknown config key '{path}{key}'. Valid keys: {sorted(defaults)}")
        if key in ("params", "data"):
            continue
        if isinstance(defaults[key], dict) and isinstance(value, dict):
            _check_keys(value, defaults[key], f"{path}{key}.")


def parse_value(text: str) -> Any:
    """Parse a command-line value with YAML rules (so 1.5 -> float, true -> bool, [1,2] -> list)."""
    return yaml.safe_load(text)


def apply_overrides(cfg: dict, overrides: list[str] | None) -> dict:
    """Apply `a.b.c=value` overrides. A bare key that is a strategy param goes to params."""
    cfg = copy.deepcopy(cfg)
    for item in overrides or []:
        if "=" not in item:
            raise ValueError(f"Override '{item}' must look like key=value")
        key, raw = item.split("=", 1)
        value = parse_value(raw)
        parts = key.strip().split(".")
        if len(parts) == 1 and parts[0] not in DEFAULTS:
            parts = ["params", parts[0]]
        node = cfg
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value
    return cfg


def load_config(strategy_dir: Path, overrides: list[str] | None = None) -> dict:
    path = Path(strategy_dir) / "config.yaml"
    user = {}
    if path.exists():
        user = yaml.safe_load(path.read_text()) or {}
    if not isinstance(user, dict):
        raise ValueError(f"{path} must contain a mapping")
    _check_keys(user, DEFAULTS)
    cfg = deep_merge(DEFAULTS, user)
    cfg = apply_overrides(cfg, overrides)
    _check_keys(cfg, DEFAULTS)
    if not cfg.get("name"):
        cfg["name"] = Path(strategy_dir).name
    if cfg["execution"]["intrabar"] not in ("worst", "best", "ohlc"):
        raise ValueError("execution.intrabar must be one of: worst, best, ohlc")
    if cfg["execution"]["market_fill"] not in ("next_open", "signal_close"):
        raise ValueError("execution.market_fill must be next_open or signal_close")
    if cfg["sizing"]["mode"] not in ("risk_percent", "risk_cash", "fixed_size", "percent_equity"):
        raise ValueError("sizing.mode must be one of: risk_percent, risk_cash, fixed_size, percent_equity")
    return cfg


def dataset_config(cfg: dict, entry: dict) -> dict:
    """Per-dataset config: a data entry may override costs/contract/sizing for that symbol."""
    local = copy.deepcopy(cfg)
    for key in ("costs", "contract", "sizing"):
        if key in entry:
            local[key] = deep_merge(local[key], entry[key])
    return local
