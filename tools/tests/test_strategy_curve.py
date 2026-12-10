"""A strategy's daily curve (tactical, symphony) enters the Monte Carlo and the Backtest Optimizer as a ticker."""

import numpy as np
import pandas as pd
import pytest

import snapshot
from oq_tools.core import backtest as bt
from oq_tools.core import tickers as tk
from oq_tools.optimization import backtest_optimizer as bo
from oq_tools.retirement import montecarlo as mc
from oq_tools.tactical import tactical

N = 800


@pytest.fixture
def df(monkeypatch):
    """Offline market: A, B, C random walks, CASHX and INFLATION on every business day."""
    index = pd.bdate_range("2020-01-01", periods=N)
    rng = np.random.default_rng(7)
    data = {t: 100 * np.cumprod(1 + rng.normal(0.0004, 0.01, N)) for t in "ABC"}
    data["CASHX"] = 100 * np.cumprod(np.full(N, 1.0001))
    data["INFLATION"] = 100 * np.cumprod(np.full(N, 1.0001))
    frame = pd.DataFrame(data, index=index)
    monkeypatch.setattr(bt, "load_prices", lambda tickers, window=None: frame[list(tickers)])
    monkeypatch.setattr(bt, "has", lambda kind, name: False)
    monkeypatch.setattr(tk, "native_start", lambda t: frame[t].first_valid_index())
    return frame


@pytest.fixture
def curve(df, monkeypatch):
    """Daily value of a 60/40 A/B strategy with no signals (the Tactical path of one fixed allocation)."""
    monkeypatch.setattr(tactical, "signals", lambda b, index, ext=None: {})
    alloc = {"name": "fixed", "signals": [], "nots": [], "ops": [],
             "tickers": [{"ticker": "A", "percent": 60}, {"ticker": "B", "percent": 40}]}
    p = tactical.path({"allocations": [alloc], "start_date": "2020-01-01", "end_date": "2030-01-01"})
    value = p["value"].rename("STRAT")
    expect = 0.6 * df["A"].pct_change() + 0.4 * df["B"].pct_change()
    np.testing.assert_allclose(value.pct_change().iloc[1:], expect.iloc[1:], atol=1e-12)
    return value


def _flat(node, path=""):
    if isinstance(node, dict):
        return {k: v for key, child in node.items() for k, v in _flat(child, f"{path}/{key}").items()}
    if isinstance(node, (list, tuple)):
        return {k: v for i, child in enumerate(node) for k, v in _flat(child, f"{path}/{i}").items()}
    return {path: node}


def _assert_same(a, b):
    fa, fb = _flat(a), _flat(b)
    assert fa.keys() == fb.keys()
    for key, x in fa.items():
        if isinstance(x, (int, float, np.floating)) and not isinstance(x, bool) and x is not None:
            assert fb[key] == pytest.approx(x, rel=1e-9, abs=1e-9), key
        else:
            assert fb[key] == x, key


def _mc(allocation, **port):
    body = snapshot.request("montecarlo/default_seed_small")
    return {**body, "end_date": "2030-01-01", "years": 2.0, "simulations": 50, "seed": 4,
            "min_block_length_years": 0.2, "max_block_length_years": 0.8,
            "portfolio": {**body["portfolio"], "allocation": allocation, **port}}


def test_montecarlo_curve_equals_its_assets(curve):
    by_curve = mc.run(_mc({"STRAT": 100}), synthetic={"STRAT": curve})
    by_assets = mc.run(_mc({"A": 60, "B": 40}, rebalance_freq="Daily"))
    assert by_curve["sample_start_date"] == by_assets["sample_start_date"]
    assert by_curve["sample_end_date"] == by_assets["sample_end_date"]
    _assert_same({k: by_curve[k] for k in ("summary", "distributions")},
                 {k: by_assets[k] for k in ("summary", "distributions")})


def _opt(tickers, **extra):
    return {"tickers": tickers, "start_date": "", "end_date": "", "start_val": 10000.0, "target_currency": "USD",
            "rebalance_freq": "Daily", "objective": "Maximize Sharpe", "seed": 0, **extra}


