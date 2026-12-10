"""Study trend-sleeve/010: the vector engine and the metrics. Target weights (decided at each close, one row per session of the
calendar, one column per fund) go in; the net daily return of the rebalanced book comes out, for any number of configurations,
one call each. No tax here: tax goes through `oq_tools.core.sim` (see `run.py`), and a test checks this engine against that
simulator.

Everything takes plain arrays, so the tests run on synthetic prices.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252
FEE_ITERATIONS = 8   # the fee solve converges like (2 x cost)^n: 1e-24 relative at 15 bps


def held_weights(target: np.ndarray, i0: int, T: int, delay: int) -> np.ndarray:
    """The weights held on each day of a window of `T` sessions starting at row `i0` of the calendar (T x A). The weights decided
    at the close of row r are held on day r + 1 + delay of the calendar: `delay` 0 trades at the same close, 1 trades at the
    next one. Row 0 of the window is the base day: it earns nothing, so it just repeats row 1."""
    if delay < 0:
        raise ValueError(f"delay must be 0 or more: got {delay}")
    if i0 - delay < 0 or i0 + T > len(target):
        raise ValueError(f"the window (row {i0}, {T} sessions) needs {delay} sessions before it and must end inside the "
                         f"calendar of {len(target)} sessions")
    H = np.empty((T, target.shape[1]))
    H[1:] = target[i0 - delay:i0 - delay + T - 1]
    H[0] = H[1] if T > 1 else target[i0]
    return H


def net_returns(target: np.ndarray, ret: np.ndarray, i0: int, T: int, *, delay: int = 0, cost: float = 0.0) -> np.ndarray:
    """Daily net returns (length T) of the book that holds `held_weights` and is rebalanced back to the held weights at
    every close. `ret` is the calendar's daily returns (rows x A), a missing one counted as 0. The day-0 return is the opening
    purchase from cash (nothing but the fee); each later day earns the weights held on it and then pays `cost` x the value
    traded to reach the next day's weights, from the drift of the holdings. The fee comes out of the portfolio, so the value
    after trading `v` solves v = 1 - cost x sum |w' v - drift| (exactly what `core.sim` does with orders sized to fit the fee);
    the last day pays nothing. Weights must sum to 1 on every row."""
    if cost < 0:
        raise ValueError(f"cost must be 0 or more (a fraction of the value traded): got {cost}")
    H = held_weights(target, i0, T, delay)
    if not np.allclose(H.sum(axis=1), 1.0, atol=1e-9) or (H < -1e-12).any():
        raise ValueError("the weights must be long only and sum to 1 on every session: put the rest in the cash asset")
    r = np.nan_to_num(ret[i0:i0 + T])
    r[0] = 0.0
    gross = (H * r).sum(axis=1)
    drift = H * (1 + r) / (1 + gross)[:, None]
    drift[0] = 0.0                                    # the opening purchase starts from cash
    nxt = np.vstack([H[1:], H[-1:]])                  # the weights to reach at this close (the last day does not trade)
    v = np.ones(T)
    if cost > 0:
        for _ in range(FEE_ITERATIONS):
            v = 1 - cost * np.abs(nxt * v[:, None] - drift).sum(axis=1)
        v[-1] = 1.0
    return (1 + gross) * v - 1


def turnover_per_year(target: np.ndarray, ret: np.ndarray, i0: int, T: int, *, delay: int = 0) -> float:
    """The value traded a year (as a multiple of the portfolio, buys plus sells) without any fee."""
    H = held_weights(target, i0, T, delay)
    r = np.nan_to_num(ret[i0:i0 + T])
    r[0] = 0.0
    gross = (H * r).sum(axis=1)
    drift = H * (1 + r) / (1 + gross)[:, None]
    traded = np.abs(H[2:] - drift[1:-1]).sum()
    return float(traded / (T / TRADING_DAYS))


# ---- metrics ------------------------------------------------------------------------------------------------

def sortino(r: np.ndarray, axis: int = 0) -> np.ndarray | float:
    """The legacy's Sortino: mean(r) / sqrt(mean(min(r, 0)^2)) x sqrt(252), target 0, no risk-free rate, the denominator over
    all the days; 0 for a column that never falls."""
    r = np.asarray(r, float)
    mean = r.mean(axis=axis)
    down = np.sqrt((np.minimum(r, 0) ** 2).mean(axis=axis))
    return np.divide(mean, down, out=np.zeros_like(np.asarray(down, float)), where=down > 0) * np.sqrt(TRADING_DAYS)


def sharpe_raw(r: np.ndarray, axis: int = 0) -> np.ndarray | float:
    """Sharpe without a risk-free rate (the post's and the legacy's): mean / sample deviation x sqrt(252); 0 for a flat column."""
    r = np.asarray(r, float)
    sd = r.std(axis=axis, ddof=1)
    return np.divide(r.mean(axis=axis), sd, out=np.zeros_like(np.asarray(sd, float)), where=sd > 0) * np.sqrt(TRADING_DAYS)


def sharpe_excess(r: np.ndarray, rc: np.ndarray, axis: int = 0) -> np.ndarray | float:
    """Sharpe of the daily return in excess of T-bills `rc` (a length-T vector), x sqrt(252): the program's metric."""
    r = np.asarray(r, float)
    ex = r - (rc[:, None] if r.ndim == 2 else rc)
    return sharpe_raw(ex, axis)


