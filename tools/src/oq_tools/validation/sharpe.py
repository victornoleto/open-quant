"""Sharpe-significance statistics: probabilistic and deflated Sharpe ratios, minimum track record, haircut.

Formulas from Bailey & Lopez de Prado (2012, 2014) and Lopez de Prado, *Advances in Financial Machine Learning*
(p.222-223, 273-275); the haircut is Harvey & Liu (2015), Bonferroni only. Sharpe ratios inside the formulas are
per period (daily), kurtosis is raw (normal = 3). Ported from the legacy `core/validation/sharpe_stats.py`, with
scipy replaced by `statistics.NormalDist` and an asymptotic log Φ for the far tail.
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

EULER_GAMMA = 0.5772156649015329
TRADING_DAYS = 252
_N = NormalDist()
_FLAT = 1e-14  # a return deviation below this is rounding: the series does not vary
_TAIL = -30.0  # below this Φ(x) nears the float floor (Φ(−37) underflows): use the asymptotic expansion


def log_ndtr(x: float) -> float:
    """log Φ(x), finite down to any x (Mills-ratio expansion below −30)."""
    if x >= _TAIL:
        return math.log(_N.cdf(x))
    z2 = x * x
    return -z2 / 2 - math.log(-x) - 0.5 * math.log(2 * math.pi) + math.log(1 - 1 / z2 + 3 / z2 ** 2)


def _inv_log_ndtr(log_p: float) -> float:
    """x such that log Φ(x) = log_p (log_p ≤ 0)."""
    if log_p > -680.0:  # exp() stays a normal float
        return _N.inv_cdf(math.exp(log_p))
    x, step = -math.sqrt(-2 * log_p), math.inf
    while abs(step) > 1e-12 * abs(x):  # Newton on log Φ, slope φ/Φ ≈ −x − 1/x in the tail; converges in a few steps
        step = (log_ndtr(x) - log_p) / (-x - 1 / x)
        x -= step
    return x


def sharpe(r: pd.Series, ppy: int = TRADING_DAYS) -> float:
    """Annualised Sharpe (risk-free 0, ddof 1); 0 when the returns do not vary."""
    r = pd.Series(r).dropna()
    sd = float(r.std(ddof=1))
    return float(r.mean()) / sd * math.sqrt(ppy) if sd > _FLAT else 0.0


def moments(r: pd.Series) -> tuple[float, float, float, int]:
    """(per-period Sharpe, skewness, raw kurtosis, observations)."""
    r = pd.Series(r).dropna()
    sd = float(r.std(ddof=1))
    return (float(r.mean()) / sd if sd > _FLAT else 0.0, float(r.skew()), float(r.kurt()) + 3.0, len(r))


def psr(sr: float, sr_star: float, n_obs: float, skew: float, kurt: float) -> float:
    """P(true SR > SR*) = Φ((SR − SR*)·√(T−1) / √(1 − γ3·SR + (γ4−1)/4·SR²)); 0 if the denominator is ≤ 0."""
    denom = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if denom <= 0:
        return 0.0
    return _N.cdf((sr - sr_star) * math.sqrt(n_obs - 1) / math.sqrt(denom))


def expected_max_sharpe(n_trials: int, sr_variance: float) -> float:
    """E[max SR] of `n_trials` zero-skill trials whose Sharpe estimates have variance `sr_variance`."""
    if n_trials < 2:
        raise ValueError(f"expected_max_sharpe needs n_trials >= 2, got {n_trials}")
    core = ((1 - EULER_GAMMA) * _N.inv_cdf(1 - 1 / n_trials)
            + EULER_GAMMA * _N.inv_cdf(1 - 1 / (n_trials * math.e)))
    return math.sqrt(max(sr_variance, 0.0)) * core


def dsr(r: pd.Series, n_trials: int, *, trial_sharpes: list[float] | None = None,
        sr_variance: float | None = None) -> dict:
    """Deflated Sharpe: PSR against the best Sharpe expected among `n_trials` zero-skill trials.

    The variance of the trial Sharpes comes from `trial_sharpes` (per period), else `sr_variance`, else the
    asymptotic (1 + SR²/2)/T. One trial is deflated as two (E[max] needs N ≥ 2): `n_trials_used` says so."""
    used = max(2, int(n_trials))
    sr, skew, kurt, n = moments(r)
    if n < 10 or sr == 0.0:
        return {"dsr": 0.0, "p_value": 1.0, "sr": 0.0, "sr0": 0.0, "n_obs": n, "n_trials_used": used}
    if sr_variance is None:
        sr_variance = (float(np.var(trial_sharpes, ddof=1)) if trial_sharpes and len(trial_sharpes) > 1
                       else (1.0 + 0.5 * sr * sr) / n)
    sr0 = expected_max_sharpe(used, sr_variance)
    p = psr(sr, sr0, n, skew, kurt)
    return {"dsr": p, "p_value": 1.0 - p, "sr": sr, "sr0": sr0, "n_obs": n, "n_trials_used": used}


def min_track_record_length(sr: float, sr_star: float, skew: float, kurt: float, *, alpha: float = 0.05) -> float:
    """Observations needed for PSR(SR*) to reach 1 − alpha; inf when SR does not beat SR*."""
    if sr <= sr_star:
        return math.inf
    denom = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    return 1.0 + denom * (_N.inv_cdf(1 - alpha) / (sr - sr_star)) ** 2


def haircut_sharpe(sr: float, n_obs: int, n_tests: int) -> dict:
    """Bonferroni haircut of a per-period Sharpe picked among `n_tests`: t = SR·√T → two-sided p → min(1, p·N) →
    back to a Sharpe. Assumes iid returns, so it is a report metric, not a gate. Computed in log space."""
    if sr <= 0:
        raise ValueError(f"haircut needs a positive Sharpe, got {sr}")
    log_p = math.log(2.0) + log_ndtr(-sr * math.sqrt(n_obs))
    log_adj = min(0.0, log_p + math.log(n_tests))
    t_adj = 0.0 if log_adj == 0.0 else max(0.0, -_inv_log_ndtr(log_adj - math.log(2.0)))
    adj = t_adj / math.sqrt(n_obs)
    return {"adjusted_sharpe": adj, "haircut": 1.0 - adj / sr, "pvalue": math.exp(log_p),
            "adjusted_pvalue": math.exp(log_adj), "n_tests": n_tests}
