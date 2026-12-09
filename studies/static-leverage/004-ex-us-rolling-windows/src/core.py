"""Study static-leverage/004: the VTI/VXUS mixes, the rolling-window statistics, the premium bootstrap, the leadership regimes, the stand-in funds
(RSIT, IDMO, AVDV, AVEM) and the 20% SMA sleeve of the portfolio the legacy work kept. The VT proxy (study static-leverage/001) and the fund
series of the stacked portfolios (study static-leverage/003, which imports return-stacking/000, static-leverage/002 and static-leverage/000) are loaded from their files, not copied.

Everything takes plain series or the `load_prices` frame, so the tests run on synthetic prices.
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
MIXES = {"VTI": 1.0, "M80_20": 0.8, "M60_40": 0.6, "M40_60": 0.4, "M20_80": 0.2, "VXUS": 0.0}     # weight on the US fund
_G60 = {"RSST": 0.30, "SPMO": 0.20, "AVUV": 0.10, "RSIT": 0.15, "IDMO": 0.10, "AVDV": 0.05, "AVEM": 0.10}
_MIRROR = {"RSST": 0.50, "SPMO": 1 / 3, "AVUV": 1 / 6}
APPLIED = {"G60": _G60,
           "G60_BETA": {"RSST": 0.30, "SPY": 0.30, "RSIT": 0.15, "VXUS": 0.25},
           "US_MIRROR": _MIRROR,
           "G60_GDE30": {**{k: 0.7 * v for k, v in _G60.items()}, "GDE": 0.30},
           "MIRROR_GDE30": {**{k: 0.7 * v for k, v in _MIRROR.items()}, "GDE": 0.30},
           "CURRENT": {"RSST": 0.30, "RSIT": 0.15, "GDE": 0.35, "SLEEVE": 0.20}}
CONFIGURATIONS = ("VTI", "VXUS", "VT", "M80_20", "M60_40", "M40_60", "M20_80", *APPLIED, "SPY")     # the registered trials


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_004():
    """Study static-leverage/001's leverage module (the VT proxy and its weight fit), under another module name."""
    return _load("leverage_004", STUDIES / "static-leverage/001-leveraged-vt" / "src" / "leverage.py")


@cache
def load_007():
    """Study static-leverage/003's core (the fund series of RSST, GDE, AVUV, SPMO and UPRO, the expense-ratio rules), under another module name."""
    return _load("core_007", STUDIES / "static-leverage/003-return-stacking-10626-mixes" / "src" / "core.py")


# ---- mixes -------------------------------------------------------------------------------------------

def month_ends(index: pd.DatetimeIndex) -> np.ndarray:
    """Positions of the base day and of the last session of each calendar month of `index`."""
    last = pd.Series(np.arange(len(index)), index).groupby(index.to_period("M")).max().to_numpy()
    return np.unique(np.r_[0, last])


def mix_levels(us: pd.Series, ex: pd.Series, w: float, freq: str = "Y") -> pd.Series:
    """Level (1 on the first day) of the mix with weight `w` on `us` and the rest on `ex` (daily returns, the first a missing
    return), the weights restored at the last session of each `freq` period ("Y" or "M") and left to drift in between. No cost."""
    r = pd.concat([us, ex], axis=1, keys=["us", "ex"]).fillna(0.0)
    gu, ge = (1 + r["us"]).cumprod().to_numpy(), (1 + r["ex"]).cumprod().to_numpy()
    last = pd.Series(np.arange(len(r)), r.index).groupby(r.index.to_period(freq)).max().to_numpy()
    out = np.empty(len(r))
    v, a = 1.0, 0
    for b in last:
        base = a - 1 if a else 0                      # the close before the segment (the base day for the first one)
        out[a:b + 1] = v * (w * gu[a:b + 1] / gu[base] + (1 - w) * ge[a:b + 1] / ge[base])
        v, a = out[b], b + 1
    return pd.Series(out, r.index)


# ---- rolling windows ---------------------------------------------------------------------------------

def window_stats(level: pd.Series, cash: pd.Series, pos: np.ndarray, years: int) -> pd.DataFrame:
    """The windows of `years` entering at each month end (`pos`, positions into the daily `level` and `cash`): the CAGR of the month-end
    levels, the Sharpe of the monthly returns in excess of the monthly cash return (annualised by the square root of 12) and
    the maximum drawdown of the daily closes inside the window. Indexed by the start date, with the end date."""
    n = 12 * years
    lm, cm = level.to_numpy(float)[pos], cash.reindex(level.index).ffill().to_numpy(float)[pos]
    count = len(pos) - n
    if count < 1:
        return pd.DataFrame(columns=["end", "cagr", "sharpe", "max_drawdown"])
    ex = lm[1:] / lm[:-1] - cm[1:] / cm[:-1]
    d = level.to_numpy(float)
    cagr = (lm[n:] / lm[:-n]) ** (1 / years) - 1
    sharpe, dd = np.empty(count), np.empty(count)
    for i in range(count):
        e = ex[i:i + n]
        sd = e.std(ddof=1)
        sharpe[i] = e.mean() / sd * np.sqrt(12) if sd > 0 else np.nan
        x = d[pos[i]:pos[i + n] + 1]
        dd[i] = (x / np.maximum.accumulate(x)).min() - 1
    return pd.DataFrame({"end": level.index[pos[n:]], "cagr": cagr, "sharpe": sharpe, "max_drawdown": dd}, level.index[pos[:count]])


