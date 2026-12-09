"""Study return-stacking/003: the rules of the RSST / RSSY comparison. The legs of the two overlays are the funds' daily returns minus SPYSIM's; the portfolios are
target weights restored every month (or every year with tax); the long window has no RSSY, so its carry leg is synthetic (a regression on the S&P 500
and on trend plus bootstrapped real residuals) and the question is turned round into a break-even premium; the proxy candidates are AQR's carry series.

Everything takes plain arrays or series, so the tests run on synthetic prices. The funds' legs of the slice (GDE, small-cap value, momentum) are study
static-leverage/005's, loaded from its file; nothing is copied.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.validation.bootstrap import stationary_indices

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
FEE = META["costs"]["er"]["RSSY"] / 100                     # 0.0099 a year: the fee the premium is quoted before
HAIRCUTS = tuple(META["synthetic_carry"]["haircuts"])
MAIN_HAIRCUT = META["synthetic_carry"]["main_haircut"]
_G = META["strategies"]["mu_grid"]
MU_GRID = np.round(np.linspace(_G["from"], _G["to"], _G["points"]), 6)


def _weights(entry: dict) -> dict:
    return {k: v / 100 for k, v in entry.items() if v}


_S = META["strategies"]
WEIGHTS = {**{n: _weights(w) for n, w in _S["isolated"].items()}, **{n: _weights(w) for n, w in _S["f5_slices"].items()}, "SPY": {"SPY": 1.0}}
ISOLATED = tuple(_S["isolated"])
SLICES = tuple(_S["f5_slices"])
PROXIES = tuple(_S["proxy_candidates"])
CONFIGURATIONS = (*ISOLATED, *SLICES, *[f"MU{m:+.1f}" for m in MU_GRID * 100], *PROXIES)      # the registered trials


@cache
def _load(name: str, *parts: str):
    spec = importlib.util.spec_from_file_location(f"{name}_012", STUDIES.joinpath(*parts))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_011():
    """Study static-leverage/005's core: the legs of the slice (GDE, small-cap value and momentum on their stand-ins) and its simulate_portfolio."""
    return _load("core_011", "static-leverage/005-satellites-btc-scv-momentum", "src", "core.py")


def load_010():
    return load_011().load_010()


def load_003():
    return load_011().load_003()


# ---- the vectorised book -----------------------------------------------------------------------------

def rebalance_dates(index: pd.DatetimeIndex, freq: str, d1: bool = False) -> pd.DatetimeIndex:
    """The sessions on which the weights are restored: the last of each `freq` period ("M", "Y"), one session later when `d1`."""
    p3 = load_003()
    sched = p3.period_ends(index, freq)
    return p3.next_session(index, sched) if d1 else sched


