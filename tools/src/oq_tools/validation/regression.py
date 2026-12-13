"""OLS of one variable on another with Newey-West standard errors, for regressions on overlapping horizons."""

from __future__ import annotations

import numpy as np


def ols_hac(x, y, lags: int) -> dict:
    """Fit `y = intercept + slope * x`; the standard error of the slope is Newey-West (Bartlett kernel) with `lags`.

    Overlapping h-month returns need `lags >= h - 1`. No small-sample correction. Returns `slope`, `intercept`, `r2`,
    `n`, `se_slope` and `t_slope` (0 error gives an infinite t, signed like the slope).
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.ndim != 1 or y.ndim != 1:
        raise ValueError(f"x and y must be one-dimensional, got shapes {x.shape} and {y.shape}")
    if len(x) != len(y):
        raise ValueError(f"x and y must have the same length, got {len(x)} and {len(y)}")
    if len(x) < 3:
        raise ValueError(f"a regression needs at least 3 observations, got {len(x)}")
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise ValueError("x and y must be finite: drop the missing observations first")
    if not 0 <= lags < len(x):
        raise ValueError(f"lags must be between 0 and n - 1 = {len(x) - 1}, got {lags}")
    d = x - x.mean()
    sxx = float(d @ d)
    if sxx == 0:
        raise ValueError("x does not vary: there is no slope to fit")
    slope = float(d @ (y - y.mean())) / sxx
    e = y - y.mean() - slope * d
    u = d * e
    s = float(u @ u)
    for k in range(1, lags + 1):
        s += 2.0 * (1.0 - k / (lags + 1.0)) * float(u[k:] @ u[:-k])
    se = float(np.sqrt(max(s, 0.0)) / sxx)
    total = float(np.sum((y - y.mean()) ** 2))
    with np.errstate(divide="ignore"):
        t = float(np.float64(slope) / se)
    return {"slope": slope, "intercept": float(y.mean() - slope * x.mean()),
            "r2": 1.0 - float(e @ e) / total if total else 0.0, "n": len(x), "se_slope": se, "t_slope": t}
