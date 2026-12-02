"""Interactive Frontier: a parametric frontier solver and its seed from history.

Two parts:

* `frontier(params)`: pure math. From CAGR, volatility
  and correlation of each asset, draws the efficient frontier (model `cagr-diversification-v1`): arithmetic μ =
  CAGR + σ²/2, portfolio CAGR = w·μ − w'Σw/2 − spread·max(0, −w_cash). Cash (`CASHX`/`TBILL`) becomes volatility
  0 and identity correlation. Sums, inner products and the order of operations follow JavaScript (sequential sums,
  never `sum()`/`np.dot`), so results match a browser implementation digit for digit; thresholds are 1e-8, 1e-10,
  1e-12, 1e-14, 64 steps, 2e4 iterations. Eigenvalues by Jacobi, simplex QP by pairs (SMO) with refinement,
  minimum variance, tangency by bisection.
* `run(body)`: the seed. History of the common window (CAGR, volatility, correlation, with TBILL) from
  `efficient_frontier.Evaluator`, and the frontier from `frontier` with the default settings (`cash_mode` exclude,
  81 points).

Out of scope (`NotImplementedError`): currency other than USD.
"""

from __future__ import annotations

import functools
import math

import numpy as np
import pandas as pd

from oq_tools.optimization import efficient_frontier as ef
from oq_tools.core import tickers as tk
from oq_tools.core.validate import checked

EPS = 1e-12  # default tolerance of the SMO
VOL_TOL = 1e-8  # two points closer than this in volatility are the same
MODEL = "cagr-diversification-v1"
CASH = ("CASHX", "TBILL")


# --- JS-like arithmetic ---

# Coverage pragmas in this module mark the solver's defensive guards: iteration caps of the Jacobi, SMO and bisection
# loops, "did not converge" / "infeasible weights" errors and bisection steps that run out of floating-point
# resolution. None was reached by the stored cases or by 1500 fuzzed assumption sets (docs/testing.md).


def _sum(xs) -> float:
    """`reduce((a, b) => a + b, 0)`: sequential sum (Python 3.12+ `sum()` compensates and changes the last bits)."""
    s = 0.0
    for x in xs:
        s += x
    return s


def _hypot(x: float, y: float) -> float:
    """V8's `Math.hypot`: scale by the largest, Kahan sum, `sqrt(sum) × largest`."""
    mx = max(abs(x), abs(y))
    if mx == 0:
        return 0.0
    if math.isinf(mx):
        return math.inf
    s = comp = 0.0
    for v in (x, y):
        n = abs(v) / mx
        t = n * n - comp
        pre = s + t
        comp = (pre - s) - t
        s = pre
    return math.sqrt(s) * mx


def _sign(x: float) -> float:
    return x if x != x or x == 0 else (1.0 if x > 0 else -1.0)


def _dot(a, b) -> float:
    s = 0.0
    for i, x in enumerate(a):
        s += x * b[i]
    return s


def _matvec(m, v) -> list:
    return [_dot(row, v) for row in m]


def _maxabs(*parts) -> float:
    return max(abs(x) for p in parts for x in p)


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def is_cash(t: str) -> bool:
    return t.strip().upper() in CASH


def jacobi(m, tol: float) -> tuple[list, list]:
    """Eigenvalues and eigenvectors (columns of `vectors`) by Jacobi rotations on the largest off-diagonal entry."""
    n = len(m)
    r = [row[:] for row in m]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    if n == 1:
        return [r[0][0]], v
    for _ in range(100 * n * n):  # pragma: no branch
        e, a = 0, 1
        for i in range(n):
            for j in range(i + 1, n):
                if abs(r[i][j]) > abs(r[e][a]):
                    e, a = i, j
        if abs(r[e][a]) <= tol:
            break
        o = (r[a][a] - r[e][e]) / (2 * r[e][a])
        s = (1 if o >= 0 else -1) / (abs(o) + _hypot(1, o))
        c = 1 / _hypot(1, s)
        l = s * c
        u = r[e][a]
        r[e][e] -= s * u
        r[a][a] += s * u
        r[e][a] = 0.0
        r[a][e] = 0.0
        for t in range(n):
            if t != e and t != a:
                x, y = r[t][e], r[t][a]
                r[t][e] = r[e][t] = c * x - l * y
                r[t][a] = r[a][t] = l * x + c * y
            x, y = v[t][e], v[t][a]
            v[t][e] = c * x - l * y
            v[t][a] = l * x + c * y
    return [r[i][i] for i in range(n)], v


