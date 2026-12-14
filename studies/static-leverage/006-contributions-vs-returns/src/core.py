"""Study static-leverage/006: the rules of the savings-rate comparison. The post's calculator (annual compounding, a year of contributions at the start of each
year), the rolling windows of real history, and the savings paths that `oq_tools.retirement.lifecycle` runs for one vehicle at a time.

A vehicle enters as one daily series, its time-weighted curve. With pro rata contributions and calendar rebalancing the curve does not depend on the flows, so one asset is
enough, and the final wealth of a saver is linear in the initial deposit and the monthly contribution: `simulate` runs twice per vehicle, horizon and variant
(one unit of initial deposit, one unit of monthly contribution) and every saver is a combination of the two paths.

Everything takes plain arrays or series, so the tests run on synthetic data.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from numpy.lib.stride_tricks import sliding_window_view

from oq_tools.calculators import tvm
from oq_tools.core import sim
from oq_tools.retirement import lifecycle
from oq_tools.retirement.sequence_risk import mwrr

TRADING_DAYS = 252
FLOW_DAYS = 21                                              # `Monthly` of the lifecycle: one contribution every 21 sessions
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
ER = dict(META["costs"]["er"])                              # % a year, as registered
COST = META["costs"]["base_bps"] / 10_000                   # per deposit


# ---- the post's calculator -----------------------------------------------------------------------

def calculator_table(start: float, monthly: float, rate: float, years: int) -> list[float]:
    """Closed-form value at the end of each year 1..years: annual compounding, 12 contributions at the start of the year (`tvm.future_value`)."""
    return [tvm.future_value(start, rate, 12 * monthly, y, 1, True) for y in range(1, years + 1)]


def sheet_table(start: float, monthly: float, rate: float, years: int) -> list[float]:
    """The sheet's own arithmetic: the same plan, rounded to the cent at the end of every year."""
    out, v = [], float(start)
    for _ in range(years):
        v = round((v + 12 * monthly) * (1 + rate), 2)
        out.append(v)
    return out


def breakeven_rate(years: int, base_rate: float, a: tuple[float, float], b: tuple[float, float]) -> float:
    """The constant yearly return r* that makes plan `a` = (initial, monthly) tie with plan `b` = (initial, monthly) earning `base_rate`, over `years`
    (the post's convention). Bisection on the closed form; `a` must be the smaller plan, so that r* > base_rate."""
    target = tvm.future_value(b[0], base_rate, 12 * b[1], years, 1, True)
    lo, hi = base_rate, 5.0
    if tvm.future_value(a[0], hi, 12 * a[1], years, 1, True) < target:
        raise ValueError(f"no return up to {hi:.0%} makes {a} tie with {b} over {years} years")
    for _ in range(200):
        mid = (lo + hi) / 2
        if tvm.future_value(a[0], mid, 12 * a[1], years, 1, True) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def first_ahead_year(a: list[float], b: list[float]) -> int | None:
    """First year (1-based) in which table `a` is above table `b`, None if it never is."""
    return next((i for i, (x, y) in enumerate(zip(a, b), 1) if x > y), None)


# ---- windows -------------------------------------------------------------------------------------

def window_starts(index: pd.DatetimeIndex, n: int, offset: int = 0) -> np.ndarray:
    """Positions of the first session of each calendar month (plus `offset` sessions, the D+1 variant), keeping those with `n` sessions after them."""
    months = index.to_period("M")
    first = np.flatnonzero(np.r_[True, months[1:] != months[:-1]]) + offset
    return first[first + n <= len(index) - 1]


def stack_windows(returns: np.ndarray, starts: np.ndarray, n: int) -> np.ndarray:
    """`returns[t]` is the return of session t. Window w holds the returns of sessions start+1 .. start+n: shape windows x n x 1 (the lifecycle's scenarios x sessions x assets)."""
    return sliding_window_view(returns[1:], n)[starts][:, :, None]


