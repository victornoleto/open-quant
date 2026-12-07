"""Stationary bootstrap (Politis & Romano 1994): resampled return paths that keep the serial dependence of blocks
with geometric lengths. Used for the confidence interval of a Sharpe ratio and the paired Sharpe difference.

Ported from the legacy gate suite (`stationary_bootstrap_sharpe_ci`) and the tactical backtester's `robust.py`
(`sharpe_ci`, `sharpe_diff_test`), with the per-step Python loop replaced by a vectorised index build.
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

from oq_tools.validation.sharpe import FLAT, sharpe

TRADING_DAYS = 252
_CHUNK = 256  # resamples per matrix: keeps memory at _CHUNK × n floats


def stationary_indices(n: int, length: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """`length` indices into a history of `n`: each block starts at a random point and runs forward (wrapping) until a
    restart, which happens with probability 1 / mean_block at every step."""
    restart = rng.random(length) < 1.0 / mean_block
    restart[0] = True
    first = np.flatnonzero(restart)
    block = np.cumsum(restart) - 1
    origin = rng.integers(n, size=first.size)
    return (origin[block] + np.arange(length) - first[block]) % n


def _sharpes(x: np.ndarray, resamples: int, block_mean: float, rng: np.random.Generator) -> np.ndarray:
    """Per-period Sharpe of each resample of the columns of `x` (T × k) → resamples × k."""
    out = []
    for start in range(0, resamples, _CHUNK):
        m = min(_CHUNK, resamples - start)
        idx = np.stack([stationary_indices(len(x), len(x), block_mean, rng) for _ in range(m)])
        y = x[idx]  # m × T × k
        sd = y.std(axis=1, ddof=1)
        out.append(np.divide(y.mean(axis=1), sd, out=np.zeros_like(sd), where=sd > FLAT))
    return np.concatenate(out)


def sharpe_ci(r: pd.Series, *, resamples: int = 5000, block_mean: float = 21, ci: float = 0.95,
              seed: int = 0) -> dict:
    """Annual Sharpe and its bootstrap interval: `ci_low` is the (1 − ci) quantile, `ci_high` the ci quantile."""
    x = pd.Series(r).dropna().to_numpy(float)
    boot = _sharpes(x[:, None], resamples, block_mean, np.random.default_rng(seed))[:, 0] * math.sqrt(TRADING_DAYS)
    return {"sharpe": sharpe(pd.Series(x)),
            "ci_low": float(np.quantile(boot, 1 - ci)), "ci_high": float(np.quantile(boot, ci)),
            "resamples": resamples, "block_mean": block_mean, "ci": ci}


def sharpe_diff(rs: pd.Series, rb: pd.Series, *, resamples: int = 3000, block_mean: float = 20,
                seed: int = 0) -> dict:
    """Sharpe of `rs` minus Sharpe of `rb`, paired on the same days.

    Jobson-Korkie with Memmel's correction (one-sided p of Sharpe_s > Sharpe_b), and a paired stationary bootstrap
    (P(diff > 0) and the 95% interval). Unlike a PSR against the benchmark's Sharpe, this treats both as estimates."""
    j = pd.concat([pd.Series(rs), pd.Series(rb)], axis=1, keys=["s", "b"]).dropna().to_numpy(float)
    a, b = j[:, 0], j[:, 1]
    T = len(a)
    s1, s2 = a.mean() / a.std(ddof=1), b.mean() / b.std(ddof=1)
    if s1 == s2:
        z = 0.0
    else:
        rho = np.corrcoef(a, b)[0, 1]
        z = float((s1 - s2) / math.sqrt((2 * (1 - rho) + 0.5 * (s1 ** 2 + s2 ** 2 - 2 * s1 * s2 * rho ** 2)) / T))
    boot = _sharpes(j, resamples, block_mean, np.random.default_rng(seed))
    d = (boot[:, 0] - boot[:, 1]) * math.sqrt(TRADING_DAYS)
    k = math.sqrt(TRADING_DAYS)
    return {"sharpe_s": float(s1 * k), "sharpe_b": float(s2 * k), "diff": float((s1 - s2) * k), "z": z,
            "p_jkm": 1.0 - NormalDist().cdf(z), "p_diff_pos": float((d > 0).mean()),
            "ci95": [float(np.quantile(d, .025)), float(np.quantile(d, .975))]}