def book(levels: list, weights, index: pd.DatetimeIndex, schedule: pd.DatetimeIndex, cost: float, *, tax_rate: float = 0.0, initial: float = 10_000.0,
         rf: np.ndarray | None = None, path: bool = False) -> dict:
    """The share-based book of oq_tools.core.sim.simulate (close execution, fractional shares, a fee on the traded value, average cost, the tax of each year paid
    on the first session of the next one, no loss carried forward) for many paths at once. `levels` are the price levels of each leg, a vector (T) shared by the
    paths or a matrix (T x S) with one column a path; `weights` the target weights restored on the first session and on `schedule`. Returns per path the final
    equity, the value after liquidation and tax, the tax paid, the CAGR (of the liquidation value), the volatility, the maximum drawdown and, with `rf` (the
    daily return of cash), the Sharpe in excess of it times sqrt(252); with `path` also the equity (T x S)."""
    T, K = len(index), len(levels)
    S = max((lv.shape[1] for lv in levels if lv.ndim == 2), default=1)
    tgt = np.asarray(weights, float)
    mask = np.zeros(T, bool)
    mask[0] = True
    mask[index.isin(schedule)] = True
    years = index.year.to_numpy()
    sh, avg, cash = np.zeros((S, K)), np.zeros((S, K)), np.full(S, float(initial))
    realized, tax_paid = np.zeros(S), np.zeros(S)
    px = np.empty((S, K))
    eq_path = np.empty((T, S)) if path else None
    peak, mdd = np.full(S, -np.inf), np.zeros(S)
    s1, s2, e1, e2 = np.zeros(S), np.zeros(S), np.zeros(S), np.zeros(S)
    prev = None

    def sell(qty):
        nonlocal cash
        fee = qty * px * cost
        realized[:] += (qty * (px - avg) - fee).sum(axis=1)
        cash += (qty * px - fee).sum(axis=1)
        sh[:] -= qty
        gone = sh < 1e-12
        sh[gone] = 0.0
        avg[gone] = 0.0

    for t in range(T):
        for k, lv in enumerate(levels):
            px[:, k] = lv[t]
        if t > 0 and tax_rate > 0 and years[t] != years[t - 1]:
            tax = tax_rate * np.maximum(0.0, realized)
            realized[:] = 0.0                                 # what is sold below belongs to the new year
            short = (tax > 0) & (cash < tax)
            if short.any():
                val = sh * px
                need = np.where(short, (tax - cash) / (1 - cost), 0.0)
                sell(np.minimum(sh, need[:, None] * val / np.where(val.sum(axis=1) > 0, val.sum(axis=1), 1.0)[:, None] / px))
            cash -= tax
            tax_paid += tax
        if mask[t]:
            val = sh * px
            eq = cash + val.sum(axis=1)
            tv = tgt[None, :] * eq[:, None]
            tv = tgt[None, :] * (eq - np.abs(tv - val).sum(axis=1) * cost)[:, None]
            delta = tv - val
            sell(np.where(delta < -1e-8, np.minimum(sh, -delta / px), 0.0))
            qty = np.where(delta > 1e-8, delta / px, 0.0)
            fee = qty * px * cost
            bought = qty > 0
            avg[:] = np.where(bought, (avg * sh + qty * px + fee) / np.where(bought, sh + qty, 1.0), avg)
            sh[:] += qty
            cash -= (qty * px + fee).sum(axis=1)
        eq_t = cash + (sh * px).sum(axis=1)
        if path:
            eq_path[t] = eq_t
        peak = np.maximum(peak, eq_t)
        mdd = np.minimum(mdd, eq_t / peak - 1)
        if prev is not None:
            r = eq_t / prev - 1
            s1 += r
            s2 += r * r
            if rf is not None:
                x = r - rf[t]
                e1 += x
                e2 += x * x
        prev = eq_t.copy()
    n = T - 1
    unreal = (sh * (px * (1 - cost) - avg)).sum(axis=1)
    liq = prev - (sh * px).sum(axis=1) * cost - tax_rate * np.maximum(0.0, realized + unreal)
    years_span = (index[-1] - index[0]).days / 365.25
    vol = np.sqrt((s2 - s1 * s1 / n) / (n - 1)) * np.sqrt(TRADING_DAYS)
    out = {"equity_final": prev, "liquidation": liq, "tax_paid": tax_paid, "cagr": (liq / initial) ** (1 / years_span) - 1, "vol": vol, "mdd": mdd}
    if rf is not None:
        out["sharpe"] = (e1 / n) / np.sqrt((e2 - e1 * e1 / n) / (n - 1)) * np.sqrt(TRADING_DAYS)
    if path:
        out["equity"] = eq_path
    return out


def levels_from(returns: np.ndarray) -> np.ndarray:
    """Price levels (1 on the first session) of daily simple returns whose first row is the base day (its return is ignored)."""
    r = np.array(returns, float, copy=True)
    r[0] = 0.0
    return np.cumprod(1.0 + r, axis=0)


# ---- the synthetic carry ----------------------------------------------------------------------------------

def ols(y: pd.Series, X: pd.DataFrame) -> dict:
    """Least squares of y on X and a constant: the coefficients by name (`const` first) and R squared."""
    j = pd.concat([y.rename("y"), X], axis=1).dropna()
    A = np.column_stack([np.ones(len(j)), j[list(X.columns)].to_numpy(float)])
    coef, *_ = np.linalg.lstsq(A, j["y"].to_numpy(float), rcond=None)
    res = j["y"].to_numpy(float) - A @ coef
    return {"coef": dict(zip(["const", *X.columns], map(float, coef))), "r2": float(1 - res.var() / j["y"].var()), "n": int(len(j))}


def residuals(y: pd.Series, X: pd.DataFrame, coef: dict) -> pd.Series:
    """y minus the fitted slopes (the weekly betas, applied to any frequency) with the mean taken out: the noise the synthetic leg bootstraps."""
    fit = sum(coef[c] * X[c] for c in X.columns)
    r = (y - fit).dropna()
    return r - r.mean()


