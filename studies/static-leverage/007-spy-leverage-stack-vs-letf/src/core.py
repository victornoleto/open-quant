"""Study static-leverage/007: the rules of the comparison between stacking a diversifier on the S&P 500 and levering the S&P itself.

What lives here: the levered S&P 500 by bands (LEV(k)) and the solve for the k that matches a stack's volatility or maximum drawdown, the metrics of a portfolio curve,
the paired stationary bootstrap of a CAGR difference, the break-even premium of a leg (the daily-rebalanced growth g = m - sigma^2/2, the crossing, the closed form), the
synthetic carry leg of RSSY, the Monte Carlo of the plain bootstrap and of the reinforced ten variants (vehicles derived on every path, a mix restored every month over
many paths at once, Student t and regime samplers), the episodes and the parity labels. Funds that other studies built are loaded from their files and never copied:
study return-stacking/001 (the stacked funds, GDE and RSSX), return-stacking/003 (the synthetic carry, the crossing), portfolio/001 (the vectorised mix, the excess
interval, the RSST discount and the long trend leg) and, through it, return-stacking/004 (the month ends, the portfolio curve).

Everything takes plain arrays or series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats

from oq_tools.retirement import regimes
from oq_tools.validation.bootstrap import stationary_indices

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
SPREAD = META["costs"]["spread"]["base"]
ER = META["costs"]["er"]                              # % a year
COST = META["costs"]["base_bps"] / 10_000
BOOT = META["bars"]["bootstrap"]
FEE = {"SPY": ER["SPY"] / 100, "GLD": ER["GLD"] / 100, "KMLM": ER["KMLM"] / 100, "GDE": ER["GDE"] / 100, "RSSY": ER["RSSY"] / 100, "BTC": 0.0025}
WINDOWS = {k: [str(d) for d in META["windows"][k]] for k in ("L2000", "L1988", "long")}
GRID = np.round(np.arange(META["strategies"]["premium_grid"]["from"], META["strategies"]["premium_grid"]["to"] + 1e-9, META["strategies"]["premium_grid"]["step"]), 4)
STACKS = {"RSST": {"RSST": 1.0}, "GDE": {"GDE": 1.0}, "RSST/GDE": {"RSST": 0.5, "GDE": 0.5}, "STACK-F5": {"RSST": 35 / 65, "GDE": 30 / 65},
          "RSSX": {"RSSX": 1.0}, "TRIO": {"RSST": 1 / 3, "GDE": 1 / 3, "RSSX": 1 / 3}}
SPLITS = {"SPLIT-TREND": {"SPY": 0.5, "TREND1X": 0.5}, "SPLIT-GOLD": {"SPY": 0.5, "GLD": 0.5}, "SPLIT-GB": {"SPY": 0.5, "GB1X": 0.5},
          "SPLIT-DBMF": {"SPY": 0.5, "DBMF": 0.5}, "SPLIT-KMLM": {"SPY": 0.5, "KMLM": 0.5}}
LETF = {"SPY": {"SPY": 1.0}, "SSO": {"SSO": 1.0}, "UPRO": {"UPRO": 1.0}, "SSO60": {"SSO": 0.6, "CASH": 0.4}}
PAIR = {"RSST": "SPLIT-TREND", "GDE": "SPLIT-GOLD", "RSSX": "SPLIT-GB"}
NEEDS_LONG = {"RSSX", "TRIO", "SPLIT-GB"}
LEV_MODES = ("SPY/SSO", "SSO/CASH", "SSO/IEF")
SCENARIOS = {"zero": 0.0, "aqr_2000": 0.032164098206941515, "aqr_2016_11": -0.006811499282663433}     # study return-stacking/003's premia, before the RSSY fee


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_001():
    """Study return-stacking/001's core: the stacked funds (`gde`, `rssx`), the risk-parity weight, the bitcoin calendar."""
    return _load("core_rs001", STUDIES / "return-stacking/001-rssx-vs-gde" / "src" / "core.py")


@cache
def load_003():
    """Study return-stacking/003's core: the synthetic carry leg, the crossing of a grid, the weekly regression."""
    return _load("core_rs003", STUDIES / "return-stacking/003-rsst-vs-rssy" / "src" / "core.py")


@cache
def load_p001():
    """Study portfolio/001's core: the vectorised mix, the RSST discount, the long trend leg and the excess interval (it also reaches study return-stacking/004's core)."""
    return _load("core_p001", STUDIES / "portfolio/001-f5-and-cart-upro" / "src" / "core.py")


