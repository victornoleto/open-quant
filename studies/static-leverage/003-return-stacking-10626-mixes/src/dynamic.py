"""Study static-leverage/003, step 7: the dynamic rules. A rebuild in numpy of the 944 pre-registered rules of the legacy work (13 families; the
six gradient-boosting rules of the family `ml` are not rebuilt), and the walk-forward that re-chooses a rule every December.

A rule is a pure function of the history up to the decision day d: weights over RSST, GDE, ZROZ, AVUV, SPMO and T-bills that
are non-negative and sum to one, or None while the history is too short (the rule then holds its base mix). Nothing here looks
at the future: changing the data after d does not change the weights of d (the tests check it).
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np
import pandas as pd

import optim
from core import META

ASSETS = ("RSST", "GDE", "ZROZ", "AVUV", "SPMO", "TBILL")
ETFS = ASSETS[:5]
CASH = len(ASSETS) - 1
DAYS_PER_MONTH = 21
MIXES = {name: np.array([m.get(a, 0.0) for a in ASSETS]) for name, m in META["dynamic"]["base_mixes"].items()}
# YAML 1.1 reads the unquoted keys `on` and `off` of the regime families as booleans; they are the parameters "on" and "off".
FAMILIES = {f: {{True: "on", False: "off"}.get(k, k): v for k, v in spec.items()} for f, spec in META["dynamic"]["families"].items()}
LEGACY = ("ml", "model", "gbm")                         # the rules not rebuilt: family, parameter, value
ML_MIN_MONTHS = 60


@dataclass(frozen=True)
class Config:
    id: str
    family: str
    params: dict
    legacy: bool = False


def grid() -> list[Config]:
    """The 944 rules in the order of the registered grid (`family|k=v|...` ids); the gbm ones are marked `legacy`."""
    out = []
    for family, spec in FAMILIES.items():
        for values in product(*spec.values()):
            params = dict(zip(spec, values))
            if family == "mom_rel" and params["score"] == "skip" and params["L"] < 2:
                continue
            out.append(Config(family + "".join(f"|{k}={v}" for k, v in params.items()), family, params,
                              legacy=params.get(LEGACY[1]) == LEGACY[2] and family == LEGACY[0]))
    return out


def vec(name: str) -> np.ndarray:
    return MIXES[name].copy()


class Context:
    """The panel (levels of the five funds, T-bills and SPY on each day) and what the rules derive from it, computed on demand."""

    def __init__(self, panel: pd.DataFrame):
        self.index = panel.index
        self.A = panel[list(ASSETS)].to_numpy(float)
        self.spy = panel["SPY"].to_numpy(float)
        mk = np.asarray(panel.index.year * 12 + panel.index.month)
        self.month = mk - mk[0]
        self.month_last = np.flatnonzero(np.r_[np.diff(mk) != 0, True])
        prices = np.c_[self.A, self.spy]
        self.R = np.vstack([np.full(prices.shape[1], np.nan), prices[1:] / prices[:-1] - 1])
        self._cache = {}

    def memo(self, key, fn):
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    def ret(self, d: int, L: int, skip: bool = False) -> np.ndarray:
        """Return of the six assets over L months up to d (`skip`: up to the end of the previous month)."""
        j = self.month[d]
        if j - L < 0:
            return np.full(len(ASSETS), np.nan)
        end = self.month_last[j - 1] if skip else d
        return self.A[end] / self.A[self.month_last[j - L]] - 1

    def excess(self, d: int, L: int) -> np.ndarray:
        r = self.ret(d, L)
        return r[:CASH] - r[CASH]

    def sma(self, d: int, n: int) -> np.ndarray:
        """Mean of the last n closes (assets and SPY), d included."""
        if d + 1 < n:
            return np.full(self.R.shape[1], np.nan)
        return np.c_[self.A, self.spy][d + 1 - n:d + 1].mean(0)

    def vol(self, d: int, n: int) -> np.ndarray:
        """Standard deviation (ddof 1) of the last n daily returns times the square root of 252 (assets and SPY)."""
        if d < n:
            return np.full(self.R.shape[1], np.nan)
        return self.R[d + 1 - n:d + 1].std(0, ddof=1) * np.sqrt(252)

    def mix_vol(self, d: int, w_etf: np.ndarray, est: str) -> float:
        """Annual volatility of the mix of the five funds: r21, r63, r126 or ewma21 (half-life 21 over 252 days)."""
        n = 252 if est == "ewma21" else int(est[1:])
        if d < n:
            return np.nan
        r = self.R[d + 1 - n:d + 1, :CASH] @ w_etf
        if est != "ewma21":
            return r.std(ddof=1) * np.sqrt(252)
        a = 0.5 ** (np.arange(n)[::-1] / 21)
        a /= a.sum()
        mu = a @ r
        return np.sqrt(a @ (r - mu) ** 2 * 252)

    def spy_vol21_series(self) -> np.ndarray:
        return self.memo("spy_vol21", lambda: pd.Series(self.R[:, -1]).rolling(21).std(ddof=1).to_numpy() * np.sqrt(252))

    def base_equity(self, base: str) -> np.ndarray:
        """Daily equity of a base mix always invested, restored at the end of each month from day 0, with no cost."""
        def build():
            w, G = vec(base), self.A
            eq = np.empty(len(G))
            ends = np.r_[0, self.month_last]
            eq[0], v = 1.0, 1.0
            for lo, hi in zip(ends[:-1], ends[1:]):
                if hi == lo:
                    continue
                eq[lo + 1:hi + 1] = v * (G[lo + 1:hi + 1] / G[lo]) @ w
                v = eq[hi]
            return eq
        return self.memo(("eq", base), build)


# ---- helpers ---------------------------------------------------------------------------------------

def _bad(*xs) -> bool:
    return any(np.isnan(np.asarray(x, dtype=float)).any() for x in xs)


def _full(w_etf: np.ndarray) -> np.ndarray:
    """Weights of the five funds (sum at most one) to six, the rest in T-bills."""
    return np.r_[w_etf, 1 - w_etf.sum()]


def _top(score: np.ndarray, k: int) -> np.ndarray:
    return np.argsort(-score, kind="stable")[:k]


def _pick_weights(ctx, d, chosen, weight):
    w = np.zeros(len(ETFS))
    if weight == "ew":
        w[chosen] = 1 / len(chosen)
    else:
        iv = 1 / ctx.vol(d, 63)[chosen]
        if _bad(iv):
            return None
        w[chosen] = iv / iv.sum()
    return w


def _vol_target(ctx, d, w6, target, est):
    sigma = ctx.mix_vol(d, w6[:CASH], est)
    if np.isnan(sigma):
        return None
    e = 1.0 if sigma <= target else target / sigma
    out = w6 * e
    out[CASH] += 1 - e
    return out


# ---- the families that need no optimiser -----------------------------------------------------------

def _mom_scores(ctx, d, score, L):
    if score == "ret":
        return ctx.ret(d, L)[:CASH]
    if score == "skip":
        return ctx.ret(d, L, skip=True)[:CASH]
    return ctx.ret(d, L)[:CASH] / ctx.vol(d, DAYS_PER_MONTH * L)[:CASH]


def mom_rel(ctx, d, score, L, k, weight):
    s = _mom_scores(ctx, d, score, L)
    if _bad(s):
        return None
    w = _pick_weights(ctx, d, _top(s, k), weight)
    return None if w is None else _full(w)


def mom_abs(ctx, d, signal, L, cut, base):
    if signal == "excess":
        x = ctx.excess(d, L)
        if _bad(x):
            return None
        on = x > 0
    else:
        m = ctx.sma(d, DAYS_PER_MONTH * L)[:CASH]
        if _bad(m):
            return None
        on = ctx.A[d, :CASH] > m
    w = vec(base)
    kept = np.where(on, w[:CASH], 0.0)
    if cut == "prorata" and kept.sum() > 0:
        kept = kept / kept.sum() * w[:CASH].sum()
    return _full(kept)


def dual_mom(ctx, d, L, k, weight):
    r, x = ctx.ret(d, L)[:CASH], ctx.excess(d, L)
    if _bad(r, x):
        return None
    w = _pick_weights(ctx, d, _top(r, k), weight)
    return None if w is None else _full(np.where(x > 0, w, 0.0))


def vol_target(ctx, d, target, est, base):
    return _vol_target(ctx, d, vec(base), target, est)


def _regime_on(ctx, d, signal):
    kind = signal.rstrip("0123456789")
    x = int(signal[len(kind):])
    if kind == "sma":
        m = ctx.sma(d, DAYS_PER_MONTH * x)[-1]
        return None if np.isnan(m) else bool(ctx.spy[d] > m)
    if kind == "dd":
        if d < 251:
            return None
        return bool(ctx.spy[d] / ctx.spy[d - 251:d + 1].max() - 1 >= -x / 100)
    v = ctx.spy_vol21_series()
    past = v[d - 1260:d] if d >= 1260 else np.array([np.nan])
    if np.isnan(v[d]) or _bad(past):
        return None
    return bool(v[d] <= np.quantile(past, x / 100))


def regime(ctx, d, signal, on, off):
    state = _regime_on(ctx, d, signal)
    return None if state is None else vec(on if state else off)


def corr_gate(ctx, d, L, to, base):
    n = DAYS_PER_MONTH * L
    if d < n:
        return None
    seg = ctx.R[d + 1 - n:d + 1]
    z = ETFS.index("ZROZ")
    rho = np.corrcoef(seg[:, -1], seg[:, z])[0, 1]
    w = vec(base)
    if np.isnan(rho) or rho < 0:
        return w
    moved, w[z] = w[z], 0.0
    if to == "cash":
        w[CASH] += moved
    elif to == "GDE":
        w[ETFS.index("GDE")] += moved
    else:
        w[:CASH] *= 1 / w[:CASH].sum()
    return w


def dd_control(ctx, d, Y, X, base):
    eq = ctx.base_equity(base)
    dd = eq[d] / eq[:d + 1].max() - 1
    w = vec(base)
    if dd < -X:
        w = w * Y
        w[CASH] += 1 - Y
    return w


def regime_vt(ctx, d, on, off, target, est):
    state = _regime_on(ctx, d, "sma10")
    return None if state is None else _vol_target(ctx, d, vec(on if state else off), target, est)


def mom_vt(ctx, d, L, k, target):
    w = mom_rel(ctx, d, "ret", L, k, "ew")
    return None if w is None else _vol_target(ctx, d, w, target, "r63")


# ---- risk and mean-variance (numpy optimisers) -----------------------------------------------------

def _cov(ctx, d, window, est="sample"):
    n = DAYS_PER_MONTH * window
    if d < n:
        return None
    r = ctx.R[d + 1 - n:d + 1, :CASH]
    if est == "sample":
        return np.cov(r.T, ddof=1) * 252
    a = 0.5 ** (np.arange(n)[::-1] / (n / 2))
    a /= a.sum()
    x = r - a @ r
    return (x * a[:, None]).T @ x * 252


def _risk_weights(ctx, d, method, window, est, cap):
    cov = _cov(ctx, d, window, est)
    if cov is None:
        return None
    if method == "iv":
        w = optim.cap_weights((iv := 1 / np.sqrt(np.diag(cov))) / iv.sum(), cap)
    elif method == "erc":
        w = optim.cap_weights(optim.erc(cov), cap)
    elif method == "hrp":
        w = optim.cap_weights(optim.hrp(cov), cap)
    elif method == "minvar":
        w = optim.min_var(cov, cap)
    else:
        w = optim.max_div(cov, cap)
    return _full(w)


def risk(ctx, d, method, window, est, cap):
    return _risk_weights(ctx, d, method, window, est, cap)


def risk_vt(ctx, d, method, window, target):
    w = _risk_weights(ctx, d, method, window, "sample", 1.0)
    return None if w is None else _vol_target(ctx, d, w, target, "r63")


def _monthly_excess(ctx, d, L):
    """The last L monthly returns in excess of T-bills up to d: L x 5."""
    j = ctx.month[d]
    if j - L < 0:
        return None
    ends = np.r_[ctx.month_last[j - L:j], d]
    m = ctx.A[ends]
    r = m[1:] / m[:-1] - 1
    return r[:, :CASH] - r[:, [CASH]]


def mv(ctx, d, L, shrink, cov, obj, cap):
    e, c = _monthly_excess(ctx, d, L), _cov(ctx, d, cov)
    if e is None or c is None:
        return None
    mu = e.mean(0) * 12
    mu = (1 - shrink) * mu + shrink * mu.mean()
    return _full(optim.mean_var(mu, c, obj, cap))


# ---- machine learning: the ridge ------------------------------------------------------------------

ML_FEATURES = ["mom1", "mom3", "mom6", "mom12", "vol63", "corr12", "dd12", "spy_sma6", "spy_sma8", "spy_sma10", "spy_sma12",
               "spy_dd12", "spy_volpct"] + [f"etf_{e}" for e in ETFS]


def _features_at(ctx, t):
    """The features at t, one row per fund (NaN where the history is short)."""
    n = len(ETFS)
    out = np.full((n, len(ML_FEATURES)), np.nan)
    for c, L in enumerate((1, 3, 6, 12)):
        out[:, c] = ctx.ret(t, L)[:CASH]
    out[:, 4] = ctx.vol(t, 63)[:CASH]
    if t >= 252:
        seg = ctx.R[t - 251:t + 1]
        x, s = seg[:, :CASH] - seg[:, :CASH].mean(0), seg[:, -1] - seg[:, -1].mean()
        out[:, 5] = (x * s[:, None]).sum(0) / np.sqrt((x ** 2).sum(0) * (s ** 2).sum())
        out[:, 6] = ctx.A[t, :CASH] / ctx.A[t - 251:t + 1, :CASH].max(0) - 1
        out[:, 11] = ctx.spy[t] / ctx.spy[t - 251:t + 1].max() - 1
    for c, L in zip((7, 8, 9, 10), (6, 8, 10, 12)):
        m = ctx.sma(t, DAYS_PER_MONTH * L)[-1]
        out[:, c] = np.nan if np.isnan(m) else float(ctx.spy[t] > m)
    v = ctx.spy_vol21_series()
    if t >= 1260 and not np.isnan(v[t - 1260:t + 1]).any():
        out[:, 12] = (v[t - 1260:t] < v[t]).mean()
    out[:, 13:] = np.eye(n)
    return out


def _ml_table(ctx):
    """The features at each month end and the next month's return in excess of T-bills."""
    def build():
        ends = ctx.month_last
        X = np.stack([_features_at(ctx, t) for t in ends])
        r = ctx.A[ends[1:]] / ctx.A[ends[:-1]] - 1
        y = np.full((len(ends), len(ETFS)), np.nan)
        y[:-1] = r[:, :CASH] - r[:, [CASH]]
        return ends, X, y
    return ctx.memo("ml_table", build)