def beta(y: pd.Series, x: pd.Series) -> float:
    j = pd.concat([y, x], axis=1).dropna()
    return float(j.iloc[:, 0].cov(j.iloc[:, 1]) / j.iloc[:, 1].var())


def synthetic_carry(x: np.ndarray, resid: np.ndarray, vol: float, seeds: int, block: float, *, seed: int, normal: bool = False) -> np.ndarray:
    """The carry leg before its constant: x (T, the part explained by the S&P 500 and trend) plus noise, a column per seed, demeaned. The noise is a stationary
    bootstrap of `resid` (or, with `normal`, i.i.d. Normal), scaled seed by seed so that the whole leg has the daily volatility `vol`. The same seed gives the
    same noise, so every premium of the grid sees the same paths."""
    T = len(x)
    rng = np.random.default_rng(seed)
    eta = np.empty((T, seeds))
    for s in range(seeds):
        eta[:, s] = rng.normal(0.0, 1.0, T) if normal else resid[stationary_indices(len(resid), T, block, rng)]
    eta -= eta.mean(axis=0)
    xc = x - x.mean()
    a, b, c = eta.var(axis=0, ddof=1), (eta * xc[:, None]).sum(axis=0) / (T - 1), xc.var(ddof=1) - vol**2
    disc = b * b - a * c
    if (disc < 0).any():
        raise ValueError(f"the part of the leg explained by the S&P 500 and trend already has more volatility than the target {vol}: no noise scale reaches the target volatility")
    scale = (-b + np.sqrt(disc)) / a
    e = xc[:, None] + scale * eta
    return e - e.mean(axis=0)


def carry_at(e0: np.ndarray, mu: float, fee: float = FEE) -> np.ndarray:
    """The daily carry leg (T x S) whose arithmetic mean times 252 is `mu` less the fee, in every seed."""
    return e0 + (mu - fee) / TRADING_DAYS


def trend_premium(trend: np.ndarray, haircut: float, fee: float = FEE) -> float:
    """The trend premium before the fee, comparable to mu: the mean of the trend leg times 252, less the haircut, plus the fee."""
    return float(TRADING_DAYS * np.mean(trend) - haircut + fee)


def crossing(grid: np.ndarray, y: np.ndarray, level: float = 0.0) -> dict:
    """The smallest grid value at which y reaches `level` from below (linear interpolation). `bound` is "below" when y is already there at the first point (the value
    is the first point), "above" when it never gets there (no value)."""
    ok = np.flatnonzero(np.asarray(y) >= level)
    if not len(ok):
        return {"value": None, "bound": "above"}
    i = int(ok[0])
    if i == 0:
        return {"value": float(grid[0]), "bound": "below"}
    x0, x1, y0, y1 = grid[i - 1], grid[i], y[i - 1], y[i]
    return {"value": float(x0 + (level - y0) / (y1 - y0) * (x1 - x0)), "bound": None}


def closed_form_mu(r_spy: np.ndarray, trend: np.ndarray, e0: np.ndarray, fee: float, haircut: float) -> float:
    """The break-even premium from growth = 252 (mean - variance / 2) of the daily-rebalanced portfolios: RSST = SPY + trend - haircut / 252 and the 50/50 = SPY +
    (trend - haircut / 252) / 2 + carry / 2. The 50/50's variance does not depend on mu and its mean is linear in it, so the equality is solved in mu seed by seed;
    the result is the mean over the seeds."""
    h = haircut / TRADING_DAYS
    r = r_spy + trend - h
    g_r = TRADING_DAYS * (r.mean() - r.var(ddof=1) / 2)
    base = r_spy[:, None] + 0.5 * (trend - h)[:, None] + 0.5 * e0                          # the 50/50 at a carry premium of 0 before the fee, i.e. mean(c) = 0
    g0 = TRADING_DAYS * (base.mean(axis=0) - base.var(axis=0, ddof=1) / 2)
    return float(np.mean(fee + 2 * (g_r - g0)))


# ---- the proxy candidates ---------------------------------------------------------------------------------

def aqr_scale(monthly: pd.Series, target: float = 0.10) -> pd.Series:
    """A monthly carry series (decimals) scaled to `target` annual volatility by the standard deviation of the whole series."""
    return monthly * target / (monthly.std(ddof=1) * np.sqrt(12))