@cache
def load_p001_run():
    """Study portfolio/001's run (`FS`, `long_funds`, `with_rsst`, `cut`): its module imports a sibling called `core`, so that name points at portfolio/001's core while it loads
    and is put back after, with `sys.path` as it was (this study's own `core` stays this one)."""
    saved_path, saved_core = list(sys.path), sys.modules.get("core")
    sys.modules["core"] = load_p001()
    try:
        return _load("run_p001", STUDIES / "portfolio/001-f5-and-cart-upro" / "src" / "run.py")
    finally:
        sys.path[:] = saved_path
        if saved_core is None:
            sys.modules.pop("core", None)
        else:
            sys.modules["core"] = saved_core


# ---- the levered S&P 500 ---------------------------------------------------------------------------

def lev_alloc(k: float, mode: str = "SPY/SSO") -> dict[str, float]:
    """LEV(k), exposure k to the S&P 500. "SPY/SSO": k <= 1 is k SPY + (1 - k) cash, 1 < k <= 2 is (2 - k) SPY + (k - 1) SSO, 2 < k <= 3 is (3 - k) SSO + (k - 2) UPRO.
    "SSO/CASH" and "SSO/IEF": k / 2 SSO and the rest in cash or IEF up to k = 2, SSO and UPRO above it. Raises for k outside [0, 3] or an unknown mode."""
    if not 0 <= k <= 3:
        raise ValueError(f"k must be between 0 and 3: got {k}")
    if mode == "SPY/SSO":
        if k <= 1:
            return {"SPY": k, "CASH": 1 - k}
        return {"SPY": 2 - k, "SSO": k - 1} if k <= 2 else {"SSO": 3 - k, "UPRO": k - 2}
    if mode not in ("SSO/CASH", "SSO/IEF"):
        raise ValueError(f"mode must be 'SPY/SSO', 'SSO/CASH' or 'SSO/IEF': got {mode!r}")
    off = "CASH" if mode == "SSO/CASH" else "IEF"
    return {"SSO": k / 2, off: 1 - k / 2} if k <= 2 else {"SSO": 3 - k, "UPRO": k - 2}


def levels_from(returns: np.ndarray) -> np.ndarray:
    """Price levels (1 on the first row) of daily simple returns whose first row is the base day (its return is ignored)."""
    return load_003().levels_from(returns)


def month_end_pos(index: pd.DatetimeIndex, d1: bool = False) -> np.ndarray:
    """Positions of the base day and of the last session of each month; with `d1` each restore one session later (the last session stays the last)."""
    pos = load_p001().load_013().month_end_positions(index)
    if d1:
        pos = np.unique(np.r_[0, np.minimum(pos[1:] + 1, len(index) - 1)])
    return pos


def mix_equity(levels: np.ndarray, W: np.ndarray, pos: np.ndarray, cost: float = COST) -> np.ndarray:
    """Equity (cells x sessions, 1 on the first) of the fixed target weights `W` (cells x legs) over the price `levels` (sessions x legs), restored at the sessions `pos`, `cost` a side."""
    init = 10_000.0
    return load_p001().fixed_curves_vectorised(levels, np.atleast_2d(W), pos, cost, initial=init) / init


def weight_row(alloc: dict[str, float], cols: list[str]) -> np.ndarray:
    return np.array([alloc.get(c, 0.0) for c in cols])


def vol_rows(eq: np.ndarray) -> np.ndarray:
    """Annualised volatility of the daily returns of each row of equity."""
    r = eq[:, 1:] / eq[:, :-1] - 1
    return r.std(axis=1, ddof=1) * np.sqrt(TRADING_DAYS)


def mdd_rows(eq: np.ndarray) -> np.ndarray:
    """Maximum drawdown (negative) of each row of equity."""
    return (eq / np.maximum.accumulate(eq, axis=1)).min(axis=1) - 1


