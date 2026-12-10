"""Hand-checked fill mechanics. Every number here can be verified with a pencil."""
import math

import numpy as np
import pandas as pd
import pytest

from backtester.config import DEFAULTS, deep_merge
from backtester.data import generate_synthetic
from backtester.engine import Engine
from backtester.strategy import Strategy


def bars(rows, start="2024-01-01", freq="h"):
    o, h, l, c = zip(*rows)
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": 1.0},
                        index=pd.DatetimeIndex(pd.date_range(start, periods=len(rows), freq=freq), name="time"))


class Scripted(Strategy):
    """Runs script[i](ctx) on bar i."""
    params = {"script": {}}

    def on_bar(self, bar, ctx):
        fn = self.p.script.get(bar.i)
        if fn:
            fn(ctx)


def run(rows, script, **cfg_over):
    cfg = deep_merge(DEFAULTS, cfg_over)
    eng = Engine(Scripted({"script": script}), cfg, "TEST")
    return eng.run(bars(rows))


FLAT = (100, 100.5, 99.5, 100)


def test_market_order_fills_next_open_and_stop_loss_is_minus_1R():
    rows = [FLAT, (101, 101, 100, 100.5), (100.5, 100.6, 95, 96), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=97)})
    (t,) = res.trades
    assert t.entry_price == 101 and t.entry_time == res.data.index[1]
    assert t.exit_price == 97 and t.exit_reason == "stop_loss"
    assert t.r_multiple == pytest.approx(-1.0)
    assert t.net_pnl == pytest.approx(-100.0)          # 1% of 10,000
    assert t.size == pytest.approx(100 / 4)
    assert res.equity["equity"].iloc[-1] == pytest.approx(9900)


def test_take_profit_with_rr():
    rows = [FLAT, (100, 100.2, 99.8, 100), (100, 104.5, 99.5, 104), FLAT]
    res = run(rows, {0: lambda c: c.buy(sl_distance=2, rr=2)})
    (t,) = res.trades
    assert t.take_profit == 104 and t.exit_price == 104
    assert t.r_multiple == pytest.approx(2.0) and t.exit_reason == "take_profit"


def test_gap_through_stop_fills_at_open_worse_than_stop():
    rows = [FLAT, (100, 100.5, 99.5, 100), (95, 96, 94, 95), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98)})
    (t,) = res.trades
    assert t.exit_price == 95
    assert t.r_multiple == pytest.approx(-2.5)


def test_gap_through_target_fills_at_better_open():
    rows = [FLAT, (100, 100.5, 99.5, 100), (106, 107, 105, 106), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98, take_profit=104)})
    assert res.trades[0].exit_price == 106


@pytest.mark.parametrize("mode,expected", [("worst", "stop_loss"), ("best", "take_profit")])
def test_same_bar_stop_and_target_ambiguity(mode, expected):
    rows = [FLAT, (100, 100.2, 99.8, 100), (100, 103, 97, 100), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98, take_profit=102)}, execution={"intrabar": mode})
    assert res.trades[0].exit_reason == expected


def test_ohlc_heuristic_uses_candle_colour():
    # bullish bar -> O,L,H,C -> low first -> stop
    rows = [FLAT, (100, 100.2, 99.8, 100), (100, 103, 97, 102.5), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98, take_profit=102)}, execution={"intrabar": "ohlc"})
    assert res.trades[0].exit_reason == "stop_loss"
    # bearish bar -> O,H,L,C -> high first -> target
    rows = [FLAT, (100, 100.2, 99.8, 100), (100, 103, 97, 97.5), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98, take_profit=102)}, execution={"intrabar": "ohlc"})
    assert res.trades[0].exit_reason == "take_profit"


def test_market_entry_and_stop_on_entry_bar():
    rows = [FLAT, (100, 100.5, 97, 98), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98.5)})
    (t,) = res.trades
    assert t.entry_time == t.exit_time and t.exit_price == 98.5


def test_limit_entry_fills_at_limit_and_gapped_limit_at_open():
    rows = [FLAT, (100, 100.5, 98.8, 99.5), FLAT, FLAT]
    res = run(rows, {0: lambda c: c.buy(type="limit", price=99, stop_loss=97, take_profit=200)})
    assert res.trades[0].entry_price == 99 and res.trades[0].entry_type == "limit"
    rows = [FLAT, (98, 98.5, 97.8, 98.2), FLAT, FLAT]
    res = run(rows, {0: lambda c: c.buy(type="limit", price=99, stop_loss=97, take_profit=200)})
    assert res.trades[0].entry_price == 98