def ridge_fit(X: np.ndarray, y: np.ndarray, alpha: float = 1.0):
    """Standardise the columns of X (population deviation, a constant column is left at zero) and fit a ridge with an intercept,
    in closed form. Returns a function of new rows."""
    mu, sd = X.mean(0), X.std(0)
    sd = np.where(sd == 0, 1.0, sd)
    Z, ym = (X - mu) / sd, y.mean()
    coef = np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T @ (y - ym))
    return lambda x: ((x - mu) / sd) @ coef + ym


def _ml_model(ctx, train, D):
    """The ridge trained at the last December D (a day of the panel) on the samples whose next month has closed; None below 60 months."""
    def fit():
        ends, X, y = _ml_table(ctx)
        m_d, months = ctx.month[D], ctx.month[ends]
        use = months + 1 <= m_d
        if train == "roll120":
            use &= months >= m_d - 120
        Xs, ys = X[use], y[use]
        ok = ~np.isnan(Xs).any(2) & ~np.isnan(ys)
        if ok.any(1).sum() < ML_MIN_MONTHS:
            return None
        return ridge_fit(Xs[ok], ys[ok])
    return ctx.memo(("ml", train, int(D)), fit)


def ml(ctx, d, model, train, map):
    if model != "ridge":
        raise ValueError(f"the {model} rules of the family ml are not rebuilt: no scikit-learn in the workspace")
    dec = ctx.month_last[(ctx.index.month[ctx.month_last] == 12) & (ctx.month_last <= d)]
    if not len(dec):
        return None
    est = _ml_model(ctx, train, dec[-1])
    x = _features_at(ctx, d)
    if est is None or np.isnan(x).any():
        return None
    pred = est(x)
    w = np.zeros(len(ETFS))
    if map == "top2":
        w[_top(pred, 2)] = 0.5
    elif map == "prop":
        pos = np.maximum(pred, 0)
        if pos.sum() > 0:
            w = pos / pos.sum()
    else:
        c = _cov(ctx, d, 36)
        if c is None:
            return None
        w = optim.mean_var(12 * pred, c, "u5", 1.0)
    return _full(w)