def match_k(levels: np.ndarray, cols: list[str], pos: np.ndarray, target: float, mode: str = "SPY/SSO", stat: str = "vol", cost: float = COST) -> float:
    """The k in [0, 3] at which LEV(k) has the volatility (or, with stat "mdd", the maximum drawdown) `target`, by bisection (both grow with k). Raises when the target is
    out of reach, with the two ends."""
    def f(k: float) -> float:
        eq = mix_equity(levels, weight_row(lev_alloc(k, mode), cols), pos, cost)
        return float(vol_rows(eq)[0] if stat == "vol" else -mdd_rows(eq)[0])
    tgt = target if stat == "vol" else -target
    lo, hi = f(0.0), f(3.0)
    if not lo <= tgt <= hi:
        raise ValueError(f"the {stat} target {target:.4f} is outside what LEV(k) reaches for k in [0, 3]: {lo:.4f} to {hi:.4f}")
    a, b = 0.0, 3.0
    for _ in range(50):
        mid = (a + b) / 2
        a, b = (mid, b) if f(mid) < tgt else (a, mid)
    return (a + b) / 2


# ---- metrics and the paired bootstrap --------------------------------------------------------------

def cagr_of(level: np.ndarray) -> float:
    """Growth a year of a curve over its sessions, 252 to the year."""
    return float((level[-1] / level[0]) ** (TRADING_DAYS / (len(level) - 1)) - 1)


def underwater_years(level: np.ndarray) -> float:
    """The longest stretch below a previous high, in years of 252 sessions."""
    below = level < np.maximum.accumulate(level)
    longest = run = 0
    for b in below:
        run = run + 1 if b else 0
        longest = max(longest, run)
    return longest / TRADING_DAYS


def metrics(level: pd.Series, cash_ret: pd.Series) -> dict:
    """CAGR, volatility, Sharpe over cash, maximum drawdown, longest time under water, ulcer index and the worst rolling 10-year CAGR of a curve."""
    x = level.to_numpy(float)
    r = x[1:] / x[:-1] - 1
    ex = r - cash_ret.reindex(level.index).to_numpy(float)[1:]
    dd = x / np.maximum.accumulate(x) - 1
    n10 = 10 * TRADING_DAYS
    roll = (x[n10:] / x[:-n10]) ** (1 / 10) - 1 if len(x) > n10 else None
    return {"cagr": cagr_of(x), "vol": float(r.std(ddof=1) * np.sqrt(TRADING_DAYS)), "sharpe": float(ex.mean() / ex.std(ddof=1) * np.sqrt(TRADING_DAYS)), "max_drawdown": float(dd.min()),
            "underwater_years": underwater_years(x), "ulcer": float(np.sqrt((dd**2).mean())), "worst_10y": None if roll is None else float(roll.min()),
            "worst_10y_end": None if roll is None else str(level.index[n10 + int(roll.argmin())].date())}


class Boot:
    """Stationary-bootstrap index matrices cached by length: every comparison of a window resamples the same days (paired), one draw of `resamples` x n indices per length."""

    def __init__(self, resamples: int = BOOT["resamples"], block: float = BOOT["block"], seed: int = BOOT["seed"]):
        self.resamples, self.block, self.seed = resamples, block, seed
        self._idx: dict[int, np.ndarray] = {}

    def idx(self, n: int) -> np.ndarray:
        if n not in self._idx:
            rng = np.random.default_rng(self.seed)
            self._idx[n] = np.stack([stationary_indices(n, n, self.block, rng) for _ in range(self.resamples)]).astype(np.int32)
        return self._idx[n]

    def means(self, d: np.ndarray) -> np.ndarray:
        """Mean of the resamples of the daily series `d`, one per path (looped by chunks: the gather of 5,000 x n values at once is large)."""
        idx = self.idx(len(d))
        return np.concatenate([d[idx[s:s + 500]].mean(axis=1) for s in range(0, len(idx), 500)])


def compare(a: np.ndarray, b: np.ndarray, boot: Boot, level: float = 0.90) -> dict:
    """CAGR of curve `a` minus the CAGR of `b`, and the paired bootstrap of the daily log difference: the annualised excess, its `level` interval, P(excess > 0) and the median."""
    d = np.diff(np.log(a)) - np.diff(np.log(b))
    ann = np.expm1(TRADING_DAYS * boot.means(d))
    lo, hi = np.percentile(ann, [100 * (1 - level) / 2, 100 * (1 + level) / 2])
    return {"d_cagr": cagr_of(a) - cagr_of(b), "excess_ann": float(np.expm1(TRADING_DAYS * d.mean())), "ci_low": float(lo), "ci_high": float(hi), "p_win": float((ann > 0).mean()),
            "median_excess": float(np.median(ann))}


def verdict(c: dict) -> str:
    """"beats" when the interval of the difference is above zero, "loses" when it is below, "tie" otherwise (the registered decision rule)."""
    return "beats" if c["ci_low"] > 0 else ("loses" if c["ci_high"] < 0 else "tie")


