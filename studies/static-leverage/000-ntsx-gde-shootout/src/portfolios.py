"""The five portfolios of the original post and the KMLM edit, as fund series and as the post's own components.

Rebuilt version: each fund is its real series from launch, spliced by returns onto the series that stands for it
before (NTSX: an explicit proxy of its stack; GDE, KMLM, SSO, ZROZ: the simulated series of the market store; GLD:
GLDSIM less its expense ratio, which that series does not carry). Parity version: the post's allocations by component,
with a negative CASHX leg for the financing, run through `oq_tools.core.backtest.run`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252
NTSX_ER = 0.0020     # WisdomTree 90/60 fund, a year; the proxy pays it on top of the financing leg
GLD_ER = 0.0040      # SPDR Gold Shares; GLDSIM is the gold price and carries no expense ratio (overlap 2004-2026)
BASE_DAY_FUNDS = ["SPY", "NTSX", "GDE", "KMLM", "SSO", "ZROZ", "GLD"]

WEIGHTS = {"SPY": {"SPY": 1.0},
           "NTSX": {"NTSX": 1.0},
           "NTSX+GDE": {"NTSX": 0.66, "GDE": 0.34},
           "GDE": {"GDE": 1.0},
           "SSO/ZROZ/GLD": {"SSO": 0.50, "ZROZ": 0.25, "GLD": 0.25},
           "NTSX+GDE+KMLM": {"NTSX": 0.40, "GDE": 0.35, "KMLM": 0.25}}
SCHEDULE_FREQ = {name: "M" if name == "SSO/ZROZ/GLD" else "Y" for name in WEIGHTS}
# The post's allocations by component, in percent (NTSX = 90 SPY + 60 IEF - 50 cash; GDE = 90 S&P + 90 gold).
PARITY = {"SPY": {"SPYSIM": 100},
          "NTSX": {"SPYSIM": 90, "IEFSIM": 60, "CASHX": -50},
          "NTSX+GDE": {"SPYSIM": 59.4, "IEFSIM": 39.6, "CASHX": -33, "GDESIM": 34},
          "GDE": {"GDESIM": 100},
          "SSO/ZROZ/GLD": {"SSOSIM": 50, "ZROZSIM": 25, "GLDSIM": 25},
          "NTSX+GDE+KMLM": {"SPYSIM": 36, "IEFSIM": 24, "CASHX": -20, "GDESIM": 35, "KMLMSIM": 25}}
POST_DRAG = 0.89     # % a year the post charges the SSO/ZROZ/GLD mix (SSO 0.91, ZROZ 0.15, GLD 0.40, roughly)


# ---- fund series -----------------------------------------------------------------------------------

def less_er(returns: pd.Series, er: float) -> pd.Series:
    """Daily returns less a yearly expense ratio."""
    return returns - er / TRADING_DAYS


def ntsx_proxy(spy: pd.Series, ief: pd.Series, cash: pd.Series, er: float = NTSX_ER) -> pd.Series:
    """Daily returns of the 90/60 stack: 0.9 SPY + 0.6 IEF - 0.5 cash (financing at the T-bill) less the expense ratio."""
    return 0.9 * spy + 0.6 * ief - 0.5 * cash - er / TRADING_DAYS


def splice(real: pd.Series, before: pd.Series) -> pd.Series:
    """Level series (1 on its first date): the returns of `before` up to the first date of `real`, the fund's own
    returns after it. `before` holds daily returns; the value on its first date only marks the base day."""
    t0 = real.index[0]
    r = pd.concat([before.loc[:t0].iloc[1:], real.pct_change().iloc[1:]])
    base = min(before.index[0], t0)
    return pd.concat([pd.Series([1.0], [base]), (1 + r).cumprod()])


def build_funds(px: pd.DataFrame) -> pd.DataFrame:
    """The seven fund series (columns `BASE_DAY_FUNDS`) from the market-store frame of `load_prices`. SPY is the
    simulated total return (no expense ratio), the same series as the benchmark."""
    sim = px[["SPYSIM", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "SSOSIM", "KMLMSIM", "CASHX"]]
    r = {c: sim[c].dropna().pct_change() for c in sim}
    spy = sim["SPYSIM"].dropna()
    funds = {"SPY": spy / spy.iloc[0],
             "NTSX": splice(px["NTSX"].dropna(), ntsx_proxy(r["SPYSIM"], r["IEFSIM"], r["CASHX"]))}
    for fund, simulated, er in (("GDE", "GDESIM", 0.0), ("KMLM", "KMLMSIM", 0.0), ("SSO", "SSOSIM", 0.0),
                                ("ZROZ", "ZROZSIM", 0.0), ("GLD", "GLDSIM", GLD_ER)):
        funds[fund] = splice(px[fund].dropna(), less_er(r[simulated], er))
    return pd.DataFrame(funds)[BASE_DAY_FUNDS]


# ---- rules -----------------------------------------------------------------------------------------

def target_weights(name: str, index: pd.DatetimeIndex) -> pd.DataFrame:
    """Constant target weights of one portfolio on every session."""
    return pd.DataFrame({fund: w for fund, w in WEIGHTS[name].items()}, index)


def period_ends(index: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    """Last session of each calendar period of `index`; freq "Y", "M" or "D" (every session)."""
    return pd.DatetimeIndex(index.to_series().groupby(index.to_period(freq)).max().to_numpy())


def next_session(index: pd.DatetimeIndex, dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The session after each of `dates` (D+1 execution); a date on the last session has none and drops out."""
    pos = index.get_indexer(dates) + 1
    return index[pos[pos < len(index)]]


