"""Leveraged ETF calculator and optimal leverage: unit checks of the model and the optimizer."""

import math

import pytest

from open_quant_tools.features import letf_calculator as lc

RTOL, ATOL = 1e-12, 1e-12


def _js(x):
    """Like `JSON.stringify` with a replacer: non-finite becomes text ("Infinity", "-Infinity", "NaN")."""
    if isinstance(x, float) and not math.isfinite(x):
        return "NaN" if x != x else ("Infinity" if x > 0 else "-Infinity")
    if isinstance(x, dict):
        return {k: _js(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_js(v) for v in x]
    return x


# --- LETF Calculator ---


def test_letf_invalid_inputs_are_null():
    f = dict(lc.DEFAULTS)
    for bad in ({"leverage": 0.25}, {"ffr": 10.1}, {"spread": -0.1}, {"swap": 0.99}, {"expense": 4.5}):
        assert all(c is None for row in lc.grid({**f, **bad}) for c in row), bad
    # from 0× to 1× there is no swap, spread or expense: the grid ignores those fields (but validates the range)
    assert lc.grid({**f, "leverage": 1, "expense": 3}) == lc.grid({**f, "leverage": 1, "expense": 0})
    assert lc.grid({**f, "leverage": 0})[0][0] == pytest.approx(3.0, abs=1e-12)  # cash: ffr = 3%


# --- Optimal Leverage ---


def test_optimizer_and_boundary_edge_cases():
    assert lc.optimizer({**lc.OPTIMAL_DEFAULTS, "ffr": 11}) is None
    assert lc.optimizer({**lc.OPTIMAL_DEFAULTS, "swap": 0.9}) is None
    assert lc.run_optimal({**lc.OPTIMAL_DEFAULTS, "ffr": 11}) == {"table": None, "selection": None}
    page = lc.run_optimal({**lc.OPTIMAL_DEFAULTS, "selectedCagr": 10, "selectedVolatility": 20})
    assert page["selection"] == lc.optimizer(lc.OPTIMAL_DEFAULTS).solve(10, 20)
    assert len(page["table"]) == len(lc.TABLE_CAGR) and len(page["table"][0]) == len(lc.TABLE_VOL)
    opt = lc.optimizer(lc.OPTIMAL_DEFAULTS, lc.RANGES[0])  # Uncapped
    with pytest.raises(ValueError, match="finite leverage limit"):
        opt.range_boundary_cagr("min", 20)
    s = lc.optimizer(lc.OPTIMAL_DEFAULTS).solve(10, 20)
    assert s["leverage"] == pytest.approx(1.8390044951081215, rel=1e-12) and s["regime"] == lc.REGIMES["Long"]
    assert lc.format_leverage(0, 0) == "0×" and lc.format_leverage(-0.0001, 0) == "0.00×"
    assert lc.format_leverage(1234567.0, 0) == "1.23e+6×"
    assert lc.run_optimal({**lc.OPTIMAL_DEFAULTS, "ffr": 11, "selectedCagr": 10, "selectedVolatility": 20}) == \
        {"table": None, "selection": None}
    assert len(lc.run_letf(lc.DEFAULTS)["table"]) == 15