def decomposition(r_x: np.ndarray, r_s: np.ndarray) -> dict:
    """The gain of X over SPY in log growth a year, g = m - sigma^2/2: the extra average return, the extra volatility drag, their sum and the realised difference."""
    g = lambda r: float(np.log1p(r).mean() * TRADING_DAYS)  # noqa: E731
    prem = float((r_x.mean() - r_s.mean()) * TRADING_DAYS)
    drag = float(-0.5 * (r_x.var(ddof=1) - r_s.var(ddof=1)) * TRADING_DAYS)
    return {"premium": prem, "drag": drag, "approx": prem + drag, "realized": g(r_x) - g(r_s), "gap": prem + drag - (g(r_x) - g(r_s))}


# ---- the break-even premium ------------------------------------------------------------------------

def growth(r: np.ndarray) -> np.ndarray:
    """Yearly log growth of daily simple returns (time on the last axis)."""
    return np.log1p(r).mean(axis=-1) * TRADING_DAYS


def lev_returns(k: float, cols: dict[str, np.ndarray]) -> np.ndarray:
    """Daily-rebalanced returns of LEV(k) (SPY/SSO) from the returns of SPY, SSO, UPRO and CASH."""
    return sum(w * cols[c] for c, w in lev_alloc(k, "SPY/SSO").items())


def lev_k_daily(cols: dict[str, np.ndarray], target_vol: float) -> tuple[float, np.ndarray]:
    """The k of the daily-rebalanced LEV(k) with the volatility `target_vol`, by bisection, and its returns."""
    lo, hi = 0.0, 3.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lev_returns(mid, cols).std() * np.sqrt(TRADING_DAYS) < target_vol else (lo, mid)
    k = (lo + hi) / 2
    return k, lev_returns(k, cols)


def crossing(grid: np.ndarray, y: np.ndarray, level: float = 0.0) -> dict:
    """The smallest grid value at which y reaches `level` from below (study return-stacking/003's rule): `bound` "below" when it is there at the first point, "above" when never."""
    return load_003().crossing(grid, y, level)


def premium_curves(spy: np.ndarray, cash: np.ndarray, leg0: np.ndarray, lev_r: np.ndarray, grid: np.ndarray = GRID) -> tuple[np.ndarray, np.ndarray]:
    """For each premium mu of the grid, g(stack) - g(split) and g(stack) - g(LEV), everything rebalanced daily: stack = SPY + leg, split = 1/2 SPY + 1/2 (cash + leg), the leg
    recentred to the mean mu / 252. Inputs are (T,) or (paths, T) with the leg already demeaned; the result is (grid,) or (grid, paths)."""
    d_split, d_lev = [], []
    for mu in grid:
        leg = leg0 + mu / TRADING_DAYS
        st = spy + leg
        d_split.append(growth(st) - growth(0.5 * spy + 0.5 * (cash + leg)))
        d_lev.append(growth(st) - growth(lev_r))
    return np.array(d_split), np.array(d_lev)


def closed_form(spy: np.ndarray, cash: np.ndarray, leg0: np.ndarray, lev_r: np.ndarray) -> dict:
    """The break-even premium from g = m - sigma^2/2 with annual sample moments: against the split mu = -(m_S - m_C) + (var_stack - var_split); against the levered S&P
    mu = g_lev - m_S + var_stack / 2 (the stack and the split recentred to mu = 0)."""
    var = lambda x: x.var(axis=-1, ddof=1) * TRADING_DAYS  # noqa: E731
    mS, mC = spy.mean() * TRADING_DAYS, cash.mean() * TRADING_DAYS
    st = spy + leg0
    sp = 0.5 * spy + 0.5 * (cash + leg0)
    g_lev = lev_r.mean() * TRADING_DAYS - 0.5 * var(lev_r)
    return {"split": float(np.median(-(mS - mC) + (var(st) - var(sp)))), "lev": float(np.median(g_lev - mS + 0.5 * var(st)))}


def summarize_curves(d_hist, d_boot: np.ndarray, closed: float, grid: np.ndarray = GRID) -> dict:
    """The break-even on the historical path (None when there is none), the crossing of the bootstrap median, the premium at which P(win) reaches 0.95, and the closed form."""
    med = np.median(d_boot, axis=1)
    p = (d_boot > 0).mean(axis=1)
    return {"hist": None if d_hist is None else crossing(grid, d_hist), "boot_median": crossing(grid, med), "boot_p95": crossing(grid, p, 0.95), "closed": closed}


