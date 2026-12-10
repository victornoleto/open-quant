"""Backtest Optimizer: weights of a portfolio over real history, by objective and constraints.

Exact: the metrics of any portfolio (`efficient_frontier.metrics` over the portfolio index),
`longest_drawdown_years`, `swr`/`pwr` of the `Maximize SWR`/`Maximize PWR` objectives (the efficient-frontier rule,
`efficient_frontier.withdrawal_rate`; only the objective's own rate is filled), the effective window, `limiting_ticker`, `currency_usage`;
and the **direct** weights (Inverse Volatility, Inverse Variance and Risk Parity/ERC), which are computed, not searched.
For the other objectives there is a single local search (evolutionary population + pairwise refinement),
deterministic per `seed`.

`run(body, synthetic=)`: the daily curve of a strategy (tactical, symphony) enters as a ticker (`bt.add_curves`, checked
against the market calendar). It equals its own assets only with `rebalance_freq: "Daily"`.


Out of scope (`NotImplementedError`): SWR/PWR with `withdrawal_projection` CAGR/LOOP (`backtest.projection`
exists), `Maximize Rolling CAGR Tail`, Maximize End Value, cashflow, rebalancing bands, short positions,
`adj_inflation` and currency ≠ USD.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.optimization import efficient_frontier as ef
from oq_tools.optimization import optimizer as op
from oq_tools.core import tickers as tk
from oq_tools.core.validate import checked

DIRECT = ("Inverse Volatility Weighting", "Inverse Variance Weighting", "Risk Parity (Equal Risk Contribution)")
# objective -> (metric key, sign): the search always maximizes `sign × metric`
OBJECTIVES = {"Maximize CAGR": ("cagr", 1), "Maximize Sharpe": ("sharpe", 1), "Maximize Sortino": ("sortino", 1),
              "Maximize Calmar": ("calmar", 1), "Maximize UPI": ("upi", 1), "Minimize Max Drawdown": ("max_drawdown", 1),
              "Minimize Volatility": ("volatility", -1), "Minimize Ulcer Index": ("ulcer_index", -1),
              "Minimize Longest Drawdown": ("longest_drawdown_years", -1),
              "Minimize Mean Drawdown": ("mean_abs_drawdown", -1),
              "Maximize SWR": ("swr", 1), "Maximize PWR": ("pwr", 1)}
# request field -> (metric, is it a minimum?). max_drawdown compares in absolute value.
LIMITS = {"max_drawdown": ("max_drawdown", False), "max_volatility": ("volatility", False),
          "min_cagr": ("cagr", True), "min_sharpe": ("sharpe", True), "min_sortino": ("sortino", True),
          "min_calmar": ("calmar", True), "max_ulcer_index": ("ulcer_index", False), "min_upi": ("upi", True),
          "max_longest_drawdown": ("longest_drawdown_years", False),
          "max_mean_drawdown": ("mean_abs_drawdown", False)}
RESPONSE_KEYS = ("cagr", "max_drawdown", "volatility", "sharpe", "sortino", "calmar", "ulcer_index", "upi",
                 "longest_drawdown_years", "mean_abs_drawdown")
TOL = 1e-9
WITHDRAWAL = {"Maximize SWR": "swr", "Maximize PWR": "pwr"}  # defaults: 20 years, confidence 99


def _check(body: dict) -> None:
    obj = body.get("objective", "Maximize CAGR")
    if obj not in OBJECTIVES and obj not in DIRECT:
        raise NotImplementedError(f"Backtest Optimizer: objective {obj!r} (End Value and Rolling CAGR Tail are not "
                                  "implemented)")
    if obj in WITHDRAWAL and (body.get("withdrawal_projection") or "NONE") != "NONE":
        raise NotImplementedError("Backtest Optimizer: SWR/PWR with a CAGR/LOOP projection")
    if body.get("cashflow"):
        raise NotImplementedError("Backtest Optimizer: cashflow")
    bands = [body.get(k) for k in ("absolute_dev", "relative_dev", "absolute_dev_below", "absolute_dev_above",
                                   "relative_dev_below", "relative_dev_above")]
    if any(bands):
        raise NotImplementedError("Backtest Optimizer: rebalancing bands")
    if body.get("allow_short_positions"):
        raise NotImplementedError("Backtest Optimizer: short positions")
    if body.get("adj_inflation"):
        raise NotImplementedError("Backtest Optimizer: adj_inflation")
    if body.get("target_currency", "USD") != "USD":
        raise NotImplementedError("Backtest Optimizer: currency other than USD")
    for toggle in ("cashflows_enabled", "rebalancing_bands_enabled", "weight_limits_enabled"):
        if body.get(toggle) is False:  # form toggle: whether the gated values should then be dropped is undefined
            raise NotImplementedError(f"Backtest Optimizer: {toggle}=False")


class Evaluator:
    """Window, returns and the portfolio index for several portfolios at once (`W` as fractions, `[P, k]`)."""

    def __init__(self, body: dict, px: pd.DataFrame | None = None, synthetic: dict[str, pd.Series] | None = None):
        """`px`: prices already loaded and cut (tickers + CASHX; the 1st row is the base day). Without it, loads."""
        self.body = body
        self.tickers = list(body["tickers"])
        start, end = body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01"
        self.start = start
        self.synthetic = synthetic or {}
        self.wd_key = WITHDRAWAL.get(body.get("objective"))  # only SWR/PWR load INFLATION and compute the rate
        if px is None:
            extra = [bt.RISK_FREE] + (["INFLATION"] if self.wd_key else [])
            real = [t for t in self.tickers if t not in self.synthetic]
            prices = bt.add_curves(bt.load_prices(real + extra, (start, end)), self.synthetic)
            px = bt.align({"start_date": start, "end_date": end}, prices[self.tickers]) \
                .join(prices[extra], how="left").ffill()
        self.px, self.index = px, px.index
        self.infl = px["INFLATION"].to_numpy() if self.wd_key else None
        self.rets = px[self.tickers].pct_change().to_numpy()[1:]
        self.rf = px[bt.RISK_FREE].pct_change().to_numpy()[1:]
        self.years = (px.index[-1] - px.index[0]).days / bt.DAYS_PER_YEAR
        freq = body.get("rebalance_freq", "Monthly")
        self.freq = freq
        self.daily = freq == "Daily" and not body.get("rebalance_offset")  # with an offset, the backtester's calendar
        if not self.daily:
            # Rebalances at the end of session `e`: the next segment starts from V[e] with hold = V[e]·w, so
            # V[t] = V[start]·(C[t]/C[start])·w, with C the cumulative growth of each asset.
            rebal = bt.period_ends(self.index, freq, body.get("rebalance_offset", 0), last=2)
            rebal[0] = False
            starts = np.r_[0, np.nonzero(rebal)[0]]
            self._ends = np.r_[starts[1:], len(self.index) - 1]
            n = len(self.index)
            seg = np.searchsorted(starts, np.arange(1, n), side="left") - 1  # starts[seg] < t <= starts[seg+1]
            self._seg = seg
            C = np.vstack([np.ones(len(self.tickers)), np.cumprod(1 + self.rets, axis=0)])
            self._growth = C[1:] / C[starts[seg]]
        self.seen: set[bytes] = set()
        self.evaluations = 0

    def index_of(self, W: np.ndarray) -> np.ndarray:
        """TWR index `[n, P]` (base 1) of each portfolio."""
        W = np.atleast_2d(W)
        if self.daily:
            return np.vstack([np.ones(len(W)), np.cumprod(1 + self.rets @ W.T, axis=0)])
        M = self._growth @ W.T  # growth inside the segment
        seg_factor = np.cumprod(M[self._ends - 1], axis=0)  # value at the end of each segment
        start_val = np.vstack([np.ones(len(W)), seg_factor[:-1]])
        return np.vstack([np.ones(len(W)), M * start_val[self._seg]])

    def vector_metrics(self, W: np.ndarray) -> dict:
        """The same metrics as `efficient_frontier.metrics`, vectorized (one column per portfolio)."""
        V = self.index_of(W)
        ret = V[1:] / V[:-1] - 1
        peak = np.maximum.accumulate(V, axis=0)
        dd = (V / peak - 1) * 100
        cagr = ((V[-1] / V[0]) ** (1 / self.years) - 1) * 100
        ex = ret - self.rf[:, None]
        mean_ex = ex.mean(axis=0) * bt.TRADING_DAYS * 100
        ulcer = np.sqrt((dd ** 2).mean(axis=0))
        down = np.sqrt((np.minimum(ex, 0) ** 2).mean(axis=0)) * np.sqrt(bt.TRADING_DAYS) * 100
        mdd = dd.min(axis=0)
        # sessions of the longest drawdown: consecutive days below the peak (the recovery day does not count)
        under = dd < -1e-10
        c = np.cumsum(under, axis=0)
        longest = (c - np.maximum.accumulate(np.where(under, 0, c), axis=0)).max(axis=0) / bt.TRADING_DAYS
        extra = {}
        if self.wd_key:
            extra[self.wd_key] = self.withdrawal(V)
        with np.errstate(divide="ignore", invalid="ignore"):
            return {**extra, "cagr": cagr, "volatility": ret.std(axis=0) * np.sqrt(bt.TRADING_DAYS) * 100,
                    "max_drawdown": mdd, "mean_abs_drawdown": np.abs(dd).mean(axis=0), "ulcer_index": ulcer,
                    "sharpe": mean_ex / (ex.std(axis=0) * np.sqrt(bt.TRADING_DAYS) * 100), "sortino": mean_ex / down,
                    "calmar": cagr / np.abs(mdd), "upi": mean_ex / ulcer, "longest_drawdown_years": longest}

    def withdrawal(self, V: np.ndarray) -> np.ndarray:
        return ef.withdrawal_rate(V, self.infl, self.body.get("withdrawal_years") or 20,
                                  self.body.get("withdrawal_confidence") or 99, self.wd_key)

    def metrics(self, w: np.ndarray) -> dict:
        """Metrics of one portfolio: `efficient_frontier.metrics` + `longest_drawdown_years`."""
        twr = self.index_of(np.asarray(w, float))[:, 0]
        m = ef.metrics(twr, self.years, self.rf)
        vec = self.vector_metrics(np.asarray(w, float))
        m["longest_drawdown_years"] = float(vec["longest_drawdown_years"][0])
        if self.wd_key:
            m[self.wd_key] = float(vec[self.wd_key][0])
        return m

    def count(self, W: np.ndarray) -> None:
        self.evaluations += len(W)
        self.seen.update(r.tobytes() for r in np.round(W, 6))


# ───────────────────────────── direct weights ─────────────────────────────

def direct_weights(body: dict, ev: Evaluator) -> np.ndarray:
    """Covariance of the window's simple daily returns (from the base day). The three rules are scale-free, so
    ddof and annualization do not change the result."""
    S = np.atleast_2d(np.cov(ev.rets.T))
    obj = body["objective"]
    if obj == "Risk Parity (Equal Risk Contribution)":
        return op.erc(S)
    x = 1 / np.sqrt(np.diag(S))
    if obj == "Inverse Variance Weighting":
        x = x ** 2
    return x / x.sum()


# ───────────────────────────── search ─────────────────────────────

class Space:
    """Weight constraints: limits per ticker, at most `max_holdings` positions and `min_weight_if_included`."""

    def __init__(self, body: dict, k: int):
        pct = lambda xs, d: np.array([d if x is None else x / 100 for x in (xs or [None] * k)], float)  # noqa: E731
        self.k = k
        self.lo, self.hi = pct(body.get("min_weights"), 0.0), pct(body.get("max_weights"), 1.0)
        self.n = min(int(body.get("max_holdings") or k), k)
        self.m = (body.get("min_weight_if_included") or 0) / 100
        if np.maximum(self.lo, self.m * (self.lo > 0)).sum() > 1 + TOL or (self.lo > 0).sum() > self.n:
            raise ValueError("infeasible weight limits")
        if np.sort(self.hi)[-self.n:].sum() < 1 - TOL:  # not even the `max_holdings` largest positions reach 100%
            raise ValueError("infeasible weight limits: the ceilings do not add up to 100%")

    def project(self, x: np.ndarray) -> np.ndarray:
        """Vector `x ≥ 0` → nearby feasible portfolio: picks the support (forced by the minimum + largest) and fits
        the sum to 1 by scaling inside [max(lo, m), hi]."""
        x = np.clip(x, 0, None)
        forced = self.lo > 0
        order = [i for i in np.argsort(-x) if not forced[i]]
        room = self.n - int(forced.sum())
        keep = forced.copy()
        for i in order[:max(room, 0)]:
            if x[i] >= self.m / 2 and x[i] > 0 and self.hi[i] > 0:
                keep[i] = True
        if not keep.any():
            keep[int(np.argmax(np.where(self.hi > 0, x, -1)))] = True
        # ceilings that do not add up to 1 on the support (e.g. a vertex with max_weights = 60%): add the next largest
        while np.where(keep, self.hi, 0).sum() < 1 and keep.sum() < self.n:
            more = [i for i in np.argsort(-x) if not keep[i] and self.hi[i] > 0]
            if not more:  # pragma: no cover  (ceilings add up to 100%, checked in __init__; rounding guard)
                break
            keep[more[0]] = True
        lb = np.where(keep, np.maximum(self.lo, self.m), 0.0)
        ub = np.where(keep, self.hi, 0.0)
        base = np.where(keep, np.maximum(x, 1e-12), 0.0)
        lo_c, hi_c = 0.0, 1.0
        while np.clip(base * hi_c, lb, ub).sum() < 1 and hi_c < 1e12:
            hi_c *= 4
        for _ in range(80):  # bisection on the scale factor
            mid = (lo_c + hi_c) / 2
            if np.clip(base * mid, lb, ub).sum() < 1:
                lo_c = mid
            else:
                hi_c = mid
        w = np.clip(base * hi_c, lb, ub)
        return w / w.sum()

    def feasible(self, W: np.ndarray) -> np.ndarray:
        inc = W > TOL
        ok = np.abs(W.sum(axis=1) - 1) < 1e-9
        ok &= (W >= self.lo - TOL).all(axis=1) & (W <= self.hi + TOL).all(axis=1)
        ok &= inc.sum(axis=1) <= self.n
        ok &= (~inc | (W >= self.m - TOL)).all(axis=1)
        return ok


def violation(body: dict, m: dict) -> np.ndarray:
    """Sum of the metric violations (relative to the limit, `0` = feasible)."""
    out = 0.0
    for key, (name, is_min) in LIMITS.items():
        lim = body.get(key)
        if lim is None:
            continue
        v = np.abs(m[name]) if name == "max_drawdown" else m[name]
        gap = (lim - v) if is_min else (v - lim)
        out = out + np.nan_to_num(np.maximum(gap, 0) / max(abs(lim), 1.0), nan=1e3)
    return out + np.zeros_like(m["cagr"])  # an array even without limits


def score(body: dict, m: dict) -> np.ndarray:
    key, sign = OBJECTIVES[body.get("objective", "Maximize CAGR")]
    obj = np.nan_to_num(sign * m[key], nan=-1e9)
    viol = violation(body, m)
    return np.where(viol <= TOL, obj, -1e6 - viol * 1e3)


def optimize(body: dict, ev: Evaluator, pop: int = 60, gens: int = 30) -> np.ndarray:
    """Elitist evolution (starts from vertices, equal weights and Dirichlet; Gaussian mutation from 8% to 0.2%) and
    local pairwise refinement i→j with steps from 10 pp to 0.01 pp. Deterministic per `seed`."""
    k = len(ev.tickers)
    sp = Space(body, k)
    rng = np.random.default_rng(body.get("seed") or 0)

    def evaluate(W):
        ev.count(W)
        f = score(body, ev.vector_metrics(W))
        return np.where(sp.feasible(W), f, np.minimum(f, -1e6 - 1))  # the projection can fail under tight limits

    def fix(X):
        return np.array([sp.project(x) for x in X])

    W = fix(np.vstack([np.eye(k), np.ones(k) / k, rng.dirichlet(np.ones(k) * 0.5, pop)]))
    f = evaluate(W)
    for g in range(gens):
        top = np.argsort(-f)[:max(pop // 5, 4)]
        elite, sigma = W[top], 0.08 * (0.002 / 0.08) ** (g / max(gens - 1, 1))
        kids = fix(elite[rng.integers(len(elite), size=pop)] + rng.normal(0, sigma, (pop, k)))
        W, f = np.vstack([elite, kids]), np.r_[f[top], evaluate(kids)]
    best = [W[i] for i in np.argsort(-f)[:3]]
    out, out_f = None, -np.inf
    for w in best:
        w, fw = _refine(sp, w, evaluate, rng if ev.wd_key else None)
        if fw > out_f:
            out, out_f = w, fw
    if out_f <= -1e6:
        raise ValueError("no feasible portfolio under the constraints")
    return out


def _refine(sp: Space, w: np.ndarray, evaluate, rng=None) -> tuple[np.ndarray, float]:
    """`rng`: SWR/PWR are percentiles (non-smooth ridge, diagonal on the simplex), so random zero-sum directions
    with the same step are tried too (the other metrics are smooth and pairs are enough)."""
    k = len(w)
    fw = float(evaluate(w[None])[0])
    pairs = [(i, j) for i in range(k) for j in range(k) if i != j]
    for step in (0.1, 0.03, 0.01, 0.003, 0.001, 0.0003, 0.0001, 3e-5, 1e-5, 3e-6, 1e-6):
        for _ in range(60):  # pragma: no branch  (iteration cap: it leaves earlier, with no better candidate)
            cand = []
            for i, j in pairs:
                for d in (step, w[i]):  # fixed step or the whole position
                    d = min(d, w[i])
                    if d > 1e-12:
                        c = w.copy()
                        c[i] -= d
                        c[j] += d
                        c[i] = 0.0 if c[i] < 1e-12 else c[i]
                        cand.append(c)
            if not cand:
                break
            if rng is not None:
                D = rng.normal(size=(24, len(w)))
                D -= D.mean(axis=1, keepdims=True)
                cand.extend(w + step * D / np.abs(D).sum(axis=1, keepdims=True) * 2)
            C = np.array(cand)
            C = C[sp.feasible(C)]
            if not len(C):
                break
            fc = evaluate(C)
            b = int(np.argmax(fc))
            if fc[b] > fw + 1e-12:
                w, fw = C[b], float(fc[b])
            else:
                break
    return w, fw


# ───────────────────────────── response ─────────────────────────────

def report(body: dict, ev: Evaluator, w: np.ndarray, evaluations: int = 1, backtest_evaluations: int = 1) -> dict:
    m = ev.metrics(w)
    firsts = {t: ev.synthetic[t].first_valid_index() if t in ev.synthetic else tk.native_start(t)
              for t in ev.tickers}
    limiting = ""
    if pd.Timestamp(ev.start) < max(firsts.values()):
        limiting = max(firsts, key=lambda t: firsts[t])
    cur = body.get("target_currency", "USD")
    return {"target_currency": cur,
            "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": False}
                               for t in ev.tickers],
            "tickers": ev.tickers, "weights": (np.asarray(w, float) * 100).tolist(),
            "effective_start_date": ev.index[0].strftime("%Y-%m-%d"),
            "effective_end_date": ev.index[-1].strftime("%Y-%m-%d"), "limiting_ticker": limiting, "end_val": None,
            **{k: float(m[k]) for k in RESPONSE_KEYS},
            **{k: float(m[k]) if k == ev.wd_key else None for k in ("swr", "pwr")}, "rolling_cagr": None,
            "rolling_excess_cagr": None, "evaluations": evaluations, "backtest_evaluations": backtest_evaluations,
            "used_fast_evaluator": ev.freq == "Daily", "errors": []}


@checked
def run(body: dict, synthetic: dict[str, pd.Series] | None = None) -> dict:
    _check(body)
    ev = Evaluator(body, synthetic=synthetic)
    if body.get("objective") in DIRECT:
        return report(body, ev, direct_weights(body, ev))
    w = optimize(body, ev)
    return report(body, ev, w, ev.evaluations, len(ev.seen))
