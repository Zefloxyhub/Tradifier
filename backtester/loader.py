"""Load a strategy class from strategies/<name>/strategy.py in isolation.

Each strategy file is imported under its own unique module name, so two strategies can define
classes or helpers with the same names without ever interfering with each other.
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import sys
from pathlib import Path

from .strategy import Strategy

ROOT = Path(__file__).resolve().parent.parent
STRATEGIES_DIR = ROOT / "strategies"


def resolve_strategy_dir(name_or_path: str) -> Path:
    p = Path(name_or_path)
    candidates = [p, ROOT / p, STRATEGIES_DIR / p]
    for c in candidates:
        if (c / "strategy.py").exists():
            return c.resolve()
    raise FileNotFoundError(f"No strategy found for '{name_or_path}' (looked for strategy.py in "
                            f"{', '.join(str(c) for c in candidates)})")


def load_strategy_class(strategy_dir: Path) -> type[Strategy]:
    path = Path(strategy_dir) / "strategy.py"
    digest = hashlib.sha1(str(path.resolve()).encode()).hexdigest()[:10]
    mod_name = f"_strategy_{Path(strategy_dir).name}_{digest}"
    spec = importlib.util.spec_from_file_location(mod_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    if hasattr(module, "STRATEGY"):
        cls = module.STRATEGY
    else:
        found = [obj for _, obj in inspect.getmembers(module, inspect.isclass)
                 if issubclass(obj, Strategy) and obj is not Strategy and obj.__module__ == mod_name]
        if len(found) != 1:
            raise ValueError(f"{path}: expected exactly one Strategy subclass, found "
                             f"{[c.__name__ for c in found]}. Set STRATEGY = YourClass to choose.")
        cls = found[0]
    return cls


def list_strategy_dirs() -> list[Path]:
    if not STRATEGIES_DIR.exists():
        return []
    return sorted(p for p in STRATEGIES_DIR.iterdir()
                  if p.is_dir() and not p.name.startswith(("_", ".")) and (p / "strategy.py").exists())
