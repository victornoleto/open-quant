"""OPTIMIZE mode of the tactical tool (`mode: OPTIMIZE`).

Rules (weights are optimized separately for each tactical
allocation, using only the days when that allocation was active):
- each allocation picks fixed weights (long-only, sum 100%, rebalanced daily) among `candidate_tickers` (plus
  `global_candidate_tickers`) for the `optimize_objective`, over the daily returns of the days it earns
  (`active_days` = sessions with the allocation in force, counting the base day, which has no return);
- MAX_CAGR maximizes geometric growth (Σ ln(1+r)); MAX_SHARPE, the mean over the deviation of the excess over CASHX
  (deviation and mean on the same daily basis, the optimum does not depend on ddof); MIN_VOLATILITY, the deviation;
- the rest of the response is the tactical backtest with those weights (`optimized_allocations` keeps name,
  objective, candidates, `active_days` and the weights > 0, in candidate order); the calendar is the candidates' union;
- the efficient frontier (`include_efficient_frontier`) is out of scope.

Solver: pairwise exchange with line search, exact to ~1e-12; another solver would agree to about 1e-6 on the
weights.
"""

from __future__ import annotations

import numpy as np

from oq_tools.core import backtest as bt

OBJECTIVES = ("MAX_CAGR", "MAX_SHARPE", "MIN_VOLATILITY")
MIN_WEIGHT_PCT = 1e-6  # smaller weights leave the list (only the chosen assets are returned)


def candidates_of(body: dict, a: dict) -> list[str]:
    return list(dict.fromkeys(list(body.get("global_candidate_tickers") or []) + list(a.get("candidate_tickers") or [])))


def candidates(body: dict) -> tuple[str, ...]:
    """Union of the candidates of all allocations (shapes the backtest calendar)."""
    return tuple(dict.fromkeys(t for a in body["allocations"] for t in candidates_of(body, a)))


def objective_value(w: np.ndarray, R: np.ndarray, rf: np.ndarray, objective: str) -> float:
    r = R @ w
    if objective == "MAX_CAGR":
        return float(np.log1p(r).sum()) if (r > -1).all() else -np.inf
    if objective == "MAX_SHARPE":
        x = r - rf
        sd = x.std()
        return float(x.mean() / sd) if sd > 0 else -np.inf
    return -float(r.std())  # MIN_VOLATILITY


def solve(R: np.ndarray, rf: np.ndarray, objective: str) -> np.ndarray:
    """Weights on the simplex that maximize the objective: mass exchange between pairs of assets with line search
    (the objective is quasi-concave in all three options), repeated until it stops improving."""
    k = R.shape[1]
    w = np.full(k, 1 / k)
    phi = (np.sqrt(5) - 1) / 2
    best = objective_value(w, R, rf, objective)
    for _ in range(2000):  # pragma: no branch  (iteration cap: it stops when the objective no longer improves)
        before = best
        for i in range(k):
            for j in range(k):
                if i == j:
                    continue
                hi = w[j]  # moves mass from j to i: t ∈ [0, w_j]
                if hi <= 0:
                    continue

                def f(t: float) -> float:
                    v = w.copy()
                    v[i] += t
                    v[j] -= t
                    return objective_value(v, R, rf, objective)

                a, b = 0.0, hi
                c, d = b - phi * (b - a), a + phi * (b - a)
                fc, fd = f(c), f(d)
                for _ in range(70):
                    if fc > fd:
                        b, d, fd = d, c, fc
                        c = b - phi * (b - a)
                        fc = f(c)
                    else:
                        a, c, fc = c, d, fd
                        d = a + phi * (b - a)
                        fd = f(d)
                t = max(((a + b) / 2, hi), key=f)  # the corner j → i counts too (the optimum may be a corner)
                v = f(t)
                if v > best:
                    best = v
                    w[i] += t
                    w[j] -= t
                w = np.clip(w, 0, None)
                w /= w.sum()
        if best - before < 1e-15:
            break
    return w


def resolve(body: dict) -> tuple[dict, list[dict]]:
    """Request in BACKTEST mode with each allocation's optimal weights and the `optimized_allocations` list."""
    from oq_tools.tactical import tactical

    if body.get("include_efficient_frontier"):
        raise NotImplementedError("tactical OPTIMIZE: efficient frontier is not supported")
    allocs = body["allocations"]
    cands = [candidates_of(body, a) for a in allocs]
    for a, c in zip(allocs, cands):
        if not c or a.get("optimize_objective") not in OBJECTIVES:
            raise ValueError(f"allocation {a['name']!r}: OPTIMIZE needs candidates and an objective among {OBJECTIVES}")
    probe = {**body, "mode": "BACKTEST", "allocations": [{**a, "kind": "FIXED", "tickers": [{"ticker": c[0], "percent": 100}]}
                                                         for a, c in zip(allocs, cands)]}
    p = tactical.path(probe, candidates(body))
    px, held = p["px_all"], p["held"]
    rets = px.pct_change()
    rf = bt.load_prices([bt.RISK_FREE], p["window"]).reindex(px.index)[bt.RISK_FREE].pct_change().to_numpy()
    out_allocs, summary = [], []
    for k, (a, c) in enumerate(zip(allocs, cands)):
        active = held == k
        use = active & ~np.isnan(rets[c].to_numpy()).any(axis=1) & ~np.isnan(rf)
        if not use.any():
            raise ValueError(f"allocation {a['name']!r} has no active days to optimize")
        w = solve(rets[c].to_numpy()[use], rf[use], a["optimize_objective"])
        keep = [(t, x * 100) for t, x in zip(c, w) if x * 100 >= MIN_WEIGHT_PCT]
        out_allocs.append({**a, "tickers": [{"ticker": t, "percent": x} for t, x in keep]})
        summary.append({"name": a["name"], "objective": a["optimize_objective"], "candidate_tickers": c,
                        "active_days": int(active.sum()), "weights": [{"ticker": t, "percent": x} for t, x in keep],
                        "frontier_points": [], "frontier_asset_points": [], "frontier_min_risk_index": None,
                        "frontier_max_return_index": None, "frontier_knee_index": None, "frontier_selected_point": None,
                        "frontier_risk_axis_label": "Volatility (%)", "frontier_return_axis_label": "CAGR (%)"})
    return {**body, "mode": "BACKTEST", "allocations": out_allocs}, summary