def leg_block(spy: np.ndarray, cash: np.ndarray, sso: np.ndarray, upro: np.ndarray, leg: np.ndarray, paths: int, block: float, seed: int, grid: np.ndarray = GRID) -> dict:
    """The break-even premium of one leg over one window: the leg's own mean, k of the levered S&P at the stack's volatility, the crossing on the historical path, on the median of
    `paths` joint stationary-bootstrap paths and at P(win) 0.95, and the closed form, against the split and against the levered S&P."""
    leg0 = leg - leg.mean()
    cols = {"SPY": spy, "SSO": sso, "UPRO": upro, "CASH": cash}
    k, lev_r = lev_k_daily(cols, (spy + leg0).std() * np.sqrt(TRADING_DAYS))
    d_split, d_lev = premium_curves(spy, cash, leg0, lev_r, grid)
    rng = np.random.default_rng(seed)
    idx = np.stack([stationary_indices(len(spy), len(spy), block, rng) for _ in range(paths)])
    b_split, b_lev = premium_curves(spy[idx], cash[idx], leg0[idx], lev_r[idx], grid)
    cf = closed_form(spy, cash, leg0, lev_r)
    return {"mu_realized": float(leg.mean() * TRADING_DAYS), "k_lev": float(k), "vol_stack": float((spy + leg0).std() * np.sqrt(TRADING_DAYS)),
            "corr_spy_leg": float(np.corrcoef(spy, leg)[0, 1]), "split": summarize_curves(d_split, b_split, cf["split"], grid), "lev": summarize_curves(d_lev, b_lev, cf["lev"], grid)}


# ---- the synthetic carry ---------------------------------------------------------------------------

def weekly_sum(daily: pd.Series) -> pd.Series:
    """Daily legs summed over each Friday-ending week."""
    return daily.groupby(daily.index.to_period("W-FRI")).sum()


def carry_fit(r: pd.DataFrame) -> dict:
    """The fit of the real carry leg (study return-stacking/003's recipe) on `r`, daily simple returns of RSSY, RSST, SPY (SPYSIM) and CASH over the live window: the weekly least
    squares of the leg RSSY - SPY on (SPY - CASH, the trend leg RSST - SPY), the daily residuals with the mean taken out, and the daily volatility of the leg."""
    p3 = load_003()
    carry, trend, exc = r["RSSY"] - r["SPY"], r["RSST"] - r["SPY"], r["SPY"] - r["CASH"]
    fit = p3.ols(weekly_sum(carry), pd.DataFrame({"exc": weekly_sum(exc), "trend": weekly_sum(trend)}))
    resid = p3.residuals(carry, pd.DataFrame({"exc": exc, "trend": trend}), fit["coef"])
    return {"coef": fit["coef"], "r2": fit["r2"], "n_weeks": fit["n"], "resid": resid.to_numpy(float), "vol_daily": float(carry.std(ddof=1)),
            "resid_vol_annual": float(resid.std(ddof=1) * np.sqrt(TRADING_DAYS))}


def carry_base(fit: dict, spy_ex: np.ndarray, trend: np.ndarray, seeds: int, seed: int, block: float = 21) -> np.ndarray:
    """The synthetic carry leg before its constant, (T, seeds): the part explained by the S&P and by trend plus bootstrapped residuals scaled to the real leg's volatility."""
    x = fit["coef"]["exc"] * spy_ex + fit["coef"]["trend"] * trend
    return load_003().synthetic_carry(x, fit["resid"], fit["vol_daily"], seeds, block, seed=seed)


def carry_leg(base: np.ndarray, mu: float, fee: float = FEE["RSSY"]) -> np.ndarray:
    """The carry leg whose mean times 252 is the premium `mu` less the fund fee, in every seed."""
    return load_003().carry_at(base, mu, fee)


# ---- Monte Carlo, Part B: the plain bootstrap ------------------------------------------------------

