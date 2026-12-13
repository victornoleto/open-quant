"""OLS of one variable with Newey-West standard errors."""

import numpy as np
import pytest

from oq_tools.validation.regression import ols_hac


def test_known_line_is_recovered():
    x = np.arange(20.0)
    out = ols_hac(x, 1.0 + 2.0 * x, 3)
    assert out["slope"] == pytest.approx(2.0) and out["intercept"] == pytest.approx(1.0)
    assert out["r2"] == pytest.approx(1.0) and out["n"] == 20
    assert out["se_slope"] == pytest.approx(0.0, abs=1e-9)


def test_without_lags_the_error_is_white():
    rng = np.random.default_rng(1)
    x = rng.normal(size=300)
    y = 0.5 * x + rng.normal(size=300) * (1 + np.abs(x))
    out = ols_hac(x, y, 0)
    d = x - x.mean()
    e = y - y.mean() - out["slope"] * d
    assert out["se_slope"] == pytest.approx(np.sqrt(np.sum((d * e) ** 2)) / np.sum(d ** 2))
    assert out["t_slope"] == pytest.approx(out["slope"] / out["se_slope"])


def test_overlapping_errors_widen_the_error():
    rng = np.random.default_rng(2)
    n = 400
    x, e = np.zeros(n), np.zeros(n)
    for i in range(1, n):
        x[i] = 0.9 * x[i - 1] + rng.normal()
        e[i] = 0.9 * e[i - 1] + rng.normal()
    y = 0.3 * x + e
    assert ols_hac(x, y, 24)["se_slope"] > 1.5 * ols_hac(x, y, 0)["se_slope"]


def test_bartlett_weights_by_hand():
    x = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
    y = np.array([0.0, 2.0, 1.0, 3.0, 2.0])
    out = ols_hac(x, y, 1)
    d = x - 2.0
    u = d * (y - y.mean() - out["slope"] * d)
    s = np.sum(u ** 2) + 2 * 0.5 * np.sum(u[1:] * u[:-1])
    assert out["se_slope"] == pytest.approx(np.sqrt(s) / np.sum(d ** 2))


@pytest.mark.parametrize(("x", "y", "lags", "message"), [
    ([1, 2, 3], [1, 2], 0, "same length"),
    ([[1], [2], [3]], [1, 2, 3], 0, "one-dimensional"),
    ([1, 2], [1, 2], 0, "at least 3"),
    ([1, 2, np.nan], [1, 2, 3], 0, "finite"),
    ([1, 1, 1], [1, 2, 3], 0, "vary"),
    ([1, 2, 3], [1, 2, 3], -1, "lags"),
    ([1, 2, 3], [1, 2, 3], 3, "lags"),
])
def test_rejects_bad_input(x, y, lags, message):
    with pytest.raises(ValueError, match=message):
        ols_hac(x, y, lags)
