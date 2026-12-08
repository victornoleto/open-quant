"""White's Reality Check (2000) and Hansen's Superior Predictive Ability test (2005, consistent recentring).

`D` is T × N: the daily performance of each of N strategies RELATIVE to the benchmark (to compare Sharpe ratios use
r_k / σ_k − r_b / σ_b). A small p says the best of the N beats the benchmark beyond what the maximum of N lucky
draws explains. Ported from the tactical backtester's `robust.reality_check`.

The bootstrap means come from a matrix of counts (`counts @ D / T`, one row per resample: how many times each day was drawn),
in chunks of columns: the same numbers as averaging `D[indices]` resample by resample, in minutes instead of hours for a
T × 76,296 matrix, and a resamples × chunk block in memory instead of resamples × N.
"""

from __future__ import annotations

import numpy as np

from oq_tools.validation.bootstrap import stationary_indices

_CHUNK = 4096  # columns of D per matrix product: bounds the resamples × chunk block


def reality_check(D: np.ndarray, *, resamples: int = 2000, block_mean: float = 20, seed: int = 0) -> dict:
    D = np.asarray(D, dtype=float)
    T, N = D.shape
    rng = np.random.default_rng(seed)
    counts = np.empty((resamples, T))  # counts[b, t]: how many times day t is in resample b
    for b in range(resamples):
        counts[b] = np.bincount(stationary_indices(T, T, block_mean, rng), minlength=T)
    mu = D.mean(axis=0)
    root = np.sqrt(T)
    slack = np.sqrt(2 * np.log(np.log(T))) / root
    rc_dist, spa_dist, spa_stat = np.full(resamples, -np.inf), np.zeros(resamples), 0.0
    for a in range(0, N, _CHUNK):
        m = mu[a:a + _CHUNK]
        boot = counts @ D[:, a:a + _CHUNK] / T  # resamples × chunk: the mean of each column in each resample
        omega = boot.std(axis=0, ddof=1) * root
        omega = np.where(omega > 0, omega, np.inf)  # a flat column never drives the statistic
        rc_dist = np.maximum(rc_dist, (root * (boot - m)).max(axis=1))
        spa_stat = max(spa_stat, float((root * m / omega).max()))
        g = np.where(m >= -slack * omega, m, 0.0)
        spa_dist = np.maximum(spa_dist, (root * (boot - g) / omega).max(axis=1))
    rc_stat = root * mu.max()
    return {"N": N, "T": T, "rc_p": float((rc_dist >= rc_stat).mean()),
            "spa_p": float((spa_dist >= spa_stat).mean()), "k_best": int(mu.argmax())}