def mc_part_b(X: np.ndarray, W: np.ndarray, years: int, paths: int, block: float, seed: int, chunk: int = 250) -> dict:
    """Stationary-bootstrap paths of `years` years of the daily returns `X` (sessions x assets), the portfolios `W` (portfolios x assets) held with a daily restore: per portfolio and
    path the CAGR and the maximum drawdown (arrays of `paths`)."""
    T = years * TRADING_DAYS
    rng = np.random.default_rng(seed)
    cagr = np.empty((len(W), paths))
    mdd = np.empty_like(cagr)
    for s0 in range(0, paths, chunk):
        n = min(chunk, paths - s0)
        idx = np.stack([stationary_indices(len(X), T, block, rng) for _ in range(n)])
        r = X[idx] @ W.T                                    # (n, T, P)
        lg = np.cumsum(np.log1p(r), axis=1)
        cagr[:, s0:s0 + n] = np.expm1(lg[:, -1].T / years)
        peak = np.maximum.accumulate(np.maximum(lg, 0.0), axis=1)
        mdd[:, s0:s0 + n] = np.expm1((lg - peak).min(axis=1)).T
    return {"cagr": cagr, "mdd": mdd}


def part_b_summary(res: dict, names: list[str], ref: str = "SPY") -> dict:
    """Median, 5th and 95th percentile of the CAGR, P(beats `ref`), P(loss), the median drawdown and P(drawdown below -40% and -60%) of each portfolio."""
    ref_c = res["cagr"][names.index(ref)]
    out = {}
    for i, n in enumerate(names):
        c, m = res["cagr"][i], res["mdd"][i]
        out[n] = {"cagr_median": float(np.median(c)), "cagr_p5": float(np.percentile(c, 5)), "cagr_p95": float(np.percentile(c, 95)), "p_beat_spy": float((c > ref_c).mean()),
                  "p_loss": float((c < 0).mean()), "mdd_median": float(np.median(m)), "p_mdd_40": float((m < -0.40).mean()), "p_mdd_60": float((m < -0.60).mean())}
    return out


# ---- Monte Carlo, Part C: vehicles on every path ---------------------------------------------------

PRIMS = ("SPYG", "CASH", "LT", "GLDG")
RISKY = ("SPYG", "GLDG", "LT")
VEHICLES = ("SPY", "SSO", "UPRO", "RSST", "GDE", "TREND1X", "GLD")
C_PORTS = {"SPY": {"SPY": 1.0}, "SSO": {"SSO": 1.0}, "UPRO": {"UPRO": 1.0}, "RSST": {"RSST": 1.0}, "GDE": {"GDE": 1.0}, "RSST/GDE": {"RSST": 0.5, "GDE": 0.5},
           "STACK-F5": {"RSST": 35 / 65, "GDE": 30 / 65}, "SPLIT-TREND": {"SPY": 0.5, "TREND1X": 0.5}, "SPLIT-GOLD": {"SPY": 0.5, "GLD": 0.5},
           "LEV-RSST/GDE": {"SPY": 0.87, "SSO": 0.13}, "LEV-RSST": {"SPY": 0.79, "SSO": 0.21}}
C_PAIRS = (("RSST/GDE", "LEV-RSST/GDE"), ("STACK-F5", "LEV-RSST/GDE"), ("RSST", "LEV-RSST"))


def letf_costs(spyg: np.ndarray, cash: np.ndarray, sso: np.ndarray, upro: np.ndarray) -> dict:
    """c2 and c3: the mean yearly gap between 2 SPYG - CASH and SSO and between 3 SPYG - 2 CASH and UPRO (the implicit cost over T-bills of the 2x and 3x funds), and the daily
    correlation of the rebuilt 2x with SSO."""
    d2 = 2 * spyg - cash - sso
    return {"c2": float(d2.mean() * TRADING_DAYS), "c3": float((3 * spyg - 2 * cash - upro).mean() * TRADING_DAYS), "corr_sso": float(np.corrcoef(2 * spyg - cash - d2.mean(), sso)[0, 1])}


def derive(p: np.ndarray, costs: dict, fin: np.ndarray | None = None, lmult: np.ndarray | None = None, spread: float = SPREAD) -> np.ndarray:
    """The seven vehicles (paths x sessions x 7, in the order of VEHICLES) from the primitives `p` (paths x sessions x 4, the order of PRIMS). `fin` (paths x 1) replaces the stack
    financing spread (the RSST pays the difference to the base spread as an extra cost) and `lmult` (paths x 1) scales the implicit cost of SSO and UPRO."""
    spyg, cash, lt, gldg = (p[..., i] for i in range(4))
    fin = np.full((p.shape[0], 1), spread) if fin is None else fin
    lm = 1.0 if lmult is None else lmult
    spy = spyg - FEE["SPY"] / TRADING_DAYS
    out = np.stack([spy, 2 * spyg - cash - lm * costs["c2"] / TRADING_DAYS, 3 * spyg - 2 * cash - lm * costs["c3"] / TRADING_DAYS, spy + lt - (fin - spread) / TRADING_DAYS,
                    0.9 * spyg + 0.9 * gldg - 0.8 * (cash + fin / TRADING_DAYS) - FEE["GDE"] / TRADING_DAYS, cash + lt, gldg - FEE["GLD"] / TRADING_DAYS], axis=-1)
    return np.maximum(out, -0.99)


