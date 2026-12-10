"""Scenario tests for strategies/gbpusd_london_crt: each rule of the spec on hand-built M5 days."""
import numpy as np
import pandas as pd
import pytest

from backtester.config import DEFAULTS, deep_merge, load_config
from backtester.engine import Engine
from backtester.loader import STRATEGIES_DIR, load_strategy_class
from backtester.lookahead import check_lookahead

SDIR = STRATEGIES_DIR / "gbpusd_london_crt"
CRT = load_strategy_class(SDIR)
CFG = load_config(SDIR)
DAY = "2025-03-04"            # a Tuesday
CRL, CRH = 1.2700, 1.2780     # anchor range used by the scenarios


def day_bars(script: dict, spread=8, end="13:00"):
    """Quiet M5 bars inside the range for the whole day; `script` overrides bars by 'HH:MM' -> (o,h,l,c)."""
    idx = pd.date_range(f"{DAY} 00:00", f"{DAY} {end}", freq="5min")
    rows = []
    for t in idx:
        o, h, l, c = 1.2740, 1.2742, 1.2738, 1.2740
        hhmm = t.strftime("%H:%M")
        if hhmm == "08:10":
            o, h, l, c = 1.2740, CRH, 1.2738, 1.2741          # anchor high
        if hhmm == "08:40":
            o, h, l, c = 1.2740, 1.2741, CRL, 1.2739          # anchor low
        if hhmm in script:
            o, h, l, c = script[hhmm]
        rows.append((o, h, l, c))
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=pd.DatetimeIndex(idx, name="time"))
    df["volume"] = 100.0
    df["spread"] = float(spread) if np.isscalar(spread) else spread
    return df


LONG_SETUP = {
    "09:00": (1.2740, 1.2741, 1.2730, 1.2731),
    "09:05": (1.2731, 1.2732, 1.2695, 1.2697),   # sweep below CRL, closes below (no reclaim yet)
    "09:10": (1.2697, 1.2699, 1.2690, 1.2692),   # sweep extreme 1.2690
    "09:15": (1.2692, 1.2702, 1.2691, 1.2701),   # reclaim: close > CRL
    "09:20": (1.2701, 1.2706, 1.2700, 1.2704),   # pivot high 1.2706 (confirmed at 09:30 close)
    "09:25": (1.2704, 1.2705, 1.2698, 1.2699),
    "09:30": (1.2699, 1.2701, 1.2697, 1.2698),
    "09:35": (1.2698, 1.2709, 1.2697, 1.2708),   # MSS: close 1.2708 > 1.2706 -> buy at 09:40
}


def run(df, params=None, **cfg_over):
    cfg = deep_merge(CFG, cfg_over)
    eng = Engine(CRT(params or {}), cfg, "GBPUSD")
    return eng.run(df)


def test_long_setup_entry_stop_target_and_sizing():
    script = dict(LONG_SETUP)
    script["10:30"] = (1.2760, 1.2785, 1.2758, 1.2770)     # target CRH 1.2780 reached
    res = run(day_bars(script))
    (t,) = res.trades
    assert t.direction == "long" and t.entry_time == pd.Timestamp(f"{DAY} 09:40")
    assert t.entry_price == pytest.approx(1.2708 + 0.00004)          # close + half spread
    assert t.stop_loss == pytest.approx(1.2690 - 0.0004)
    assert t.take_profit == pytest.approx(CRH) and t.exit_reason == "take_profit"
    assert t.planned_rr >= 2
    # 0.25% of 10,000 = $25 / (stop pips x $10), rounded DOWN to 0.01 lots
    stop_pips = (t.entry_price - t.stop_loss) / 0.0001
    assert t.size == pytest.approx(np.floor(25 / (stop_pips * 10) / 0.01 + 1e-9) * 0.01)
    assert t.risk_cash <= 25 + 1e-9
    # costs: spread in prices, $2/lot/fill slippage equivalent on both fills
    assert t.commission == pytest.approx(2 * 2.0 * t.size)
    assert res.counters["entries_long"] == 1


