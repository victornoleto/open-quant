"""S&P 500 Fair Value Calculator: sensitivity axes, live inputs and edge cases."""

import math

import pytest

from open_quant_tools.features import sp500_fair_value as fv
from open_quant_tools.features import sp500_market as mk

RTOL, ATOL = 1e-12, 1e-12


def _drop_none(x):
    """JS `undefined` disappears from JSON; `null` stays. Only `retrievedAt` may be missing here."""
    if isinstance(x, dict):
        return {k: _drop_none(v) for k, v in x.items() if not (k == "retrievedAt" and v is None)}
    if isinstance(x, list):
        return [_drop_none(v) for v in x]
    return x


def test_sensitivity_axes():
    """Columns: 11 points within ±limit plus the base spread; rows: 13 premiums cut at 0 with step ≥ 0.5."""
    cols = fv.spread_columns(4.92, 4.92)
    assert cols["limit"] == 1 and cols["baseSpread"] == 0 and len(cols["columns"]) == 11
    assert fv.spread_columns(7.3, 4.0)["limit"] == 4 and 3.3 in fv.spread_columns(7.3, 4.0)["columns"]
    axis = fv.premium_axis(1.0)
    assert axis[0] == 0 and len(axis) < 13 and fv.premium_step(0) == 0.5
    assert fv.premium_axis(5) == [2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8]
    assert fv.premium_step(50) == 1 and fv.premium_step(500) == 10 and fv.premium_step(0.2) == 0.5


# --- display: half a unit of the last decimal ---


# --- live inputs: snapshot → forecasts → plan → value ---


def test_validation_errors():
    with pytest.raises(ValueError, match="Invalid market snapshot"):
        mk.parse_snapshot({"version": 2, "observations": []})
    with pytest.raises(ValueError, match="Invalid market observation"):
        mk.parse_snapshot({"version": 1, "observations": [{"series": "close", "date": "2026-02-30", "value": 1}]})
    with pytest.raises(ValueError, match="Missing market snapshot"):
        fv._market_state(None, {})


# --- edge cases ---


def test_js_arithmetic_and_small_helpers():
    assert math.isnan(fv._div(0, 0)) and fv._div(1, 0) == math.inf and fv._div(-1, 0) == -math.inf
    assert fv._pow(10, 400) == math.inf and math.isnan(fv._pow(-8, 0.5))
    assert fv._add_rate(4, None) is None and fv._add_rate(4, -1) is None and fv._add_rate(-150, 1) is None
    assert fv._add_rate(4, 2) == 6
    assert fv._lerp(None, 5, 1, 4) is None and fv._lerp(math.inf, 5, 1, 4) is None


def test_implied_return_without_a_solution():
    rows = [{"remainingCash": 0.0}, {"cash": 0.0, "growth": 3.0}]
    assert fv.implied_return(rows, 0.5, 100) is None  # no cash at all
    assert fv.implied_return([{"remainingCash": 5.0}, {"cash": None, "growth": 3.0}], 0.5, 100) is None
    assert fv.implied_return([{"remainingCash": 5.0}, {"cash": 5.0, "growth": 3.0}], 0.5, 0) is None
    # explicit cash only (no terminal value): a price equal to the undiscounted cash is a 0% return
    assert fv.implied_return([{"remainingCash": 100.0}, {"cash": 0.0, "growth": 3.0}], 1.0, 100) == 0
    # price so large that even the rate closest to the terminal growth (where the perpetuity explodes) falls short
    assert fv.implied_return([{"remainingCash": 1.0}, {"cash": 1.0, "growth": 3.0}], 1.0, 1e30) is None
    # price so small that no finite rate discounts the flows down to it
    assert fv.implied_return([{"remainingCash": 1e300}, {"cash": 1e300, "growth": 3.0}], 1.0, 1e-300) is None


def test_forecast_rows_without_a_terminal_row_add_no_steady_state():
    history = [{"year": 2024, "eps": 200.0, "growth": None}]
    assert fv.forecast_rows(history, [], None) == [{**history[0], "openingFairValue": None}]
    row = {"year": 2025, "eps": 210.0, "growth": 5.0, "openingFairValue": 4000.0, "terminal": False}
    assert len(fv.forecast_rows(history, [row], 5.0)) == 2