def recenter(p: np.ndarray, trend: float, gold: float, gold_cost: float = SPREAD + FEE["GDE"]) -> np.ndarray:
    """The history `p` (sessions x 4) with the trend leg's arithmetic mean set to `trend` a year and the gold leg (GLDG - CASH - `gold_cost`) to `gold` a year, net."""
    q = p.copy()
    q[:, 2] = p[:, 2] - p[:, 2].mean() + trend / TRADING_DAYS
    ex = p[:, 3] - p[:, 1]
    q[:, 3] = p[:, 1] + ex - ex.mean() + (gold + gold_cost) / TRADING_DAYS
    return q


def mix_paths(R: np.ndarray, W: np.ndarray, step: int = 21, cost: float = COST) -> np.ndarray:
    """Equity (paths x portfolios x (sessions + 1), 1 on the first) of the fixed target weights `W` (portfolios x assets) over `R` (paths x sessions x assets, daily simple returns),
    bought at the start and restored every `step` sessions from it, `cost` a side on the traded value (the room for the fees inside the target, as the single-path mix)."""
    S, T, A = R.shape
    L = np.concatenate([np.ones((S, 1, A)), np.cumprod(1 + R, axis=1)], axis=1)
    eq = np.empty((S, len(W), T + 1))
    val = np.zeros((S, len(W), A))
    marks = list(range(0, T, step))
    prev = None
    for j, a in enumerate(marks):
        end = marks[j + 1] if j + 1 < len(marks) else T + 1
        if prev is not None:
            val = val * (L[:, a, :] / L[:, prev, :])[:, None, :]
        total = val.sum(axis=2) if prev is not None else np.ones((S, len(W)))
        tv = W[None] * total[..., None]
        val = W[None] * (total - np.abs(tv - val).sum(axis=2) * cost)[..., None]
        eq[:, :, a:end] = np.einsum("spa,sta->spt", val, L[:, a:end, :] / L[:, a:a + 1, :])
        prev = a
    return eq


def path_stats(eq: np.ndarray, years: float) -> dict:
    """CAGR and maximum drawdown per path and portfolio (paths x portfolios) of the equity from `mix_paths`."""
    return {"cagr": eq[:, :, -1] ** (1 / years) - 1, "mdd": (eq / np.maximum.accumulate(eq, axis=2)).min(axis=2) - 1}


def part_c_summary(stats_: dict, names: list[str], pairs=C_PAIRS) -> dict:
    """Per portfolio: CAGR percentiles, the median drawdown, P(drawdown below -40% and -60%) and P(beats SPY); per pair, P(a > b), the median CAGR difference and of the drawdowns."""
    c, m = stats_["cagr"], stats_["mdd"]
    spy = c[:, names.index("SPY")]
    ports = {n: {"cagr": {f"p{q}": float(np.percentile(c[:, i], q)) for q in (5, 50, 95)}, "mdd_p50": float(np.median(m[:, i])), "p_mdd_40": float((m[:, i] < -0.40).mean()),
                 "p_mdd_60": float((m[:, i] < -0.60).mean()), "p_beat_spy": float((c[:, i] > spy).mean())} for i, n in enumerate(names)}
    pr = {f"{a} > {b}": {"p": float((c[:, names.index(a)] > c[:, names.index(b)]).mean()), "d_p50": float(np.median(c[:, names.index(a)] - c[:, names.index(b)])),
                         "mdd_d_p50": float(np.median(m[:, names.index(a)] - m[:, names.index(b)]))} for a, b in pairs}
    return {"ports": ports, "pairs": pr}