def test_stop_entry_with_slippage_and_spread():
    rows = [FLAT, (100, 102, 99.9, 101.8), FLAT, FLAT]
    res = run(rows, {0: lambda c: c.buy(type="stop", price=101, stop_loss=99, take_profit=200)},
              costs={"slippage": 0.1, "spread": 0.2})
    t = res.trades[0]
    assert t.entry_price == pytest.approx(101 + 0.1 + 0.1)   # stop + half spread + slippage


def test_order_never_fills_on_the_bar_it_was_placed():
    # bar 1 trades through 99 but the limit is placed at bar 1's close: must not fill on bar 1
    rows = [FLAT, (100, 100.5, 98, 100), (100, 100.5, 99.5, 100), FLAT]
    res = run(rows, {1: lambda c: c.buy(type="limit", price=99, stop_loss=97, take_profit=200, expiry_bars=1)})
    assert res.trades == []


def test_expiry_and_oco():
    rows = [FLAT, (100, 101.5, 99.8, 101.2), (101, 101.2, 98, 98.5), FLAT, FLAT]

    def place(c):
        c.buy(type="stop", price=101, stop_loss=99, take_profit=300)
        c.sell(type="stop", price=98.5, stop_loss=101, take_profit=1)
    res = run(rows, {0: place})
    assert len(res.trades) == 1 and res.trades[0].direction == "long"    # short leg was cancelled
    assert any(e["type"] == "cancel" for e in res.events)
    res = run([FLAT] * 6, {0: lambda c: c.buy(type="limit", price=90, stop_loss=85, expiry_bars=2)})
    assert any(e["type"] == "expire" for e in res.events) and res.trades == []


def test_partial_close_and_reversal():
    rows = [FLAT, (100, 100.5, 99.5, 100), (102, 102.5, 101.5, 102), (104, 104.5, 103.5, 104),
            (106, 106.5, 105.5, 106), FLAT]

    def reverse(c):
        c.close()
        c.sell(stop_loss=110, size=1)
    res = run(rows, {0: lambda c: c.buy(stop_loss=98, size=10),
                     1: lambda c: c.close(0.5),
                     2: reverse})
    long_t, short_t = res.trades
    assert long_t.partial_exits == 1
    assert long_t.exit_price == pytest.approx((102 * 5 + 104 * 5) / 10)
    assert long_t.net_pnl == pytest.approx(5 * 2 + 5 * 4)
    assert short_t.direction == "short" and short_t.entry_price == 104
    assert short_t.exit_reason == "end_of_data"


def test_breakeven_and_trailing_labels():
    rows = [FLAT, (100, 100.5, 99.5, 100), (100, 103, 99.8, 102.5), (102, 102.2, 99, 99.5), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98),
                     2: lambda c: c.move_stop_to_breakeven()})
    t = res.trades[0]
    assert t.exit_reason == "breakeven_stop" and t.net_pnl == pytest.approx(0)


def test_commissions_and_cash_identity():
    rows = [FLAT, (100, 100.5, 99.5, 100), (101, 103, 100.5, 102), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=98, take_profit=102, size=10)},
              costs={"commission_pct": 0.1, "commission_per_order": 1.0})
    t = res.trades[0]
    exp_comm = (10 * 100 * 0.001 + 1) + (10 * 102 * 0.001 + 1)
    assert t.commission == pytest.approx(exp_comm)
    assert t.net_pnl == pytest.approx(20 - exp_comm)
    assert res.equity["equity"].iloc[-1] == pytest.approx(10000 + t.net_pnl)


def test_leverage_cap_and_size_step():
    rows = [FLAT, (100, 100.5, 99.5, 100), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=99.9)},
              sizing={"max_leverage": 2, "size_step": 1})
    assert res.trades[0].size == 200     # risk sizing wants 1000 units, capped at 2x equity / 100


def test_risk_sizing_requires_stop():
    res = run([FLAT] * 4, {0: lambda c: c.buy()})
    assert res.trades == [] and any(e["type"] == "reject" for e in res.events)


def test_invalid_stop_after_gap_is_rejected():
    rows = [FLAT, (96, 96.5, 95.5, 96), FLAT]
    res = run(rows, {0: lambda c: c.buy(stop_loss=97)})
    assert res.trades == [] and any("stop loss" in e["message"] for e in res.events)


def test_short_trade_math():
    rows = [FLAT, (100, 100.5, 99.5, 100), (99, 99.2, 94, 95), FLAT]
    res = run(rows, {0: lambda c: c.sell(stop_loss=102, rr=2)})
    t = res.trades[0]
    assert t.take_profit == 96 and t.exit_price == 96 and t.r_multiple == pytest.approx(2)


