"""Study portfolio/000: the rules around the final portfolio (30 RSST + 15 JPFP / 35 GDE / a 20% SMA200 +-2% slice, UPRO / IEF) and the one bar
for the twelve decisions of the post. Study return-stacking/004's code (the signal, the position, the target weights of a slice, the portfolio curve,
the rolling windows) is loaded from its file, never copied and never edited; the signals come from `oq_tools.signals`.

What lives here is new and small: the verdict of the one bar, the JPFP proxy and its splice, the RSIT and SWAP twins, the stress
constructions (gold at a real drift, the co-fall of gold and trend, SPY levered to a volatility), the hunt's filters, the correlation
interval, the deflated information ratio and the reader of the numbers cited from other studies.

Everything takes plain series or the `load_prices` frame, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.trend import ma_signal
from oq_tools.validation.sharpe import dsr

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BAR = META["one_bar"]
VERDICTS = ("holds", "tie", "undoes")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_013():
    """Study return-stacking/004's core (the signal, the position, the target weights of a slice, the portfolio curve, the windows), under another module name."""
    return _load("core_013", STUDIES / "return-stacking/004-return-stacking-part2" / "src" / "core.py")


@cache
def load_run_013():
    """Study return-stacking/004's run (`Setup`, `head`, `cagr_bootstrap`, `pbo_of`, `stress`, `sharpe_post`): its module imports a sibling called `core`, so that name is pointed
    at study return-stacking/004's core while it loads and put back after, with `sys.path` as it was (this study's own `core` stays this one)."""
    saved_path, saved_core = list(sys.path), sys.modules.get("core")
    sys.modules["core"] = load_013()
    try:
        return _load("run_013", STUDIES / "return-stacking/004-return-stacking-part2" / "src" / "run.py")
    finally:
        sys.path[:] = saved_path
        if saved_core is None:
            sys.modules.pop("core", None)
        else:
            sys.modules["core"] = saved_core


@cache
def load_008():
    """Study static-leverage/004's core (the VT proxy loader of study static-leverage/001), under another module name."""
    return _load("core_008", STUDIES / "static-leverage/004-ex-us-rolling-windows" / "src" / "core.py")


# ---- the numbers cited from the studies already migrated ---------------------------------------------

def cited(study: str, key_path: str) -> dict:
    """The value at `key_path` (dots between keys; a key may hold spaces and signs) of `results/summary.json` of `study`, with its source:
    {"source": "studies/<study>/results/summary.json#<key_path>", "value": ...}. Raises with the missing key and the keys that exist when it is gone."""
    path = STUDIES / study / "results" / "summary.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run study {study} first (its numbers are cited here, not recomputed)")
    node, walked = json.loads(path.read_text()), []
    for part in key_path.split("."):
        if not isinstance(node, dict) or part not in node:
            have = sorted(node) if isinstance(node, dict) else type(node).__name__
            raise KeyError(f"{key_path!r} is not in {path} (stopped after {'.'.join(walked) or '<root>'}; found: {have})")
        node = node[part]
        walked.append(part)
    return {"source": f"studies/{study}/results/summary.json#{key_path}", "value": node}



# ---- the one bar -------------------------------------------------------------------------------------

def verdict(p: float, mdd_c: float, mdd_a: float, kind: str = "growth", switch_ratio: float | None = None) -> str:
    """The verdict of the one bar for the chosen portfolio C against the rejected alternative A. `p` is P(CAGR_C > CAGR_A); `mdd_c` and `mdd_a` are the
    maximum drawdowns as negative fractions. `gap` = mdd_c - mdd_a is positive when C is shallower.
    "holds": p >= 0.80 and C not deeper than A by more than 2 points; with `kind` "brake" also when C is at least 2 points shallower (or trades at most
    `switch_ratio` 0.5 of A's switches) with p >= 0.20. "undoes": p <= 0.20 and C not shallower than A by 2 points. "tie": everything else."""
    if kind not in ("growth", "brake"):
        raise ValueError(f"kind must be 'growth' or 'brake', got {kind!r}")
    eps = 1e-9
    gap = mdd_c - mdd_a
    holds, undoes = BAR["holds"], BAR["undoes"]
    if p >= holds["p_min"] - eps and gap >= -holds["drawdown_deeper_max"] - eps:
        return "holds"
    if kind == "brake":
        b = BAR["brake"]
        shallower = gap >= b["drawdown_shallower_min"] - eps or (switch_ratio is not None and switch_ratio <= b["switches_ratio_max"] + eps)
        if shallower and p >= b["p_min"] - eps:
            return "holds"
    if p <= undoes["p_max"] + eps and gap < undoes["drawdown_not_shallower_by"] - eps:
        return "undoes"
    return "tie"


