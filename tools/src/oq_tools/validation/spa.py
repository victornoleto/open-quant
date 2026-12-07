"""White's Reality Check (2000) and Hansen's Superior Predictive Ability test (2005, consistent recentring).

`D` is T × N: the daily performance of each of N strategies RELATIVE to the benchmark (to compare Sharpe ratios use
r_k / σ_k − r_b / σ_b). A small p says the best of the N beats the benchmark beyond what the maximum of N lucky
draws explains. Ported from the tactical backtester's `robust.reality_check`.
"""

from __future__ import annotations

import numpy as np

from oq_tools.validation.bootstrap import stationary_indices


def reality_check(D: np.ndarray, *, resamples: int = 2000, block_mean: float = 20, seed: int = 0) -> dict:
    D = np.asarray(D, dtype=float)
    T, N = D.shape
    rng = np.random.default_rng(seed)
    mu = D.mean(axis=0)
    boot = np.stack([D[stationary_indices(T, T, block_mean, rng)].mean(axis=0) for _ in range(resamples)])
    omega = boot.std(axis=0, ddof=1) * np.sqrt(T)
    omega = np.where(omega > 0, omega, np.inf)  # a flat column never drives the statistic
    rc_stat = np.sqrt(T) * mu.max()
    rc_dist = (np.sqrt(T) * (boot - mu)).max(axis=1)
    spa_stat = max(0.0, float((np.sqrt(T) * mu / omega).max()))
    g = np.where(mu >= -np.sqrt(2 * np.log(np.log(T))) * omega / np.sqrt(T), mu, 0.0)
    spa_dist = np.maximum(0.0, (np.sqrt(T) * (boot - g) / omega).max(axis=1))
    return {"N": N, "T": T, "rc_p": float((rc_dist >= rc_stat).mean()),
            "spa_p": float((spa_dist >= spa_stat).mean()), "k_best": int(mu.argmax())}
