"""Gaussian hidden Markov model for regime-switching Monte Carlo: fit by Baum-Welch, sample paths, make a crash regime likelier.

Rules:

- `fit_gaussian_hmm` fits `states` regimes with full covariances to the rows of X (T x d) by Baum-Welch with the scaled
  forward-backward pass, from a start that is a function of X and the seed only; with `n_init` starts it keeps the best
  likelihood. States come back ordered by the mean of column 0 (state 0 is the lowest, a crash when column 0 is a return).
- `sample_hmm` draws `paths` chains of `n` steps from the stationary distribution of the transition matrix; `means` and
  `transmat` override the fitted ones (shrunk means, a likelier crash) and the covariances stay the fitted ones.
- `crash_boost` multiplies by `factor` the chance of entering `state` from every other state and rescales the rest of
  each row; the row of `state` itself is untouched.

Draws come from numpy PCG64 generators: the same seed gives the same result. hmmlearn and scikit-learn are not dependencies.
"""

from __future__ import annotations

import numpy as np

_EPS = 1e-12


def _log_emissions(X: np.ndarray, means: np.ndarray, covars: np.ndarray) -> np.ndarray:
    """log N(x_t | mean_k, cov_k) for every row and state: T x K."""
    T, d = X.shape
    out = np.empty((T, len(means)))
    for k in range(len(means)):
        chol = np.linalg.cholesky(covars[k])
        z = np.linalg.solve(chol, (X - means[k]).T)
        out[:, k] = -0.5 * (z * z).sum(axis=0) - np.log(np.diag(chol)).sum() - 0.5 * d * np.log(2 * np.pi)
    return out


