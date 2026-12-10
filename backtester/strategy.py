"""Strategy base class and the Context object a strategy trades through.

A strategy only ever sees data up to and including the bar that just closed. Orders it places
are executed from the NEXT bar onward (market orders at the next bar's open), so a strategy
cannot trade on information it would not have had in real time.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Optional

import pandas as pd

from .orders import Order

if TYPE_CHECKING:  # pragma: no cover
    from .engine import Engine


class Params(dict):
    """dict with attribute access: self.p.fast == self.p['fast']."""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"Unknown parameter '{name}'. Defined: {sorted(self)}") from None


class Strategy:
    """Subclass this in strategies/<name>/strategy.py.

    - `params`: default parameter values (overridden by `params:` in config.yaml).
    - `prepare(df)`: add indicator columns using only past/current data (vectorised, fast).
    - `on_bar(bar, ctx)`: called once per bar after it closes; place/modify orders via ctx.
    """

    params: dict = {}

    def __init__(self, params: Optional[dict] = None):
        merged = dict(self.params)
        for key, value in (params or {}).items():
            if key not in merged:
                raise ValueError(f"{type(self).__name__}: unknown param '{key}'. Defined: {sorted(merged)}")
            merged[key] = value
        self.p = Params(merged)

    # --- hooks -------------------------------------------------------------
    def prepare(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def on_start(self, ctx: "Context") -> None:
        pass

    def on_bar(self, bar: "Bar", ctx: "Context") -> None:
        raise NotImplementedError

    def on_trade_closed(self, trade, ctx: "Context") -> None:
        pass

    def on_end(self, ctx: "Context") -> None:
        pass


class Bar:
    """The bar that just closed. Access columns as attributes or keys: bar.close, bar['ema_20']."""

    __slots__ = ("_e", "i")

    def __init__(self, engine: "Engine", i: int):
        self._e = engine
        self.i = i

    def __getattr__(self, name: str) -> Any:
        try:
            return self._e.columns[name][self.i]
        except KeyError:
            raise AttributeError(f"No column '{name}'. Available: {sorted(self._e.columns)}") from None

    def __getitem__(self, name: str) -> Any:
        return self._e.columns[name][self.i]

    @property
    def time(self) -> pd.Timestamp:
        return self._e.times[self.i]

    @property
    def index(self) -> int:
        return self.i

    def __repr__(self) -> str:
        return (f"Bar({self.time} O={self.open} H={self.high} L={self.low} C={self.close})")


class PositionView:
    """Read-only snapshot of the open position."""

    def __init__(self, engine: "Engine", pos):
        self._pos = pos
        self._e = engine

    direction = property(lambda s: s._pos.direction)
    side = property(lambda s: "long" if s._pos.direction == 1 else "short")
    is_long = property(lambda s: s._pos.direction == 1)
    is_short = property(lambda s: s._pos.direction == -1)
    size = property(lambda s: s._pos.size)
    entry_price = property(lambda s: s._pos.entry_price)
    entry_time = property(lambda s: s._pos.entry_time)
    entry_index = property(lambda s: s._pos.entry_index)
    stop_loss = property(lambda s: s._pos.stop_loss)
    take_profit = property(lambda s: s._pos.take_profit)
    initial_stop = property(lambda s: s._pos.initial_stop)
    initial_target = property(lambda s: s._pos.initial_target)
    tag = property(lambda s: s._pos.tag)

    @property
    def bars_held(self) -> int:
        return self._e.i - self._pos.entry_index

    @property
    def unrealized_pnl(self) -> float:
        return self._e.unrealized(self._pos, self._e.closes[self._e.i])

    @property
    def unrealized_r(self) -> float:
        p = self._pos
        if p.initial_stop is None:
            return math.nan
        risk = abs(p.entry_price - p.initial_stop)
        return p.direction * (self._e.closes[self._e.i] - p.entry_price) / risk if risk else math.nan

    def __repr__(self) -> str:
        return (f"Position({self.side} {self.size:g} @ {self.entry_price:g} SL={self.stop_loss} "
                f"TP={self.take_profit})")


class Context:
    """Everything a strategy may use inside on_bar(). All orders act from the next bar."""

    def __init__(self, engine: "Engine"):
        self._e = engine

    # --- information --------------------------------------------------------
    @property
    def params(self):
        return self._e.strategy.p

    @property
    def symbol(self) -> str:
        return self._e.symbol

    @property
    def i(self) -> int:
        return self._e.i

    @property
    def time(self) -> pd.Timestamp:
        return self._e.times[self._e.i]

    @property
    def position(self) -> Optional[PositionView]:
        pos = self._e.state.position
        return PositionView(self._e, pos) if pos is not None else None

    @property
    def is_flat(self) -> bool:
        return self._e.state.position is None

    @property
    def is_long(self) -> bool:
        pos = self._e.state.position
        return pos is not None and pos.direction == 1

    @property
    def is_short(self) -> bool:
        pos = self._e.state.position
        return pos is not None and pos.direction == -1

    @property
    def cash(self) -> float:
        return self._e.state.cash

    @property
    def equity(self) -> float:
        st = self._e.state
        return st.cash + self._e.unrealized(st.position, self._e.closes[self._e.i])

    @property
    def pending_orders(self) -> list[Order]:
        return list(self._e.state.pending)

    @property
    def trades(self) -> list:
        """Closed trades so far (list of Trade)."""
        return list(self._e.trades)

    def get(self, column: str, ago: int = 0) -> Any:
        """Value of `column` `ago` bars back (0 = current closed bar). Never looks forward."""
        if ago < 0:
            raise ValueError("ago must be >= 0 (the future is not available)")
        j = self._e.i - ago
        if j < 0:
            return math.nan
        return self._e.columns[column][j]

    def history(self, n: Optional[int] = None) -> pd.DataFrame:
        """DataFrame of the last n bars up to and including the current bar (all bars if n is None)."""
        end = self._e.i + 1
        start = 0 if n is None else max(0, end - n)
        return self._e.data.iloc[start:end]

    def log(self, message: str) -> None:
        self._e.log_event("note", message)

    def count(self, name: str, n: int = 1) -> None:
        """Increment a named counter (e.g. rejected setups by reason). Shown in the report."""
        self._e.counters[name] = self._e.counters.get(name, 0) + n

    # --- orders -------------------------------------------------------------
    def buy(self, **kwargs) -> Optional[Order]:
        """Open a long. See `_order` for arguments."""
        return self._order(1, **kwargs)

    def sell(self, **kwargs) -> Optional[Order]:
        """Open a short. See `_order` for arguments."""
        return self._order(-1, **kwargs)

    def _order(self, side: int, *, type: str = "market", price: Optional[float] = None,
               stop_loss: Optional[float] = None, take_profit: Optional[float] = None,
               sl_distance: Optional[float] = None, tp_distance: Optional[float] = None,
               rr: Optional[float] = None, size: Optional[float] = None,
               risk_pct: Optional[float] = None, expiry_bars: Optional[int] = None,
               tag: str = "") -> Order:
        """
        type        : "market" (fills at next bar open, or this bar's close with
                      execution.market_fill: signal_close), "limit" or "stop" (needs price).
        stop_loss   : absolute stop price            | sl_distance: stop distance from the fill
        take_profit : absolute target price          | tp_distance: target distance from the fill
        rr          : target = fill +/- rr * |fill - stop|  (reward:risk multiple)
        size        : fixed units for this order (overrides the config sizing mode)
        risk_pct    : % of equity to risk on this order (risk_percent sizing)
        expiry_bars : cancel a limit/stop order if not filled within this many bars
        tag         : free text label stored on the trade (e.g. setup name)
        """
        if type not in ("market", "limit", "stop"):
            raise ValueError("type must be 'market', 'limit' or 'stop'")
        if type != "market" and (price is None or not math.isfinite(price)):
            raise ValueError(f"{type} order needs a finite price")
        if stop_loss is not None and sl_distance is not None:
            raise ValueError("give stop_loss or sl_distance, not both")
        if sum(x is not None for x in (take_profit, tp_distance, rr)) > 1:
            raise ValueError("give only one of take_profit, tp_distance, rr")
        if rr is not None and stop_loss is None and sl_distance is None:
            raise ValueError("rr needs a stop (stop_loss or sl_distance)")
        for name, val in (("stop_loss", stop_loss), ("take_profit", take_profit),
                          ("sl_distance", sl_distance), ("tp_distance", tp_distance), ("rr", rr)):
            if val is not None and not (math.isfinite(val)):
                raise ValueError(f"{name} must be finite, got {val}")
        if sl_distance is not None and sl_distance <= 0:
            raise ValueError("sl_distance must be > 0")
        if tp_distance is not None and tp_distance <= 0:
            raise ValueError("tp_distance must be > 0")
        if rr is not None and rr <= 0:
            raise ValueError("rr must be > 0")
        if size is not None and size <= 0:
            raise ValueError("size must be > 0")
        order = Order(
            id=self._e.next_id(), side=side, type=type,
            price=None if price is None else float(price),
            stop_loss=None if stop_loss is None else float(stop_loss),
            take_profit=None if take_profit is None else float(take_profit),
            sl_distance=sl_distance, tp_distance=tp_distance, rr=rr, size=size, risk_pct=risk_pct,
            created_index=self._e.i, expiry_bars=expiry_bars, tag=tag,
        )
        self._e.state.pending.append(order)
        return order

    def close(self, fraction: float = 1.0, reason: str = "signal") -> None:
        """Close the position (or a fraction of it) at the next bar's open
        (or at this bar's close with execution.market_fill: signal_close)."""
        if not 0 < fraction <= 1:
            raise ValueError("fraction must be in (0, 1]")
        if self._e.state.position is not None:
            self._e.state.close_requests.append((float(fraction), reason))

    def cancel_orders(self) -> None:
        """Cancel all pending (unfilled) entry orders."""
        for o in self._e.state.pending:
            self._e.log_event("cancel", f"order {o.id} cancelled by strategy")
        self._e.state.pending = []

    def set_stop(self, price: Optional[float]) -> None:
        """Move the stop loss (None removes it). If already through price, exits at next open."""
        pos = self._e.state.position
        if pos is not None:
            pos.stop_loss = None if price is None else float(price)

    def set_target(self, price: Optional[float]) -> None:
        """Move the take profit (None removes it)."""
        pos = self._e.state.position
        if pos is not None:
            pos.take_profit = None if price is None else float(price)

    def move_stop_to_breakeven(self, offset: float = 0.0) -> None:
        """Stop to entry price (+offset in the trade's favour)."""
        pos = self._e.state.position
        if pos is not None:
            pos.stop_loss = pos.entry_price + pos.direction * offset