def test_optimizer_curve_equals_its_assets(curve):
    res = bo.run(_opt(["STRAT", "C"]), synthetic={"STRAT": curve})
    w = np.array(res["weights"]) / 100
    ev = bo.Evaluator(_opt(["A", "B", "C"]))
    m = ev.metrics(np.array([0.6 * w[0], 0.4 * w[0], w[1]]))
    for key in bo.RESPONSE_KEYS:
        assert res[key] == pytest.approx(float(m[key]), rel=1e-9, abs=1e-12), key
    assert res["effective_start_date"] == ev.index[0].strftime("%Y-%m-%d")
    assert res["effective_end_date"] == ev.index[-1].strftime("%Y-%m-%d")
    assert res["tickers"] == ["STRAT", "C"]


def test_optimizer_curve_that_starts_late_is_the_limiting_ticker(curve):
    late = curve.copy()
    late.iloc[:100] = np.nan
    res = bo.run(_opt(["STRAT", "C"], start_date="2020-01-01"), synthetic={"STRAT": late})
    assert res["limiting_ticker"] == "STRAT"
    assert res["effective_start_date"] == late.first_valid_index().strftime("%Y-%m-%d")


def _saturday(curve):
    out = curve.copy()
    out[pd.Timestamp("2020-06-13")] = out.iloc[100]  # a Saturday between two sessions
    return out.sort_index()


def _nan(curve):
    out = curve.copy()
    out.iloc[50] = np.nan
    return out


BROKEN = {
    "missing session": (lambda c: c.drop(c.index[50]), rf"STRAT.*has no value on {'2020-03-11'}.*gap"),
    "NaN in the middle": (_nan, r"STRAT.*has no value on 2020-03-11.*gap"),
    "not a session": (_saturday, r"STRAT.*2020-06-13 is not a market session"),
    "no values": (lambda c: c * np.nan, r"STRAT.*no values"),
    "not dates": (lambda c: c.reset_index(drop=True), r"STRAT.*DatetimeIndex"),
    "repeated dates": (lambda c: pd.concat([c, c.iloc[[10]]]).sort_index(), r"STRAT.*repeated"),
    "unsorted": (lambda c: c.iloc[::-1], r"STRAT.*ascending"),
    "zero value": (lambda c: c.where(c.index != c.index[20], 0.0), r"STRAT.*2020-01-29.*positive"),
    "infinite value": (lambda c: c.where(c.index != c.index[20], np.inf), r"STRAT.*2020-01-29.*finite"),
}


@pytest.mark.parametrize("how", BROKEN)
def test_a_broken_curve_raises_a_clear_error_in_both_tools(curve, how):
    fix, message = BROKEN[how]
    broken = fix(curve)
    with pytest.raises(ValueError, match=message):
        mc.run(_mc({"STRAT": 100}), synthetic={"STRAT": broken})
    with pytest.raises(ValueError, match=message):
        bo.run(_opt(["STRAT", "C"]), synthetic={"STRAT": broken})


def test_a_curve_cannot_take_the_name_of_a_loaded_series(curve):
    with pytest.raises(ValueError, match=r"CASHX.*rename"):
        mc.run(_mc({"CASHX": 100}), synthetic={"CASHX": curve})


def test_the_check_lets_a_late_or_early_ending_curve_through(curve):
    short = curve.iloc[100:700]
    res = mc.run(_mc({"STRAT": 100}), synthetic={"STRAT": short})
    assert res["sample_start_date"] == short.index[1].strftime("%Y-%m-%d")
    assert res["sample_end_date"] == short.index[-1].strftime("%Y-%m-%d")


def test_the_backtest_path_keeps_accepting_a_curve_with_a_gap(curve):
    body = {"start_date": "2020-01-01", "end_date": "2030-01-01", "benchmark_ticker": "A",
            "backtests": [{"allocation": {"STRAT": 100}}]}
    gap = curve.drop(curve.index[50])
    prices, _ = bt.market(body, {"STRAT": gap})
    assert prices["STRAT"].isna().sum() == 1
    with pytest.raises(ValueError, match="gap"):
        bt.market(body, {"STRAT": gap}, strict=True)