def test_pivot_formed_before_the_sweep_is_not_used():
    script = {
        "09:00": (1.2740, 1.2741, 1.2706, 1.2707),
        "09:05": (1.2707, 1.2709, 1.2703, 1.2705),
        "09:10": (1.2705, 1.2708, 1.2702, 1.2704),
        "09:15": (1.2704, 1.2712, 1.2703, 1.2710),   # pivot high 1.2712, formed BEFORE the sweep
        "09:20": (1.2710, 1.2711, 1.2703, 1.2704),
        "09:25": (1.2704, 1.2706, 1.2695, 1.2701),   # sweep + reclaim (pivot confirmed at this close)
        "09:30": (1.2701, 1.2715, 1.2700, 1.2714),   # close > 1.2712 with RR ~2.9: NOT an MSS
    }
    res = run(day_bars(script))
    assert res.trades == []
    assert "rejected_rr_below_2" not in res.counters and "entries_long" not in res.counters


def test_mss_must_be_a_later_candle_than_the_reclaim():
    script = {
        "09:00": (1.2740, 1.2741, 1.2696, 1.2697),   # sweep, closes below CRL
        "09:05": (1.2697, 1.2697, 1.2692, 1.2693),
        "09:10": (1.2693, 1.2695, 1.2690, 1.2691),
        "09:15": (1.2691, 1.2699, 1.2690, 1.2698),   # post-sweep pivot high 1.2699
        "09:20": (1.2698, 1.2698, 1.2692, 1.2693),
        "09:25": (1.2693, 1.2696, 1.2691, 1.2694),   # pivot confirmed; still below CRL
        "09:30": (1.2694, 1.2706, 1.2693, 1.2705),   # reclaim AND close > pivot: same candle -> no entry
        "09:35": (1.2705, 1.2705, 1.2698, 1.2699),   # close == pivot: not strictly above
    }
    res = run(day_bars(script))
    assert all(t.entry_time != pd.Timestamp(f"{DAY} 09:35") for t in res.trades)
    # the first valid MSS is the 09:40 candle (close 1.2740), whose RR is < 2
    assert res.trades == [] and res.counters.get("rejected_rr_below_2") == 1


def test_both_sides_swept_invalidates_day():
    script = dict(LONG_SETUP)
    script["09:25"] = (1.2704, 1.2790, 1.2698, 1.2699)   # trades above CRH before entry
    res = run(day_bars(script))
    assert res.trades == [] and res.counters.get("invalidated_both_sides_swept") == 1


def test_opposite_boundary_touch_invalidates():
    script = dict(LONG_SETUP)
    script["09:25"] = (1.2704, CRH, 1.2698, 1.2699)      # touches CRH exactly
    res = run(day_bars(script))
    assert res.trades == [] and res.counters.get("invalidated_opposite_boundary_reached") == 1


def test_rr_filter_rejects_and_ends_day():
    script = dict(LONG_SETUP)
    script["09:10"] = (1.2697, 1.2699, 1.2672, 1.2692)   # deeper sweep: RR = 0.0072 / 0.0040 = 1.8 < 2
    res = run(day_bars(script))
    assert res.trades == [] and res.counters.get("rejected_rr_below_2") == 1


def test_touching_the_boundary_is_not_a_sweep():
    script = {
        "09:00": (1.2740, 1.2741, 1.2702, 1.2703),
        "09:05": (1.2703, 1.2704, CRL, 1.2701),      # low == CRL exactly: a touch, not a sweep
        "09:10": (1.2701, 1.2703, CRL, 1.2702),
        "09:15": (1.2702, 1.2709, 1.2701, 1.2707),   # pivot high 1.2709
        "09:20": (1.2707, 1.2708, 1.2703, 1.2704),
        "09:25": (1.2704, 1.2705, 1.2702, 1.2703),
        "09:30": (1.2703, 1.2712, 1.2702, 1.2711),   # would be an MSS if the touch were a sweep
    }
    res = run(day_bars(script))
    assert "setups_long_sweep" not in res.counters and res.trades == []


