"""Cross-library comparison helpers (pure: no third-party backtest library needed)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import crosslib  # noqa: E402

IDX = pd.bdate_range("2020-01-01", periods=600)
RNG = np.random.default_rng(0)
CURVE = pd.Series(100 * np.cumprod(1 + RNG.normal(0.0004, 0.01, len(IDX))), IDX)


def test_identical_curves_have_no_gap():
    out = crosslib.compare(CURVE, CURVE * 3)  # scale does not matter: both are renormalized
    assert out["max_rel_gap"] == pytest.approx(0, abs=1e-15)
    assert out["ret_corr"] == pytest.approx(1)
    assert out["d_cagr"] == pytest.approx(0, abs=1e-15) and out["d_maxdd"] == pytest.approx(0, abs=1e-15)
    assert out["days"] == len(IDX)


def test_curve_missing_its_first_day_is_aligned_not_shifted():
    out = crosslib.compare(CURVE, CURVE.iloc[1:])
    assert out["max_rel_gap"] == pytest.approx(0, abs=1e-12) and out["days"] == len(IDX) - 1


def test_gap_and_drawdown_sign():
    worse = CURVE.copy()
    worse.iloc[300:] *= 0.9  # a 10% hit halfway
    out = crosslib.compare(worse, CURVE)
    assert out["max_rel_gap"] == pytest.approx(0.1)
    assert out["d_maxdd"] < 0  # max drawdown is a negative fraction: a deeper drawdown gives a negative delta
    assert out["d_cagr"] < 0


def test_metrics():
    m = crosslib.metrics(pd.Series([1.0, 2.0, 1.0, 4.0], pd.bdate_range("2020-01-01", periods=4)))
    assert m["maxdd"] == pytest.approx(-0.5)
    assert set(m) == {"cagr", "sharpe", "maxdd"}
