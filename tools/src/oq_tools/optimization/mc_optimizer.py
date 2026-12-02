"""Monte Carlo Portfolio Optimizer.

It is **parametric**: separate from the historical block-bootstrap Monte Carlo simulator, it reads no historical
estimates. There is no historical series or block, so the block engine of `montecarlo.py` does not apply.
Only `summary_stats` is reused (numpy's linear percentile and `std` with ddof=0) and
`efficient_frontier._nondominated`.

Everything after the draw is closed-form, and the **draw is deterministic too**: the seed feeds
`numpy.random.default_rng` and the order of the draws is fixed (see below).

Assumptions per scenario (in %, used as fractions): T-bill `rf`, CAGR (or excess) and volatility of each ticker, and
the correlation. `μ_i = CAGR_i + σ_i²/2` (continuous arithmetic mean) and a ticker's Sharpe is `(μ_i − rf)/σ_i`.

Portfolio with exposures `e_i = weight_i × leverage_i` (fractions), `L = Σe_i` and `u = e/L`:

    var = eᵀΣe,  Σ = diag(σ) ρ diag(σ),  vol = √var,  σu² = var/L²
    B   = u·μ − σu²/2                          (CAGR of the unlevered portfolio)
    lg  = L·ln(1+B) + (L − L²)·σu²/2           (log growth rebalanced every day)
    fin = (1−L)·ln(1+rf)                       L ≤ 1: what is left earns the T-bill
    fin = (1−L)·ln(1+rf+0.5%) − (L−1)·0.5%     L > 1: borrows at T-bill + 0.5% and pays 0.5% of expense
    CAGR   = exp(lg + fin) − 1
    Sharpe = (CAGR + var/2 − rf)/vol

("T-bill + 1%" is 0.5% of borrowing spread **inside** the logarithm and 0.5% of expense **outside** it).
The residue `1 − L` goes to T-bills; negative means borrowing. L = 0: CAGR = rf, vol = 0, Sharpe = 0
(our convention).

Draw (`default_rng(seed)`), with `n` scenarios:

* without dependencies: per ticker, `cagr` (or excess) and then `vol`, and `rf` last, each in a block of `n`
  (`normal` = mean + deviation·`standard_normal`; `triangular(low, mid, high)`; `uniform(low, high)`);
* with dependencies (Gaussian copula): one matrix `multivariate_normal(0, C, (n, m), method="eigh")` with the
  variables in the order [rf, CAGR_1..k, vol_1..k] and `C` = identity with `strength` on the linked pairs; normal
  uses `z` directly, triangular/uniform go through `Φ(z)` and the inverse;
* sampled correlation (`sample_correlations`): after the normals, `uniform(lower, upper, n)` per pair (i<j).

The **optimizer** is a local evolutionary search: GA, DE and PSO share it, and NSGA2 uses the same search with a
Pareto front. It is deterministic per seed.


Inferred or unsupported: PSO, `min_exposure`, `max_ticker_leverage` (raises
`NotImplementedError`), MIN_VOLATILITY as the primary objective, a copula with triangular/uniform shapes, and
sampled correlation with k ≥ 3 and more than 100 scenarios.
"""
from __future__ import annotations

import math

import numpy as np

from oq_tools.optimization.efficient_frontier import _nondominated
from oq_tools.retirement.montecarlo import summary_stats
from oq_tools.core.validate import checked

SPREAD, EXPENSE = 0.005, 0.005  # 0.5% above T-bill on borrowing + 0.5% of expense per unit of leverage
STATS = (("minimum", "minimum"), ("p1", "percentile_1"), ("p5", "percentile_5"), ("p10", "percentile_10"),
         ("p25", "percentile_25"), ("median", "median"), ("p75", "percentile_75"), ("p90", "percentile_90"),
         ("p95", "percentile_95"), ("p99", "percentile_99"), ("maximum", "maximum"), ("mean", "mean"),
         ("std", "std_dev"))
MAX_LEVERAGE = 10.0  # ceiling when `max_leverage` is null
FRONTIER_POINTS = 80
_phi = np.vectorize(lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2))))


# ───────────────────────────── draw ─────────────────────────────

def _ppf(d: dict, u: np.ndarray) -> np.ndarray:
    """Inverse CDF of distribution `d` (for the copula)."""
    if d["shape"] == "UNIFORM":
        return d["low"] + (d["high"] - d["low"]) * u
    lo, mid, hi = d["low"], d["midpoint"], d["high"]  # TRIANGULAR
    f = (mid - lo) / (hi - lo)
    return np.where(u < f, lo + np.sqrt(u * (hi - lo) * (mid - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mid)))