# ---- the fund series of the study --------------------------------------------------------------------

def jpfp_proxy(spy: pd.Series, mf: pd.Series, cash: pd.Series, fallback: pd.Series, er: float) -> pd.Series:
    """Daily returns of the stand-in for JPFP, a stack of the S&P 500 and a trend program of another manager: r(SPY) + r(MF) - r(cash) less the expense ratio
    `er` (% a year). On the days `mf` has no return (its first session) the return is `fallback` (RSST's)."""
    r = spy + mf - cash - er / 100 / TRADING_DAYS
    return r.where(mf.notna(), fallback)


def splice_real(real: pd.Series, proxy: pd.Series) -> pd.Series:
    """Level (1 on the first date of `proxy`) of a fund that is the proxy's daily returns up to the first date of `real` and the real fund's own returns after
    it, spliced by returns (not by level), as study static-leverage/000's `splice`."""
    t0 = real.dropna().index[0]
    r = pd.concat([proxy.loc[:t0].iloc[1:], real.dropna().pct_change().iloc[1:]])
    return pd.concat([pd.Series([1.0], [proxy.index[0]]), (1 + r).cumprod()])


def rsit_returns(vxus: pd.Series, rsst: pd.Series, spy: pd.Series) -> pd.Series:
    """Daily returns of the ex-US base under the trend leg of RSST, as study static-leverage/004: r(VXUS) + r(RSST) - r(SPY)."""
    return vxus + rsst - spy


def trend_leg(fund: pd.Series, spy: pd.Series, cash: pd.Series) -> pd.Series:
    """Daily returns of the trend leg of a fund that stacks the S&P 500 and a trend program: r(fund) - r(SPY) + r(cash)."""
    return fund - spy + cash


def swap_returns(base: pd.Series, leg: pd.Series, share: float = 0.5) -> pd.Series:
    """Daily returns of "swapping instead of stacking": `share` in the base asset (SPY) and 1 - `share` in the diversifier's own leg (the trend leg, gold)."""
    return share * base + (1 - share) * leg


def levels(returns: pd.Series, start_level: float = 1.0) -> pd.Series:
    """Level series from daily returns (the first return is the base day and is taken as zero)."""
    r = returns.copy()
    r.iloc[0] = 0.0
    return start_level * (1 + r).cumprod()


# ---- the stress constructions ------------------------------------------------------------------------

def retarget_drift(r: pd.Series, annual_log_drift: float) -> pd.Series:
    """The same daily noise with another drift: the log returns less their mean plus `annual_log_drift` / 252, back to simple returns."""
    lr = np.log1p(r)
    return np.expm1(lr - lr.mean() + annual_log_drift / TRADING_DAYS)


def real_drift_log(real_annual: float, cpi_cagr: float) -> float:
    """The nominal log drift of an asset that loses `real_annual` (-0.091 = -9.1%) a year over the CPI that grows at `cpi_cagr`."""
    return math.log(1 + real_annual) + math.log(1 + cpi_cagr)


def rebuilt_gde(gde: pd.Series, gold: pd.Series, new_gold: pd.Series, gold_weight: float = 0.9) -> pd.Series:
    """GDE's daily returns when its gold leg (a 0.9 weight) is `new_gold` instead of `gold`: GDE + 0.9 x (new - old)."""
    return gde + gold_weight * (new_gold - gold)


def co_fall_days(spy: pd.Series, window: int, drop: float) -> pd.Series:
    """True on the days the `window`-session compounded return of SPY is `drop` (-0.10) or worse."""
    cum = (1 + spy).rolling(window).apply(np.prod, raw=True) - 1
    return (cum <= drop).fillna(False)


def co_fall(leg: pd.Series, spy: pd.Series, days: pd.Series, beta: float) -> pd.Series:
    """The leg's returns with `beta` x SPY's return of the day on the stress `days` (gold and trend falling with stocks)."""
    return leg.where(~days, beta * spy)


def levered_spy(spy: pd.Series, cash: pd.Series, lev: float) -> pd.Series:
    """Daily returns of SPY levered `lev` times and rebalanced every day, financed at the cash rate: lev x r(SPY) - (lev - 1) x r(cash)."""
    return lev * spy - (lev - 1) * cash


# ---- the hunt's filters ------------------------------------------------------------------------------