def inflation_index(level: np.ndarray, starts: np.ndarray, n: int) -> np.ndarray:
    """The price level of each window over its first day: windows x (n + 1), 1 on day 0."""
    return sliding_window_view(level, n + 1)[starts] / level[starts][:, None]


# ---- savings paths -------------------------------------------------------------------------------

def _phase(years: int, drag: float, amount: float) -> dict:
    return {"years": years, "portfolio": {"allocation": {"X": 100}, "rebalance_freq": "Yearly", "drag": drag},
            "cashflow_mode": "CONTRIBUTE_FIXED_AMOUNT", "cashflow_amount": amount, "cashflow_freq": "Monthly",
            "adjust_cashflows_for_inflation": True}


def _real_wealth(R: np.ndarray, infl_idx: np.ndarray, years: int, drag: float, sv: float, amount: float) -> np.ndarray:
    n = lifecycle.quarter_days(years)
    f = lifecycle.prepare(_phase(years, drag, amount), ["X"], last=True, advanced=False)
    sim = lifecycle.simulate([f], R, infl_idx, sv, n)
    return sim["values"] / infl_idx


def unit_paths(R: np.ndarray, infl_idx: np.ndarray, years: int, drag: float = 0.0) -> dict[str, np.ndarray]:
    """Real wealth at every month end (day 0, 21, 42 ... n) of one unit of initial deposit (`a`) and of one unit of monthly contribution, constant in
    start-of-plan dollars (`b`); windows x (12 x years + 1). `drag` is the extra cost in % a year."""
    month = np.arange(0, R.shape[1] + 1, FLOW_DAYS)
    return {"a": _real_wealth(R, infl_idx, years, drag, 1.0, 0.0)[:, month],
            "b": _real_wealth(R, infl_idx, years, drag, 0.0, 1.0)[:, month]}


def saver(unit: dict[str, np.ndarray], initial: float, monthly: float, cost: float = COST) -> np.ndarray:
    """Real wealth of a saver at each month end: every deposit pays `cost` and is invested net of it."""
    return (1 - cost) * (initial * unit["a"] + monthly * unit["b"])


def multiplier(unit_x: dict[str, np.ndarray], unit_spy: dict[str, np.ndarray]) -> np.ndarray:
    """Per window, how many times the monthly contribution of a SPY saver must exceed the contribution of an X saver for the two to tie at the end (no initial
    deposit): c_spy x B_spy = c_x x B_x, so M = B_x / B_spy. M = 1 is the same contribution, M = 2 is double; M < 1 means X needs a smaller contribution than SPY."""
    return unit_x["b"][:, -1] / unit_spy["b"][:, -1]


def compare(a: np.ndarray, b: np.ndarray) -> dict:
    """Saver `a` against saver `b` over windows x months: the share of windows in which `a` ends at or above `b`, the share in which `a` is never above `b`
    at any month end after the start ('at no time'), and the quantiles of the final ratio a / b."""
    ratio = a[:, -1] / b[:, -1]
    p5, med, p95 = (float(q) for q in np.quantile(ratio, [0.05, 0.5, 0.95]))
    return {"n_windows": int(len(ratio)), "share_a_ahead": float((ratio >= 1).mean()),
            "share_never_ahead": float((~(a[:, 1:] > b[:, 1:]).any(axis=1)).mean()),
            "ratio_p5": p5, "ratio_median": med, "ratio_p95": p95}


def quantiles(x: np.ndarray) -> dict:
    p5, med, p95 = (float(q) for q in np.quantile(x, [0.05, 0.5, 0.95]))
    return {"p5": p5, "median": med, "p95": p95}


def twr_cagr(R: np.ndarray, infl_idx: np.ndarray, years: int, drag: float = 0.0) -> np.ndarray:
    """Real time-weighted CAGR of each window (fractions a year)."""
    grow = np.prod(1 + R[:, :, 0] - drag / 100 / TRADING_DAYS, axis=1)
    return (grow / infl_idx[:, -1]) ** (1 / years) - 1