FAMILY_FN = {"mom_rel": mom_rel, "mom_abs": mom_abs, "dual_mom": dual_mom, "risk": risk, "mv": mv, "vol_target": vol_target,
             "regime": regime, "corr_gate": corr_gate, "dd_control": dd_control, "regime_vt": regime_vt, "mom_vt": mom_vt,
             "risk_vt": risk_vt, "ml": ml}


def target_weights(cfg: Config, ctx: Context, decisions: np.ndarray) -> np.ndarray:
    """The weights of one rule at each decision day (rows of NaN while it has no history)."""
    fn = FAMILY_FN[cfg.family]
    out = np.full((len(decisions), len(ASSETS)), np.nan)
    for i, d in enumerate(np.asarray(decisions)):
        w = fn(ctx, int(d), **cfg.params)
        if w is not None:
            w = np.clip(w, 0, None)
            out[i] = w / w.sum()
    return out


def fallback(cfg: Config, W: np.ndarray) -> np.ndarray:
    """Rows with no weights hold the rule's base mix (its `base` parameter, ZMIX when it has none)."""
    base = vec(cfg.params["base"]) if "base" in cfg.params else vec("ZMIX")
    out = W.copy()
    out[np.isnan(out).any(1)] = base
    return out


# ---- the walk-forward ------------------------------------------------------------------------------