def psd(corr) -> tuple[list, list]:
    """Symmetrizes, requires positive semidefinite (minimum eigenvalue ≥ −1e-8) and returns (matrix, factors)."""
    n = len(corr)
    sym = [[(corr[i][j] + corr[j][i]) / 2 for j in range(n)] for i in range(n)]
    values, vectors = jacobi(sym, 1e-14)
    lo = min(values)
    if lo < -1e-8:
        raise ValueError("Correlation matrix must be positive semidefinite.")
    factors = [[math.sqrt(values[k] if values[k] > 1e-14 else 0.0) * vectors[j][k] for j in range(n)]
               for k in range(n)]
    if lo >= 0:
        return sym, factors
    return [[_sum(f[i] * f[j] for f in factors) for j in range(n)] for i in range(n)], factors


def normalize_cash(p: dict) -> dict:
    """Cash becomes volatility 0 and identity correlation."""
    tk_ = p["tickers"]
    return {"tickers": list(tk_), "cagr": list(p["cagr"]),
            "volatility": [0 if is_cash(tk_[i]) else x for i, x in enumerate(p["volatility"])],
            "correlation_matrix": [[float(i == j) if is_cash(tk_[i]) or is_cash(tk_[j]) else x
                                    for j, x in enumerate(row)] for i, row in enumerate(p["correlation_matrix"])]}


def validate(p: dict) -> None:
    """Input checks."""
    tickers = p.get("tickers")
    n = len(tickers) if isinstance(tickers, list) else None
    bad = "Choose up to 15 assets plus one cash asset."
    if not isinstance(tickers, list) or n < 1 or n > 16 or any(not isinstance(t, str) or not t.strip()
                                                                for t in tickers):
        raise ValueError(bad)
    r = sum(is_cash(t) for t in tickers)
    if r > 1 or n - r > 15 or (n == 1 and not r):
        raise ValueError(bad)
    if len({t.strip().upper() for t in tickers}) != n:
        raise ValueError("Tickers must be unique.")
    cagr, vol = p.get("cagr"), p.get("volatility")
    if not isinstance(cagr, list) or not isinstance(vol, list) or len(cagr) != n or len(vol) != n:
        raise ValueError("CAGR and volatility must align with ticker order.")
    if any(not _finite(x) or x <= -100 or x > 1e3 for x in cagr):
        raise ValueError("CAGR must be finite, greater than -100%, and at most 1000%.")
    if any(not _finite(x) or x < 0 or x > 1e3 for x in vol):
        raise ValueError("Volatility must be finite and between 0% and 1000%.")
    c = p.get("correlation_matrix")
    if not isinstance(c, list) or len(c) != n or any(not isinstance(row, list) or len(row) != n for row in c):
        raise ValueError("Correlation matrix must be square and align with tickers.")
    for i in range(n):
        for j in range(n):
            x = c[i][j]
            if not _finite(x) or x < -1 or x > 1:
                raise ValueError("Correlations must be finite and between -1 and 1.")
            if i == j and abs(x - 1) > 1e-10:
                raise ValueError("Correlation matrix diagonal must be 1.")
            if abs(x - c[j][i]) > 1e-10:
                raise ValueError("Correlation matrix must be symmetric.")
    psd(c)


def sharpe(point: dict, cash_cagr) -> float | None:
    """Sharpe ratio, `(cagr − cash_cagr + vol²/200) / vol`."""
    if cash_cagr is None or not _finite(point["cagr"]) or not _finite(point["volatility"]) \
            or point["volatility"] <= 0:
        return None
    v = (point["cagr"] - cash_cagr + point["volatility"] ** 2 / 200) / point["volatility"]
    return v if math.isfinite(v) else None