def aqr_premium(scaled: pd.Series, start: str) -> float:
    """The arithmetic mean times 12 from the month `start`."""
    return float(12 * scaled.loc[start:].mean())


def rp_weights(classes: pd.DataFrame, window: int = 36) -> pd.DataFrame:
    """Risk-parity weights of each month: proportional to 1 / the standard deviation of the previous `window` months, a class only once it has the whole window
    (zero before), normalised to add up to 1. NaN before any class qualifies."""
    sd = classes.rolling(window).std(ddof=1).shift(1)
    inv = (1.0 / sd).where(sd.notna() & (sd > 0)).fillna(0.0)
    tot = inv.sum(axis=1)
    return inv.div(tot.where(tot > 0), axis=0)


def risk_parity_carry(classes: pd.DataFrame, window: int = 36, target: float = 0.10) -> pd.Series:
    """C1: the classes in risk parity (`rp_weights`), the composite scaled to `target` annual volatility by its own standard deviation over the previous `window`
    months (causal). NaN until both histories exist."""
    raw = (rp_weights(classes, window) * classes.fillna(0.0)).sum(axis=1, min_count=1).where(rp_weights(classes, window).notna().any(axis=1))
    sd = raw.rolling(window).std(ddof=1).shift(1)
    return raw * target / (sd * np.sqrt(12))


# ---- legs, episodes, correlations --------------------------------------------------------------------------

def leg(fund: pd.Series, spy: pd.Series) -> pd.Series:
    """The overlay's daily leg: the fund's daily return minus the S&P 500's (beta 1)."""
    return fund - spy


def beta_leg(fund: pd.Series, spy: pd.Series, cash: pd.Series) -> tuple[float, pd.Series]:
    """The leg with the beta of the fund to the S&P 500 fitted by least squares on the excess over cash: leg = (fund - cash) - beta (spy - cash)."""
    f, s = fund - cash, spy - cash
    b = beta(f, s)
    return b, f - b * s


def compounded(leg_returns: pd.Series, a: str, b: str) -> float:
    """The daily legs compounded from the session after `a` to `b`: the leg between the closes of the two dates."""
    x = leg_returns.loc[(leg_returns.index > pd.Timestamp(a)) & (leg_returns.index <= pd.Timestamp(b))]
    return float((1 + x).prod() - 1)


def weekly(level: pd.Series) -> pd.Series:
    """Returns between the last closes of each week (Friday)."""
    return level.resample("W-FRI").last().pct_change().dropna()


def monthly_leg(daily_leg: pd.Series) -> pd.Series:
    """The daily legs compounded to calendar months, indexed by month."""
    return (1 + daily_leg).groupby(daily_leg.index.to_period("M")).prod() - 1


def drawdown_episodes(level: pd.Series, depth: float) -> list[dict]:
    """Every underwater stretch (from a close that is a running high to the next one) whose deepest close is at least `depth` below that high; the episode runs
    from the high to the deepest close."""
    hi = np.flatnonzero((level == level.cummax()).to_numpy())
    ends = np.r_[hi[1:], len(level)]
    out = []
    for h, e in zip(hi, ends):
        seg = level.iloc[h:e]
        trough = seg.idxmin()
        d = float(seg.min() / seg.iloc[0] - 1)
        if d <= -depth:
            out.append({"peak": seg.index[0], "trough": trough, "depth": d})
    return out


def rolling_corr(a: pd.Series, b: pd.Series, n: int) -> pd.Series:
    return a.rolling(n).corr(b).dropna()


def _paired(a: pd.Series, b: pd.Series, stat, block: float, draws: int, seed: int, level: float) -> dict:
    j = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    x, y = j["a"].to_numpy(float), j["b"].to_numpy(float)
    rng = np.random.default_rng(seed)
    boot = np.empty(draws)
    for i in range(draws):
        k = stationary_indices(len(j), len(j), block, rng)
        boot[i] = stat(x[k], y[k])
    lo, hi = (1 - level) / 2, 1 - (1 - level) / 2
    return {"stat": float(stat(x, y)), "ci_low": float(np.quantile(boot, lo)), "ci_high": float(np.quantile(boot, hi)), "p_pos": float((boot > 0).mean()), "n": int(len(j)), "draws": draws}


