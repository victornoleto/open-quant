"""Allocators: functions `returns (DataFrame) -> weights (Series)`, long-only, sum 1, indexed by the columns.

`r` holds periodic returns (rows = dates, columns = assets). Premise: an allocator reduces risk, it does not create
return. `max_sharpe` is the least stable, as it depends on the estimated mean; use it resampled with
`bootstrap_weights` and read the spread.

Ported from the legacy research lab. Reused from this package instead of ported: `optimizer.hrp` (HRP, Lopez de
Prado, *Advances in Financial Machine Learning*, 2018) and `validation.bootstrap.stationary_indices` (stationary
bootstrap behind the weight resampling of Carver, *Systematic Trading*, 2015, ~10% of the history per sample).
`min_cvar` is the Rockafellar–Uryasev (2000) linear program; `min_variance` and `max_sharpe` use scipy's SLSQP.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize

from oq_tools.optimization.optimizer import hrp as _hrp
from oq_tools.validation.bootstrap import stationary_indices

Allocator = Callable[[pd.DataFrame], pd.Series]
_MIN_VAR = 1e-16


def _finish(w: np.ndarray, cols) -> pd.Series:
    w = np.clip(np.asarray(w, dtype=float), 0.0, None)
    return pd.Series(w / w.sum(), index=cols)


def _check(r: pd.DataFrame, name: str) -> None:
    if not np.isfinite(r.to_numpy(float)).all():
        raise ValueError(f"{name}: returns hold NaN or inf; drop the dates without a return before calling")


def _check_var(r: pd.DataFrame, name: str) -> None:
    _check(r, name)
    var = r.var().to_numpy()
    if (var <= _MIN_VAR).any():
        raise ValueError(f"{name}: zero variance in {list(r.columns[var <= _MIN_VAR])}")


def inverse_vol(r: pd.DataFrame) -> pd.Series:
    """Weights proportional to 1 / volatility."""
    _check_var(r, "inverse_vol")
    return _finish(1 / r.std().to_numpy(), r.columns)


def _slsqp(fun, k: int, name: str) -> np.ndarray:
    res = minimize(fun, np.full(k, 1 / k), method="SLSQP", bounds=[(0, 1)] * k,
                   constraints=({"type": "eq", "fun": lambda w: w.sum() - 1},))
    if not res.success:
        raise ValueError(f"{name}: {res.message}")
    return res.x


def min_variance(r: pd.DataFrame) -> pd.Series:
    """Long-only minimum-variance weights."""
    _check_var(r, "min_variance")
    cov = r.cov().to_numpy() * 1e4  # scale only for SLSQP's stopping criterion
    return _finish(_slsqp(lambda w: w @ cov @ w, r.shape[1], "min_variance"), r.columns)


def max_sharpe(r: pd.DataFrame) -> pd.Series:
    """Long-only maximum-Sharpe weights (zero risk-free rate)."""
    _check_var(r, "max_sharpe")
    mu, cov = r.mean().to_numpy(), r.cov().to_numpy()
    return _finish(_slsqp(lambda w: -(mu @ w) / np.sqrt(w @ cov @ w), r.shape[1], "max_sharpe"), r.columns)


def min_cvar(r: pd.DataFrame, alpha: float = 0.05) -> pd.Series:
    """Long-only weights minimising the historical CVaR at `alpha`, as a linear program: x = [w (k), z, u (T)]."""
    _check(r, "min_cvar")
    if not 0 < alpha < 1:
        raise ValueError(f"min_cvar: alpha must be in (0, 1), got {alpha}")
    R = r.to_numpy(float)
    t, k = R.shape
    c = np.r_[np.zeros(k), 1.0, np.full(t, 1 / (alpha * t))]
    a_ub = np.hstack([-R, -np.ones((t, 1)), -np.eye(t)])  # -r_t'w - z - u_t <= 0
    a_eq = np.r_[np.ones(k), 0.0, np.zeros(t)][None, :]
    bounds = [(0, 1)] * k + [(None, None)] + [(0, None)] * t
    res = linprog(c, A_ub=a_ub, b_ub=np.zeros(t), A_eq=a_eq, b_eq=[1.0], bounds=bounds, method="highs")
    if res.status != 0:
        raise ValueError(f"min_cvar: {res.message}")
    return _finish(res.x[:k], r.columns)


def hrp(r: pd.DataFrame) -> pd.Series:
    """Hierarchical risk parity on the sample covariance (`optimizer.hrp`)."""
    _check(r, "hrp")
    return pd.Series(_hrp(r.cov().to_numpy()), index=r.columns)


def bootstrap_weights(r: pd.DataFrame, allocator: Allocator, *, n: int = 100, block_mean: float = 21,
                      sample_frac: float = 0.1, seed: int = 0) -> pd.Series:
    """Mean of the `allocator`'s weights over `n` stationary-bootstrap samples, each with `sample_frac` of the history
    (Carver: ~10%): dampens the estimation error of the inputs. Costs `n` calls of `allocator`."""
    length, k = int(sample_frac * len(r)), r.shape[1]
    if length < k + 2:
        raise ValueError(f"bootstrap_weights: sample of {length} rows for {k} assets; raise sample_frac")
    acc = np.zeros(k)
    for ss in np.random.SeedSequence(seed).spawn(n):
        idx = stationary_indices(len(r), length, block_mean, np.random.default_rng(ss))
        acc += allocator(r.iloc[idx]).reindex(r.columns).to_numpy()
    return _finish(acc / n, r.columns)


def risk_contributions(w: pd.Series, cov: pd.DataFrame) -> pd.Series:
    """Euler risk contribution as a fraction of the variance: w_i (Σw)_i / (w'Σw). Sums to 1, leveraged or not."""
    cov = cov.loc[w.index, w.index].to_numpy(float)
    x = w.to_numpy(float)
    m = cov @ x
    return pd.Series(x * m / (x @ m), index=w.index)