def _draw(rng: np.random.Generator, d: dict, n: int) -> np.ndarray:
    if d["shape"] == "NORMAL":
        return d["mean"] + d["std"] * rng.standard_normal(n)
    if d["shape"] == "TRIANGULAR":
        return rng.triangular(d["low"], d["midpoint"], d["high"], n)
    return rng.uniform(d["low"], d["high"], n)


def _dep_index(ref: dict, tickers: list[str]) -> int:
    k = len(tickers)
    if ref["kind"] == "TBILL_RATE":
        return 0
    return (1 if ref["kind"] == "CAGR" else 1 + k) + tickers.index(ref["ticker"])


def sample(body: dict, rng: np.random.Generator | None = None) -> dict:
    """Assumptions per scenario, in %: `rf[n]`, `cagr[n,k]` (already with the T-bill in EXCESS mode),
    `excess[n,k]` (None in ABSOLUTE), `vol[n,k]` and `corr[n,k,k]`."""
    rng = rng or np.random.default_rng(body.get("seed"))
    n, tickers, k = body["scenarios"], body["tickers"], len(body["tickers"])
    ass = {a["ticker"]: a for a in body["assumptions"]}
    if missing := [t for t in tickers if t not in ass]:
        raise ValueError(f"no assumptions (CAGR, volatility) for {missing}")
    dists = [body["tbill_rate"]] + [ass[t]["cagr"] for t in tickers] + [ass[t]["volatility"] for t in tickers]
    deps = body.get("assumption_dependencies") or []
    if deps:
        C = np.eye(1 + 2 * k)
        for dep in deps:
            i, j = _dep_index(dep["left"], tickers), _dep_index(dep["right"], tickers)
            C[i, j] = C[j, i] = dep["strength"]
        Z = rng.multivariate_normal(np.zeros(len(dists)), C, size=n, method="eigh")
        cols = [Z[:, j] * d["std"] + d["mean"] if d["shape"] == "NORMAL" else _ppf(d, _phi(Z[:, j]))
                for j, d in enumerate(dists)]
        rf, mid, vol = cols[0], np.stack(cols[1:1 + k], 1), np.stack(cols[1 + k:], 1)
    else:
        mid, vol = np.empty((n, k)), np.empty((n, k))
        for i, t in enumerate(tickers):
            mid[:, i] = _draw(rng, ass[t]["cagr"], n)
            vol[:, i] = _draw(rng, ass[t]["volatility"], n)
        rf = _draw(rng, body["tbill_rate"], n)
    excess = mid if body.get("cagr_mode") == "EXCESS" else None
    corr = np.broadcast_to(np.asarray(body["correlation_matrix"], float), (n, k, k)).copy()
    if body.get("sample_correlations"):
        lo, hi = np.asarray(body["correlation_lower_matrix"], float), np.asarray(body["correlation_upper_matrix"], float)
        for i in range(k):
            for j in range(i + 1, k):
                corr[:, i, j] = corr[:, j, i] = rng.uniform(lo[i, j], hi[i, j], n)
    return {"rf": rf, "cagr": mid + rf[:, None] if excess is not None else mid, "excess": excess,
            "vol": np.maximum(vol, 0.0), "corr": corr}


# ───────────────────────────── metrics ─────────────────────────────

