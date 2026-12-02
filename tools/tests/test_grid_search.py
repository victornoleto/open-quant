
import pytest

import snapshot
from open_quant_tools.features import backtest as bt
from open_quant_tools.features import grid_search as gs
from open_quant_tools.features import tactical
from open_quant_tools.features.tactical import run as tactical_run


CASE = "grid_search/sma_ticker_window"


def test_light_stats_match_tactical_run():
    """The light path (without the whole backtester) is `tactical.run` on the strategy, to 1e-12."""
    g = snapshot.request(CASE)
    combo = {"X": 200, "Y": "KMLMSIM"}
    body = {**gs.substitute(g["base_params"], combo), "start_date": "1987-12-31", "end_date": "2005-12-30"}
    body["start_date"] = "1988-01-01"  # base day = last session before
    full = tactical_run(body)
    st, alloc = full["stats"][-1], full["allocation_stats"][-1]
    prices = bt.load_prices(["SPYSIM", bt.RISK_FREE])
    light = gs.light_stats(tactical.path(body), prices["SPYSIM"], prices[bt.RISK_FREE])
    for k, v in light.items():
        want = alloc[k] if k.startswith("switches") else (st["beta"] if k == "beta" else st[k])
        assert v == pytest.approx(want, rel=1e-12, abs=1e-12), k


def test_substitute():
    base = {
        "signals": [{"name": "s", "indicator_1": {"type": "Price", "ticker": "spysim", "lookback": None, "delay": None},
                     "comparison": ">",
                     "indicator_2": {"type": "SMA", "ticker": "X1", "lookback": "X", "delay": "D"}}],
        "derived_signals": [{"name": "d", "threshold": "T", "expr": {
            "op": None, "left": {"type": "RSI", "ticker": "Z", "lookback": 14}, "right": None}}],
        "allocations": [{"name": "a", "tickers": [{"ticker": "Z", "percent": 50}, {"ticker": "shysim", "percent": 50}]}],
    }
    out = gs.substitute(base, {"X": 50, "D": 21, "T": 3, "Z": "gldsim"})
    ind = out["signals"][0]
    assert ind["indicator_1"]["ticker"] == "SPYSIM"  # lowercase input becomes uppercase
    assert (ind["indicator_2"]["lookback"], ind["indicator_2"]["delay"]) == (50, 21)
    assert out["derived_signals"][0]["threshold"] == 3
    assert out["derived_signals"][0]["expr"]["left"]["ticker"] == "GLDSIM"
    assert [(t["ticker"], t["percent"]) for t in out["allocations"][0]["tickers"]] == [("GLDSIM", 50), ("SHYSIM", 50)]
    assert out["allocations"][0]["kind"] == "FIXED"  # the grid request carries no `kind`
    assert base["signals"][0]["indicator_2"]["lookback"] == "X"  # the original request is unchanged


def test_peso_nunca_e_substituido():
    base = {"signals": [], "derived_signals": [],
            "allocations": [{"name": "a", "tickers": [{"ticker": "SPYSIM", "percent": "P"}]}]}
    assert gs.substitute(base, {"P": 10})["allocations"][0]["tickers"][0]["percent"] == "P"


def test_combos_ordem_e_repetidas():
    grid, requested = gs.combos([{"name": "X", "values": [1, 2]}, {"name": "Y", "values": ["a", "b", "a"]}])
    assert requested == 6
    assert [tuple(c.values()) for c in grid] == [(1, "a"), (1, "b"), (2, "a"), (2, "b")]  # 1st variable outermost