def refine(e, t, n):
    """Newton step in the subspace of the SMO's active positions, backing off to the simplex boundary."""
    r = [k for k, x in enumerate(e) if x > 1e-14]
    if len(r) < 2:
        return e
    i = r[-1]
    c = r[:-1]
    l = [[2 * (t[a][b] - t[a][i] - t[i][b] + t[i][i]) for b in c] for a in c]
    d = max(abs(x) for row in l for x in row)
    if d == 0:
        return e
    f, p = jacobi(l, 1e-15 * d)
    m = [n[a] - n[i] for a in c]
    h = [_sum(p[rr][tt] * m[rr] for rr in range(len(c))) for tt in range(len(c))]
    g = [_sum((-h[rr] * p[tt][rr] if f[rr] <= 1e-14 * d else 0) for rr in range(len(c))) for tt in range(len(c))]
    if max(abs(x) for x in g) > 1e-13:
        w = g
    else:
        w = [_sum((-h[rr] / f[rr] * p[tt][rr] if f[rr] > 1e-14 * d else 0) for rr in range(len(c)))
             for tt in range(len(c))]
    v = [0.0] * len(e)
    for k, idx in enumerate(c):
        v[idx] = w[k]
    v[i] = -_sum(w)
    y = _dot(n, v)
    if not math.isfinite(y) or y >= -1e-28:
        return e
    b = [-e[k] / v[k] for k in r if v[k] < 0]
    if not b:  # pragma: no cover
        return e
    x = min(b)
    s = 2 * _dot(v, _matvec(t, v))
    if s > 0:
        x = min(x, -y / s)
    if not math.isfinite(x) or x <= 0:  # pragma: no cover
        return e
    cc = [max(0, e[k] + x * v[k]) for k in range(len(e))]
    tot = _sum(cc)
    cc = [z / tot for z in cc]
    if sum(1 for z in cc if z > 1e-14) < len(r):
        step = _matvec(t, [cc[k] - e[k] for k in range(len(e))])
        return refine(cc, t, [n[k] + 2 * step[k] for k in range(len(n))])
    return cc


def smo(e, t, r, i, a=EPS):
    """Minimizes w'Σw − r·w·(μ − min μ) on the simplex, by pairs (SMO) with a refinement every `s` steps."""
    s = len(i)
    c = min(t)
    l = [r * (x - c) for x in t]
    d = max(_maxabs(*e), max(abs(x) for x in l), 1e-300)
    f = [[x / d for x in row] for row in e]
    l = [x / d for x in l]
    p = list(i)
    m = [2 * x - l[k] for k, x in enumerate(_matvec(f, p))]
    for it in range(20000):
        t_ = 0
        n = next((k for k, x in enumerate(p) if x > 0), -1)
        for k in range(s):
            if m[k] < m[t_]:
                t_ = k
            if p[k] > 0 and m[k] > m[n]:
                n = k
        gap = m[n] - m[t_]
        if gap <= a:
            if not all(_finite(x) and x >= 0 for x in p) or abs(_sum(p) - 1) > 1e-10:  # pragma: no cover
                raise ValueError("Frontier optimization produced infeasible weights.")
            return p
        q = 2 * (f[t_][t_] + f[n][n] - 2 * f[t_][n])
        cstep = min(p[n], gap / q) if q > 0 else p[n]
        p[t_] += cstep
        p[n] -= cstep
        for k in range(s):
            m[k] += 2 * cstep * (f[k][t_] - f[k][n])
        if it % s == s - 1:
            p = refine(p, f, m)
            m = [2 * x - l[k] for k, x in enumerate(_matvec(f, p))]
    raise ValueError("Frontier optimization did not converge for these assumptions.")  # pragma: no cover


def nondominated(points: list) -> list:
    """Sorts by volatility (tie: higher CAGR first) and keeps only what raises the CAGR."""
    def cmp(a, b):
        d = a["volatility"] - b["volatility"]
        if d == 0 or d != d:
            d = b["cagr"] - a["cagr"]
        return -1 if d < 0 else 1 if d > 0 else 0
    srt = sorted(points, key=functools.cmp_to_key(cmp))
    merged = []
    for p in srt:
        last = merged[-1] if merged else None
        if last and p["volatility"] - last["volatility"] <= VOL_TOL:
            if p["cagr"] > last["cagr"]:
                merged[-1] = p
        else:
            merged.append(p)
    out = []
    for p in merged:
        if not out or p["cagr"] > out[-1]["cagr"] + 1e-10:
            out.append(p)
    return out