def _forward_backward(log_b: np.ndarray, start: np.ndarray, trans: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Scaled forward-backward: the state posteriors (T x K), the expected transitions (K x K) and the log-likelihood."""
    T, K = log_b.shape
    shift = log_b.max(axis=1, keepdims=True)
    b = np.exp(log_b - shift)
    alpha, scale = np.empty((T, K)), np.empty(T)
    a = start * b[0]
    scale[0] = a.sum()
    alpha[0] = a / scale[0]
    for t in range(1, T):
        a = (alpha[t - 1] @ trans) * b[t]
        scale[t] = a.sum()
        alpha[t] = a / scale[t]
    beta = np.empty((T, K))
    beta[-1] = 1.0
    for t in range(T - 2, -1, -1):
        beta[t] = trans @ (b[t + 1] * beta[t + 1]) / scale[t + 1]
    gamma = alpha * beta
    gamma /= gamma.sum(axis=1, keepdims=True)
    xi = trans * (alpha[:-1].T @ (b[1:] * beta[1:] / scale[1:, None]))
    return gamma, xi, float(np.log(scale).sum() + shift.sum())


def _initial(X: np.ndarray, states: int, rng: np.random.Generator) -> dict:
    """Start: the rows split by the quantiles of column 0 (each group a regime), the means jittered by the seed, sticky transitions."""
    order = np.argsort(X[:, 0], kind="stable")
    groups = np.array_split(order, states)
    scale = X.std(axis=0)
    means = np.array([X[g].mean(axis=0) for g in groups]) + rng.normal(0.0, 0.1, (states, X.shape[1])) * scale
    covars = np.array([np.cov(X[g].T).reshape(X.shape[1], X.shape[1]) + _EPS * np.eye(X.shape[1]) for g in groups])
    trans = np.full((states, states), 0.1 / (states - 1))
    np.fill_diagonal(trans, 0.9)
    return {"startprob": np.full(states, 1.0 / states), "transmat": trans, "means": means, "covars": covars}


def _fit_once(X: np.ndarray, states: int, rng: np.random.Generator, iters: int, tol: float) -> dict:
    p = _initial(X, states, rng)
    d = X.shape[1]
    prev = -np.inf
    for _ in range(iters):
        gamma, xi, ll = _forward_backward(_log_emissions(X, p["means"], p["covars"]), p["startprob"], p["transmat"])
        p["startprob"] = gamma[0]
        p["transmat"] = xi / xi.sum(axis=1, keepdims=True)
        w = gamma.sum(axis=0)
        p["means"] = (gamma.T @ X) / w[:, None]
        for k in range(states):
            dx = X - p["means"][k]
            p["covars"][k] = (gamma[:, k, None] * dx).T @ dx / w[k] + 1e-9 * np.eye(d)
        if ll - prev < tol:
            break
        prev = ll
    gamma, xi, ll = _forward_backward(_log_emissions(X, p["means"], p["covars"]), p["startprob"], p["transmat"])
    return {**p, "loglik": ll}


def fit_gaussian_hmm(X, states: int = 3, *, seed: int, iters: int = 200, tol: float = 1e-6, n_init: int = 1) -> dict:
    """Fit `states` Gaussian regimes to the rows of X (T x d). Returns `startprob`, `transmat`, `means` (K x d), `covars` (K x d x d) and `loglik`,
    the states ordered by the mean of column 0. Raises ValueError for a non-2-D X, fewer than two states or fewer than 10 rows per state."""
    X = np.asarray(X, float)
    if X.ndim != 2:
        raise ValueError(f"X must be a 2-D array (rows are observations): got {X.ndim} dimension(s)")
    if states < 2:
        raise ValueError(f"states must be at least 2: got {states}")
    if len(X) < 10 * states:
        raise ValueError(f"need at least {10 * states} rows for {states} states: got {len(X)}")
    rng = np.random.default_rng(seed)
    best = max((_fit_once(X, states, rng, iters, tol) for _ in range(n_init)), key=lambda p: p["loglik"])
    order = np.argsort(best["means"][:, 0])
    return {"startprob": best["startprob"][order], "transmat": best["transmat"][np.ix_(order, order)], "means": best["means"][order],
            "covars": best["covars"][order], "loglik": best["loglik"]}


def stationary(transmat: np.ndarray) -> np.ndarray:
    """The stationary distribution of a transition matrix (the left eigenvector for eigenvalue 1)."""
    vals, vecs = np.linalg.eig(np.asarray(transmat, float).T)
    pi = np.real(vecs[:, np.argmin(np.abs(vals - 1.0))])
    return pi / pi.sum()


def sample_hmm(params: dict, n: int, paths: int, rng: np.random.Generator, *, means=None, transmat=None) -> tuple[np.ndarray, np.ndarray]:
    """`paths` chains of `n` observations: X (paths x n x d) and the states (paths x n). The first state is drawn from the stationary distribution
    of the transition matrix in use (`transmat` or the fitted one); `means` replaces the fitted means."""
    trans = np.asarray(params["transmat"] if transmat is None else transmat, float)
    mu = np.asarray(params["means"] if means is None else means, float)
    covars = np.asarray(params["covars"], float)
    if mu.shape != np.asarray(params["means"]).shape:
        raise ValueError(f"means must have shape {np.asarray(params['means']).shape}: got {mu.shape}")
    K, d = mu.shape
    cum = np.cumsum(trans, axis=1)
    states = np.empty((paths, n), dtype=np.intp)
    states[:, 0] = np.minimum((rng.random(paths)[:, None] > np.cumsum(stationary(trans))[None, :]).sum(axis=1), K - 1)
    u = rng.random((paths, n))
    for t in range(1, n):
        states[:, t] = np.minimum((u[:, t, None] > cum[states[:, t - 1]]).sum(axis=1), K - 1)
    z = rng.standard_normal((paths, n, d))
    X = np.empty((paths, n, d))
    for k in range(K):
        m = states == k
        X[m] = mu[k] + z[m] @ np.linalg.cholesky(covars[k]).T
    return X, states


def crash_boost(transmat, state: int, factor: float) -> np.ndarray:
    """The transition matrix in which every row but `state`'s enters `state` `factor` times as often, the other entries of the row rescaled to sum to one.
    Raises ValueError when `factor` is below 1 or the boosted chance reaches 1."""
    if factor < 1:
        raise ValueError(f"factor must be at least 1 (it makes the state likelier): got {factor}")
    t = np.array(transmat, float)
    for i in range(len(t)):
        if i == state:
            continue
        p = t[i, state]
        if factor * p >= 1.0:
            raise ValueError(f"factor {factor} takes the chance of entering state {state} from state {i} to {factor * p:.3f}: it must stay below 1")
        rest = np.arange(len(t)) != state
        t[i, rest] *= (1 - factor * p) / (1 - p)
        t[i, state] = factor * p
    return t
