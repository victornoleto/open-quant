"""Study static-leverage/003, step 8: the lens relative to SPY. R = mix / SPY at the month ends; every entry month and every horizon of 3, 5, 10, 15
and 20 years gives a final wealth R(s + 12h) / R(s). Everything takes the monthly equity of N mixes (N x (M + 1), column 0 the base
day) and SPY's, so a search of 53,130 mixes is one array.
"""

from __future__ import annotations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def relative_levels(eq: np.ndarray, spy: np.ndarray) -> np.ndarray:
    """R = mix / SPY on the month ends, 1 on the base day."""
    r = eq / spy
    return r / r[:, :1]


def ending_wealth(R: np.ndarray, horizons: tuple, weights: tuple) -> dict:
    """For each mix: the geometric mean over entry months of the final wealth R(s + 12h) / R(s) at each horizon, their weighted
    geometric mean (`wealth`, in units of SPY's final wealth) and the share of all (entry, horizon) windows that end ahead of
    SPY (`share`)."""
    M = R.shape[1] - 1
    logs = np.log(R)
    per_h, ahead, count = [], np.zeros(len(R)), 0
    for h in horizons:
        n = 12 * h
        if M < n:
            raise ValueError(f"{M} months do not cover one window of {h} years")
        d = logs[:, n:] - logs[:, :M + 1 - n]
        per_h.append(d.mean(1))
        ahead += (d > 0).sum(1)
        count += d.shape[1]
    per_h = np.stack(per_h, axis=1)
    w = np.asarray(weights, dtype=float)
    return {"wealth": np.exp(per_h @ w / w.sum()), "share": ahead / count, "by_horizon": np.exp(per_h)}


def worst_point(R: np.ndarray, horizons: tuple, chunk: int = 4000) -> np.ndarray:
    """For each mix, the deepest point of R(t) / R(s) - 1 over every entry month s and every t from s to s + 12 h_max(s), where
    h_max(s) is the longest horizon that still fits after s (entries with no horizon that fits are left out)."""
    M = R.shape[1] - 1
    hs = sorted(horizons)
    out = np.full(len(R), np.inf)
    for a in range(0, len(R), chunk):
        x = R[a:a + chunk]
        top = np.inf
        for i, h in enumerate(hs):
            lo = M - 12 * hs[i + 1] + 1 if i + 1 < len(hs) else 0          # entries whose longest fitting horizon is h
            hi = M - 12 * h
            if hi < max(lo, 0):
                continue
            L = 12 * h
            win = sliding_window_view(x, L + 1, axis=1).min(-1)             # min of R over [s, s + L] for every s
            s = np.arange(max(lo, 0), hi + 1)
            top = np.minimum(top, (win[:, s] / x[:, s]).min(1) - 1)
        out[a:a + len(x)] = top
    return out


def longest_stretch(r: np.ndarray, years: int = 10) -> int:
    """The longest run of consecutive month ends, inside a window of `years` years from some entry month s, with R(t) below R(s)."""
    n = 12 * years
    best = 0
    for s in range(len(r) - n):
        below = np.r_[False, r[s + 1:s + n + 1] < r[s], False].astype(np.int8)
        edges = np.flatnonzero(np.diff(below))
        if len(edges):
            best = max(best, int((edges[1::2] - edges[::2]).max()))
    return best


def worst_point_daily(mix: np.ndarray, spy: np.ndarray, ends: np.ndarray, horizons: tuple) -> float:
    """The worst point as `worst_point` but on daily closes: `mix` and `spy` are daily levels, `ends` the positions of the base
    day and of each month end."""
    M = len(ends) - 1
    R = mix / spy
    hs = sorted(horizons)
    worst = np.inf
    for s in range(M + 1):
        fit = [h for h in hs if s + 12 * h <= M]
        if not fit:
            continue
        a, b = ends[s], ends[s + 12 * fit[-1]]
        worst = min(worst, float((R[a:b + 1] / R[a]).min() - 1))
    return worst


def argmax_under(wealth: np.ndarray, worst: np.ndarray, cap: float | None) -> int:
    """The mix with the highest final wealth among those whose worst point is no deeper than `cap` (every mix when None)."""
    ok = np.ones(len(wealth), bool) if cap is None else worst >= cap
    if not ok.any():
        raise ValueError(f"no mix has a worst point at or above {cap}")
    return int(np.flatnonzero(ok)[np.argmax(wealth[ok])])
