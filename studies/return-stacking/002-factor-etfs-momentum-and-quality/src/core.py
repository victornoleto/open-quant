"""Study return-stacking/002: the rules of the factor-ETF comparison (momentum and quality). A fund with a short history gets a proxy before its launch
(the S&P 500 plus a beta on a Ken French factor, less the expense ratio), the families come from the weekly active return against SPY,
the crash is the fall from the June 2026 peak, the factors are tested month by month, and the blends are two funds at 50/50.

Everything takes plain series or frames, so the tests run on synthetic prices. The fit, the splice and the bootstrap are the earlier
studies' (static-leverage/003, static-leverage/000 and return-stacking/001), loaded from their files; nothing is copied.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
ER = dict(META["costs"]["expense_ratios_proxy"])              # a year
FACTOR_OF = {"SPMO": "MOM", "MTUM": "MOM", "QUAL": "RMW", "SPHQ": "RMW"}     # the proxied funds and the Ken French factor of each
MOMENTUM = tuple(META["strategies"]["momentum"])
QUALITY = tuple(META["strategies"]["quality"])
BLENDS = {"BLEND_SM": {"SPMO": 0.5, "MTUM": 0.5}, "BLEND_QQ": {"SPHQ": 0.5, "QUAL": 0.5},
          "BLEND_MQ": {"SPMO": 0.5, "QUAL": 0.5}, "BLEND_MV": {"SPMO": 0.5, "AVUV": 0.5}}
CONFIGURATIONS = (*MOMENTUM, "GARP", *QUALITY, "SPY", *BLENDS)    # the registered trials


@cache
def load_009():
    """Study return-stacking/001's core (its `load_008()` reaches static-leverage/003 and static-leverage/000), under another module name; it carries the paired bootstrap."""
    path = STUDIES / "return-stacking/001-rssx-vs-gde" / "src" / "core.py"
    spec = importlib.util.spec_from_file_location("core_009", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_007():
    return load_009().load_008().load_007()


def load_003():
    return load_007().load_003()


# ---- the proxy before launch -------------------------------------------------------------------------

def fit(spy: pd.Series, fund: pd.Series, factor: pd.Series, start: str, end: str) -> dict:
    """Least squares of the daily return of a real fund less SPY's on a daily factor (a fraction), with an intercept, between `start` and
    `end` (study static-leverage/003's fit): alpha and beta, the R2 and the monthly correlation and tracking error of the fit, the CAGR of the fund and of the fit."""
    return load_007().fit_spmo(spy, fund, factor, start, end)


def proxy_fund(spy: pd.Series, real: pd.Series, factor: pd.Series, beta: float, er: float = 0.0, alpha_day: float = 0.0) -> pd.Series:
    """Level series (1 on SPY's first session): SPY + alpha + beta x factor - er / 252 a day up to the real fund's first session, the fund's own
    returns after it. The base proxy has `alpha_day` 0 and charges the expense ratio `er`; the variant with the fitted alpha passes `er` 0 (the fitted
    intercept already is net of the fee). A session before the launch that the factor does not cover is an error: a gap would run on as NaN."""
    before = load_007().spmo_before(spy, factor, alpha_day, beta)
    t0 = real.index[0]
    need = before.loc[:t0].index[1:]
    if factor.reindex(need).isna().any():
        raise ValueError(f"the factor misses {int(factor.reindex(need).isna().sum())} sessions of SPY before {t0.date()}: sync the factor before building the proxy")
    return load_003().splice(real, load_003().less_er(before, er))


# ---- active returns and families -----------------------------------------------------------------------

def active_weekly(fund: pd.Series, spy: pd.Series) -> pd.Series:
    """Weekly (Monday to Friday, last close of the week) return of a fund less SPY's."""
    w = pd.concat([fund, spy], axis=1, keys=["f", "s"]).dropna().resample("W-FRI").last().pct_change().dropna()
    return w["f"] - w["s"]


def family_corr(corr: pd.DataFrame, groups: list[list[str]]) -> dict:
    """Mean correlation over the pairs within each group and over the pairs of different groups."""
    where = {n: i for i, g in enumerate(groups) for n in g}
    names = list(where)
    within, between = [], []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            (within if where[a] == where[b] else between).append(float(corr.loc[a, b]))
    mean = lambda x: float(np.mean(x)) if x else None  # noqa: E731
    return {"within": mean(within), "between": mean(between), "n_within": len(within), "n_between": len(between)}


def top_partner(corr: pd.DataFrame, name: str) -> str:
    """The fund most correlated with `name` (itself left out)."""
    return str(corr[name].drop(name).idxmax())


# ---- the crash -------------------------------------------------------------------------------------------

def crash_fall(px: pd.Series, peak: tuple[str, str], window: tuple[str, str]) -> float:
    """Fall of the lowest close in `window` from the highest close in the `peak` range: 1 - low / peak."""
    return float(1 - px.loc[window[0]:window[1]].min() / px.loc[peak[0]:peak[1]].max())


# ---- windows, calendar, drawdown ------------------------------------------------------------------------

def rolling_cagr_diff(a: pd.Series, b: pd.Series, years: int) -> pd.Series:
    """Annualised return of `a` minus `b` over every window of `years` x 252 sessions, indexed by the window's last session."""
    j = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    w = years * TRADING_DAYS
    ga = j["a"].to_numpy()[w:] / j["a"].to_numpy()[:-w]
    gb = j["b"].to_numpy()[w:] / j["b"].to_numpy()[:-w]
    return pd.Series(ga ** (1 / years) - gb ** (1 / years), j.index[w:])


def share_behind(a: pd.Series, b: pd.Series, years: int) -> float:
    """Share of the windows of `years` in which `a` returned less than `b`."""
    return float((rolling_cagr_diff(a, b, years) < 0).mean())


def calendar_returns(level: pd.Series) -> pd.Series:
    """Return of each calendar year of the window (the first and the last may be partial)."""
    ye = level.groupby(level.index.year).last()
    prev = pd.Series([level.iloc[0], *ye.iloc[:-1]], ye.index)
    return ye / prev - 1


def calendar_diff(a: pd.Series, b: pd.Series) -> pd.Series:
    return calendar_returns(a) - calendar_returns(b)


def recovery_years(eq: pd.Series) -> dict:
    """The maximum drawdown and the years from its peak to the next close at or above the peak (to the end of the data when there is none)."""
    dd = eq / eq.cummax() - 1
    trough = dd.idxmin()
    peak = eq.loc[:trough].idxmax()
    after = eq.loc[trough:]
    back = after[after >= eq.loc[peak]]
    end = back.index[0] if len(back) else eq.index[-1]
    return {"max_drawdown": float(dd.min()), "peak": str(peak.date()), "trough": str(trough.date()), "recovered": bool(len(back)),
            "years": float((end - peak).days / 365.25)}


def longest_underwater(eq: pd.Series) -> dict:
    """The longest stretch below a previous peak: years from a close that sets a high to the next one (to the last close for the final, open stretch)."""
    hi = np.flatnonzero((eq == eq.cummax()).to_numpy())
    ends = np.r_[hi[1:], len(eq) - 1]
    years = np.asarray((eq.index[ends] - eq.index[hi]).days) / 365.25
    i = int(np.argmax(years))
    return {"years": float(years[i]), "peak": str(eq.index[hi[i]].date()), "end": str(eq.index[ends[i]].date()), "recovered": bool(not (i == len(hi) - 1 and hi[-1] != len(eq) - 1))}


def worst_window(eq: pd.Series, years: int) -> float:
    """The lowest annualised return over the windows of `years` x 252 sessions."""
    w = years * TRADING_DAYS
    v = eq.to_numpy(float)
    return float((v[w:] / v[:-w]).min() ** (1 / years) - 1)


# ---- factors ---------------------------------------------------------------------------------------------

def monthly_pct(daily_pct: pd.Series) -> pd.Series:
    """A daily factor in % a day composed by calendar month (% a month), indexed by month."""
    return ((1 + daily_pct / 100).groupby(daily_pct.index.to_period("M")).prod() - 1) * 100


def factor_t(monthly: pd.Series) -> dict:
    """Monthly mean (% a month), annualised (x 12), the t-statistic mean / (sd / sqrt(n)) of the months and n."""
    n = len(monthly)
    mean, sd = float(monthly.mean()), float(monthly.std(ddof=1))
    return {"n": n, "mean": mean, "annual_mean": 12 * mean, "sd": sd, "t": mean / (sd / np.sqrt(n))}


def factor_droughts(monthly: pd.Series, years: int) -> dict:
    """Share of the rolling windows of `years` x 12 months whose mean is negative (a window needs all its months)."""
    m = monthly.rolling(years * 12).mean().dropna()
    return {"n_windows": int(len(m)), "share_negative": float((m < 0).mean()), "years": years}


def exposures(y: pd.Series, X: pd.DataFrame) -> dict:
    """Least squares of `y` on the columns of `X` with an intercept: betas, their classical t-statistics (no autocorrelation correction), the
    intercept a year (x 252), the R2 and n."""
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    A = np.column_stack([np.ones(len(d)), d[list(X.columns)].to_numpy()])
    coef = np.linalg.lstsq(A, d["y"].to_numpy(), rcond=None)[0]
    res = d["y"].to_numpy() - A @ coef
    sigma2 = res @ res / (len(d) - A.shape[1])
    se = np.sqrt(np.diag(sigma2 * np.linalg.inv(A.T @ A)))
    return {"alpha_per_year": float(coef[0] * TRADING_DAYS), "beta": {c: float(b) for c, b in zip(X.columns, coef[1:])},
            "t": {c: float(b / s) for c, b, s in zip(X.columns, coef[1:], se[1:])}, "r2": float(1 - res.var() / d["y"].var()), "n": int(len(d))}


# ---- the paired bootstrap ----------------------------------------------------------------------------------

def cagr_diff_bootstrap(a: pd.Series, b: pd.Series, block: float, draws: int, seed: int) -> dict:
    """Study return-stacking/001's: the CAGR of `a` minus `b` on paired daily simple returns, stationary bootstrap, P(difference > 0) and the 90% interval."""
    return load_009().cagr_diff_bootstrap(a, b, block, draws, seed)
