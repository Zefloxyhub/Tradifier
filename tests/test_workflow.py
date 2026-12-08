"""End-to-end: create strategy folders, run, isolate, export."""
import json
import shutil
import zipfile

import pytest

from backtester.cli import main
from backtester.export import EXPORTS_DIR, export_strategy
from backtester.loader import ROOT, STRATEGIES_DIR, load_strategy_class

NAMES = ["zz_test_a", "zz_test_b"]


@pytest.fixture(autouse=True)
def cleanup():
    yield
    for n in NAMES:
        shutil.rmtree(STRATEGIES_DIR / n, ignore_errors=True)
        for p in EXPORTS_DIR.glob(f"{n}_*"):
            shutil.rmtree(p) if p.is_dir() else p.unlink()


def test_new_run_isolation_and_export():
    assert main(["new", NAMES[0]]) == 0
    assert main(["new", NAMES[0]]) == 2              # never overwrites
    assert main(["new", NAMES[1], "--from", NAMES[0]]) == 0
    a, b = STRATEGIES_DIR / NAMES[0], STRATEGIES_DIR / NAMES[1]

    # Same class name in both files, different behaviour: they must not interfere.
    b_code = (b / "strategy.py").read_text().replace('"rr": 2.0', '"rr": 3.0')
    (b / "strategy.py").write_text(b_code)
    ca, cb = load_strategy_class(a), load_strategy_class(b)
    assert ca is not cb and ca.params["rr"] == 2.0 and cb.params["rr"] == 3.0

    cfg = (b / "config.yaml").read_text()
    cfg = cfg.replace("min_trades: 30", "min_trades: 5").replace("min_profit_factor: 1.2", "min_profit_factor: 0") \
             .replace("min_expectancy_r: 0.1", "min_expectancy_r: -10").replace("max_drawdown_pct: 30", "max_drawdown_pct: 100") \
             .replace("min_oos_expectancy_r: 0.0", "min_oos_expectancy_r: -10") \
             .replace("params: {}", "params: {atr_stop: 1.5, rr: 3.0}")
    (b / "config.yaml").write_text(cfg)

    assert main(["run", NAMES[0]]) == 0
    assert main(["run", NAMES[1]]) == 0
    ma = json.loads((a / "results" / "metrics.json").read_text())
    mb = json.loads((b / "results" / "metrics.json").read_text())
    assert ma["metrics"]["avg_rr_planned"] == pytest.approx(2.0)
    assert mb["metrics"]["avg_rr_planned"] == pytest.approx(3.0)
    assert (a / "results" / "history.csv").exists()

    # a has not been proven profitable -> export refused unless forced
    with pytest.raises(RuntimeError):
        export_strategy(a)
    assert mb["verdict"]["passed"]
    with pytest.raises(RuntimeError, match="RULES.md"):
        export_strategy(b)                            # rules still the template
    (b / "RULES.md").write_text("### Long entry\nEMA 20 crosses above EMA 50.\n")
    z = export_strategy(b)
    with zipfile.ZipFile(z) as zf:
        names = zf.namelist()
    assert any(n.endswith("SPEC.md") for n in names)
    assert any(n.endswith("engine/backtester/engine.py") for n in names)
    spec = (z.with_suffix("") / "SPEC.md").read_text()
    assert "EMA 20 crosses above EMA 50" in spec and "class TemplateStrategy" in spec and "Win rate" in spec

    # changing code after the run invalidates the results for export
    (a / "strategy.py").write_text((a / "strategy.py").read_text() + "\n# edited\n")
    with pytest.raises(RuntimeError):
        export_strategy(a, force=True)


def test_results_are_deterministic():
    assert main(["new", NAMES[0]]) == 0
    main(["run", NAMES[0]])
    first = json.loads((STRATEGIES_DIR / NAMES[0] / "results" / "metrics.json").read_text())
    main(["run", NAMES[0]])
    second = json.loads((STRATEGIES_DIR / NAMES[0] / "results" / "metrics.json").read_text())
    assert first == second
