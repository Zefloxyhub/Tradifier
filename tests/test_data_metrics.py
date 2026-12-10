import json
import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtester import indicators as ta
from backtester.data import generate_synthetic, load_csv
from backtester.lookahead import check_lookahead
from backtester.metrics import trade_stats
from backtester.strategy import Strategy


def test_mt4_headerless(tmp_path):
    p = tmp_path / "EURUSD60.csv"
    p.write_text("2020.01.02,00:00,1.1210,1.1220,1.1200,1.1215,100\n"
                 "2020.01.02,01:00,1.1215,1.1230,1.1210,1.1225,120\n"
                 "2020.01.02,02:00,1.1225,1.1226,1.1201,1.1205,90\n")
    ds = load_csv(p)
    assert len(ds.df) == 3 and ds.df.index[1] == pd.Timestamp("2020-01-02 01:00")
    assert ds.timeframe == "1h" and ds.symbol == "EURUSD60"


def test_mt5_tab_export(tmp_path):
    p = tmp_path / "XAUUSD_M15.csv"
    p.write_text("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n"
                 "2023.05.01\t00:00:00\t1990.1\t1991.0\t1989.5\t1990.8\t300\t0\t12\n"
                 "2023.05.01\t00:15:00\t1990.8\t1992.0\t1990.2\t1991.5\t280\t0\t12\n"
                 "2023.05.01\t00:30:00\t1991.5\t1991.9\t1990.0\t1990.3\t250\t0\t12\n")
    ds = load_csv(p)
    assert ds.symbol == "XAUUSD" and ds.timeframe == "15m"
    assert ds.df["volume"].iloc[0] == 300


def test_epoch_ms_and_unsorted_duplicates(tmp_path):
    p = tmp_path / "btc.csv"
    p.write_text("open_time,open,high,low,close,volume\n"
                 "1700003600000,101,102,100,101.5,5\n"
                 "1700000000000,100,101,99,100.5,4\n"
                 "1700003600000,101,102,100,101.6,5\n"
                 "1700007200000,101.6,103,101,102,6\n")
    ds = load_csv(p, symbol="BTCUSDT")
    assert list(ds.df.index) == sorted(ds.df.index) and len(ds.df) == 3
    assert ds.df["close"].iloc[1] == 101.6
    assert any("duplicate" in w for w in ds.warnings) and any("sorted" in w for w in ds.warnings)


def test_yahoo_style_and_bad_bars(tmp_path):
    p = tmp_path / "AAPL.csv"
    p.write_text("Date,Open,High,Low,Close,Adj Close,Volume\n"
                 "2024-01-02,10,11,9,10.5,10.4,1000\n"
                 "2024-01-03,10.5,10.6,10.7,10.2,10.1,1000\n"   # high < open: gets fixed
                 "2024-01-04,10.2,10.9,10.0,10.8,10.7,1000\n")
    ds = load_csv(p)
    assert ds.df["high"].iloc[1] == 10.7 and ds.df["low"].iloc[1] == 10.2
    assert ds.timeframe == "1d"


def test_metrics_known_values():
    tr = pd.DataFrame({
        "net_pnl": [200, -100, -100, 300, 0], "r_multiple": [2, -1, -1, 3, 0],
        "planned_rr": [2, 2, 2, 3, 2], "bars_held": [1, 2, 3, 4, 5], "mfe_r": 0.0, "mae_r": 0.0,
        "commission": 0.0, "friction_cost": 0.0, "direction": ["long"] * 5,
        "entry_time": pd.date_range("2024", periods=5, freq="D"),
        "exit_time": pd.date_range("2024-01-02", periods=5, freq="D")})
    s = trade_stats(tr)
    assert s["trades"] == 5 and s["wins"] == 2 and s["losses"] == 2 and s["breakeven"] == 1
    assert s["win_rate_pct"] == 40
    assert s["profit_factor"] == 2.5
    assert s["expectancy"] == 60 and s["expectancy_r"] == pytest.approx(0.6)
    assert s["avg_win_r"] == 2.5 and s["avg_loss_r"] == -1 and s["avg_realized_rr"] == 2.5
    assert s["avg_rr_planned"] == pytest.approx(2.2)
    assert s["max_consecutive_losses"] == 2


def _make(fn):
    class S(Strategy):
        def prepare(self, df):
            return fn(df)

        def on_bar(self, bar, ctx):
            pass
    return S


def test_lookahead_detector():
    df = generate_synthetic(800, "h")

    def honest(d):
        d["a"] = ta.ema(d["close"], 10)
        d["b"] = ta.rsi(d["close"])
        d["c"] = ta.donchian(d, 20)["dc_upper"]
        d["s"] = ta.swing_highs(d["high"], 3, 3)
        d["v"] = ta.session_vwap(d)
        d["x"] = ta.adx(d)["adx"]
        d["m"] = ta.macd(d["close"])["macd_hist"]
        return d

    def leaky(d):
        d["peek"] = d["close"].shift(-2)
        return d

    assert check_lookahead(_make(honest), df)["passed"]
    res = check_lookahead(_make(leaky), df)
    assert not res["passed"] and "peek" in res["leaky_columns"]


def test_higher_timeframe_has_no_lookahead_and_correct_alignment():
    df = generate_synthetic(24 * 30, "h")

    def f(d):
        h = ta.higher_timeframe(d, "4h", lambda x: ta.sma(x["close"], 3).rename("sma"))
        d["h_close"] = h["htf_close"]
        d["h_sma"] = h["htf_sma"]
        return d

    assert check_lookahead(_make(f), df)["passed"]
    out = f(df.copy())
    # the 1h bar starting 07:00 closes at 08:00, when the 04:00-08:00 4h bar is complete
    t = pd.Timestamp("2020-01-02 07:00")
    expected = df.loc["2020-01-02 04:00":"2020-01-02 07:00", "close"].iloc[-1]
    assert out.loc[t, "h_close"] == expected
    # the bar starting 06:00 only knows the 00:00-04:00 4h bar
    assert out.loc[pd.Timestamp("2020-01-02 06:00"), "h_close"] == df.loc[pd.Timestamp("2020-01-02 03:00"), "close"]

    def daily(d):
        d["d_close"] = ta.higher_timeframe(d, "1D")["htf_close"]
        return d
    assert check_lookahead(_make(daily), df)["passed"]


def test_extra_numeric_columns_pass_through(tmp_path):
    p = tmp_path / "GBPUSD_M5.csv"
    p.write_text("time,open,high,low,close,tick_volume,spread\n"
                 "2025-01-02 08:00:00,1.25,1.2510,1.2490,1.2505,100,8\n"
                 "2025-01-02 08:05:00,1.2505,1.2512,1.2500,1.2501,90,12\n"
                 "2025-01-02 08:10:00,1.2501,1.2503,1.2495,1.2499,80,9\n")
    ds = load_csv(p)
    assert list(ds.df["spread"]) == [8, 12, 9] and ds.df["volume"].iloc[0] == 100
    assert "tick_volume" not in ds.df.columns