def parity_request(name: str, start: str, end: str, freq: str | None = None) -> dict:
    """Request of `oq_tools.core.backtest.run` for the post's allocation by component: no cost, no inflation,
    yearly rebalancing (monthly for the SSO/ZROZ/GLD mix) unless `freq` ("Daily", the post's own caveat) says otherwise;
    the mix always carries the post's drag."""
    monthly = name == "SSO/ZROZ/GLD"
    return {"start_date": start, "end_date": end, "start_val": 10_000_000, "adj_inflation": False,
            "adjust_cashflows_for_inflation": False, "annual_cashflow_growth_rate": 0, "benchmark_ticker": "SPYSIM",
            "cashflow": 0, "cashflow_freq": "Yearly", "cashflow_offset": 0,
            "match_first_portfolio_income_cashflows": False, "one_time_cashflows": [], "rolling_window": 60,
            "withdrawal_surface_include": False, "withdrawal_surface_projection": "NONE",
            "withdrawal_surface_projection_min_years": 10, "withdrawal_surface_start_years": 5,
            "withdrawal_surface_end_years": 50, "withdrawal_surface_step_years": 1, "target_currency": "USD",
            "backtests": [{"invest_dividends": True, "rebalance_freq": freq or ("Monthly" if monthly else "Yearly"),
                           "rebalance_offset": 0, "allocation": dict(PARITY[name]),
                           "drag": POST_DRAG if monthly else 0, "absolute_dev": 0, "relative_dev": 0}],
            "cashflow_legs": []}


# ---- statistics ------------------------------------------------------------------------------------

def rolling_cagr(equity: pd.Series, years: int) -> pd.Series:
    """Annualised return of every window of `years · 252` sessions, indexed by its first session."""
    w = years * TRADING_DAYS
    if len(equity) - 1 < w:
        raise ValueError(f"{len(equity)} sessions do not cover one window of {years} years ({w} sessions)")
    return (equity.shift(-w) / equity).dropna() ** (1 / years) - 1


def rolling_summary(cagr: pd.Series) -> dict:
    """Mean, minimum, 5th percentile and the share of windows below 5% a year."""
    return {"mean": float(cagr.mean()), "min": float(cagr.min()), "p5": float(np.quantile(cagr, 0.05)),
            "p_below_5": float((cagr < 0.05).mean()), "n": int(cagr.size)}


def sharpe_rf0(equity: pd.Series) -> float:
    """The post's convention: annualised arithmetic mean of the daily returns over their annualised deviation, no
    risk-free rate."""
    r = equity.pct_change().dropna()
    return float(r.mean() * TRADING_DAYS / (r.std() * np.sqrt(TRADING_DAYS)))


def excess_returns(equity: pd.Series, cash: pd.Series) -> pd.Series:
    """Daily returns of `equity` less those of the cash series, on their common dates."""
    return (equity.pct_change() - cash.pct_change()).dropna()
