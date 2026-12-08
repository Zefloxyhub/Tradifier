"""Order, position and trade records used by the engine."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace
from typing import Any, Optional

NAN = float("nan")


@dataclass(frozen=True)
class Order:
    id: int
    side: int                       # +1 buy, -1 sell
    type: str                       # market | limit | stop
    price: Optional[float]          # trigger price for limit/stop
    stop_loss: Optional[float]
    take_profit: Optional[float]
    sl_distance: Optional[float]    # stop distance from the fill price
    tp_distance: Optional[float]    # target distance from the fill price
    rr: Optional[float]             # target = fill +/- rr * |fill - stop|
    size: Optional[float]           # explicit size (units) overrides sizing mode
    risk_pct: Optional[float]       # override sizing.value for risk_percent sizing
    created_index: int
    expiry_bars: Optional[int]
    tag: str = ""

    def triggers_up(self) -> bool:
        """True if this order is triggered by price rising to its level."""
        return (self.type == "stop" and self.side == 1) or (self.type == "limit" and self.side == -1)


@dataclass
class Position:
    id: int
    direction: int
    size: float
    initial_size: float
    entry_price: float
    entry_time: Any
    entry_index: int
    stop_loss: Optional[float]
    take_profit: Optional[float]
    initial_stop: Optional[float]
    initial_target: Optional[float]
    risk_cash: float
    equity_at_entry: float
    entry_commission: float
    entry_type: str
    tag: str
    realized_gross: float = 0.0
    exit_commission: float = 0.0
    exit_value: float = 0.0
    exit_qty: float = 0.0
    friction_cost: float = 0.0      # spread + slippage paid (already inside fill prices)
    best_price: float = NAN
    worst_price: float = NAN
    last_exit_reason: str = ""
    partial_exits: int = 0

    def clone(self) -> "Position":
        return replace(self)

    def touch(self, price: float) -> None:
        if self.direction == 1:
            self.best_price = price if math.isnan(self.best_price) else max(self.best_price, price)
            self.worst_price = price if math.isnan(self.worst_price) else min(self.worst_price, price)
        else:
            self.best_price = price if math.isnan(self.best_price) else min(self.best_price, price)
            self.worst_price = price if math.isnan(self.worst_price) else max(self.worst_price, price)


@dataclass
class Trade:
    id: int
    symbol: str
    direction: str
    entry_time: Any
    entry_price: float
    exit_time: Any
    exit_price: float
    size: float
    stop_loss: float
    take_profit: float
    exit_reason: str
    entry_type: str
    gross_pnl: float
    commission: float
    friction_cost: float
    net_pnl: float
    risk_cash: float
    r_multiple: float
    planned_rr: float
    return_pct: float
    bars_held: int
    mfe_r: float
    mae_r: float
    partial_exits: int
    tag: str

    def to_dict(self) -> dict:
        return asdict(self)
