"""The SPY-relative lens on hand-made and brute-force cases."""

import sys
from pathlib import Path

import numpy as np
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import relative as R  # noqa: E402


def test_relative_levels_start_at_one():
    eq, spy = np.array([[1.0, 2.0, 3.0]]), np.array([1.0, 1.0, 2.0])
    np.testing.assert_allclose(R.relative_levels(eq, spy), [[1.0, 2.0, 1.5]])


def test_ending_wealth_of_a_constant_edge():
    g = 1.01                                           # 1% a month ahead of SPY
    M = 12 * 6
    lv = g ** np.arange(M + 1)[None, :]
    out = R.ending_wealth(lv, (3, 5), (1, 3))
    assert out["wealth"][0] == pytest.approx(g ** (12 * (1 * 3 + 3 * 5) / 4))
    assert out["share"][0] == 1.0
    np.testing.assert_allclose(out["by_horizon"][0], [g ** 36, g ** 60])
    behind = lv[:, ::-1]                               # the mirror image: always behind
    assert R.ending_wealth(behind, (3, 5), (1, 3))["share"][0] == 0.0


def test_ending_wealth_needs_the_window_to_fit():
    with pytest.raises(ValueError, match="do not cover"):
        R.ending_wealth(np.ones((1, 30)), (3,), (1,))


def test_worst_point_equals_brute_force():
    rng = np.random.default_rng(0)
    M, hs = 80, (1, 2, 3)
    lv = np.exp(np.cumsum(rng.normal(0, 0.03, (5, M + 1)), axis=1))
    got = R.worst_point(lv, hs, chunk=2)
    for i, x in enumerate(lv):
        worst = np.inf
        for s in range(M + 1):
            fit = [h for h in hs if s + 12 * h <= M]
            if fit:
                worst = min(worst, (x[s:s + 12 * fit[-1] + 1] / x[s]).min() - 1)
        assert got[i] == pytest.approx(worst)


def test_longest_stretch_by_hand():
    # entry at month 0 (R = 1), then 3 months behind, one ahead, 2 behind; the window is 10 years so pad with a rise
    r = np.r_[1.0, 0.9, 0.8, 0.9, 1.1, 0.9, 0.9, np.full(150, 1.5)]
    assert R.longest_stretch(r, years=1) == 3
    assert R.longest_stretch(np.full(40, 1.0), years=1) == 0          # never behind: equal is not behind


def test_worst_point_daily_reads_the_days_between_month_ends():
    ends = np.array([0, 3, 6, 9])                       # base day and three month ends, horizons of 1 "year" = 12 months do not fit
    mix = np.array([1.0, 0.5, 2.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    spy = np.ones(10)
    assert R.worst_point_daily(mix, spy, ends, (1,)) == np.inf       # no entry has a horizon that fits
    ends = np.arange(0, 14)                             # 13 month ends: one entry fits a 12-month horizon
    mix = np.r_[1.0, 0.6, np.full(12, 1.2)]
    assert R.worst_point_daily(mix, np.ones(14), ends, (1,)) == pytest.approx(-0.4)


def test_argmax_under_a_cap():
    wealth, worst = np.array([2.0, 3.0, 1.0]), np.array([-0.1, -0.3, -0.05])
    assert R.argmax_under(wealth, worst, None) == 1
    assert R.argmax_under(wealth, worst, -0.15) == 0
    with pytest.raises(ValueError, match="worst point"):
        R.argmax_under(wealth, worst, -0.01)
