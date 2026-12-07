"""White's Reality Check and Hansen's SPA on performance relative to a benchmark."""

import numpy as np

from oq_tools.validation.spa import reality_check


def zero_mean(t=1000, n=5, seed=0):
    d = np.random.default_rng(seed).normal(0, 0.01, (t, n))
    return d - d.mean(axis=0)


def test_no_edge_is_not_rejected():
    out = reality_check(zero_mean(), resamples=500, seed=1)
    assert out["rc_p"] > 0.1 and out["spa_p"] > 0.1 and out["N"] == 5 and out["T"] == 1000


def test_a_real_edge_is_found():
    d = zero_mean()
    d[:, 3] += 0.002
    out = reality_check(d, resamples=500, seed=1)
    assert out["rc_p"] < 0.01 and out["spa_p"] < 0.01 and out["k_best"] == 3


def test_a_flat_column_does_not_crash():
    d = zero_mean()
    d[:, 0] = 0.0
    out = reality_check(d, resamples=200, seed=2)
    assert 0 <= out["spa_p"] <= 1
