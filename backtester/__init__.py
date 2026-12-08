"""Tradifier backtesting engine.

Strategies live in strategies/<name>/ (strategy.py + config.yaml + RULES.md).
Run:  python -m backtester run <name>
"""
__version__ = "1.0.0"

from . import indicators  # noqa: E402,F401
from .strategy import Bar, Context, Strategy  # noqa: E402,F401
