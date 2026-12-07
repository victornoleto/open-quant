"""Relative equity against a benchmark: the curve, its summary, rolling-entry windows and the telltale."""

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from oq_tools.core.relative import relative_equity, relative_summary


def curve(values, start="2000-01-03") -> pd.Series:
    return pd.Series(np.asarray(values, float), pd.bdate_range(start, periods=len(values)))


def test_exponential_curves():
    t = np.arange(2000) / 252
    s, b = curve(100 * np.exp(0.10 * t)), curve(50 * np.exp(0.05 * t))
    ratio = relative_equity(s, b)
    assert ratio.name == "relative"
    assert ratio.iloc[0] == 1.0
    np.testing.assert_allclose(ratio.to_numpy(), np.exp(0.05 * t), rtol=1e-12)
    summ = relative_summary(ratio)
    assert summ["pct_above"] == 1.0
    days = (ratio.index[-1] - ratio.index[0]).days
    assert summ["excess_cagr"] == pytest.approx(ratio.iloc[-1] ** (365.25 / days) - 1, rel=1e-12)
    assert summ["end"] == pytest.approx(ratio.iloc[-1])
    assert summ["min"] == pytest.approx(ratio.iloc[252])
    assert summ["min_date"] == ratio.index[252].strftime("%Y-%m-%d")
    assert summ["max"] == pytest.approx(ratio.iloc[-1])
    assert summ["n_days"] == 2000 and summ["warmup"] == 252
    assert summ["max_relative_drawdown"] == 0.0


@given(st.lists(st.floats(0.01, 1e6), min_size=3, max_size=50), st.floats(1e-3, 1e3))
def test_same_curve_is_one(values, k):
    x = curve(values)
    ratio = relative_equity(x, k * x)
    np.testing.assert_allclose(ratio.to_numpy(), 1.0, rtol=1e-12)
    assert relative_summary(ratio.round(12), warmup=0)["pct_above"] == 0.0


def test_common_dates_only():
    s = curve(np.linspace(1, 2, 50))
    b = curve(np.linspace(5, 6, 40), start=s.index[10])
    ratio = relative_equity(s, b)
    assert ratio.index.equals(s.index.intersection(b.index))
    assert ratio.iloc[0] == 1.0


def test_max_relative_drawdown():
    ratio = relative_equity(curve([1, 2, 1, 3]), curve([1, 1, 1, 1]))
    assert relative_summary(ratio, warmup=0)["max_relative_drawdown"] == -0.5


@pytest.mark.parametrize("s, b, needle", [
    (curve([1.0]), curve([1.0]), "common dates"),
    (curve([1.0, 0.0, 2.0]), curve([1.0, 1.0, 1.0]), "strategy"),
    (curve([1.0, 1.0, 1.0]), curve([1.0, np.nan, 1.0]), "benchmark"),
    (curve([1.0, 1.0, 1.0]), curve([1.0, -1.0, 1.0]), "2000-01-04"),
])
def test_curve_errors(s, b, needle):
    with pytest.raises(ValueError, match=needle):
        relative_equity(s, b)


def test_warmup_longer_than_ratio():
    with pytest.raises(ValueError, match="warmup"):
        relative_summary(relative_equity(curve([1, 2, 3]), curve([1, 1, 1])), warmup=3)