def min_variance(e, t, r, solve, sign=lambda w: 0):
    """Minimum-variance portfolio (λ = 0), refined by bisection on λ until the solution settles."""
    c = _maxabs(*e)
    if c == 0:
        return r
    last = len(r) - 1
    u = [[e[a][b] - e[a][last] - e[last][b] + e[last][last] for b in range(last)] for a in range(last)]
    f = max([abs(x) for row in u for x in row] + [0])
    if f > 0:
        values, _ = jacobi(u, 1e-15 * f)
        if min(values) > 1e-14 * f:
            zero = next((k for k in range(len(e)) if e[k][k] == 0), -1)
            if zero != -1:
                return [float(k == zero) for k in range(len(r))]
            if min(values) <= 1e-11 * f:  # pragma: no cover
                return solve(0, r, 1e-14)
    p = solve(0, r)
    m = 2.0
    h = r
    for _ in range(64):  # pragma: no branch
        m /= 2
        t_ = solve(m, h)
        same = all((x > 1e-10) == (h[k] > 1e-10) for k, x in enumerate(t_))
        rr = [2 * x - h[k] for k, x in enumerate(t_)]
        if same and min(rr) >= -1e-10 and sign(t_) == sign(h) and sign(rr) == sign(t_):
            rr = [max(0, x) for x in rr]
            tot = _sum(rr)
            rr = [x / tot for x in rr]
            n = _matvec(e, rr)
            if max(x for k, x in enumerate(n) if rr[k] > 1e-10) - min(n) <= 1e-11 * c:
                return rr
        h = t_
    if max(abs(x - p[k]) for k, x in enumerate(h)) <= 1e-9:  # pragma: no cover
        return p
    raise ValueError("Minimum-variance frontier refinement did not converge.")  # pragma: no cover


def tangency(pts, t, n, excess, cash_idx, point):
    """Maximum-Sharpe point, by bisection on the λ where the tangent to the frontier goes through cash."""
    c, l = pts[0], pts[-1]
    if l["point"]["volatility"] == 0:
        return None
    if c["point"]["volatility"] == 0:
        w = [0 if k in cash_idx else x for k, x in enumerate(c["weights"])]
        tot = _sum(w)
        if tot > 0:
            w = [x / tot for x in w]
            if point(w)["volatility"] == 0 and _dot(w, excess) > 1e-12:
                return None

    def ok(p):
        if any(p["weights"][k] > 1e-10 for k in cash_idx):
            return True
        a = 2 * (p["point"]["volatility"] / 100) ** 2
        b = p["parameter"] * _dot(p["weights"], excess)
        tol = 1e-11 * max(a, abs(b), 1e-300)
        return a - b >= -tol

    if ok(l):
        return l
    f, p = c, l
    for q in pts[1:]:  # pragma: no branch
        if ok(q):
            f = q
        else:
            p = q
            break
    for _ in range(64):  # pragma: no branch
        if p["point"]["volatility"] - f["point"]["volatility"] <= VOL_TOL and \
                max(abs(x - p["weights"][k]) for k, x in enumerate(f["weights"])) <= 1e-10:
            break
        mid = (f["parameter"] + p["parameter"]) / 2
        if mid == f["parameter"] or mid == p["parameter"]:  # pragma: no cover
            break
        w = smo(t, n, mid, [(x + p["weights"][k]) / 2 for k, x in enumerate(f["weights"])], 1e-14)
        cand = {"parameter": mid, "weights": w, "point": point(w)}
        if ok(cand):
            f = cand
        else:
            p = cand
    return f if f["point"]["volatility"] > 0 else None