def metrics(e: np.ndarray, sc: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """CAGR, vol and Sharpe (fractions) per portfolio and scenario. `e[m,k]`: exposures as fractions. Outputs `[m, n]`."""
    e = np.atleast_2d(np.asarray(e, float))
    rf, vol, corr = sc["rf"] / 100, sc["vol"] / 100, sc["corr"]
    mu = sc["cagr"] / 100 + vol * vol / 2
    S = vol[:, :, None] * corr * vol[:, None, :]
    var = np.einsum("mi,nij,mj->mn", e, S, e)
    L = e.sum(axis=1)[:, None]
    safe = np.where(L > 0, L, 1.0)
    B = (mu @ e.T).T / safe - var / safe**2 / 2
    lg = L * np.log1p(B) + (var / safe - var) / 2
    r = rf[None, :]
    borrow = L > 1
    fin = (1 - L) * np.log1p(r + SPREAD * borrow) - (L - 1) * EXPENSE * borrow
    cagr = np.where(L > 0, np.expm1(lg + fin), r)
    sd = np.sqrt(var)
    sharpe = np.divide(cagr + var / 2 - r, sd, out=np.zeros_like(sd), where=sd > 0)
    return cagr, sd, sharpe


_METRIC = {"MAX_CAGR": (0, 1.0), "MIN_VOLATILITY": (1, -1.0), "MAX_SHARPE": (2, 1.0)}


def score(e: np.ndarray, sc: dict, objective: str, percentile: float, chunk: int = 4_000_000) -> np.ndarray:
    """Objective to **maximize** (volatility enters with the sign flipped) of each portfolio of `e[m,k]`."""
    idx, sign = _METRIC[objective]
    e = np.atleast_2d(e)
    step = max(1, chunk // max(1, len(sc["rf"])))
    out = [sign * np.percentile(metrics(e[i:i + step], sc)[idx], percentile, axis=1) for i in range(0, len(e), step)]
    return np.concatenate(out)


# ───────────────────────────── optimizer ─────────────────────────────

class Limits:
    """Constraints of the request as fractions: total leverage and exposure per ticker."""

    def __init__(self, body: dict):
        k = len(body["tickers"])
        if body.get("leverage_constraints_by_ticker") or any(x is not None for x in body.get("max_ticker_leverage") or []):
            raise NotImplementedError("max_ticker_leverage is not supported")
        self.lmin = float(body.get("min_leverage") or 0.0)
        self.lmax = float(MAX_LEVERAGE if body.get("max_leverage") is None else body["max_leverage"])
        lo = body.get("min_exposure") or [None] * k
        hi = body.get("max_exposure") or [None] * k
        self.lo = np.array([0.0 if x is None else x / 100 for x in lo])
        self.hi = np.array([self.lmax if x is None else min(x / 100, self.lmax) for x in hi])

    def repair(self, e: np.ndarray) -> np.ndarray:
        """Brings the exposures inside the limits (clip per ticker and scale of the sum to [lmin, lmax])."""
        e = np.clip(e, self.lo, self.hi)
        for _ in range(6):
            s = e.sum(axis=1, keepdims=True)
            target = np.clip(s, self.lmin, self.lmax)
            e = np.clip(np.where(s > 0, e * target / np.where(s > 0, s, 1), target / e.shape[1]), self.lo, self.hi)
        return e

    def feasible(self, e: np.ndarray, tol: float = 1e-9) -> np.ndarray:
        s = e.sum(axis=1)
        return (s >= self.lmin - tol) & (s <= self.lmax + tol) & np.all(e >= self.lo - tol, 1) & np.all(e <= self.hi + tol, 1)


def _seeds(lim: Limits, k: int, rng: np.random.Generator, pop: int) -> np.ndarray:
    """Vertices (everything in one ticker, at maximum leverage), cash and Dirichlet at drawn leverages."""
    lev = rng.uniform(lim.lmin, lim.lmax, pop)
    W = np.vstack([np.eye(k) * lim.lmax, np.zeros((1, k)), np.full((1, k), 1 / k) * lim.lmax,
                   np.eye(k) * max(lim.lmin, min(1.0, lim.lmax)), rng.dirichlet(np.ones(k) * 0.7, pop) * lev[:, None]])
    return lim.repair(W)


def optimize(body: dict, sc: dict, rng: np.random.Generator | None = None, generations: int = 80,
             pop: int = 240) -> dict:
    """Evolutionary search over the exposures. Returns `{"e": best[k], "front": (E[p,k], s1[p], s2[p]) | None}`.

    Differential evolution with elitism and decreasing Gaussian mutation (the same for GA/DE/PSO); with a secondary
    objective it keeps the Pareto front (simplified NSGA-II: elite = non-dominated)."""
    rng = rng or np.random.default_rng(body.get("seed"))
    k, lim = len(body["tickers"]), Limits(body)
    obj1, p1 = body["objective"], body["percentile"]
    obj2, p2 = body.get("secondary_objective"), body.get("secondary_percentile")

    def fit(E: np.ndarray) -> np.ndarray:
        cols = [score(E, sc, obj1, p1)] + ([score(E, sc, obj2, p2)] if obj2 else [])
        return np.stack(cols, 1)

    P = _seeds(lim, k, rng, pop)
    F = fit(P)
    for gen in range(generations):
        scale = 0.15 * (0.00005 / 0.15) ** (gen / max(1, generations - 1)) * max(lim.lmax, 1.0)
        if obj2:
            elite = P[_nondominated(np.stack([F[:, 0], -F[:, 1]], 1))]
            if len(elite) > pop:
                elite = elite[rng.choice(len(elite), pop, replace=False)]
            a = elite[rng.integers(len(elite), size=pop)]
            b, c = (elite[rng.integers(len(elite), size=pop)] for _ in range(2))
        else:
            order = np.argsort(-F[:, 0])
            elite = P[order[:pop // 4]]
            a = elite[rng.integers(len(elite), size=pop)]
            b, c = (P[rng.integers(len(P), size=pop)] for _ in range(2))
        kids = np.where(rng.random((pop, 1)) < 0.5, a + 0.7 * (b - c), a) + rng.normal(0, scale, (pop, k))
        kids = lim.repair(kids)
        kids = kids[lim.feasible(kids)]
        P = np.vstack([P, kids])
        F = np.vstack([F, fit(kids)]) if len(kids) else F
        if obj2:
            keep = _nondominated(np.stack([F[:, 0], -F[:, 1]], 1))
            rest = np.flatnonzero(~keep)
            extra = rest[np.argsort(-F[rest, 0])[:pop]]
            sel = np.r_[np.flatnonzero(keep), extra]
        else:
            sel = np.argsort(-F[:, 0])[:pop]
        P, F = P[sel], F[sel]
    best = int(np.argmax(F[:, 0]))
    out = {"e": P[best], "front": None}
    if obj2:
        keep = _nondominated(np.stack([F[:, 0], -F[:, 1]], 1))
        E, f = P[keep], F[keep]
        o = np.argsort(f[:, 0])
        E, f = E[o], f[o]
        if len(E) > FRONTIER_POINTS:
            z = (f - f.min(axis=0)) / np.where(np.ptp(f, axis=0) > 0, np.ptp(f, axis=0), 1)
            arc = np.r_[0, np.cumsum(np.hypot(*np.diff(z, axis=0).T))]
            pick = np.unique(np.abs(arc[None, :] - np.linspace(0, arc[-1], FRONTIER_POINTS)[:, None]).argmin(axis=1))
            E, f = E[pick], f[pick]
        out["front"] = (E, f[:, 0], f[:, 1])
    return out


# ───────────────────────────── report ─────────────────────────────

def _portfolio(name: str, e: np.ndarray, w: np.ndarray, lev: np.ndarray, tickers: list[str]) -> dict:
    """`e`, `w` as fractions (weight as a fraction of the total, `lev` per ticker). Output: everything in %."""
    L = float(e.sum())
    comp = [{"name": t, "weight": float(w[i] * 100), "leverage": float(lev[i]), "exposure": float(e[i] * 100)}
            for i, t in enumerate(tickers)]
    tb = (1 - L) * 100
    comp.append({"name": "T-bills", "weight": float(100 - w.sum() * 100) if L > 1 else float(tb), "leverage": 1.0,
                 "exposure": float(tb)})
    return {"name": name, "leverage": L, "weights": [c["weight"] for c in comp[:-1]],
            "exposures": [c["exposure"] for c in comp[:-1]], "composition": comp}


def candidate_exposures(body: dict) -> np.ndarray:
    return np.asarray(body["weights"], float) / 100 * np.asarray(body["leverage"], float)


def candidate_portfolio(body: dict) -> dict:
    e = candidate_exposures(body)
    p = _portfolio("Candidate Portfolio", e, np.asarray(body["weights"], float) / 100, np.asarray(body["leverage"], float),
                   body["tickers"])
    p["composition"][-1]["weight"] = p["composition"][-1]["exposure"]  # cash: the weight repeats the exposure
    return p


def optimized_portfolio(e: np.ndarray, tickers: list[str]) -> dict:
    """Optimized portfolio from the exposures: with L > 1 the weights add up to 100% and leverage is L for all;
    with L ≤ 1 the weight is the exposure itself and leverage is 1."""
    L = float(e.sum())
    if L > 1:
        return _portfolio("Optimized Portfolio", e, e / L, np.full(len(e), L), tickers)
    return _portfolio("Optimized Portfolio", e, e, np.ones(len(e)), tickers)


def _stats(x: np.ndarray) -> dict:
    s = summary_stats(x)
    return {api: s[mine] for mine, api in STATS}


def _label(ref_kind: str, ticker: str | None, excess: bool) -> str:
    if ref_kind == "TBILL_RATE":
        return "T-bill rate"
    return f"{ticker} {'Excess CAGR' if (excess and ref_kind == 'CAGR') else 'CAGR' if ref_kind == 'CAGR' else 'Volatility'}"


def report(body: dict, sc: dict, e_opt: np.ndarray, front: tuple | None = None) -> dict:
    """Response from the scenarios `sc` and the optimized exposures `e_opt` (fractions)."""
    tickers, n = body["tickers"], len(sc["rf"])
    e_c = candidate_exposures(body)
    pct = body["percentile"]
    cm, om = metrics(e_c, sc), metrics(e_opt, sc)
    dists, mets = [], [{"name": "Candidate Portfolio"}, {"name": "Optimized Portfolio"}]
    for idx, (name, key, scale) in enumerate((("CAGR", "cagr", 100), ("Volatility", "volatility", 100), ("Sharpe", "sharpe", 1))):
        c, o = cm[idx][0] * scale, om[idx][0] * scale
        dists.append({"metric": name, "candidate_values": c.tolist(), "optimized_values": o.tolist(),
                      "candidate_statistics": _stats(c), "optimized_statistics": _stats(o), "full_count": n,
                      "sample_count": n})
        mets[0][key], mets[1][key] = float(np.percentile(c, pct)), float(np.percentile(o, pct))
    rf = sc["rf"] / 100
    tdist = []
    for i, t in enumerate(tickers):
        v = sc["vol"][:, i] / 100
        sharpe = (sc["cagr"][:, i] / 100 + v * v / 2 - rf) / v
        for m, vals in (("CAGR", sc["cagr"][:, i]), ("Volatility", sc["vol"][:, i]), ("Sharpe", sharpe)):
            tdist.append({"ticker": t, "metric": m, "values": vals.tolist(), "full_count": n, "sample_count": n})
    series = [{"id": "tbill-rate", "label": "T-bill rate", "metric": "T-bill rate", "ticker": None,
               "values": sc["rf"].tolist(), "full_count": n, "sample_count": n}]
    if sc["excess"] is not None:
        series += [{"id": f"{t.lower()}-excess-cagr", "label": f"{t} Excess CAGR", "metric": "Excess CAGR", "ticker": t,
                    "values": sc["excess"][:, i].tolist(), "full_count": n, "sample_count": n}
                   for i, t in enumerate(tickers)]
    cdist = [{"left_ticker": tickers[i], "right_ticker": tickers[j], "metric": "Correlation",
              "values": sc["corr"][:, i, j].tolist(), "full_count": n, "sample_count": n}
             for i in range(len(tickers)) for j in range(i + 1, len(tickers))]
    excess = sc["excess"] is not None

    def values(ref: dict) -> list:
        if ref["kind"] == "TBILL_RATE":
            return sc["rf"].tolist()
        i = tickers.index(ref["ticker"])
        return (sc["vol"] if ref["kind"] == "VOLATILITY" else sc["excess"] if excess else sc["cagr"])[:, i].tolist()

    scatters = [{"left_label": _label(d["left"]["kind"], d["left"].get("ticker"), excess),
                 "right_label": _label(d["right"]["kind"], d["right"].get("ticker"), excess),
                 "left_values": values(d["left"]), "right_values": values(d["right"]), "strength": d["strength"],
                 "full_count": n, "sample_count": n} for d in body.get("assumption_dependencies") or []]
    points, sel = [], None
    if front is not None:
        E, s1, s2 = front
        sign1, sign2 = _METRIC[body["objective"]][1], _METRIC[body["secondary_objective"]][1]
        for i, ex in enumerate(E):
            points.append({"primary_value": float(s1[i] * sign1 * 100 if body["objective"] != "MAX_SHARPE" else s1[i]),
                           "secondary_value": float(s2[i] * sign2 * 100 if body["secondary_objective"] != "MAX_SHARPE" else s2[i]),
                           "exposures": (ex * 100).tolist(), "cash_exposure": float((1 - ex.sum()) * 100),
                           "leverage": float(ex.sum())})
        sel = int(len(s1) - 1 - np.argmax(s1[::-1]))  # tie at the maximum: the last one is chosen
    return {"status": "complete", "seed_used": body.get("seed"), "candidate_portfolio": candidate_portfolio(body),
            "optimized_portfolio": optimized_portfolio(np.asarray(e_opt, float), tickers), "metrics": mets,
            "distributions": dists, "ticker_distributions": tdist, "scenario_series": series,
            "correlation_distributions": cdist, "dependency_scatters": scatters, "frontier_points": points,
            "frontier_selected_index": sel, "warnings": [], "errors": []}


@checked
def run(body: dict, seed: int | None = None) -> dict:
    """Draw, optimization and report. Uses `body["seed"]` when `seed` is not given."""
    seed = body.get("seed") if seed is None else seed
    rng = np.random.default_rng(seed)
    sc = sample(body, rng)
    opt = optimize(body, sc, np.random.default_rng(seed))
    return report({**body, "seed": seed}, sc, opt["e"], opt["front"])