def wealth_ratio(cagr_p: float, cagr_b: float, years: float) -> float:
    """Final wealth of the portfolio over the benchmark's across a window of `years`: ((1 + CAGR_p) / (1 + CAGR_b)) ^ years."""
    return float(((1 + cagr_p) / (1 + cagr_b)) ** years)


def share_above(a: pd.Series, b: pd.Series) -> float:
    """Share of the windows in which `a` is above `b`."""
    return float((a.to_numpy() > b.to_numpy()).mean())


def distribution(s: pd.Series) -> dict:
    """Median, 10th and 90th percentile, worst and best of the windows of one statistic."""
    q = np.quantile(s.dropna().to_numpy(float), [0.10, 0.50, 0.90])
    return {"n": int(s.notna().sum()), "median": float(q[1]), "p10": float(q[0]), "p90": float(q[2]),
            "worst": float(s.min()), "best": float(s.max())}


# ---- the premium -------------------------------------------------------------------------------------

def premium_bootstrap(gap: pd.Series, block: float, draws: int, seed: int) -> dict:
    """The premium (twelve times the mean monthly log gap) with a stationary bootstrap of the months (mean block `block`):
    the 95% percentile interval, the two-sided p (share of resampled means at least as far from the sample mean as the sample
    mean is from zero) and the years the premium would take to be seen, (1.96 sd / premium)^2 with annual terms."""
    x = gap.dropna().to_numpy(float)
    rng = np.random.default_rng(seed)
    boot = np.array([x[stationary_indices(len(x), len(x), block, rng)].mean() for _ in range(draws)])
    mean = x.mean()
    sd_a, mu_a = x.std(ddof=1) * np.sqrt(12), 12 * mean
    return {"premium": float(12 * mean), "ci_low": float(12 * np.quantile(boot, 0.025)), "ci_high": float(12 * np.quantile(boot, 0.975)),
            "p": float((np.abs(boot - mean) >= abs(mean)).mean()), "years_needed": float((1.96 * sd_a / mu_a) ** 2) if mu_a else None,
            "n_months": int(len(x)), "draws": draws, "block_mean_months": block}


def regimes(gap: pd.Series, min_starts: int) -> list[dict]:
    """Runs of at least `min_starts` consecutive starts with the same sign of `gap`: first and last start, count, sign and mean."""
    sign = np.sign(gap.to_numpy(float))
    out, a = [], 0
    for b in range(1, len(sign) + 1):
        if b == len(sign) or sign[b] != sign[a]:
            if b - a >= min_starts and sign[a] != 0:
                out.append({"start": gap.index[a], "end": gap.index[b - 1], "n": b - a, "sign": int(sign[a]), "mean": float(gap.iloc[a:b].mean())})
            a = b
    return out


def cape_at(cape: pd.Series, starts: pd.DatetimeIndex) -> np.ndarray:
    """The CAPE of the month of each start date (the series is dated on the first of the month)."""
    return cape.groupby(cape.index.to_period("M")).last().reindex(starts.to_period("M")).to_numpy()


# ---- stand-in funds ----------------------------------------------------------------------------------

def rsit_proxy(vxus: pd.Series, rsst: pd.Series, spy: pd.Series) -> pd.Series:
    """Daily returns of the ex-US base under the trend leg of RSST: r(VXUS) + r(RSST) - r(SPY)."""
    return vxus + rsst - spy


def beta_fund(real: pd.Series, base: pd.Series, er: float, start=None) -> pd.Series:
    """Level (1 on its first day) of a fund that is real from `start` (its first date when omitted) and, before it, the daily returns
    `base` less the expense ratio `er` (% a year). The launch day itself carries the base's return, as in study static-leverage/000's splice."""
    real = real.dropna() if start is None else real.dropna().loc[start:]
    return load_007().load_003().splice(real, load_007().load_003().less_er(base, er / 100))


# ---- the SMA sleeve ----------------------------------------------------------------------------------

def sleeve_state(spy: pd.Series, n: int, band: float) -> pd.Series:
    """True while the risk-on state holds: on when `spy` closes above its `n`-day average by more than `band`, off when it closes below
    it by more than `band`, the previous state in between (the first valid day starts on its side of the average). False before the
    average exists."""
    sma = spy.rolling(n).mean()
    s, v, up, dn = [], None, (spy > sma * (1 + band)).to_numpy(), (spy < sma * (1 - band)).to_numpy()
    for i, m in enumerate(sma.to_numpy()):
        if np.isnan(m):
            s.append(False)
            continue
        v = True if up[i] else False if dn[i] else (bool(spy.iloc[i] > m) if v is None else v)
        s.append(v)
    return pd.Series(s, spy.index, dtype=bool)


def sleeve_returns(spy: pd.Series, upro: pd.Series, ief: pd.Series, n: int, band: float, cost: float) -> pd.Series:
    """Daily returns of the sleeve: `upro` while the state of `sleeve_state` is on, `ief` while it is off, the state of the previous
    close acting on each session, `cost` on both legs (2 x `cost`) on every day the position switches."""
    on = sleeve_state(spy, n, band).shift(1, fill_value=False)
    r = upro.where(on, ief)
    return r - 2 * cost * (on != on.shift(1, fill_value=False)).astype(float)