def frontier(params: dict) -> dict:
    """The frontier. `params` = {tickers, cagr, volatility, correlation_matrix (in %), n_points=81,
    target_volatility=None, cash_mode='include'|'exclude'|'borrow', max_cash_short=100, borrowing_spread=0}."""
    validate(params)
    o = {**params, **normalize_cash(params)}
    npts = o.get("n_points")
    npts = 81 if npts is None else npts
    if not _finite(npts) or npts != int(npts) or npts < 10 or npts > 101:
        raise ValueError("Frontier resolution must be between 10 and 101 points.")
    npts = int(npts)
    target = o.get("target_volatility")
    if target is not None and (not _finite(target) or target < 0):
        raise ValueError("Target volatility must be finite and nonnegative.")
    mode = o["cash_mode"] if "cash_mode" in o else "include"
    if mode not in ("exclude", "include", "borrow"):
        raise ValueError("Choose exclude, include, or borrow cash.")
    max_short = o["max_cash_short"] if "max_cash_short" in o else 100
    if not _finite(max_short) or max_short < 0 or max_short > 900:
        raise ValueError("Maximum cash short must be finite and between 0% and 900%.")
    spread = o["borrowing_spread"] if "borrowing_spread" in o else 0
    if not _finite(spread) or spread < 0 or spread > 100:
        raise ValueError("Borrowing spread must be finite and between 0% and 100%.")
    names = o["tickers"]
    v = next((k for k, t in enumerate(names) if is_cash(t)), -1)
    if mode == "borrow" and v == -1:
        raise ValueError("Borrow cash requires a CASHX or TBILL asset.")
    y = [k for k in range(len(names)) if not (mode == "exclude" and k == v)]
    if not y:
        raise ValueError("Excluding cash requires at least one non-cash asset.")
    b = max_short / 100 if mode == "borrow" else 0
    x = 1 + b
    S = spread / 100 if b > 0 else 0
    C = [t / 100 for t in o["volatility"]]
    w = [t / 100 + C[k] ** 2 / 2 for k, t in enumerate(o["cagr"])]
    T, E = psd(o["correlation_matrix"])
    D = [[T[i][j] * C[i] * C[j] for j in range(len(T))] for i in range(len(T))]
    O = [[val * C[k] for k, val in enumerate(row)] for row in E]
    kmax = max(c ** 2 for c in C)
    A = [[D[i][j] * x ** 2 for j in y] for i in y]
    J = [w[i] * x for i in y]
    M = y.index(v) if v in y else -1

    def N(e):
        return x * e[M] - b

    def P(e):
        return _sign(N(e)) if S > 0 else 0

    F = [val + (x * S if k == M else 0) for k, val in enumerate(J)]
    I = [k for k, i in enumerate(y) if i != v]
    L = [[A[i][j] / x ** 2 for j in I] for i in I]
    R = [J[i] / x for i in I]

    def z(e, t, r=EPS):
        i = smo(A, J, e, t, r)
        if S == 0 or N(i) >= 0:
            return i
        a = smo(A, F, e, i, r)
        if N(a) <= 0:
            return a
        tot = _sum(t[k] for k in I)
        s = smo(L, R, e, [t[k] / tot if tot > 0 else 1 / len(I) for k in I], r)
        c = [0.0] * len(y)
        for k, idx in enumerate(I):
            c[idx] = s[k] / x
        c[M] = b / x
        return c

    def B(e, t=x, n=b):
        r = [0.0] * len(C)
        for i, k in enumerate(y):
            r[k] = t * e[i]
        if v != -1:
            r[v] -= n
        if any((not math.isfinite(q)) or q < (-b if k == v else 0) for k, q in enumerate(r)) \
                or abs(_sum(r) - 1) > 1e-10:  # pragma: no cover
            raise ValueError("Frontier optimization produced infeasible weights.")
        i = _sum(_dot(row, r) ** 2 for row in O)
        if i <= 1e-24 * kmax:
            i = 0.0
        return {"weights": [q * 100 for q in r],
                "cagr": (_dot(r, w) - i / 2 - (S * max(0, -r[v]) if S > 0 else 0)) * 100,
                "volatility": math.sqrt(i) * 100}

    V = z(2, [1 / len(y)] * len(y))
    H = min_variance(A, J, V, z, P)
    U, W = B(H), B(V)
    G = [{"parameter": 0, "weights": H, "point": U}, {"parameter": 2, "weights": V, "point": W}]
    K = nondominated([U, W])
    for _ in range(npts * 8):  # pragma: no branch
        if len(K) >= npts:
            break
        e = 0
        for t in range(1, len(G) - 1):
            if G[t + 1]["point"]["volatility"] - G[t]["point"]["volatility"] \
                    > G[e + 1]["point"]["volatility"] - G[e]["point"]["volatility"] + VOL_TOL:
                e = t
        lo, hi = G[e], G[e + 1]
        if hi["point"]["volatility"] - lo["point"]["volatility"] <= VOL_TOL:
            break
        mid = (lo["parameter"] + hi["parameter"]) / 2
        if mid == lo["parameter"] or mid == hi["parameter"]:  # pragma: no cover
            break
        wts = z(mid, [(q + hi["weights"][k]) / 2 for k, q in enumerate(lo["weights"])])
        G.insert(e + 1, {"parameter": mid, "weights": wts, "point": B(wts)})
        K = nondominated([g["point"] for g in G])

    best = ratio = None
    if v != -1:
        cash = o["cagr"][v]
        eq = [k for k, i in enumerate(y) if C[i] == 0 and o["cagr"][i] == cash]
        if S > 0:
            rr = [[D[i][j] for j in y] for i in y]
            mu = [w[i] for i in y]

            def plain(e):
                return B(e, 1, 0)

            hi_w = smo(rr, mu, 2, [1 / len(y)] * len(y))
            lo_w = min_variance(rr, mu, hi_w, lambda e_, h_, a_=EPS: smo(rr, mu, e_, h_, a_))
            n = tangency([{"parameter": 0, "weights": lo_w, "point": plain(lo_w)},
                          {"parameter": 2, "weights": hi_w, "point": plain(hi_w)}], rr, mu,
                         [w[i] - cash / 100 for i in y], eq, plain)
            if n:
                n["weights"] = [(q + (b if k == M else 0)) / x for k, q in enumerate(n["weights"])]
        else:
            n = tangency(G, A, J, [(w[i] - cash / 100) * x for i in y], eq, B)
        if n:
            best = n["point"]
            G.append(n)
            G.sort(key=lambda g: g["parameter"])
        if best:
            ratio = sharpe(best, cash)
            if ratio is None:  # pragma: no cover
                best = None

    tpoint, feasible = None, True
    if target is not None:
        if S > 0 and best and target == best["volatility"]:
            tpoint = best
        elif target < U["volatility"] - VOL_TOL:
            feasible = False
        elif target >= W["volatility"]:
            tpoint = W
        elif target <= U["volatility"]:
            tpoint = U
        else:
            lo, hi = G[0], G[-1]
            for g in G:  # pragma: no branch
                if g["point"]["volatility"] <= target:
                    lo = g
                else:
                    hi = g
                    break
            for _ in range(64):  # pragma: no branch
                if target - lo["point"]["volatility"] <= VOL_TOL:
                    break
                mid = (lo["parameter"] + hi["parameter"]) / 2
                if mid == lo["parameter"] or mid == hi["parameter"]:  # pragma: no cover
                    break
                wts = z(mid, [(q + hi["weights"][k]) / 2 for k, q in enumerate(lo["weights"])])
                cand = {"parameter": mid, "weights": wts, "point": B(wts)}
                if cand["point"]["volatility"] <= target:
                    lo = cand
                else:
                    hi = cand
            tpoint = lo["point"]
    return {"points": K, "min_risk_index": 0, "max_return_index": len(K) - 1, "target_point": tpoint,
            "target_feasible": feasible, "max_sharpe_point": best, "max_sharpe_ratio": ratio, "model_version": MODEL}