def test_spread_filter():
    df = day_bars(LONG_SETUP)
    df.loc[pd.Timestamp(f"{DAY} 09:35"), "spread"] = 11      # 1.1 pip on the MSS candle
    res = run(df)
    assert res.trades == [] and res.counters.get("rejected_spread_above_1pip") == 1


def test_news_filter(tmp_path):
    f = tmp_path / "news.csv"
    f.write_text("time,currency,impact\n2025-03-04 09:50:00,USD,High\n")
    res = run(day_bars(LONG_SETUP), {"news_file": str(f)})
    assert res.trades == [] and res.counters.get("rejected_news_window") == 1
    f.write_text("time,currency,impact\n2025-03-04 09:50:00,JPY,High\n")   # other currency: ignored
    assert len(run(day_bars(LONG_SETUP), {"news_file": str(f)}).trades) == 1


def test_forced_exit_at_12_utc_and_one_trade_per_day():
    script = dict(LONG_SETUP)
    script["10:00"] = (1.2709, 1.2710, 1.2696, 1.2700)
    # a second valid-looking setup later must not trade
    script["10:30"] = (1.2700, 1.2701, 1.2688, 1.2690)
    res = run(day_bars(script))
    (t,) = res.trades
    assert t.exit_reason == "time_exit_12utc" and t.exit_time == pd.Timestamp(f"{DAY} 12:00")


def test_stop_first_when_both_hit_in_one_candle():
    script = dict(LONG_SETUP)
    script["10:00"] = (1.2709, 1.2790, 1.2680, 1.2700)
    res = run(day_bars(script))
    assert res.trades[0].exit_reason == "stop_loss"


def test_short_setup_mirror():
    script = {
        "09:00": (1.2740, 1.2745, 1.2739, 1.2744),
        "09:05": (1.2744, 1.2785, 1.2743, 1.2783),   # sweep above CRH
        "09:10": (1.2783, 1.2790, 1.2781, 1.2788),   # extreme 1.2790
        "09:15": (1.2788, 1.2789, 1.2778, 1.2779),   # reclaim: close < CRH
        "09:20": (1.2779, 1.2780, 1.2774, 1.2776),   # pivot low 1.2774
        "09:25": (1.2776, 1.2782, 1.2775, 1.2781),
        "09:30": (1.2781, 1.2783, 1.2777, 1.2782),
        "09:35": (1.2782, 1.2783, 1.2771, 1.2772),   # MSS: close < 1.2774 -> sell
        "10:30": (1.2720, 1.2722, 1.2695, 1.2705),   # target CRL
    }
    (t,) = run(day_bars(script)).trades
    assert t.direction == "short" and t.stop_loss == pytest.approx(1.2790 + 0.0004)
    assert t.take_profit == pytest.approx(CRL) and t.exit_reason == "take_profit"


def shifted(minutes):
    out = {}
    for k, v in LONG_SETUP.items():
        out[(pd.Timestamp(f"{DAY} {k}") + pd.Timedelta(minutes=minutes)).strftime("%H:%M")] = v
    return out


def test_last_entry_is_at_1155():
    # MSS candle 11:50-11:55 -> entry at 11:55, then forced exit at 12:00
    (t,) = run(day_bars(shifted(135))).trades
    assert t.entry_time == pd.Timestamp(f"{DAY} 11:55") and t.exit_time == pd.Timestamp(f"{DAY} 12:00")
    # MSS candle 11:55-12:00 closes at 12:00: outside the entry window
    res = run(day_bars(shifted(140)))
    assert res.trades == [] and res.counters.get("invalidated_window_ended") == 1


def test_requires_m5_and_has_no_lookahead():
    df = day_bars(LONG_SETUP)
    with pytest.raises(ValueError, match="M5"):
        run(df.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last",
                                      "volume": "sum", "spread": "max"}))
    multi = pd.concat([day_bars(LONG_SETUP).set_axis(day_bars(LONG_SETUP).index + pd.Timedelta(days=k))
                       for k in range(3)])
    assert check_lookahead(lambda: CRT({}), multi, samples=40)["passed"]