class RandomTrader(Strategy):
    params = {"seed": 1}

    def on_start(self, ctx):
        self.rng = np.random.default_rng(self.p.seed)

    def on_bar(self, bar, ctx):
        r = self.rng.random()
        if ctx.is_flat and r < 0.05:
            side = ctx.buy if self.rng.random() < 0.5 else ctx.sell
            kind = self.rng.choice(["market", "limit", "stop"])
            px = bar.close * (1 + self.rng.normal(0, 0.003))
            kw = {} if kind == "market" else {"type": kind, "price": px, "expiry_bars": 5}
            side(sl_distance=bar.close * 0.01, rr=float(self.rng.uniform(0.5, 3)), **kw)
        elif not ctx.is_flat and r < 0.02:
            ctx.close(0.5 if self.rng.random() < 0.5 else 1.0)
        elif not ctx.is_flat and r < 0.04:
            ctx.move_stop_to_breakeven()


@pytest.mark.parametrize("mode", ["worst", "best", "ohlc"])
def test_accounting_identity_random_strategy(mode):
    df = generate_synthetic(3000, "h", seed=3)
    cfg = deep_merge(DEFAULTS, {"execution": {"intrabar": mode},
                                "costs": {"spread": 0.02, "slippage": 0.01, "commission_pct": 0.05}})
    res = Engine(RandomTrader(), cfg, "X").run(df)
    assert len(res.trades) > 20
    total = sum(t.net_pnl for t in res.trades)
    assert res.equity["equity"].iloc[-1] == pytest.approx(10000 + total, rel=1e-9)
    for t in res.trades:
        # stops never fill better than their price, R of a plain stop-out is <= -1
        if t.exit_reason == "stop_loss" and t.partial_exits == 0:
            assert t.r_multiple <= -1 + 1e-9


def test_worst_is_never_better_than_best():
    df = generate_synthetic(3000, "h", seed=5)
    finals = {}
    for mode in ("worst", "ohlc", "best"):
        cfg = deep_merge(DEFAULTS, {"execution": {"intrabar": mode}})
        finals[mode] = Engine(RandomTrader({"seed": 9}), cfg, "X").run(df).equity["equity"].iloc[-1]
    assert finals["worst"] <= finals["best"]


def test_prepare_cannot_drop_rows():
    class Bad(Strategy):
        def prepare(self, df):
            return df.dropna().iloc[5:]

        def on_bar(self, bar, ctx):
            pass
    with pytest.raises(ValueError):
        Engine(Bad(), deep_merge(DEFAULTS, {}), "X").run(bars([FLAT] * 10))


def test_unknown_param_rejected():
    with pytest.raises(ValueError):
        Scripted({"nope": 1})


def test_signal_close_fills_at_the_signal_bar_close():
    rows = [FLAT, (100, 101, 99, 100.7), (100.5, 103, 100.4, 102.5), (102.6, 102.8, 102.0, 102.2), FLAT]

    def place(c):
        c.buy(stop_loss=99.5, take_profit=110, size=1)
    res = run(rows, {1: place, 3: lambda c: c.close(reason="time_exit")},
              execution={"market_fill": "signal_close"}, costs={"spread": 0.2})
    (t,) = res.trades
    assert t.entry_time == res.data.index[2] and t.entry_price == pytest.approx(100.7 + 0.1)   # close of bar 1
    assert t.exit_time == res.data.index[4] and t.exit_price == pytest.approx(102.2 - 0.1)
    assert t.exit_reason == "time_exit"
    # equity at the entry bar reflects only the half spread paid
    assert res.equity["equity"].iloc[1] == pytest.approx(10000 - 0.1)
    assert res.equity["equity"].iloc[-1] == pytest.approx(10000 + t.net_pnl)


def test_signal_close_position_is_checked_from_next_bar():
    # entry at close 100.7 of bar 1; bar 2 opens below the stop -> stopped at the open of bar 2
    rows = [FLAT, (100, 101, 99, 100.7), (99, 99.5, 98.5, 99.2), FLAT]
    res = run(rows, {1: lambda c: c.buy(stop_loss=99.5, size=1)}, execution={"market_fill": "signal_close"})
    t = res.trades[0]
    assert t.entry_time == res.data.index[2] and t.exit_price == 99 and t.exit_reason == "stop_loss"


def test_counters_and_extra_columns():
    class Counter(Strategy):
        def on_bar(self, bar, ctx):
            ctx.count("bars")
            if bar.spread > 5:
                ctx.count("wide_spread")
    df = bars([FLAT] * 6)
    df["spread"] = [1, 2, 9, 9, 1, 1]
    res = Engine(Counter(), deep_merge(DEFAULTS, {}), "X").run(df)
    assert res.counters == {"bars": 6, "wide_spread": 2}
