"""Relative equity against a benchmark: the curve, its summary, rolling-entry windows and the telltale."""

import json

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows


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


def test_windows_match_naive_loop():
    rng = np.random.default_rng(3)
    s, b = curve(np.exp(np.cumsum(rng.normal(0, .01, 600)))), curve(np.exp(np.cumsum(rng.normal(0, .01, 600))))
    win = windows(s, b, 1, warmup=5)
    rows = [{"start": s.index[i], "end": s.index[i + 252], "growth_s": s.iloc[i + 252] / s.iloc[i],
             "growth_b": b.iloc[i + 252] / b.iloc[i]} for i in range(5, 600 - 252)]
    naive = pd.DataFrame(rows)
    naive["ratio"] = naive.growth_s / naive.growth_b
    assert len(win) == 600 - 1 - 252 - 5 + 1
    pd.testing.assert_frame_equal(win, naive)


def test_telltale_values():
    win = pd.DataFrame({"ratio": [0.5, 1.0, 2.0, 4.0]})
    t = telltale(win, 2)
    assert t["n_windows"] == 4 and t["p_gt1"] == 0.5
    assert t["median"] == 1.5 and t["mean"] == 1.875
    assert t["gmean"] == pytest.approx(2 ** 0.5)
    assert t["excess_ann_p50"] == pytest.approx(1.5 ** 0.5 - 1)
    assert t["excess_ann_p10"] == pytest.approx(np.quantile([0.5, 1, 2, 4], .1) ** 0.5 - 1)
    assert t["mean_when_lose"] == 0.5 and t["worst"] == 0.5 and t["best"] == 4.0
    assert t["independent"] == round((4 - 1 + 504) / 504, 1)
    assert [t[k] for k in ("p10", "p25", "p75", "p90")] == list(np.quantile([0.5, 1, 2, 4], [.1, .25, .75, .9]))


def test_never_loses():
    t = telltale(pd.DataFrame({"ratio": [1.1, 1.2]}), 1)
    assert t["mean_when_lose"] is None
    json.dumps(t)


def test_window_longer_than_history():
    with pytest.raises(ValueError, match="sessions.*years"):
        windows(curve(np.linspace(1, 2, 300)), curve(np.linspace(1, 2, 300)), 1, warmup=50)


def test_telltale_of_nothing():
    with pytest.raises(ValueError, match="no windows"):
        telltale(pd.DataFrame({"ratio": []}), 1)
