"""Stationary bootstrap, the Sharpe interval and the paired Sharpe difference."""

import math

import numpy as np
import pandas as pd
import pytest

from oq_tools.validation.bootstrap import sharpe_ci, sharpe_diff, stationary_indices


def test_indices_in_range_and_blocks_have_the_mean_length():
    idx = stationary_indices(1000, 200_000, 20, np.random.default_rng(0))
    assert idx.min() >= 0 and idx.max() < 1000 and len(idx) == 200_000
    breaks = np.count_nonzero(np.diff(idx) != 1) - np.count_nonzero(np.diff(idx) == -999)
    assert 200_000 / (breaks + 1) == pytest.approx(20, rel=0.1)


def test_indices_wrap_around():
    idx = stationary_indices(5, 1000, 1e9, np.random.default_rng(1))
    assert set(np.diff(idx).tolist()) <= {1, -4}


def test_same_seed_same_output():
    a = stationary_indices(50, 100, 5, np.random.default_rng(7))
    assert np.array_equal(a, stationary_indices(50, 100, 5, np.random.default_rng(7)))


def iid(sharpe_ann: float, years: int = 20, seed: int = 0) -> pd.Series:
    n = years * 252
    r = np.random.default_rng(seed).normal(0, 0.01, n)
    return pd.Series((r - r.mean()) / r.std(ddof=1) * 0.01 + sharpe_ann / math.sqrt(252) * 0.01)


def test_sharpe_ci_covers_the_truth():
    ci = sharpe_ci(iid(1.0), resamples=500, block_mean=20, ci=0.95, seed=3)
    assert ci["sharpe"] == pytest.approx(1.0, rel=1e-9)
    assert ci["ci_low"] < 1.0 < ci["ci_high"]
    assert ci["resamples"] == 500 and ci["block_mean"] == 20 and ci["ci"] == 0.95


def test_sharpe_diff_is_antisymmetric():
    a, b = iid(1.0, seed=1), iid(0.3, seed=2)
    ab, ba = sharpe_diff(a, b, resamples=300, seed=0), sharpe_diff(b, a, resamples=300, seed=0)
    assert ab["z"] == pytest.approx(-ba["z"]) and ab["diff"] == pytest.approx(-ba["diff"])
    assert ab["p_jkm"] < 0.5 < ba["p_jkm"]
    assert ab["ci95"][0] < ab["diff"] < ab["ci95"][1] and 0 <= ab["p_diff_pos"] <= 1


def test_sharpe_diff_of_identical_series():
    a = iid(0.5)
    d = sharpe_diff(a, a, resamples=100, seed=0)
    assert d["diff"] == 0.0 and d["z"] == 0.0 and d["p_jkm"] == 0.5


def test_constant_returns_give_zero_not_nan():
    ci = sharpe_ci(pd.Series([0.001] * 300), resamples=50, seed=0)
    assert ci["sharpe"] == 0.0 and ci["ci_low"] == 0.0 and ci["ci_high"] == 0.0
