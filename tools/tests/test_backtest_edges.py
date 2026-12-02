"""Backtester branches the stored cases do not reach: one-time percentage cashflows, a withdrawal order that runs out of
the listed tickers, glidepath validation and windows without rate history."""

import numpy as np
import pandas as pd
import pytest

import snapshot
from open_quant_tools.features import backtest as bt


def _body(name: str) -> dict:
    return snapshot.request(f"backtest/{name}")


def _history(res: dict, j: int = 0) -> np.ndarray:
    return np.array(res["charts"]["history"][1 + j], dtype=float)


def test_one_time_percentage_cashflow_and_dates_outside_the_window():
    body = {**_body("cashflow_extras"), "cashflow": 0}
    none = bt.run({**body, "one_time_cashflows": []})
    outside = bt.run({**body, "one_time_cashflows": [{"date": "1990-01-01", "amount": 5000},
                                                     {"date": "2090-01-01", "amount": 5000}]})
    assert np.array_equal(_history(outside), _history(none))  # before the base day or after the end: ignored
    pct = bt.run({**body, "one_time_cashflows": [{"date": "2012-06-15", "amount": 10, "cashflow_type": "PERCENT"}]})
    dates = pd.to_datetime(pct["charts"]["history"][0], unit="s")
    i = int(dates.searchsorted(pd.Timestamp("2012-06-15")))
    # the same market return on that day, plus 10% of the balance
    assert _history(pct)[i] / _history(pct)[i - 1] == pytest.approx(1.1 * _history(none)[i] / _history(none)[i - 1], rel=1e-4)


def test_withdrawal_order_falls_back_to_current_weights_when_the_listed_tickers_run_out():
    alloc = {"withdrawals": "TICKER_ORDER", "ticker_order": ["GLD"]}
    hold = np.array([100.0, 300.0, 20.0])  # SPY, TLT, GLD
    out = bt.apply_cashflow(hold, -70.0, hold / hold.sum(), ["SPY", "TLT", "GLD"], alloc)
    assert np.allclose(out, [87.5, 262.5, 0.0])  # GLD covers 20; the other 50 come out of the rest pro rata
    enough = bt.apply_cashflow(hold, -15.0, hold / hold.sum(), ["SPY", "TLT", "GLD"], alloc)
    assert np.allclose(enough, [100.0, 300.0, 5.0])
    # end to end: once GLD (10% of 500k) is gone, the monthly withdrawal keeps being paid
    body = _body("withdrawal_order")
    res = bt.run({**body, "end_date": "2012-01-01", "cashflow": -5000,
                  "backtests": [{**body["backtests"][0], "cashflow_allocation": alloc}]})
    assert (_history(res) > 0).all()
    paid = [e for e in res["cashflow_events"][0] if e] if isinstance(res["cashflow_events"][0], list) else []
    assert len(paid) >= 40


def test_glidepath_validation():
    body = _body("glidepath")
    glide = body["backtests"][2]["glide"]
    with_glide = lambda g, ports=body["backtests"][:2]: {**body, "backtests": [*ports, {"glide": g}]}
    with pytest.raises(ValueError, match="2 anchors"):
        bt.run(with_glide({**glide, "anchors": glide["anchors"][:1]}))
    late_first = [glide["anchors"][0], {"date": "2010-01-04", "weights": [50, 50]},
                  {"date": "2005-01-03", "weights": [40, 60]}, glide["anchors"][-1]]
    with pytest.raises(ValueError, match="out of order"):
        bt.run(with_glide({**glide, "anchors": late_first}))
    dragged = [body["backtests"][0], {**body["backtests"][1], "drag": 1}]
    with pytest.raises(NotImplementedError, match="different returns"):
        bt.run(with_glide(glide, dragged))


def test_glidepath_ignores_zero_weight_tickers_of_a_source():
    body = _body("glidepath")
    extra = [body["backtests"][0], {**body["backtests"][1], "allocation": {"IEFSIM": 60, "CASHX": 40, "GLDSIM": 0}}]
    base = bt.run(body)
    res = bt.run({**body, "backtests": [*extra, body["backtests"][2]]})
    assert np.array_equal(_history(res, 2), _history(base, 2))
    assert "GLDSIM" not in bt.glide_port(extra, body["backtests"][2])["allocation"]


def test_interest_rates_before_the_treasury_series_start():
    old = bt.interest_rates(pd.bdate_range("1950-01-02", "1950-03-01"))
    assert old == {"interest_rate_series": [], "treasury_yield_start": None, "treasury_yield_end": None,
                   "treasury_yield_avg": None}


def test_withdrawal_surface_skips_horizons_longer_than_the_history():
    body = {**_body("withdrawal_order"), "cashflow": 0, "withdrawal_surface_include": True,
            "withdrawal_surface_start_years": 5, "withdrawal_surface_end_years": 40, "withdrawal_surface_step_years": 5}
    surface = bt.run({**body, "backtests": body["backtests"][:1]})["withdrawal_surface"][0]
    assert surface["horizons_years"] == [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0]
    worst = surface["representatives_swr"][0]["values"]
    assert np.isfinite(worst[:3]).all() and np.isnan(worst[3:]).all()  # 16 years of data: nothing from 20 on