# --- seed ---

# `cash_mode` of the seed: cash stays out of the frontier ("exclude"), except with no assets (TBILL only), which can
# only be "include". `max_cash_short` is always 100.
DEFAULTS = {"cash_mode": "exclude", "max_cash_short": 100.0}


@checked
def run(body: dict) -> dict:
    if body.get("target_currency", "USD") != "USD":
        raise NotImplementedError("Interactive Frontier: currency other than USD")
    names = [t.strip().upper() for t in body["tickers"]]
    assets = [t for t in names if not is_cash(t)]
    cash_label = next((t for t in names if is_cash(t)), "TBILL")
    # with no assets (TBILL only) the Evaluator returns CASHX's own window
    ev = ef.Evaluator({"tickers": assets, "start_date": body.get("start_date"), "end_date": body.get("end_date")})
    rets, cash, years, index = ev.rets, ev.cash, ev.years, ev.index
    series = [rets[:, i] for i in range(len(assets))] + [cash]
    with np.errstate(all="ignore"):  # cash against itself (Sharpe, Calmar, UPI) divides by zero; only CAGR and vol are used
        stats = [ef.metrics(ev.twr(r), years, cash) for r in series]
    k = len(series)
    k_assets = len(assets)
    corr = np.eye(k)  # cash gets identity correlation
    if k_assets:
        corr[:k_assets, :k_assets] = np.atleast_2d(np.corrcoef(rets.T))
    labels = assets + [cash_label]
    spread = float(body.get("borrowing_spread") or 0)
    defaults = {**DEFAULTS, "cash_mode": "exclude" if assets else "include"}
    firsts = {t: tk.native_start(t) for t in assets}
    # as in the Backtest Optimizer: the newest asset is the limit when the requested start precedes its own
    start = pd.Timestamp(body.get("start_date") or "1800-01-01")
    limiting = max(firsts, key=lambda t: firsts[t]) if assets and start < max(firsts.values()) else ""
    assumptions = {"tickers": labels, "cagr": [float(s["cagr"]) for s in stats],
                   "volatility": [float(s["volatility"]) for s in stats[:-1]] + [0.0],
                   "correlation_matrix": corr.tolist()}
    cur = body.get("target_currency", "USD")
    return {"assumptions": assumptions,
            "frontier": frontier({**assumptions, **defaults, "borrowing_spread": spread}),
            "effective_start_date": index[0].strftime("%Y-%m-%d"),
            "effective_end_date": index[-1].strftime("%Y-%m-%d"), "limiting_ticker": limiting,
            "target_currency": cur,
            "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": False}
                               for t in labels],
            **defaults, "borrowing_spread": spread}
