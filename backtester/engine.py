"""Bar-by-bar execution engine.

Timeline for every bar i:
  1. Orders placed at the close of bar i-1 become live.
  2. The price path inside bar i is simulated: open, then the two extremes, then close.
     - at the open: stops/targets gapped through fill at the open, pending close requests and
       market entries fill at the open, gapped limit/stop entries fill at the open.
     - along the path: stop/limit entries, stop losses and take profits fill at their level
       (stops get slippage, limits do not) in the exact order the price reaches them.
     When the order of high and low matters, `execution.intrabar` decides (default: worst case).
  3. Equity is marked to the close.
  4. strategy.on_bar(bar i) runs and may place orders for bar i+1.

No information from bar i+1 or later can reach a decision made at bar i.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .orders import Order, Position, Trade
from .strategy import Bar, Context, Strategy

TINY = 1e-12


@dataclass
class State:
    cash: float
    position: Position | None = None
    pending: list = field(default_factory=list)
    close_requests: list = field(default_factory=list)
    new_trades: list = field(default_factory=list)
    events: list = field(default_factory=list)

    def clone(self) -> "State":
        return State(self.cash, self.position.clone() if self.position else None,
                     list(self.pending), list(self.close_requests),
                     list(self.new_trades), list(self.events))

    def active(self) -> bool:
        return bool(self.position is not None or self.pending or self.close_requests)


@dataclass
class RunResult:
    symbol: str
    trades: list[Trade]
    equity: pd.DataFrame          # columns: equity, cash, in_position
    events: list[dict]
    data: pd.DataFrame
    config: dict
    counters: dict = field(default_factory=dict)


class Engine:
    def __init__(self, strategy: Strategy, cfg: dict, symbol: str = "SYMBOL"):
        self.strategy = strategy
        self.cfg = cfg
        self.symbol = symbol
        costs = cfg["costs"]
        self.mult = float(cfg["contract"]["multiplier"])
        self.half_spread = float(costs["spread"]) / 2.0
        self.slip_abs = float(costs["slippage"])
        self.slip_pct = float(costs["slippage_pct"]) / 100.0
        self.comm_pct = float(costs["commission_pct"]) / 100.0
        self.comm_unit = float(costs["commission_per_unit"])
        self.comm_order = float(costs["commission_per_order"])
        sz = cfg["sizing"]
        self.size_mode = sz["mode"]
        self.size_value = float(sz["value"])
        self.max_lev = None if sz.get("max_leverage") in (None, 0) else float(sz["max_leverage"])
        self.size_step = float(sz.get("size_step") or 0.0)
        self.min_size = float(sz.get("min_size") or 0.0)
        ex = cfg["execution"]
        self.intrabar = ex["intrabar"]
        self.oco = bool(ex["oco"])
        self.close_at_end = bool(ex["close_at_end"])
        self.fill_at_close = ex.get("market_fill", "next_open") == "signal_close"
        self.counters: dict[str, int] = {}
        self._time_override = None
        self.capital = float(cfg["capital"])
        self._id = 0
        self.i = 0
        self.trades: list[Trade] = []
        self.events: list[dict] = []

    # ------------------------------------------------------------------ utils
    def next_id(self) -> int:
        self._id += 1
        return self._id

    def log_event(self, kind: str, message: str, state: State | None = None) -> None:
        ev = {"time": self.times[self.i] if hasattr(self, "times") else None, "bar": self.i,
              "type": kind, "message": message}
        (state.events if state is not None else self.events).append(ev)

    def now(self, i: int):
        """Timestamp of a fill on bar i: the bar's open time, or its close time for close fills."""
        return self._time_override if self._time_override is not None else self.times[i]

    def unrealized(self, pos: Position | None, price: float) -> float:
        if pos is None:
            return 0.0
        return pos.direction * (price - pos.entry_price) * pos.size * self.mult

    def _slip(self, price: float) -> float:
        return self.slip_abs + abs(price) * self.slip_pct

    def _commission(self, qty: float, price: float) -> float:
        return qty * abs(price) * self.mult * self.comm_pct + qty * self.comm_unit + self.comm_order

    def _round_size(self, size: float) -> float:
        if self.size_step > 0:
            return math.floor(size / self.size_step + 1e-9) * self.size_step
        return size

    # -------------------------------------------------------------------- run
    def run(self, df: pd.DataFrame) -> RunResult:
        prepared = self.strategy.prepare(df.copy())
        if not isinstance(prepared, pd.DataFrame):
            raise TypeError("prepare() must return a DataFrame")
        if len(prepared) != len(df) or not prepared.index.equals(df.index):
            raise ValueError("prepare() must keep the same rows/index (add columns, don't drop or shift rows)")
        for c in ("open", "high", "low", "close"):
            if not np.allclose(prepared[c].to_numpy(), df[c].to_numpy(), equal_nan=True):
                raise ValueError(f"prepare() must not modify the '{c}' column")

        self.data = prepared
        self.times = list(prepared.index)
        self.columns = {c: prepared[c].to_numpy() for c in prepared.columns}
        self.opens = prepared["open"].tolist()
        self.highs = prepared["high"].tolist()
        self.lows = prepared["low"].tolist()
        self.closes = prepared["close"].tolist()
        n = len(prepared)
        self.bar_step = pd.Series(prepared.index).diff().median() if n > 1 else pd.Timedelta(0)

        self.state = State(cash=self.capital)
        ctx = Context(self)
        equity = np.empty(n)
        cash = np.empty(n)
        in_pos = np.zeros(n, dtype=bool)

        self.i = 0
        self.strategy.on_start(ctx)
        for i in range(n):
            self.i = i
            if self.state.active():
                self.state = self._simulate_bar(self.state, i)
            st = self.state
            self.events.extend(st.events)
            st.events = []
            closed, st.new_trades = st.new_trades, []
            for t in closed:
                self.trades.append(t)
                self.strategy.on_trade_closed(t, ctx)
            equity[i] = st.cash + self.unrealized(st.position, self.closes[i])
            cash[i] = st.cash
            in_pos[i] = st.position is not None
            self.strategy.on_bar(Bar(self, i), ctx)
            if self.fill_at_close and (st.close_requests or any(o.type == "market" for o in st.pending)):
                self._fill_at_close(st, i)
                self.events.extend(st.events)
                st.events = []
                closed, st.new_trades = st.new_trades, []
                for t in closed:
                    self.trades.append(t)
                    self.strategy.on_trade_closed(t, ctx)
                equity[i] = st.cash + self.unrealized(st.position, self.closes[i])
                cash[i] = st.cash
                in_pos[i] = st.position is not None
            if st.pending:
                keep = []
                for o in st.pending:
                    if o.expiry_bars is not None and i - o.created_index >= o.expiry_bars:
                        self.log_event("expire", f"order {o.id} ({o.type} {'buy' if o.side > 0 else 'sell'} "
                                                 f"@ {o.price}) expired unfilled")
                    else:
                        keep.append(o)
                st.pending = keep
        self.strategy.on_end(ctx)

        st = self.state
        if st.position is not None and self.close_at_end:
            self._exit(st, n - 1, 1.0, self.closes[-1], "end_of_data", "market")
            self.events.extend(st.events)
            st.events = []
            self.trades.extend(st.new_trades)
            st.new_trades = []
            equity[-1] = st.cash
            cash[-1] = st.cash
        elif st.position is not None:
            self.log_event("open_at_end", "a position was still open at the end of data (not counted)")

        eq = pd.DataFrame({"equity": equity, "cash": cash, "in_position": in_pos}, index=prepared.index)
        return RunResult(self.symbol, self.trades, eq, self.events, prepared, self.cfg, dict(self.counters))

    def _fill_at_close(self, st: State, i: int) -> None:
        """execution.market_fill = signal_close: market orders fill at the close of the bar that placed them."""
        c = self.closes[i]
        self._time_override = self.times[i] + self.bar_step
        try:
            self._fill_at_close_inner(st, i, c)
        finally:
            self._time_override = None

    def _fill_at_close_inner(self, st: State, i: int, c: float) -> None:
        for frac, reason in st.close_requests:
            if st.position is not None:
                self._exit(st, i, frac, c, reason, "market")
        st.close_requests = []
        market = [o for o in st.pending if o.type == "market"]
        st.pending = [o for o in st.pending if o.type != "market"]
        for k, od in enumerate(market):
            if st.position is not None:
                self.log_event("reject", f"order {od.id}: market entry ignored, position already open", st)
                continue
            if self._fill_entry(st, i, od, c, "market") and self.oco:
                for other in st.pending + market[k + 1:]:
                    self.log_event("cancel", f"order {other.id} cancelled (OCO: order {od.id} filled)", st)
                st.pending = []
                return

    # ------------------------------------------------------------ bar logic
    def _simulate_bar(self, st: State, i: int) -> State:
        o, h, l, c = self.opens[i], self.highs[i], self.lows[i], self.closes[i]
        down_first = (o, l, h, c)
        up_first = (o, h, l, c)
        heuristic = down_first if c >= o else up_first
        if self.intrabar == "ohlc" or h == l:
            s = st.clone()
            self._run_path(s, i, heuristic)
            return s
        s1 = st.clone()
        self._run_path(s1, i, down_first)
        s2 = st.clone()
        self._run_path(s2, i, up_first)
        e1 = s1.cash + self.unrealized(s1.position, c)
        e2 = s2.cash + self.unrealized(s2.position, c)
        if abs(e1 - e2) <= 1e-9 * max(1.0, abs(e1)):
            # same outcome either way: use the more natural path (keeps event ordering realistic)
            return s1 if heuristic is down_first else s2
        if self.intrabar == "worst":
            return s1 if e1 < e2 else s2
        return s1 if e1 > e2 else s2

    def _run_path(self, st: State, i: int, path: tuple) -> None:
        o = path[0]
        # 1. stop / target gapped through at the open
        pos = st.position
        if pos is not None:
            pos.touch(o)
            self._gap_exit(st, i, o)
        # 2. strategy close requests (market, at the open)
        if st.close_requests:
            for frac, reason in st.close_requests:
                if st.position is not None:
                    self._exit(st, i, frac, o, reason, "market")
            st.close_requests = []
        # 3. entries at the open
        if st.pending:
            self._entries_at_open(st, i, o)
        # 4. walk the intrabar path
        cur = o
        for p in path[1:]:
            self._walk(st, i, cur, p)
            cur = p

    def _stop_reason(self, pos: Position) -> str:
        if pos.initial_stop is not None and pos.stop_loss == pos.initial_stop:
            return "stop_loss"
        if pos.stop_loss == pos.entry_price:
            return "breakeven_stop"
        return "trailing_stop"

    def _gap_exit(self, st: State, i: int, o: float) -> None:
        pos = st.position
        d = pos.direction
        if pos.stop_loss is not None and d * (o - pos.stop_loss) <= 0:
            self._exit(st, i, 1.0, o, self._stop_reason(pos), "stop")
        elif pos.take_profit is not None and d * (o - pos.take_profit) >= 0:
            self._exit(st, i, 1.0, o, "take_profit", "limit")

    def _entries_at_open(self, st: State, i: int, o: float) -> None:
        orders = st.pending
        st.pending = []
        for k, od in enumerate(orders):
            if od.type == "market":
                if st.position is not None:
                    self.log_event("reject", f"order {od.id}: market entry ignored, position already open", st)
                    continue
                filled = self._fill_entry(st, i, od, o, "market")
            else:
                if st.position is not None:
                    st.pending.append(od)
                    continue
                gapped = (od.type == "stop" and od.side * (o - od.price) >= 0) or \
                         (od.type == "limit" and od.side * (od.price - o) >= 0)
                if not gapped:
                    st.pending.append(od)
                    continue
                filled = self._fill_entry(st, i, od, o, od.type)
            if filled and self.oco:
                for other in st.pending + orders[k + 1:]:
                    self.log_event("cancel", f"order {other.id} cancelled (OCO: order {od.id} filled)", st)
                st.pending = []
                return

    def _walk(self, st: State, i: int, a: float, b: float) -> None:
        if a == b:
            return
        up = b > a
        while True:
            pos = st.position
            level = None
            if pos is not None:
                for lvl in (pos.stop_loss, pos.take_profit):
                    if lvl is None:
                        continue
                    if (a < lvl <= b) if up else (b <= lvl < a):
                        if level is None or (lvl < level if up else lvl > level):
                            level = lvl
            else:
                for od in st.pending:
                    if od.triggers_up() != up:
                        continue
                    lvl = od.price
                    if (a < lvl <= b) if up else (b <= lvl < a):
                        if level is None or (lvl < level if up else lvl > level):
                            level = lvl
            if level is None:
                break
            # exits at this level
            pos = st.position
            if pos is not None:
                pos.touch(level)
                if pos.stop_loss is not None and level == pos.stop_loss:
                    self._exit(st, i, 1.0, level, self._stop_reason(pos), "stop")
                elif pos.take_profit is not None and level == pos.take_profit:
                    self._exit(st, i, 1.0, level, "take_profit", "limit")
            # entries at this level (a reversal at the same price is possible)
            if st.position is None and st.pending:
                for od in list(st.pending):
                    if od.triggers_up() == up and od.price == level:
                        st.pending.remove(od)
                        if self._fill_entry(st, i, od, level, od.type):
                            if self.oco:
                                for other in st.pending:
                                    self.log_event("cancel", f"order {other.id} cancelled (OCO: order {od.id} filled)", st)
                                st.pending = []
                            break
            if st.position is not None:
                st.position.touch(level)
            a = level
        if st.position is not None:
            st.position.touch(b)

    # ---------------------------------------------------------- fills
    def _fill_entry(self, st: State, i: int, od: Order, raw: float, kind: str) -> bool:
        d = od.side
        friction = self.half_spread + (self._slip(raw) if kind in ("market", "stop") else 0.0)
        fill = raw + d * friction
        sl = od.stop_loss
        if sl is None and od.sl_distance is not None:
            sl = fill - d * od.sl_distance
        tp = od.take_profit
        if tp is None and od.tp_distance is not None:
            tp = fill + d * od.tp_distance
        if tp is None and od.rr is not None and sl is not None:
            tp = fill + d * od.rr * abs(fill - sl)
        label = f"order {od.id} ({kind} {'buy' if d > 0 else 'sell'} @ {raw:.6g})"
        if sl is not None and d * (raw - sl) <= 0:
            self.log_event("reject", f"{label}: stop loss {sl:.6g} is at/through the entry price", st)
            return False
        if tp is not None and d * (tp - raw) <= 0:
            self.log_event("reject", f"{label}: take profit {tp:.6g} is at/through the entry price", st)
            return False

        equity = st.cash
        if equity <= 0:
            self.log_event("reject", f"{label}: account equity is {equity:.2f}", st)
            return False
        if od.size is not None:
            size = float(od.size)
        elif self.size_mode in ("risk_percent", "risk_cash"):
            if sl is None:
                self.log_event("reject", f"{label}: risk-based sizing needs a stop loss", st)
                return False
            pct = od.risk_pct if od.risk_pct is not None else self.size_value
            risk_amount = equity * pct / 100.0 if self.size_mode == "risk_percent" else self.size_value
            size = risk_amount / (abs(fill - sl) * self.mult)
        elif self.size_mode == "fixed_size":
            size = self.size_value
        else:  # percent_equity
            size = equity * self.size_value / 100.0 / (fill * self.mult)
        if self.max_lev is not None:
            cap = equity * self.max_lev / (abs(fill) * self.mult)
            if size > cap:
                self.log_event("cap", f"{label}: size {size:.6g} capped to {cap:.6g} by max_leverage", st)
                size = cap
        size = self._round_size(size)
        if size <= 0 or size < self.min_size:
            self.log_event("reject", f"{label}: size {size:.6g} below minimum", st)
            return False

        comm = self._commission(size, fill)
        st.cash -= comm
        risk_cash = abs(fill - sl) * size * self.mult if sl is not None else math.nan
        pos = Position(
            id=od.id, direction=d, size=size, initial_size=size, entry_price=fill,
            entry_time=self.now(i), entry_index=i, stop_loss=sl, take_profit=tp,
            initial_stop=sl, initial_target=tp, risk_cash=risk_cash, equity_at_entry=equity,
            entry_commission=comm, entry_type=kind, tag=od.tag,
            friction_cost=friction * size * self.mult,
        )
        pos.touch(raw)
        st.position = pos
        self.log_event("entry", f"{label} filled at {fill:.6g} size {size:.6g} "
                                f"SL={'none' if sl is None else f'{sl:.6g}'} TP={'none' if tp is None else f'{tp:.6g}'}", st)
        return True

    def _exit(self, st: State, i: int, fraction: float, raw: float, reason: str, kind: str) -> None:
        pos = st.position
        d = pos.direction
        friction = self.half_spread + (self._slip(raw) if kind in ("market", "stop") else 0.0)
        fill = raw - d * friction
        if fraction >= 1.0 - 1e-9:
            qty = pos.size
        else:
            qty = self._round_size(pos.size * fraction)
            if qty <= 0:
                self.log_event("reject", f"partial close of {fraction:.0%} rounds to zero size", st)
                return
            if qty >= pos.size - TINY:
                qty = pos.size
        gross = d * (fill - pos.entry_price) * qty * self.mult
        comm = self._commission(qty, fill)
        st.cash += gross - comm
        pos.touch(raw)
        pos.realized_gross += gross
        pos.exit_commission += comm
        pos.exit_value += fill * qty
        pos.exit_qty += qty
        pos.friction_cost += friction * qty * self.mult
        pos.size -= qty
        pos.last_exit_reason = reason
        if pos.size > TINY * max(1.0, pos.initial_size):
            pos.partial_exits += 1
            self.log_event("partial_exit", f"closed {qty:.6g} at {fill:.6g} ({reason}), {pos.size:.6g} left", st)
            return
        st.position = None
        st.new_trades.append(self._make_trade(pos, i))
        self.log_event("exit", f"position {pos.id} closed at {fill:.6g} ({reason})", st)

    def _make_trade(self, pos: Position, i: int) -> Trade:
        commission = pos.entry_commission + pos.exit_commission
        net = pos.realized_gross - commission
        risk = pos.risk_cash
        r = net / risk if risk and risk > 0 else math.nan
        planned = math.nan
        if pos.initial_stop is not None and pos.initial_target is not None:
            planned = abs(pos.initial_target - pos.entry_price) / abs(pos.entry_price - pos.initial_stop)
        unit_risk = abs(pos.entry_price - pos.initial_stop) if pos.initial_stop is not None else math.nan
        mfe = pos.direction * (pos.best_price - pos.entry_price) / unit_risk if unit_risk else math.nan
        mae = pos.direction * (pos.worst_price - pos.entry_price) / unit_risk if unit_risk else math.nan
        return Trade(
            id=pos.id, symbol=self.symbol, direction="long" if pos.direction == 1 else "short",
            entry_time=pos.entry_time, entry_price=pos.entry_price, exit_time=self.now(i),
            exit_price=pos.exit_value / pos.exit_qty if pos.exit_qty else math.nan,
            size=pos.initial_size,
            stop_loss=pos.initial_stop if pos.initial_stop is not None else math.nan,
            take_profit=pos.initial_target if pos.initial_target is not None else math.nan,
            exit_reason=pos.last_exit_reason, entry_type=pos.entry_type,
            gross_pnl=pos.realized_gross, commission=commission, friction_cost=pos.friction_cost,
            net_pnl=net, risk_cash=risk, r_multiple=r, planned_rr=planned,
            return_pct=net / pos.equity_at_entry * 100.0 if pos.equity_at_entry else math.nan,
            bars_held=i - pos.entry_index, mfe_r=mfe, mae_r=min(mae, 0.0) if not math.isnan(mae) else mae,
            partial_exits=pos.partial_exits, tag=pos.tag,
        )