def asym_state(px: pd.Series, n: int, band: float, k: int) -> pd.Series:
    """Leave at the first close at or below (1 - `band`) x SMA`n`, come back only after `k` closes in a row above (1 + `band`) x SMA`n`; off in the warm-up."""
    sma = px.rolling(n).mean()
    up = (px > sma * (1 + band)).astype(float)
    up_k = up.rolling(k).min() == 1
    down = px <= sma * (1 - band)
    ev = pd.Series(np.nan, px.index)
    ev[up_k] = 1.0
    ev[down] = 0.0
    ev[sma.isna()] = 0.0
    return ev.ffill().fillna(0).astype(int)


def vol_filter(state: pd.Series, px: pd.Series, window: int, theta: float) -> pd.Series:
    """The state while the annualised `window`-session volatility of `px` is below `theta`; 0 otherwise (and while the volatility does not exist)."""
    vol = px.pct_change().rolling(window).std() * math.sqrt(TRADING_DAYS)
    return (state.astype(bool) & (vol < theta)).astype(int)


def vol_scale(px: pd.Series, window: int, target: float) -> pd.Series:
    """min(1, target / annualised `window`-session volatility of `px`); 0 while the volatility does not exist."""
    vol = px.pct_change().rolling(window).std() * math.sqrt(TRADING_DAYS)
    return (target / vol).clip(upper=1.0).fillna(0.0)


def gold_state(px: pd.Series, n: int, band: float) -> pd.Series:
    """The gold trend state: SMA`n` +-`band` on the gold price (`oq_tools.signals.ma_signal`)."""
    return ma_signal(px, n, kind="sma", enter=band, exit=band)


def move_when_off(w: pd.DataFrame, state: pd.Series, asset: str, into: dict, lag: int = 1) -> pd.DataFrame:
    """Target weights where, while the state of `lag` sessions earlier is 0, the weight of `asset` is held as `into` ({column: share}) instead."""
    held = state.shift(lag, fill_value=0).astype(float)
    out = w.copy()
    freed = w[asset] * (1 - held)
    out[asset] = w[asset] * held
    for col, share in into.items():
        out[col] = (out[col] if col in out else 0.0) + freed * share
    return out


def scaled(base: dict, factor: float) -> dict:
    """The weights of `base` multiplied by `factor`."""
    return {k: v * factor for k, v in base.items()}


# ---- the correlation interval and the deflated information ratio ------------------------------------

def fisher_ci(r: float, n: int, level: float = 0.95) -> tuple[float, float]:
    """Confidence interval of a correlation `r` from `n` observations by Fisher's z (the normal quantile of `level`, two-sided)."""
    if n <= 3:
        raise ValueError(f"a Fisher interval needs more than 3 observations, got {n}")
    from statistics import NormalDist

    z = NormalDist().inv_cdf(0.5 + level / 2)
    c, se = math.atanh(r), 1 / math.sqrt(n - 3)
    return math.tanh(c - z * se), math.tanh(c + z * se)


def corr_ci(a: pd.Series, b: pd.Series, weekly: bool, level: float = 0.95) -> dict:
    """Correlation of two daily return series on their common sessions (weekly: Friday compounded returns) with its Fisher interval."""
    d = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    if weekly:
        d = (1 + d).resample("W-FRI").prod() - 1
    r, n = float(d["a"].corr(d["b"])), int(len(d))
    lo, hi = fisher_ci(r, n, level)
    return {"corr": r, "n": n, "low": lo, "high": hi}


def ir_stats(active: pd.Series) -> dict:
    """Information ratio (annualised mean over standard deviation of the daily active return) and its t-statistic, sqrt(years) x IR."""
    a = active.dropna()
    ir = float(a.mean() / a.std(ddof=1) * math.sqrt(TRADING_DAYS))
    return {"ir": ir, "t": ir * math.sqrt(len(a) / TRADING_DAYS), "years": len(a) / TRADING_DAYS}


def max_trials_significant(active: pd.Series, alpha: float = 0.05, ceiling: int = 10**12) -> int:
    """The largest number of independent trials at which the deflated Sharpe of the daily `active` return still has p < `alpha` (0 when it fails at 2 trials).
    The p-value grows with the number of trials, so a bisection on the integer finds the edge."""
    if dsr(active, 2)["p_value"] >= alpha:
        return 0
    lo, hi = 2, ceiling
    if dsr(active, hi)["p_value"] < alpha:
        return hi
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if dsr(active, mid)["p_value"] < alpha else (lo, mid)
    return lo
