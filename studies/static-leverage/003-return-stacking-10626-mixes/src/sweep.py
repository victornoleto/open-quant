"""Study static-leverage/003: the vectorised engine of the weight grids and the statistics read off its monthly equity.

`sweep` computes the equity of N fixed-weight mixes at once, month by month, the way `oq_tools.core.sim.simulate` does it
for one (target weights restored at the close of the last session of each month, `cost` per side on the traded value,
the first purchase at the close of the first session). Only the equity at the month ends and the running statistics of
the daily returns are kept, so the daily matrix of a grid is never held.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np

TRADING_DAYS = 252
DAYS_PER_YEAR = 365.25          # the convention of oq_tools.core.backtest.stats


def grid(n_funds: int, step: float = 0.05) -> np.ndarray:
    """Every weight vector of `n_funds` funds in steps of `step` that sums to one (C(n + k - 1, k - 1) rows, k = n_funds)."""
    n = round(1 / step)
    if n_funds == 1:
        return np.ones((1, 1))
    bars = np.array(list(combinations(range(n + n_funds - 1), n_funds - 1)), dtype=np.int64)
    edges = np.concatenate([np.full((len(bars), 1), -1), bars, np.full((len(bars), 1), n + n_funds - 1)], axis=1)
    return (np.diff(edges, axis=1) - 1) / n


def month_ends(index) -> np.ndarray:
    """Positions of the last session of each calendar month of `index` (the base day is one when it ends its month)."""
    m = index.year * 12 + index.month
    return np.flatnonzero(np.r_[np.diff(np.asarray(m)) != 0, True])


def sweep(W: np.ndarray, G: np.ndarray, ends: np.ndarray, rf: np.ndarray, cost: float = 0.0, chunk: int = 2000) -> dict:
    """Mixes `W` (N x K weights summing to at most one) over the fund levels `G` (T x K). `ends` are the positions of the month
    ends (increasing, the last is T - 1); the first purchase is at the close of day 0, the target is restored at each end.
    `rf` is the cash return of each day (length T, the first is unused). Returns, per mix and for day 0 followed by each month
    end: `eq` the equity (day 0 is 1 before the first fee), and the running sums since day 0 of the daily excess returns
    (`ex1`, `ex2`) and the running minimum drawdown (`dd`), plus the number of days (`n`)."""
    N, K = W.shape
    T = G.shape[0]
    pos = np.unique(np.r_[0, ends])
    M = len(pos)
    out = {k: np.empty((N, M)) for k in ("eq", "ex1", "ex2", "dd")}
    out["n"] = pos.copy()
    for a in range(0, N, chunk):
        w = W[a:a + chunk]
        n = len(w)
        # day 0: the first purchase at the close
        eq0 = 1.0
        tv = w * (eq0 - np.abs(w * eq0).sum(1, keepdims=True) * cost)
        cash = eq0 - (tv * (1 + cost)).sum(1)
        H = tv
        e_prev = cash + H.sum(1)
        peak, dd = e_prev.copy(), np.zeros(n)
        s1, s2 = np.zeros(n), np.zeros(n)
        out["eq"][a:a + n, 0], out["ex1"][a:a + n, 0], out["ex2"][a:a + n, 0], out["dd"][a:a + n, 0] = e_prev, 0, 0, 0
        for j in range(1, M):
            lo, hi = pos[j - 1], pos[j]                       # the month runs over days lo + 1 .. hi
            R = G[lo + 1:hi + 1] / G[lo]                      # growth of each fund since the last rebalance
            E = cash[:, None] + H @ R.T                       # equity on each day before the rebalance at `hi`
            val = H * R[-1]
            eq_hi = E[:, -1]
            tv0 = w * eq_hi[:, None]
            tv = w * (eq_hi[:, None] - np.abs(tv0 - val).sum(1, keepdims=True) * cost)
            delta = tv - val
            cash = cash + np.where(delta < 0, -delta, 0).sum(1) * (1 - cost) - np.where(delta > 0, delta, 0).sum(1) * (1 + cost)
            H = tv
            E[:, -1] = cash + H.sum(1)                        # the day of the rebalance closes after its fees
            r = E / np.c_[e_prev, E[:, :-1]] - 1
            ex = r - rf[lo + 1:hi + 1]
            s1 += ex.sum(1)
            s2 += (ex * ex).sum(1)
            run = np.maximum(np.maximum.accumulate(E, axis=1), peak[:, None])
            dd = np.minimum(dd, (E / run - 1).min(1))
            peak = run[:, -1]
            e_prev = E[:, -1]
            out["eq"][a:a + n, j], out["ex1"][a:a + n, j], out["ex2"][a:a + n, j], out["dd"][a:a + n, j] = e_prev, s1, s2, dd
    return out


def stats_at(res: dict, dates, j: int | None = None) -> dict:
    """CAGR (calendar years), maximum drawdown, Sharpe in excess of cash (mean over the standard deviation of the daily excess
    returns, annualised by 252, the convention of `oq_tools.core.backtest.stats`) of every mix from day 0 to the month end
    number `j` (the last one by default); `dates` are the dates of day 0 and of each month end (the `n` positions)."""
    j = len(dates) - 1 if j is None else j
    n = res["n"][j]
    years = (dates[j] - dates[0]).days / DAYS_PER_YEAR
    mean = res["ex1"][:, j] / n
    sd = np.sqrt(np.maximum(res["ex2"][:, j] / n - mean ** 2, 0))
    with np.errstate(divide="ignore", invalid="ignore"):
        sharpe = mean * TRADING_DAYS / (sd * np.sqrt(TRADING_DAYS))
    return {"cagr": (res["eq"][:, j] / res["eq"][:, 0]) ** (1 / years) - 1, "max_drawdown": res["dd"][:, j], "sharpe": sharpe}
