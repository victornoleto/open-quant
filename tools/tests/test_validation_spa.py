"""White's Reality Check and Hansen's SPA on performance relative to a benchmark."""

import numpy as np

from oq_tools.validation import spa
from oq_tools.validation.bootstrap import stationary_indices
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


def reference_reality_check(D, *, resamples, block_mean, seed):
    """The first implementation: one bootstrap mean per resample, the whole resamples × N matrix in memory."""
    D = np.asarray(D, dtype=float)
    T, N = D.shape
    rng = np.random.default_rng(seed)
    mu = D.mean(axis=0)
    boot = np.stack([D[stationary_indices(T, T, block_mean, rng)].mean(axis=0) for _ in range(resamples)])
    omega = boot.std(axis=0, ddof=1) * np.sqrt(T)
    omega = np.where(omega > 0, omega, np.inf)
    rc_stat = np.sqrt(T) * mu.max()
    rc_dist = (np.sqrt(T) * (boot - mu)).max(axis=1)
    spa_stat = max(0.0, float((np.sqrt(T) * mu / omega).max()))
    g = np.where(mu >= -np.sqrt(2 * np.log(np.log(T))) * omega / np.sqrt(T), mu, 0.0)
    spa_dist = np.maximum(0.0, (np.sqrt(T) * (boot - g) / omega).max(axis=1))
    return {"N": N, "T": T, "rc_p": float((rc_dist >= rc_stat).mean()),
            "spa_p": float((spa_dist >= spa_stat).mean()), "k_best": int(mu.argmax())}


def test_counts_matrix_gives_the_same_answer_as_resampling_each_column(monkeypatch):
    monkeypatch.setattr(spa, "_CHUNK", 7)  # 23 columns in four chunks: the running maxima cross chunk borders
    d = zero_mean(t=240, n=23, seed=3)
    d[:, 5] += 0.0015
    d[:, 9] = 0.0
    for seed, block in ((0, 12), (4, 20)):
        want = reference_reality_check(d, resamples=300, block_mean=block, seed=seed)
        assert reality_check(d, resamples=300, block_mean=block, seed=seed) == want


def test_bootstrap_means_equal_the_resample_average_to_1e_10():
    d = zero_mean(t=180, n=6, seed=8)
    rng = np.random.default_rng(1)
    counts = np.empty((50, 180))
    again = np.random.default_rng(1)
    for b in range(50):
        counts[b] = np.bincount(stationary_indices(180, 180, 20, rng), minlength=180)
    want = np.stack([d[stationary_indices(180, 180, 20, again)].mean(axis=0) for _ in range(50)])
    np.testing.assert_allclose(counts @ d / 180, want, atol=1e-10)