def irr(final: np.ndarray, initial: float, monthly: float, years: int) -> np.ndarray:
    """Real yearly IRR (%) of the saver's own payments (before the deposit cost) given the final real wealth of each window, by `sequence_risk.mwrr`:
    the flows sit on day 0 (the initial deposit) and on every 21st session."""
    n = TRADING_DAYS * years
    flows = np.zeros(n + 1)
    flows[0] = initial
    flows[FLOW_DAYS::FLOW_DAYS] = monthly
    return mwrr(final, flows)


# ---- vehicles ------------------------------------------------------------------------------------

@cache
def load_003():
    """The rules of study static-leverage/000 loaded from its file: NTSX and GDE as published there, the splice and the schedules."""
    spec = importlib.util.spec_from_file_location("ntsx_gde_006", STUDIES / "static-leverage/000-ntsx-gde-shootout" / "src" / "portfolios.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ntsx_gde_level(px: pd.DataFrame, cost: float = COST, weights: dict | None = None) -> pd.Series:
    """The NTSX 66 / GDE 34 curve (or the `weights` given) with a yearly rebalance, as study static-leverage/000's run builds it (`core.sim`, close execution, `cost` a side)."""
    p3 = load_003()
    funds = p3.build_funds(px)
    w = p3.target_weights("NTSX+GDE", funds.index) if weights is None else pd.DataFrame(dict(weights), funds.index)
    quote = funds[list(w.columns)].dropna()
    schedule = p3.period_ends(quote.index, "Y")
    eq = sim.simulate(w.loc[quote.index], quote, quote, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=10_000.0).gross.equity
    return eq / eq.iloc[0]


def ntsx_gde_free_level(px: pd.DataFrame, weights: dict) -> pd.Series:
    """Diagnostic for the legacy's V1: NTSX and GDE rebuilt as the legacy's `synth_construction` (ITER035 variants file): stacks of the plain series with NO financing cost on the
    borrowed leg and 0.20% a year of expense ratio on each (NTSX = 0.9 SPYSIM + 0.6 IEFSIM, GDE = 0.9 SPYSIM + 0.9 GLDSIM), yearly rebalance. The legacy's own V0 assumes free leverage too."""
    p3 = load_003()
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "IEFSIM", "GLDSIM")}
    legs = pd.DataFrame({"NTSX": 0.9 * r["SPYSIM"] + 0.6 * r["IEFSIM"] - p3.NTSX_ER / TRADING_DAYS, "GDE": 0.9 * r["GLDSIM"] + 0.9 * r["SPYSIM"] - p3.NTSX_ER / TRADING_DAYS}).dropna()
    quote = (1 + legs).cumprod()
    quote = quote / quote.iloc[0]
    w = pd.DataFrame(dict(weights), quote.index)
    eq = sim.simulate(w, quote, quote, exec="close", cost=0.0, min_change=0.0, schedule=p3.period_ends(quote.index, "Y"), initial=10_000.0).gross.equity
    return eq / eq.iloc[0]


def vehicle_levels(px: pd.DataFrame, chains: dict[str, str]) -> pd.DataFrame:
    """Level of each vehicle on the sessions of SPYSIM, the chain of `chains[name]` read from the `load_prices` frame `px`; NTSX_GDE is `ntsx_gde_level`.
    The frame keeps its gaps; `carry_forward` fills them."""
    spy = px["SPYSIM"].dropna()
    cols = {name: px[chain].dropna().reindex(spy.index) for name, chain in chains.items() if name != "NTSX_GDE"}
    cols["NTSX_GDE"] = ntsx_gde_level(px).reindex(spy.index)
    return pd.DataFrame({"SPY": spy, **cols})


def carry_forward(levels: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """A chain has no level on its splice session (the first session of the real fund). The level is carried forward, so the next session's return holds both
    days; the gap before a series starts stays empty. Returns the frame and the count of carried sessions by column."""
    gaps = {c: int(levels[c].loc[levels[c].first_valid_index():].isna().sum()) for c in levels}
    return levels.ffill(), gaps

