"""Sharpe significance: PSR, DSR, MinTRL and the haircut, scipy-free."""

import math
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest

from oq_tools.validation.sharpe import (dsr, expected_max_sharpe, haircut_sharpe, log_ndtr, min_track_record_length,
                                        moments, psr, sharpe)

N = NormalDist()
GAMMA = 0.5772156649015329


def returns(sr_daily=0.05, n=2520, seed=0) -> pd.Series:
    r = np.random.default_rng(seed).normal(0, 0.01, n)
    r = (r - r.mean()) / r.std(ddof=1) * 0.01 + sr_daily * 0.01
    return pd.Series(r, pd.bdate_range("2000-01-03", periods=n))


def test_sharpe_and_moments():
    r = returns()
    assert sharpe(r) == pytest.approx(0.05 * math.sqrt(252), rel=1e-12)
    sr, skew, kurt, n = moments(r)
    assert sr == pytest.approx(0.05, rel=1e-12)
    assert n == 2520 and abs(skew) < 0.2 and kurt == pytest.approx(3, abs=0.3)


def test_constant_returns_have_zero_sharpe():
    flat = pd.Series([0.001] * 100)
    assert sharpe(flat) == 0.0
    assert dsr(flat, 10)["dsr"] == 0.0


def test_psr_normal_case():
    assert psr(0.1, 0.0, 101, 0.0, 3.0) == pytest.approx(N.cdf(1.0 / math.sqrt(1 + 0.5 * 0.01)), rel=1e-12)


def test_psr_non_positive_denominator():
    assert psr(1.0, 0.0, 100, 10.0, 3.0) == 0.0


def test_expected_max_sharpe():
    want = (1 - GAMMA) * N.inv_cdf(1 - 1 / 1000) + GAMMA * N.inv_cdf(1 - 1 / (1000 * math.e))
    assert expected_max_sharpe(1000, 1.0) == pytest.approx(want, rel=1e-12)
    assert expected_max_sharpe(1000, 4.0) == pytest.approx(2 * want, rel=1e-12)
    with pytest.raises(ValueError, match="n_trials"):
        expected_max_sharpe(1, 1.0)


def test_dsr_uses_trials():
    r = returns()
    one = dsr(r, 1)
    assert one["n_trials_used"] == 2
    many = dsr(r, 10_000)
    assert many["sr0"] > one["sr0"] and many["dsr"] < one["dsr"]
    assert many["p_value"] == pytest.approx(1 - many["dsr"])
    assert dsr(r, 100, trial_sharpes=[0.01, 0.03, 0.05])["sr0"] == pytest.approx(
        expected_max_sharpe(100, float(np.var([0.01, 0.03, 0.05], ddof=1))))
    assert dsr(r, 100, sr_variance=0.0)["sr0"] == 0.0


def test_dsr_short_sample():
    assert dsr(returns(n=5), 10) == {"dsr": 0.0, "p_value": 1.0, "sr": 0.0, "sr0": 0.0, "n_obs": 5,
                                     "n_trials_used": 10}


def test_min_track_record_length_inverts_psr():
    t = min_track_record_length(0.1, 0.02, -0.5, 6.0, alpha=0.05)
    assert psr(0.1, 0.02, t, -0.5, 6.0) == pytest.approx(0.95, rel=1e-9)
    assert min_track_record_length(0.02, 0.02, 0.0, 3.0) == math.inf


def test_haircut_bonferroni():
    h = haircut_sharpe(0.1, 1000, 10)
    assert h["adjusted_pvalue"] == pytest.approx(min(1.0, 10 * h["pvalue"]), rel=1e-9)
    assert 0 < h["adjusted_sharpe"] < 0.1 and h["haircut"] == pytest.approx(1 - h["adjusted_sharpe"] / 0.1)
    assert haircut_sharpe(0.001, 100, 1000)["adjusted_sharpe"] == 0.0
    huge = haircut_sharpe(1.0, 1_000_000, 10)
    assert math.isfinite(huge["adjusted_sharpe"]) and huge["adjusted_sharpe"] > 0.99
    with pytest.raises(ValueError, match="positive"):
        haircut_sharpe(0.0, 100, 10)


@pytest.mark.parametrize("x", [-5.0, -1.0, 0.0, 2.0])
def test_log_ndtr_exact_range(x):
    assert log_ndtr(x) == pytest.approx(math.log(N.cdf(x)), rel=1e-12)


def test_log_ndtr_tail_is_continuous():
    assert log_ndtr(-30.0) == pytest.approx(log_ndtr(-30.0 + 1e-9), rel=1e-6)
    assert log_ndtr(-1000.0) == pytest.approx(-500_000 - math.log(1000) - 0.5 * math.log(2 * math.pi), rel=1e-9)
