"""The statistics helpers of run.py on synthetic curves (no market store)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import run  # noqa: E402

DAYS = pd.bdate_range("1999-12-31", periods=3000)


def curve(daily: float, crash_on: int | None = None, crash: float = 0.0) -> pd.Series:
    r = np.full(len(DAYS), daily)
    r[0] = 0.0
    if crash_on is not None:
        r[crash_on] = crash
    return pd.Series(10_000 * np.cumprod(1 + r), DAYS)


CASH = pd.Series(np.cumprod(np.full(len(DAYS), 1.0001)), DAYS)


def test_headline_of_a_constant_growth_curve():
    h = run.headline(curve(0.0004), CASH)
    years = (DAYS[-1] - DAYS[0]).days / 365.25
    assert h["cagr"] == pytest.approx((1.0004 ** (len(DAYS) - 1)) ** (1 / years) - 1, abs=1e-3)
    assert h["max_drawdown"] == pytest.approx(0.0, abs=1e-9)
    assert h["end_multiple"] == pytest.approx(1.0004 ** (len(DAYS) - 1))
    assert h["sharpe_rf0"] > 0


def test_dual_needs_both_gaps_strictly_positive():
    a = {"cagr": 0.12, "max_drawdown": -0.20}
    assert run.dual(a, {"cagr": 0.10, "max_drawdown": -0.30})["dual"]
    assert not run.dual(a, {"cagr": 0.12, "max_drawdown": -0.30})["dual"]      # a tie on CAGR is not a win
    assert not run.dual(a, {"cagr": 0.10, "max_drawdown": -0.20})["dual"]      # nor is a tie on drawdown
    d = run.dual(a, {"cagr": 0.15, "max_drawdown": -0.30})
    assert d["beats_drawdown"] and not d["beats_cagr"] and d["cagr_gap"] == pytest.approx(-0.03)


def test_stress_returns_measures_each_registered_period_and_none_before_the_start():
    eq = curve(0.0, crash_on=5, crash=-0.5)
    out = run.stress_returns(eq)
    assert set(out) == set(run.META["bars"]["stress"])
    assert out["dot-com"] == pytest.approx(0.0)                       # the crash is before the period, flat inside it
    early = pd.Series(10_000.0 * np.cumprod(1 + np.full(400, 0.001)), pd.bdate_range("2021-01-04", periods=400))
    assert run.stress_returns(early)["dot-com"] is None and run.stress_returns(early)["GFC"] is None
    # calendar 2022 starts on January 1: measured from the close before it
    flat = pd.Series(np.r_[np.full(300, 100.0), np.full(300, 50.0)], pd.bdate_range("2021-06-01", periods=600))
    assert run.stress_returns(flat)["calendar 2022"] == pytest.approx(-0.5)


def test_periods_cut_each_registered_window_and_mark_the_dual_criterion():
    eq, bench = curve(0.0005), curve(0.0003)
    out = run.periods(eq, bench, CASH, "B4")
    assert {"since_2000", "since_2010", "to_post", "from_peak_2000", "from_peak_2007"} <= set(out)
    assert out["since_2010"]["dual_vs_spy"]["beats_cagr"] and not out["since_2010"]["dual_vs_spy"]["beats_drawdown"]   # no drawdown to beat
    assert "dual_vs_spy" not in run.periods(bench, bench, CASH, "SPY")["since_2000"]


def test_overlap_of_a_fund_and_a_scaled_copy():
    real = curve(0.0004)
    sim = real * 1.0
    o = run.overlap(real, sim)
    assert o["corr"] == pytest.approx(1.0) and o["tracking_error"] == pytest.approx(0.0, abs=1e-9)
    assert o["cagr_real"] == pytest.approx(o["cagr_sim"])


def test_within_skips_cells_the_post_did_not_print():
    got = {"cagr": 0.1301, "max_drawdown": -0.29, "sharpe": 0.74}
    assert run.within(got, (0.13, -0.29, None)) == {"cagr": True, "max_drawdown": True}
    assert run.within(got, (0.10, -0.29, 0.74))["cagr"] is False


def test_equity_starts_at_the_base_day():
    eq = run.equity(pd.Series([np.nan, 0.1, -0.1], DAYS[:3]))
    assert eq.iloc[0] == run.INITIAL and eq.iloc[1] == pytest.approx(11_000.0) and eq.iloc[2] == pytest.approx(9_900.0)
