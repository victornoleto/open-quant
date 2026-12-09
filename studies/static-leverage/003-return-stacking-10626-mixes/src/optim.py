"""Study static-leverage/003: the portfolio optimisers of the dynamic rules in numpy (no scipy, no scikit-learn).

Long-only problems on at most a handful of assets are solved exactly by enumerating the active sets: every asset is at zero,
at its cap or free, each pattern is a small linear (KKT) system solved in one batched call, and the feasible pattern with the
best objective wins. The legacy rules used SLSQP and L-BFGS-B; these agree with them in what they optimise, not digit by digit.
"""

from __future__ import annotations

from functools import cache
from itertools import product

import numpy as np

RIDGE = 1e-10


@cache
def _patterns(k: int) -> np.ndarray:
    """Every assignment of the `k` assets to 0 (at zero), 1 (free) or 2 (at the cap): 3^k rows."""
    return np.array(list(product((0, 1, 2), repeat=k)), dtype=np.int8)


def cap_weights(w: np.ndarray, cap: float) -> np.ndarray:
    """Cuts the weights at `cap` and spreads the excess pro rata over the others, until nobody is over."""
    w = np.asarray(w, dtype=float).copy()
    for _ in range(len(w)):
        over = w > cap + 1e-15
        if not over.any():
            break
        excess = (w[over] - cap).sum()
        w[over] = cap
        free = ~over & (w < cap)
        w[free] += excess * w[free] / w[free].sum()
    return w


def _solve(M: np.ndarray, rhs: np.ndarray) -> np.ndarray:
    scale = np.abs(M).max(axis=(1, 2), keepdims=True)
    M = M + RIDGE * np.maximum(scale, 1e-12) * np.eye(M.shape[1])
    return np.linalg.solve(M, rhs[..., None])[..., 0]


def qp_box(Q: np.ndarray, c: np.ndarray, cap: float, budget: str) -> np.ndarray:
    """Minimises 0.5 w'Qw - c'w with 0 <= w <= cap and sum(w) = 1 (`budget` "eq") or sum(w) <= 1 ("le"); Q positive semidefinite."""
    k = len(c)
    pat = _patterns(k)
    free = (pat == 1).astype(float)                       # P x k
    fixed = np.where(pat == 2, cap, 0.0)                  # value of the assets that are not free
    P = len(pat)
    # unknowns: w (k) and the multiplier of the budget (1); rows of fixed assets just say w_i = fixed_i
    M = np.zeros((P, k + 1, k + 1))
    M[:, :k, :k] = free[:, :, None] * free[:, None, :] * Q + (1 - free)[:, :, None] * np.eye(k)
    M[:, :k, k] = free
    M[:, k, :k] = free
    rhs = np.zeros((P, k + 1))
    rhs[:, :k] = free * (c - np.einsum("ij,pj->pi", Q, fixed)) + (1 - free) * fixed
    rhs[:, k] = 1 - fixed.sum(1)
    cands = [_solve(M, rhs)[:, :k]]
    if budget == "le":                                    # no budget: the multiplier is pinned to zero
        M2 = M.copy()
        M2[:, k, :] = 0
        M2[:, :, k] = 0
        M2[:, k, k] = 1
        rhs2 = rhs.copy()
        rhs2[:, k] = 0
        cands.append(_solve(M2, rhs2)[:, :k])
    w = np.concatenate(cands)
    tol = 1e-9
    ok = (w >= -tol).all(1) & (w <= cap + tol).all(1)
    s = w.sum(1)
    ok &= np.abs(s - 1) <= tol if budget == "eq" else s <= 1 + tol
    if not ok.any():
        raise ValueError("no feasible active set: the box cannot hold the budget (cap times the number of assets under 1)")
    w = np.clip(w[ok], 0, cap)
    obj = 0.5 * np.einsum("pi,ij,pj->p", w, Q, w) - w @ c
    return w[np.argmin(obj)]


def min_var(cov: np.ndarray, cap: float) -> np.ndarray:
    return qp_box(cov, np.zeros(len(cov)), cap, "eq")


def _ratio(a: np.ndarray, cov: np.ndarray, cap: float) -> np.ndarray | None:
    """Maximises a'w / sqrt(w'cov w) with 0 <= w <= cap and sum(w) = 1, through y = w / (a'w): minimise y'cov y with a'y = 1,
    y >= 0 and y_i <= cap sum(y), by enumerating the active constraints. None when no y has a positive a'y (all a <= 0)."""
    k = len(a)
    pat = _patterns(k)
    P = len(pat)
    n = k + 1                                              # k + the constraint a'y = 1; one row per asset after it
    M = np.zeros((P, k + n, k + n))                        # unknowns: y (k), multipliers (n)
    M[:, :k, :k] = 2 * cov
    B = np.zeros((P, n, k))
    B[:, 0, :] = a
    for i in range(k):
        zero, atcap = pat[:, i] == 0, pat[:, i] == 2
        B[zero, 1 + i, i] = 1
        B[atcap, 1 + i, :] = -cap
        B[atcap, 1 + i, i] += 1
    M[:, :k, k:] = B.transpose(0, 2, 1)
    M[:, k:, :k] = B
    idle = np.stack([pat[:, i] == 1 for i in range(k)], axis=1)         # a free asset has no active constraint: pin its multiplier
    for i in range(k):
        M[idle[:, i], k + 1 + i, k + 1 + i] = 1
    rhs = np.zeros((P, k + n))
    rhs[:, k] = 1
    y = _solve(M, rhs)[:, :k]
    tol = 1e-9
    total = y.sum(1)
    ok = (y >= -tol).all(1) & (y <= cap * total[:, None] + tol).all(1) & (np.abs(y @ a - 1) <= 1e-7) & (total > 0)
    if not ok.any():
        return None
    y = np.clip(y[ok], 0, None)
    obj = np.einsum("pi,ij,pj->p", y, cov, y)
    best = y[np.argmin(obj)]
    return best / best.sum()


