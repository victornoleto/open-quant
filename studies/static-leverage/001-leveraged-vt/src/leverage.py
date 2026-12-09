"""Leveraged VT: the VT series (a proxy before its launch), the daily-reset leveraged fund with its financing and
expense ratio, the reference site's own formula, and the stack rules of study static-leverage/000 (imported, not copied).

Rebuilt version: `letf` charges the borrowed part at the cash rate (CASHX) plus a spread, and the fund's expense ratio.
Parity version: `reference_letf` is the formula behind the reference site's `?L=` modifier, so the post's numbers can be
read against it. Rates and costs are in percent a year, as the site's `SP` and `E`.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

from oq_tools.core.tickers import levered

TRADING_DAYS = 252
LEVERAGES = (1.5, 2.0, 3.0)
SPREAD = 0.50        # % a year over CASHX on the borrowed part (swap and repo spreads of a 2x/3x fund)
ER = 0.95            # % a year, the expense ratio range of the 2x/3x leveraged funds; 1.5x has no US fund, so the same
NAMES = ("SPY", "VT 1x", "VT 1.5x", "VT 2x", "VT 3x", "NTSX+GDE")
LEVERED = {"VT 1.5x": 1.5, "VT 2x": 2.0, "VT 3x": 3.0}
GRID = tuple(round(0.30 + 0.01 * i, 2) for i in range(51))     # US weights tried for the VT proxy: 0.30 to 0.80
STUDIES = Path(__file__).resolve().parents[3]


@cache
def load_003():
    """The rules of study static-leverage/000 (funds, splice, schedules, rolling statistics) loaded from its file, so the stack here is
    exactly the one it published. Under another module name: this study has no `portfolios` of its own."""
    path = STUDIES / "static-leverage/000-ntsx-gde-shootout" / "src" / "portfolios.py"
    spec = importlib.util.spec_from_file_location("ntsx_gde_003", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- the VT series ---------------------------------------------------------------------------------

def vt_proxy(us: pd.Series, ex: pd.Series, w: float) -> pd.Series:
    """Daily returns of the fixed mix: weight `w` on the US series, the rest on the ex-US one, reset every session."""
    return w * us + (1 - w) * ex


def monthly(returns: pd.Series) -> pd.Series:
    """Calendar-month compounded returns of a daily series."""
    return (1 + returns).groupby(returns.index.to_period("M")).prod() - 1


def fit_us_weight(us: pd.Series, ex: pd.Series, vt: pd.Series, grid=GRID) -> tuple[float, float]:
    """The weight of `grid` whose proxy tracks `vt` best on monthly returns over their common days: (weight, tracking
    error: the annualised standard deviation of the monthly differences). Fitted against the real fund, never the post."""
    d = pd.concat([us, ex, vt], axis=1, keys=["us", "ex", "vt"]).dropna()
    target = monthly(d["vt"])
    te = {w: float((monthly(vt_proxy(d["us"], d["ex"], w)) - target).std() * np.sqrt(12)) for w in grid}
    best = min(te, key=te.get)
    return best, te[best]


def build_vt(px: pd.DataFrame, w: float) -> pd.Series:
    """Level series of VT (1 on its first date): the proxy from the day both simulated series exist up to the launch of
    VT, the fund's own returns after it. `px` is the `load_prices` frame (VTISIM, VXUSSIM, VT)."""
    us, ex = px["VTISIM"].dropna().pct_change(), px["VXUSSIM"].dropna().pct_change()
    start = max(us.index[0], ex.index[0])
    return load_003().splice(px["VT"].dropna(), vt_proxy(us, ex, w).loc[start:])


# ---- leveraged funds -------------------------------------------------------------------------------

def letf(r: pd.Series, lev: float, fr: pd.Series, spread: float = SPREAD, er: float = ER, sw: float = 1.0) -> pd.Series:
    """Daily returns of a fund with leverage `lev` and daily reset: `lev·r − sw·(lev−1)·(fr + spread/252) − er/252`.
    `fr` is the daily cost of cash (CASHX returns), `spread` and `er` are % a year; `sw` scales the whole financing of
    the borrowed part, the cash rate and the spread (1: all of it; the reference site uses 1.1). A day below -100% cannot happen in a fund: it floors at -1."""
    return (levered(r, lev, sw, spread, fr) - er / 100 / TRADING_DAYS).clip(lower=-1)


def reference_letf(r: pd.Series, lev: float, effr: pd.Series) -> pd.Series:
    """The reference site's default `?L=` (SW 1.1, SP 0.4, FR EFFRX, E 0.5·(L−1) % a year): the version of the post."""
    return (levered(r, lev, 1.1, 0.4, effr) - 0.5 * (lev - 1) / 100 / TRADING_DAYS).clip(lower=-1)