def cagr(r: np.ndarray, years: float, axis: int = 0) -> np.ndarray | float:
    """Compound annual growth of the daily returns over `years` calendar years."""
    return np.expm1(np.log1p(np.asarray(r, float)).sum(axis=axis) / years)


def max_drawdown(r: np.ndarray, axis: int = 0) -> np.ndarray | float:
    """The deepest daily drawdown of the equity of `r` (negative or 0), the equity starting at 1."""
    cum = np.cumsum(np.log1p(np.asarray(r, float)), axis=axis)
    peak = np.maximum(np.maximum.accumulate(cum, axis=axis), 0)
    return np.expm1((cum - peak).min(axis=axis))


def years_between(dates: pd.DatetimeIndex) -> float:
    return float((dates[-1] - dates[0]).days / 365.25)


def summarize(r: np.ndarray, rc: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    """The metrics of one return series over a window."""
    years = years_between(dates)
    return {"CAGR": float(cagr(r, years)), "VOL": float(np.std(r, ddof=1) * np.sqrt(TRADING_DAYS)), "S": float(sharpe_excess(r, rc)),
            "S_RAW": float(sharpe_raw(r)), "SORTINO": float(sortino(r)), "MDD": float(max_drawdown(r)),
            "final": float(np.prod(1 + r)), "years": years}


def matrix_metrics(R: np.ndarray, rc: np.ndarray, years: float) -> dict[str, np.ndarray]:
    """The same metrics for every column of `R` (T x N) at once."""
    return {"CAGR": cagr(R, years), "VOL": R.std(axis=0, ddof=1) * np.sqrt(TRADING_DAYS), "S": sharpe_excess(R, rc),
            "S_RAW": sharpe_raw(R), "SORTINO": sortino(R), "MDD": max_drawdown(R)}


def curve(r: np.ndarray, dates: pd.DatetimeIndex) -> pd.Series:
    """Equity (1.0 before the first return) of a daily return series."""
    return pd.Series(np.cumprod(1 + np.asarray(r, float)), dates)


def share_above(strategy: np.ndarray, benchmark: np.ndarray, warmup: int = TRADING_DAYS) -> float:
    """Share of the days after the first `warmup` on which the strategy's equity is above the benchmark's (both from 1)."""
    s, b = np.cumprod(1 + strategy), np.cumprod(1 + benchmark)
    return float((s[warmup:] > b[warmup:]).mean())