def max_sharpe(mu: np.ndarray, cov: np.ndarray, cap: float) -> np.ndarray:
    """Maximum Sharpe long-only weights summing to one under `cap`; the minimum-variance ones when no asset has a positive mean."""
    if (mu <= 0).all():
        return min_var(cov, cap)
    w = _ratio(mu, cov, cap)
    return min_var(cov, cap) if w is None else w


def max_div(cov: np.ndarray, cap: float) -> np.ndarray:
    """Maximum diversification (weighted average volatility over portfolio volatility), long-only, sum one, under `cap`."""
    w = _ratio(np.sqrt(np.diag(cov)), cov, cap)
    return min_var(cov, cap) if w is None else w


def mean_var(mu: np.ndarray, cov: np.ndarray, obj: str, cap: float) -> np.ndarray:
    """Weights of the assets (sum at most one; the rest is cash) for `obj`: "maxsharpe" or "u<gamma>", the utility
    mu'w - gamma/2 w'cov w."""
    if obj == "maxsharpe":
        return max_sharpe(mu, cov, cap)
    gamma = float(obj[1:])
    return qp_box(gamma * cov, mu, cap, "le")


def erc(cov: np.ndarray) -> np.ndarray:
    """Equal risk contribution weights: Newton on 0.5 y'cov y - mean(log y), then y / sum(y); equal weights if it does not converge."""
    n = len(cov)
    y = np.full(n, 1 / np.sqrt(np.mean(np.diag(cov))))
    f = lambda v: 0.5 * v @ cov @ v - np.log(v).sum() / n  # noqa: E731
    for _ in range(100):
        g = cov @ y - 1 / (n * y)
        if np.abs(g).max() < 1e-12:
            break
        step = np.linalg.solve(cov + np.diag(1 / (n * y ** 2)), g)
        t = 1.0
        while (y - t * step <= 0).any() or f(y - t * step) > f(y) + 1e-14:
            t /= 2
            if t < 1e-12:
                return np.full(n, 1 / n)
        y = y - t * step
    else:
        return np.full(n, 1 / n)
    return y / y.sum()


def hrp(cov: np.ndarray) -> np.ndarray:
    """Hierarchical risk parity (Lopez de Prado 2018, ch. 16): single linkage on sqrt(0.5 (1 - rho)), quasi-diagonal order,
    recursive bisection on inverse-variance cluster variances."""
    n = len(cov)
    sd = np.sqrt(np.diag(cov))
    rho = np.clip(cov / np.outer(sd, sd), -1, 1)
    dist = np.sqrt(np.clip(0.5 * (1 - rho), 0, None))
    leaves = {i: [i] for i in range(n)}
    d = {(i, j): dist[i, j] for i in range(n) for j in range(i + 1, n)}
    nxt = n
    while len(leaves) > 1:
        (i, j), _ = min(d.items(), key=lambda kv: (kv[1], kv[0]))
        leaves[nxt] = leaves.pop(i) + leaves.pop(j)           # the lower id goes first, as in scipy's dendrogram order
        d = {k: v for k, v in d.items() if i not in k and j not in k}
        for c in leaves:
            if c != nxt:
                old = [dist_between(leaves[c], leaves[nxt], dist)]
                d[(c, nxt)] = old[0]
        nxt += 1
    order = list(next(iter(leaves.values())))
    w = np.ones(n)

    def cluster_var(idx):
        c = cov[np.ix_(idx, idx)]
        ivp = 1 / np.diag(c)
        ivp /= ivp.sum()
        return ivp @ c @ ivp

    stack = [order]
    while stack:
        items = stack.pop()
        if len(items) < 2:
            continue
        half = len(items) // 2
        left, right = items[:half], items[half:]
        vl, vr = cluster_var(left), cluster_var(right)
        alpha = 1 - vl / (vl + vr)
        w[left] *= alpha
        w[right] *= 1 - alpha
        stack += [left, right]
    return w / w.sum()


def dist_between(a: list, b: list, dist: np.ndarray) -> float:
    """Single-linkage distance: the smallest distance between a member of `a` and one of `b`."""
    return float(dist[np.ix_(a, b)].min())