def param_base(p: np.ndarray, halve: float = 0.5) -> dict:
    """The parametric model of the three risky primitives on the history `p` (sessions x 4): the means of the log returns shrunk by `halve` toward cash (trend toward zero), their covariance
    and the degrees of freedom of a Student t (the median of the per-asset fits)."""
    L = np.log1p(p[:, [0, 3, 2]])                                         # SPYG, GLDG, LT: the order of RISKY
    cash = float(np.log1p(p[:, 1]).mean())
    hist = L.mean(axis=0)
    mu = np.array([cash + halve * (hist[0] - cash), cash + halve * (hist[1] - cash), halve * hist[2]])
    dfs = [float(stats.t.fit(L[:, j])[0]) for j in range(3)]
    return {"mu": mu, "cov": np.cov(L.T), "cash_log": cash, "df_by_asset": dfs, "df": float(np.median(dfs)), "hist_ann": (hist * TRADING_DAYS).tolist(), "mu_ann": (mu * TRADING_DAYS).tolist()}


def _frame(X: np.ndarray, cash_log: float) -> np.ndarray:
    """Primitives (paths x sessions x 4, the order of PRIMS) from log returns of (SPYG, GLDG, LT) and a constant cash return."""
    out = np.empty(X.shape[:-1] + (4,))
    out[..., 0], out[..., 3], out[..., 2] = np.expm1(X[..., 0]), np.expm1(X[..., 1]), np.expm1(X[..., 2])
    out[..., 1] = np.expm1(cash_log)
    return out


def sample_t(base: dict, n: int, paths: int, rng: np.random.Generator) -> np.ndarray:
    """`paths` x `n` primitives from a multivariate Student t with the base's means, covariance and degrees of freedom (a Normal scaled by sqrt(chi2 / df) on every row)."""
    if base["df"] <= 2:
        raise ValueError(f"a Student t needs more than 2 degrees of freedom to have a covariance; the fit gave {base['df']:.2f}. Use a thinner-tailed sampler or fix the degrees of freedom.")
    scale = base["cov"] * (base["df"] - 2) / base["df"]                  # a t with df degrees has covariance scale * df / (df - 2): this scale makes it the sample covariance
    z = rng.multivariate_normal(np.zeros(3), scale, size=(paths, n))
    w = rng.chisquare(base["df"], size=(paths, n, 1)) / base["df"]
    return _frame(base["mu"] + z / np.sqrt(w), base["cash_log"])


def fit_hmm(p: np.ndarray, seed: int, n_init: int = 5) -> dict:
    """A three-state Gaussian HMM on the log returns of (SPYG, GLDG, LT), state 0 the lowest mean of SPYG (the crash), fitted by `oq_tools.retirement.regimes` on percent returns."""
    L = np.log1p(p[:, [0, 3, 2]]) * 100
    f = regimes.fit_gaussian_hmm(L, 3, seed=seed, n_init=n_init)
    return {**f, "means": f["means"] / 100, "covars": f["covars"] / 1e4, "pi": regimes.stationary(f["transmat"])}


def sample_hmm_primitives(base: dict, hmm: dict, n: int, paths: int, rng: np.random.Generator, crash_factor: float = 1.0) -> np.ndarray:
    """`paths` x `n` primitives from the HMM, the means shifted so that the unconditional mean is the base's shrunk mean, and with `crash_factor` times the chance of entering the crash state."""
    trans = regimes.crash_boost(hmm["transmat"], 0, crash_factor)
    pi = regimes.stationary(trans)
    means = hmm["means"] + (base["mu"] - pi @ hmm["means"])
    X, _ = regimes.sample_hmm({**hmm, "transmat": trans}, n, paths, rng, means=means)
    return _frame(X, base["cash_log"])


def bootstrap_primitives(p: np.ndarray, n: int, paths: int, block: float, rng: np.random.Generator) -> np.ndarray:
    """`paths` stationary-bootstrap paths of `n` sessions of the history `p`."""
    idx = np.stack([stationary_indices(len(p), n, block, rng) for _ in range(paths)])
    return p[idx]


# ---- episodes and parity ---------------------------------------------------------------------------

def episode_return(level: pd.Series, a: str, b: str) -> float | None:
    """Close-to-close return of a curve between two dates; None when the curve does not cover both."""
    lv = level.dropna()
    if lv.empty or lv.index[0] > pd.Timestamp(a) or lv.index[-1] < pd.Timestamp(b):
        return None
    return float(lv.asof(pd.Timestamp(b)) / lv.asof(pd.Timestamp(a)) - 1)


def parity_label(post: float, got: float, tol: float) -> dict:
    """One cell of the What changed table: the draft's value, the rebuilt one, the gap and whether it is within the tolerance."""
    return {"post": post, "rebuilt": got, "diff": got - post, "tolerance": tol, "within": bool(abs(got - post) <= tol + 1e-12)}