def corr_ci(a: pd.Series, b: pd.Series, block: float, draws: int, seed: int, level: float = 0.90) -> dict:
    """The correlation of two series and its interval from a paired stationary bootstrap (mean block `block` observations)."""
    with np.errstate(invalid="ignore"):
        r = _paired(a, b, lambda x, y: np.corrcoef(x, y)[0, 1], block, draws, seed, level)
    return {"corr": r["stat"], "ci_low": r["ci_low"], "ci_high": r["ci_high"], "n": r["n"], "draws": draws, "block": block}


def sharpe_daily(excess: pd.Series) -> float:
    return float(excess.mean() / excess.std(ddof=1) * np.sqrt(TRADING_DAYS))


def sharpe_diff_ci(a: pd.Series, b: pd.Series, block: float, draws: int, seed: int, level: float = 0.90) -> dict:
    """The Sharpe of `a` minus the Sharpe of `b` (daily excess returns, times sqrt(252)) and its paired stationary-bootstrap interval."""
    def stat(x, y):
        sx, sy = x.std(ddof=1), y.std(ddof=1)
        return (x.mean() / sx - y.mean() / sy) * np.sqrt(TRADING_DAYS) if sx > 0 and sy > 0 else 0.0

    r = _paired(a, b, stat, block, draws, seed, level)
    return {"diff": r["stat"], "ci_low": r["ci_low"], "ci_high": r["ci_high"], "p_pos": r["p_pos"], "n": r["n"], "draws": draws}


def cagr_diff_ci(a: pd.Series, b: pd.Series, block: float, draws: int, seed: int, level: float = 0.90) -> dict:
    """The CAGR of `a` minus the CAGR of `b` from the mean log return of paired daily simple returns, with its stationary-bootstrap interval and P(difference > 0)."""
    stat = lambda x, y: np.expm1(TRADING_DAYS * np.log1p(x).mean()) - np.expm1(TRADING_DAYS * np.log1p(y).mean())  # noqa: E731
    r = _paired(a, b, stat, block, draws, seed, level)
    return {"diff": r["stat"], "ci_low": r["ci_low"], "ci_high": r["ci_high"], "p_better": r["p_pos"], "n": r["n"], "draws": draws}


# ---- the rule, the claims and the parity -------------------------------------------------------------------

def decision(c1_p: float, c2_gain: float, c3_upper: float, p_min: float = 0.95, upper_max: float = 0.50) -> dict:
    """The post's three conditions (fixed before the run): split the slot only if all hold, otherwise keep 100% RSST."""
    c1, c2, c3 = bool(c1_p >= p_min), bool(c2_gain >= 0), bool(c3_upper < upper_max)
    return {"c1": c1, "c2": c2, "c3": c3, "verdict": "split" if c1 and c2 and c3 else "keep_rsst"}


def claim_a1(rsst: float, rssy: float, claim_rsst: float, claim_rssy: float, tol: float) -> bool:
    return bool(abs(rsst - claim_rsst) <= tol + 1e-12 and abs(rssy - claim_rssy) <= tol + 1e-12)


def claim_a2(ci_low: float, ci_high: float, rolling_mean: float, low: float, upper: float) -> bool:
    return bool(ci_low <= low and ci_high < upper and rolling_mean < 0)


def claim_a3(corr_spy: float, leg_in_episodes: list, corr_max: float) -> bool:
    return bool(abs(corr_spy) < corr_max and sum(x > 0 for x in leg_in_episodes) > len(leg_in_episodes) / 2)


def claim_a4(mdd_mix: float, mdd_a: float, mdd_b: float, vol_mix: float, vols_mean: float, _unused: float = 0.0) -> bool:
    return bool(mdd_mix > max(mdd_a, mdd_b) and vol_mix < vols_mean)


def claim_a5(trend: float, carry: float, corr: float, corr_max: float) -> bool:
    return bool(trend < 0 and carry < 0 and abs(corr) < corr_max)


def claim_a6(beta_carry: float, beta_trend: float) -> bool:
    return bool(beta_carry < 0 < beta_trend)


def claim_a7(carry_cumulative: float) -> bool:
    return bool(carry_cumulative < 0)


def claim_a8(ci_low: float, ci_high: float) -> bool:
    return bool(ci_low > 0)


def label(post: float, got: float, tol: float) -> str:
    return "within" if abs(got - post) <= tol + 1e-12 else "outside"