def cum_stats(eq: np.ndarray, rf: np.ndarray, dates: pd.DatetimeIndex, at: np.ndarray) -> np.ndarray:
    """CAGR (calendar years), maximum drawdown and Sharpe in excess of cash (daily, annualised by 252; the convention of
    oq_tools.core.backtest.stats) of the curve `eq` from its first day to each position in `at`: len(at) x 3."""
    r = eq[1:] / eq[:-1] - 1
    ex = r - rf[1:]
    s1, s2 = np.cumsum(ex), np.cumsum(ex * ex)
    dd = np.minimum.accumulate(eq / np.maximum.accumulate(eq) - 1)
    out = np.empty((len(at), 3))
    for i, a in enumerate(at):
        years = (dates[a] - dates[0]).days / 365.25
        n = a
        mean = s1[a - 1] / n
        sd = np.sqrt(max(s2[a - 1] / n - mean ** 2, 0.0))
        out[i] = (eq[a] / eq[0]) ** (1 / years) - 1, dd[a], mean * 252 / (sd * np.sqrt(252)) if sd > 0 else np.nan
    return out


def choose(stats: np.ndarray, spy_dd: np.ndarray, kind: str) -> np.ndarray:
    """The walk-forward choice at each decision: `stats` is R x D x 3 (CAGR, maximum drawdown, Sharpe in-sample), `spy_dd` the
    in-sample maximum drawdown of SPY at each decision. c1: the highest CAGR among the rules whose drawdown is not worse than
    SPY's; c2: the highest Sharpe. -1 when nothing qualifies (c1 then holds the reference mix); the first of a tie wins."""
    R, D, _ = stats.shape
    out = np.full(D, -1, dtype=int)
    for d in range(D):
        if kind == "c1":
            ok = stats[:, d, 1] >= spy_dd[d] - 1e-12
            score = np.where(ok, stats[:, d, 0], -np.inf)
        else:
            score = np.where(np.isnan(stats[:, d, 2]), -np.inf, stats[:, d, 2])
        if np.isfinite(score.max()):
            out[d] = int(np.argmax(score))
    return out


def stitch(choice: np.ndarray, years: np.ndarray, W: np.ndarray, ref: np.ndarray, dec_year: np.ndarray, dec_is_dec: np.ndarray) -> np.ndarray:
    """The weights of the walk-forward track at every decision day: the rule chosen at the last December up to the day (`choice`
    by December, `years` their calendar years; `ref` the weights when nothing was chosen), read from `W` (R x decisions x 6).
    Decisions before the first December get NaN. `dec_year` is the year of each decision day, `dec_is_dec` whether it is a December."""
    out = np.full((len(dec_year), W.shape[2]), np.nan)
    for i, (y, is_dec) in enumerate(zip(dec_year, dec_is_dec)):
        k = np.searchsorted(years, y if is_dec else y - 1, side="right") - 1      # a December decides from its own day on
        if k < 0:
            continue
        out[i] = ref if choice[k] < 0 else W[choice[k], i]
    return out
