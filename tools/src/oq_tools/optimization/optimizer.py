"""Portfolio Optimizer.

It is **parametric**, like the Monte Carlo Portfolio Optimizer: the request carries CAGR, volatility and correlation
of each ticker (in %), the T-bill rate and the constraints; there is no historical series. The per-portfolio formula
is exactly `mc_optimizer.metrics` with **a single scenario** (daily rebalancing, exposures ≥ 0 only, T-bill + 0.5%
on borrowing and 0.5% of expense per unit of leverage; cash earns the T-bill). Limits come from
`mc_optimizer.Limits`, which raises `NotImplementedError` for `max_ticker_leverage` and
`leverage_constraints_by_ticker`.

Objectives (`objective`): `Maximize CAGR`, `Minimize Volatility`, `Maximize Sharpe` and the 3 `Risk Parity - …` variants.
With Risk Parity the unlevered weights are the risk-parity (ERC) ones and only the leverage L is optimized, within
`[min_leverage, max_leverage]`, vol ≤ `max_volatility_constraint` and CAGR ≥ `min_cagr_constraint`.

Response: `weights[i] = exposure_i / L × 100` (for any L, and `null` for T-bills),
`exposures[i] = e_i × 100` and T-bills `= (1 − L) × 100`; without a frontier, `frontier` is `null`.

Solver: an augmented Lagrangian with projected gradient (analytic gradient, exact Euclidean projection onto
box + sum) and several starting points, deterministic; no scipy needed. The frontier maximizes CAGR under
`n + 1` volatility ceilings equally spaced between minimum risk and maximum CAGR.

"""
from __future__ import annotations

import math

import numpy as np

from oq_tools.optimization import mc_optimizer as mc
from oq_tools.core.validate import checked

OBJECTIVES = {"Maximize CAGR": "cagr", "Minimize Volatility": "vol", "Maximize Sharpe": "sharpe"}
RISK_PARITY = {"Risk Parity - Maximize CAGR": "cagr", "Risk Parity - Minimize Volatility": "vol",
               "Risk Parity - Maximize Sharpe": "sharpe"}
EVALUATIONS = 20_000  # nominal budget echoed in the response; the solver counts its own evaluations


# ───────────────────────────── formula ─────────────────────────────

def scenario(body: dict) -> dict:
    """The `sc` of one scenario for `mc.metrics`."""
    return {"rf": np.array([float(body["tbill_rate"])]), "cagr": np.array([body["cagr"]], float),
            "vol": np.array([body["volatility"]], float), "corr": np.array([body["correlation_matrix"]], float)}


def evaluate(body: dict, E: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """CAGR (%), vol (%) and Sharpe of the portfolios `E[m,k]` (exposures as fractions)."""
    c, v, s = mc.metrics(E, scenario(body))
    return c[:, 0] * 100, v[:, 0] * 100, s[:, 0]


class _Model:
    """Assumptions as fractions and analytic value + gradient (in fractions) of CAGR, vol and Sharpe."""

    def __init__(self, body: dict):
        self.rf = float(body["tbill_rate"]) / 100
        sig = np.asarray(body["volatility"], float) / 100
        self.cov = sig[:, None] * np.asarray(body["correlation_matrix"], float) * sig[None, :]
        self.mu = np.asarray(body["cagr"], float) / 100 + sig * sig / 2
        self.k = len(sig)
        self.calls = 0

    def vg(self, e: np.ndarray):
        """(cagr, vol, sharpe, ∇cagr, ∇vol, ∇sharpe)."""
        self.calls += 1
        L, rf = float(e.sum()), self.rf
        g = self.cov @ e
        var = float(e @ g)
        if L <= 1e-12 or var <= 1e-24:
            z = np.zeros(self.k)
            return rf, 0.0, 0.0, z, z, z
        m = float(self.mu @ e)
        B = m / L - var / (2 * L * L)
        lg = L * math.log1p(B) + (var / L - var) / 2
        b = 1.0 if L > 1 else 0.0
        a = math.log1p(rf + mc.SPREAD * b)
        cagr = math.expm1(lg + (1 - L) * a - (L - 1) * mc.EXPENSE * b)
        dB = self.mu / L - m / L**2 - g / L**2 + var / L**3
        dlg = math.log1p(B) + L * dB / (1 + B) + ((2 * g / L - var / L**2) - 2 * g) / 2
        gc = (1 + cagr) * (dlg - a - mc.EXPENSE * b)
        vol = math.sqrt(var)
        gv = g / vol
        ex = cagr + var / 2 - rf
        sharpe = ex / vol
        gs = (gc + g) / vol - ex * g / vol**3
        return cagr, vol, sharpe, gc, gv, gs


# ───────────────────────────── projection ─────────────────────────────

class _Feasible:
    """`lo ≤ e ≤ hi` and `lmin ≤ Σe ≤ lmax` (from `mc.Limits`), with exact Euclidean projection."""

    def __init__(self, body: dict):
        lim = mc.Limits(body)
        self.lo, self.hi = lim.lo, lim.hi
        self.lmin, self.lmax = lim.lmin, min(lim.lmax, float(lim.hi.sum()))
        if self.lmin > self.lmax + 1e-12 or self.lo.sum() > self.lmax + 1e-12:
            raise ValueError("infeasible leverage and exposure limits")
        self.k = len(lim.lo)

    def project(self, x: np.ndarray) -> np.ndarray:
        e = np.clip(x, self.lo, self.hi)
        s = float(e.sum())
        if self.lmin <= s <= self.lmax:
            return e
        t = self.lmin if s < self.lmin else self.lmax
        T = np.sort(np.concatenate([x - self.lo, x - self.hi]))
        S = np.clip(x[None, :] - T[:, None], self.lo, self.hi).sum(axis=1)  # decreasing in τ
        j = int(np.clip(np.searchsorted(-S, -t) - 1, 0, len(T) - 2))
        d = S[j] - S[j + 1]
        tau = T[j] + (S[j] - t) / d * (T[j + 1] - T[j]) if d > 0 else T[j]
        return np.clip(x - tau, self.lo, self.hi)

    def starts(self) -> list[np.ndarray]:
        """Deterministic starting points: equal, vertices and a few fixed-seed Dirichlet draws."""
        k, rng = self.k, np.random.default_rng(0)
        mid = (self.lmin + self.lmax) / 2
        pts = [np.full(k, mid / k)] + [np.eye(k)[i] * max(mid, 1e-3) for i in range(k)]
        pts += [rng.dirichlet(np.ones(k)) * rng.uniform(self.lmin, self.lmax) for _ in range(4)]
        return [self.project(p) for p in pts]


# ───────────────────────────── solver ─────────────────────────────

def _al(m: _Model, F: _Feasible, kind: str, vcap, ccap, e0: np.ndarray, outer: int = 14, inner: int = 600) -> np.ndarray:
    """Maximizes `kind` with vol ≤ `vcap` and CAGR ≥ `ccap` (fractions; None = none). Augmented Lagrangian +
    projected gradient with Barzilai-Borwein step and line search. Returns the final point."""
    idx = {"cagr": 0, "vol": 1, "sharpe": 2}[kind]
    sign = -1.0 if kind == "vol" else 1.0
    lam, rho = np.zeros(2), 10.0

    def phi(e):
        c = m.vg(e)
        g = np.array([(c[1] - vcap) * 100 if vcap is not None else -1.0, (ccap - c[0]) * 100 if ccap is not None else -1.0])
        pen = np.maximum(0.0, g + lam / rho)
        val = -sign * c[idx] * 100 + rho / 2 * float(pen @ pen)
        grad = -sign * c[3 + idx] * 100
        if vcap is not None:
            grad = grad + rho * pen[0] * c[4] * 100
        if ccap is not None:
            grad = grad - rho * pen[1] * c[3] * 100
        return val, grad, g

    e = F.project(e0)
    for _ in range(outer):
        val, grad, g = phi(e)
        step = 1.0 / max(1.0, float(np.abs(grad).max()))
        for _ in range(inner):  # pragma: no branch  (iteration cap: the search stops earlier, with no improving step)
            ok = False
            for _ in range(40):
                en = F.project(e - step * grad)
                vn, gn, gg = phi(en)
                if vn <= val - 1e-4 * float(grad @ (e - en)):
                    ok = True
                    break
                step *= 0.5
            if not ok:
                break
            s, y = en - e, gn - grad
            e, val, grad, g = en, vn, gn, gg
            sy = float(s @ y)
            if float(np.abs(s).max()) < 1e-14:
                break
            step = float(s @ s) / sy if sy > 1e-300 else step * 2
            step = float(np.clip(step, 1e-12, 1e6))
        lam = np.maximum(0.0, lam + rho * g)
        if float(np.maximum(g, 0).max()) < 1e-8 and rho > 1e3:
            break
        rho = min(rho * 4, 1e9)
    return e


def _feasible(m: _Model, e: np.ndarray, vcap, ccap, tol: float = 1e-9) -> bool:
    c, v = m.vg(e)[:2]
    return (vcap is None or v <= vcap + tol) and (ccap is None or c >= ccap - tol)


def _kind(body: dict) -> str:
    return OBJECTIVES.get(body["objective"]) or RISK_PARITY[body["objective"]]


def _caps(body: dict) -> tuple[float | None, float | None]:
    v, c = body.get("max_volatility_constraint"), body.get("min_cagr_constraint")
    return (None if v is None else v / 100), (None if c is None else c / 100)


def _value(c: tuple, kind: str) -> float:
    return {"cagr": c[0], "vol": -c[1], "sharpe": c[2]}[kind]


def solve(body: dict, kind: str | None = None, vol_cap: float | None = None, starts: list | None = None,
          model: _Model | None = None) -> np.ndarray:
    """Optimal exposures (fractions) of `kind` (`cagr`/`vol`/`sharpe`) under the request's limits, vol ≤ cap and CAGR ≥
    minimum. `vol_cap` as a fraction (default: `max_volatility_constraint`). Deterministic multi-start; best feasible."""
    m, F = model or _Model(body), _Feasible(body)
    vcap, ccap = _caps(body)
    vcap = vcap if vol_cap is None else vol_cap
    kind = kind or _kind(body)
    best, best_v = None, -np.inf
    for s in starts if starts is not None else F.starts():
        e = _al(m, F, kind, vcap, ccap, s)
        if not _feasible(m, e, vcap, ccap):
            continue
        v = _value(m.vg(e), kind)
        if v > best_v:
            best, best_v = e, v
    if best is None:
        raise ValueError("no feasible portfolio under the constraints")
    return best


# ───────────────────────────── Risk Parity ─────────────────────────────

def erc(S: np.ndarray) -> np.ndarray:
    """Risk-parity weights (sum 1) for a covariance `S`: `min ½yᵀΣy − (1/k)Σ ln yᵢ` by coordinate
    descent, `w = y/Σy`."""
    k = len(S)
    y = 1 / np.sqrt(np.diag(S))
    for _ in range(100_000):
        old = y.copy()
        for i in range(k):
            b = float(S[i] @ y - S[i, i] * y[i])
            y[i] = (-b + math.sqrt(b * b + 4 * S[i, i] / k)) / (2 * S[i, i])
        if float(np.abs(y - old).max()) < 1e-15:
            break
    return y / y.sum()


def hrp(S: np.ndarray) -> np.ndarray:
    """Hierarchical risk parity weights (sum 1, all positive) for a covariance `S`, in the order of `S` (Lopez de
    Prado): cluster the assets on the distance √(½(1 − ρ)) with single linkage, order them so that close assets
    sit side by side, then split the book top-down: each cluster is cut in half (by position) and the two halves
    share their parent's weight inversely to their variance, each measured with its own inverse-variance weights.
    Numpy only; ties in the linkage break toward the lower asset index. A diagonal `S` gives inverse variance."""
    S = np.asarray(S, float)
    if S.ndim != 2 or S.shape[0] != S.shape[1] or S.shape[0] == 0:
        raise ValueError(f"S must be a square covariance matrix, got shape {S.shape}")
    if not np.isfinite(S).all():
        raise ValueError("S must be finite: drop assets with missing returns before calling")
    sd = np.sqrt(np.diag(S))
    if not (sd > 0).all():
        raise ValueError("every variance in S must be positive: drop assets without variation before calling")
    k = len(S)
    dist = np.sqrt(0.5 * (1 - np.clip(S / np.outer(sd, sd), -1.0, 1.0)))
    members = {i: [i] for i in range(k)}  # cluster id -> leaves in tree order (the quasi-diagonal order)
    gap = dist.copy()
    np.fill_diagonal(gap, np.inf)
    live = list(range(k))
    for new in range(k, 2 * k - 1):
        sub = gap[np.ix_(live, live)]
        i, j = divmod(int(sub.argmin()), len(live))  # row-major argmin: the lowest pair wins a tie
        a, b = live[i], live[j]
        members[new] = members.pop(a) + members.pop(b)
        merged = np.minimum(gap[a], gap[b])  # single linkage: the closest pair of leaves
        gap = np.pad(gap, ((0, 1), (0, 1)), constant_values=np.inf)
        gap[new, :-1] = gap[:-1, new] = merged
        gap[new, new] = np.inf
        live = [c for c in live if c not in (a, b)] + [new]
    order = members[2 * k - 2]
    w = np.ones(k)
    pos = {leaf: p for p, leaf in enumerate(order)}
    clusters = [order]
    while clusters:
        nxt = []
        for c in clusters:
            if len(c) < 2:
                continue
            left, right = c[:len(c) // 2], c[len(c) // 2:]
            var_l, var_r = _cluster_variance(S, left), _cluster_variance(S, right)
            alpha = 1 - var_l / (var_l + var_r)
            for leaf in left:
                w[pos[leaf]] *= alpha
            for leaf in right:
                w[pos[leaf]] *= 1 - alpha
            nxt += [left, right]
        clusters = nxt
    out = np.empty(k)
    out[order] = w
    return out


def _cluster_variance(S: np.ndarray, idx: list[int]) -> float:
    """Variance of a cluster held at inverse-variance weights."""
    sub = S[np.ix_(idx, idx)]
    iv = 1 / np.diag(sub)
    w = iv / iv.sum()
    return float(w @ sub @ w)


def erc_weights(body: dict) -> np.ndarray:
    """ERC of the request's parametric covariance (volatilities × correlation matrix)."""
    sig = np.asarray(body["volatility"], float) / 100
    return erc(sig[:, None] * np.asarray(body["correlation_matrix"], float) * sig[None, :])


def solve_risk_parity(body: dict, kind: str | None = None, w: np.ndarray | None = None) -> np.ndarray:
    """Fixed ERC (or the given weights `w`) and a search over L ∈ [lmin, lmax] ∩ {L·σ_w ≤ max vol} ∩ {CAGR(L) ≥ minimum}: fine grid and golden-section refinement."""
    if any(x is not None for x in (body.get("min_exposure") or []) + (body.get("max_exposure") or [])):
        raise NotImplementedError("Risk Parity with exposure limits is not supported")
    lim = mc.Limits(body)
    kind = kind or _kind(body)
    w = erc_weights(body) if w is None else np.asarray(w, float)
    m = _Model(body)
    vcap, ccap = _caps(body)
    sw = math.sqrt(float(w @ m.cov @ w))
    hi = min(lim.lmax, vcap / sw) if vcap is not None else lim.lmax

    def val(L: float) -> float:
        c = m.vg(w * L)
        if ccap is not None and c[0] < ccap - 1e-12:
            return -np.inf
        return _value(c, kind)

    if hi < lim.lmin:
        raise ValueError("no feasible portfolio under the constraints")
    grid = np.linspace(lim.lmin, hi, 2001)
    vals = np.array([val(L) for L in grid])
    if not np.isfinite(vals).any():
        raise ValueError("no feasible portfolio under the constraints")
    i = int(np.argmax(vals))
    a, b = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
    cand = [(vals[i], grid[i])]
    phi = (math.sqrt(5) - 1) / 2
    c, d = b - phi * (b - a), a + phi * (b - a)
    for _ in range(80):
        if val(c) > val(d):
            b, d = d, c
            c = b - phi * (b - a)
        else:
            a, c = c, d
            d = a + phi * (b - a)
    for L in ((a + b) / 2, a, b):
        cand.append((val(L), L))
    return w * max(cand, key=lambda t: t[0])[1]


# ───────────────────────────── response ─────────────────────────────

def report(body: dict, e: np.ndarray) -> dict:
    """Response (without a frontier) for the exposures `e` (fractions)."""
    e = np.asarray(e, float)
    L = float(e.sum())
    cagr, vol, sharpe = (float(x[0]) for x in evaluate(body, e[None]))
    return {"tickers": [*body["tickers"], "T-bills"],
            "weights": [*((e / L * 100).tolist() if L > 0 else [0.0] * len(e)), None],
            "exposures": [*(e * 100).tolist(), (1 - L) * 100], "leverage": L, "opt_cagr": cagr, "opt_vol": vol,
            "opt_sharpe": sharpe, "frontier": None, "errors": []}


def _point(body: dict, e: np.ndarray) -> dict:
    c, v, s = (float(x[0]) for x in evaluate(body, np.asarray(e)[None]))
    return {"exposures": (e * 100).tolist(), "weights": [], "cash_exposure": (1 - float(e.sum())) * 100,
            "cash_weight": 0.0, "leverage": float(e.sum()), "cagr": c, "volatility": v, "sharpe": s}


def asset_points(body: dict) -> list[dict]:
    k = len(body["tickers"])
    out = []
    for i, t in enumerate(body["tickers"]):
        c, v, s = (float(x[0]) for x in evaluate(body, np.eye(k)[i][None]))
        out.append({"ticker": t, "exposure": 100.0, "weight": 100.0, "leverage": 1.0, "cash_exposure": 0.0, "cagr": c,
                    "volatility": v, "sharpe": s})
    out.append({"ticker": "T-bills", "exposure": 0.0, "weight": 100.0, "leverage": 0.0, "cash_exposure": 100.0,
                "cagr": float(body["tbill_rate"]), "volatility": 0.0, "sharpe": None})
    return out


def indices(points: list[dict]) -> dict:
    """Minimum risk (lowest vol), maximum return (highest CAGR) and knee (highest Sharpe)."""
    return {"min_risk_index": int(np.argmin([p["volatility"] for p in points])),
            "max_return_index": int(np.argmax([p["cagr"] for p in points])),
            "knee_index": int(np.argmax([p["sharpe"] for p in points]))}


def frontier(body: dict) -> dict:
    """Frontier: `frontier_n_points + 1` volatility ceilings equally spaced between minimum risk and maximum CAGR
    (same constraints as the request), maximizing CAGR with a warm start at the previous point."""
    n = int(body.get("frontier_n_points") or 50)
    m = _Model(body)
    e_lo = solve(body, "vol", model=m)
    e_hi = solve(body, "cagr", model=m)
    v_lo, v_hi = m.vg(e_lo)[1], m.vg(e_hi)[1]
    pts, prev = [e_lo], e_lo
    for t in np.linspace(v_lo, v_hi, n + 1)[1:-1]:
        e = solve(body, "cagr", vol_cap=float(t), starts=[prev], model=m)
        pts.append(e)
        prev = e
    pts.append(e_hi)
    points = [_point(body, e) for e in pts]
    return {"tickers": list(body["tickers"]), "points": points, "asset_points": asset_points(body),
            **indices(points), "evaluations": m.calls, "used_speed": body.get("frontier_solve_speed") or "FAST",
            "errors": []}


@checked
def run(body: dict) -> dict:
    """Optimum (and frontier, with `compute_frontier`)."""
    if body["objective"] in RISK_PARITY:
        e = solve_risk_parity(body)
    else:
        e = solve(body)
    out = report(body, e)
    if body.get("compute_frontier"):
        out["frontier"] = frontier(body)
    return out
