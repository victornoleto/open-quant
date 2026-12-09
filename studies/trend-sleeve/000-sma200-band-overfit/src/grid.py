"""Study trend-sleeve/000: the vectorised band grid. One matrix of states per (average, lookback) block from `oq_tools.signals.band_grid`
and `confirm`, read on the check days, shifted into positions and priced for every (entry, exit) pair at once; never a backtest per
cell. The metrics of each cell (G, S, CAGR, maximum drawdown, Calmar, switches a year, share of time on) per era and its monthly log
returns come out of `grid_universe`.

Everything takes plain arrays or the `load_prices` frame, so the tests run on synthetic prices.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core.backtest import load_prices, period_ends
from oq_tools.signals.composite import confirm
from oq_tools.signals.trend import band_grid

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
CACHE = STUDY / "cache"
COST = META["costs"]["base_bps"] / 10_000
_G = META["grid"]
KINDS = list(_G["kinds"])
LOOKBACKS = list(_G["lookbacks"])
BANDS = [round(i * _G["enter"]["step"], 10) for i in range(_G["enter"]["count"])]   # 0, 0.5, ..., 8 %
KS = list(_G["confirmation"])
CHECKS = list(_G["check"])
SHAPE = (len(KINDS), len(LOOKBACKS), len(BANDS), len(BANDS), len(KS), len(CHECKS))
N_CELLS = int(np.prod(SHAPE))
METRICS = ["G", "S", "CAGR", "MDD", "Calmar", "TPY", "ON"]
ERAS = ["full", "e1", "e2"]
assert N_CELLS == _G["cells_per_universe"] == 76_296 and 10 * N_CELLS == _G["cells_total"] == 762_960
assert BANDS[-1] == _G["enter"]["to"]
# YAML 1.1 reads the keys `on` and `off` as booleans; they are put back so a universe is {signal, on, off, start, legs}
UNIVERSES = {k: ({{True: "on", False: "off"}.get(a, a): b for a, b in v.items()} if isinstance(v, dict) else v) for k, v in META["universes"].items()}


def cells_table() -> pd.DataFrame:
    """The 76,296 cells in grid order (C order over SHAPE)."""
    rows = list(itertools.product(KINDS, LOOKBACKS, BANDS, BANDS, KS, CHECKS))
    return pd.DataFrame(rows, columns=["kind", "n", "enter", "exit", "k", "check"])


def cell_index(kind: str, n: int, enter: float, exit: float, k: int, check: str) -> int:
    """Position of a cell in the grid order; the bands must be on the 0.5% step."""
    i = (KINDS.index(kind), LOOKBACKS.index(n), int(round(enter / _G["enter"]["step"])),
         int(round(exit / _G["exit"]["step"])), KS.index(k), CHECKS.index(check))
    if not (np.isclose(BANDS[i[2]], enter) and np.isclose(BANDS[i[3]], exit)):
        raise ValueError(f"the bands ({enter}, {exit}) are not on the grid of 0.5% steps")
    return int(np.ravel_multi_index(i, SHAPE))


# ---- the universe ------------------------------------------------------------------------------------

@dataclass
class Setup:
    """One rotation over one window: `px` is the signal series on the full calendar (NaN before it exists), `r_on`, `r_off` and
    `rc` are the daily returns of the on asset, the off asset and T-bills on the window only (length T; the first is the base day),
    `i0` the position of the window's first day on the full calendar, `legs` the sides a switch pays (1 into or out of T-bills, 2
    between two funds)."""
    idx: pd.DatetimeIndex
    px: np.ndarray
    r_on: np.ndarray
    r_off: np.ndarray
    rc: np.ndarray
    i0: int
    legs: int

    @property
    def T(self) -> int:
        return len(self.r_on)

    @property
    def window(self) -> pd.DatetimeIndex:
        return self.idx[self.i0:self.i0 + self.T]

    def check_days(self, check: str) -> np.ndarray | None:
        """True on the sessions where the state is read: every session up to the window's first day, then the last session of
        each period of the window (the last day of the window never counts). None for a daily check."""
        if check == "Daily":
            return None
        ok = np.zeros(len(self.idx), bool)
        ok[:self.i0 + 1] = True
        ok[self.i0:self.i0 + self.T] |= period_ends(self.window, check)
        return ok

    def source_rows(self, check: str, delay: int) -> np.ndarray:
        """For each day of the window, the row of the full state matrix its position comes from: the state of the last check
        day at or before the close of t - 1 - delay (decide at the close, trade `delay` closes later, earn the day after)."""
        rows = self.i0 + np.arange(self.T) - 1 - delay
        if rows[0] < 0:
            raise ValueError(f"the window starts on day {self.i0} of the calendar: it needs {delay + 1} sessions before it")
        ok = self.check_days(check)
        if ok is None:
            return rows
        last = np.maximum.accumulate(np.where(ok, np.arange(len(ok)), 0))
        return last[rows]

    def states(self, kind: str, n: int, enters, exits) -> pd.DataFrame:
        """T_full × (len(enters) · len(exits)) states of the band on the signal's own history, on the full calendar."""
        s = pd.Series(self.px, self.idx).dropna()
        out = band_grid(s, n, kind=kind, enters=enters, exits=exits)
        return out if len(out) == len(self.idx) else out.reindex(self.idx, fill_value=0)

    def net(self, pos: np.ndarray, cost: float = COST) -> np.ndarray:
        """Daily net returns (T × P) of 0/1 positions (T × P): the on asset where 1, the off asset where 0, `cost` per side on the
        value traded at the close of the day before the position changes. The base day's return is 0; the opening position
        pays one side on day 1 (a fund is bought; T-bills are free)."""
        pos = np.asarray(pos)
        gross = np.where(pos == 1, self.r_on[:, None], self.r_off[:, None])
        nxt = np.vstack([pos[1:], pos[-1:]])
        r = (1 + gross) * (1 - cost * self.legs * np.abs(nxt.astype(np.int8) - pos.astype(np.int8))) - 1
        r[0] = 0.0
        if len(r) > 1:
            buys = (pos[1] == 1) | (self.legs == 2)
            r[1] = np.where(buys, (1 + r[1]) * (1 - cost) - 1, r[1])
        return r

    def positions(self, state: np.ndarray, check: str, delay: int) -> np.ndarray:
        return state[self.source_rows(check, delay)]


def build_setup(frame: pd.DataFrame, signal: str, on: str, off: str, start, end, *, cash: str = "CASHX") -> Setup:
    """The `Setup` of a rotation from a `load_prices` frame, over the window [start, end] (dates; the first one is the base)."""
    idx = frame.index
    window = idx[(idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(end))]
    i0 = int(idx.get_loc(window[0]))

    def rets(c: str) -> np.ndarray:
        r = frame[c].ffill().pct_change(fill_method=None).iloc[i0:i0 + len(window)].to_numpy(float)
        return np.nan_to_num(r)

    legs = 1 if off == cash else 2
    return Setup(idx, frame[signal].to_numpy(float), rets(on), rets(off), rets(cash), i0, legs)


# ---- metrics ------------------------------------------------------------------------------------------

def era_metrics(r: np.ndarray, pos: np.ndarray, rc: np.ndarray, days: float) -> np.ndarray:
    """The seven metrics (METRICS order, 7 × P) of the days in `r` (T × P): G is the mean daily log return x 252, S the Sharpe of
    the daily excess over `rc` x sqrt(252) (0 for a flat column), CAGR from the summed log returns over `days` calendar days, MDD
    the deepest daily drawdown, TPY the changes of position a year, ON the share of days on."""
    lg = np.log1p(r)
    ex = r - rc[:, None]
    sd = ex.std(axis=0)
    years = days / 365.25
    cum = np.cumsum(lg, axis=0)
    mdd = np.expm1((cum - np.maximum(np.maximum.accumulate(cum, axis=0), 0)).min(axis=0))
    cagr = np.expm1(lg.sum(axis=0) / years)
    sharpe = np.divide(ex.mean(axis=0), sd, out=np.zeros_like(sd), where=sd > 0) * np.sqrt(TRADING_DAYS)
    calmar = np.divide(cagr, -mdd, out=np.full_like(cagr, np.nan), where=mdd < 0)
    tpy = np.abs(np.diff(pos.astype(np.int8), axis=0)).sum(axis=0) / years
    return np.stack([lg.mean(axis=0) * TRADING_DAYS, sharpe, cagr, mdd, calmar, tpy, pos.mean(axis=0)])


def month_starts(window: pd.DatetimeIndex) -> np.ndarray:
    key = window.year * 12 + window.month
    return np.r_[0, np.flatnonzero(np.diff(key)) + 1]


def era_bounds(window: pd.DatetimeIndex, split) -> list[tuple[int, int, float]]:
    """(from, to, calendar days) of the whole window, era 1 (before `split`) and era 2."""
    b = int(np.searchsorted(window, pd.Timestamp(split)))
    spans = [(0, len(window)), (0, b), (b, len(window))]
    return [(a, z, float((window[z - 1] - window[a]).days)) for a, z in spans]


# ---- one block (average, lookback) --------------------------------------------------------------------

_SETUP: Setup | None = None
_SPLIT = META["universes"]["era_split"]
_DELAY = 1


def block(kind_n: tuple[str, int]) -> tuple[np.ndarray, np.ndarray]:
    """Metrics (3 eras × 7, 17, 17, 4, 3) and monthly log returns (months, 17, 17, 4, 3) of one (average, lookback) block."""
    kind, n = kind_n
    s = _SETUP
    ne = len(BANDS)
    base = s.states(kind, n, BANDS, BANDS).to_numpy()
    window = s.window
    eras = era_bounds(window, _SPLIT)
    mstart = month_starts(window)
    metrics = np.empty((len(ERAS) * len(METRICS), ne, ne, len(KS), len(CHECKS)))
    monthly = np.empty((len(mstart), ne, ne, len(KS), len(CHECKS)), np.float32)
    for ki, k in enumerate(KS):
        state = base if k == 1 else confirm(pd.DataFrame(base), k).to_numpy(np.int8)
        for ci, check in enumerate(CHECKS):
            pos = s.positions(state, check, _DELAY)
            r = s.net(pos)
            lg = np.log1p(r)
            monthly[..., ki, ci] = np.add.reduceat(lg, mstart, axis=0).astype(np.float32).reshape(-1, ne, ne)
            for ei, (a, z, days) in enumerate(eras):
                m = era_metrics(r[a:z], pos[a:z], s.rc[a:z], days)
                metrics[ei * len(METRICS):(ei + 1) * len(METRICS), :, :, ki, ci] = m.reshape(len(METRICS), ne, ne)
    return metrics, monthly


def grid_universe(setup: Setup, *, workers: int = 4, split=None, delay: int = 1) -> dict:
    """The 76,296 cells of one universe: `cells` (table with the metrics of each era as `G_full`, `S_e1`, ...), `monthly` (months ×
    76,296 float32 log returns), `months` (the last session of each month) and `cash` (the monthly log return of T-bills)."""
    global _SETUP, _SPLIT, _DELAY
    _SETUP, _DELAY = setup, delay
    _SPLIT = META["universes"]["era_split"] if split is None else split
    jobs = list(itertools.product(KINDS, LOOKBACKS))
    if workers > 1:
        with get_context("fork").Pool(workers) as pool:
            parts = pool.map(block, jobs)
    else:
        parts = [block(j) for j in jobs]
    m = np.stack([p[0] for p in parts]).reshape(len(KINDS), len(LOOKBACKS), len(ERAS) * len(METRICS), *SHAPE[2:])
    monthly = np.stack([p[1] for p in parts]).reshape(len(KINDS), len(LOOKBACKS), -1, *SHAPE[2:])
    cells = cells_table()
    flat = np.moveaxis(m, 2, 0).reshape(len(ERAS) * len(METRICS), N_CELLS)
    for ei, era in enumerate(ERAS):
        for mi, name in enumerate(METRICS):
            cells[f"{name}_{era}"] = flat[ei * len(METRICS) + mi].astype(np.float32)
    months = np.moveaxis(monthly, 2, 0).reshape(monthly.shape[2], N_CELLS)
    window = setup.window
    ms = month_starts(window)
    lc = np.add.reduceat(np.log1p(setup.rc), ms)
    return {"cells": cells, "monthly": months, "months": window[np.r_[ms[1:] - 1, len(window) - 1]], "cash": lc}


# ---- single cells ----------------------------------------------------------------------------------

def cell_run(setup: Setup, kind: str, n: int, enter: float, exit: float, k: int = 1, check: str = "Daily", *, delay: int = 1,
             cost: float = COST) -> tuple[np.ndarray, np.ndarray]:
    """Position and net daily returns (both length T) of one cell, by the same functions as the grid."""
    state = setup.states(kind, n, [enter], [exit]).to_numpy()
    if k > 1:
        state = confirm(pd.DataFrame(state), k).to_numpy(np.int8)
    pos = setup.positions(state, check, delay)
    return pos[:, 0], setup.net(pos, cost)[:, 0]


def plane_run(setup: Setup, enters, exits, *, kind: str = "sma", n: int = 200, delay: int = 1, cost: float = COST) -> tuple[np.ndarray, np.ndarray]:
    """Positions and net returns (T × len(enters)·len(exits)) of a whole entry × exit plane (k = 1, daily check)."""
    pos = setup.positions(setup.states(kind, n, enters, exits).to_numpy(), "Daily", delay)
    return pos, setup.net(pos, cost)


def summarize(r: np.ndarray, pos: np.ndarray, rc: np.ndarray, window: pd.DatetimeIndex) -> dict:
    """The seven metrics of one return series over a window, plus the final wealth."""
    m = era_metrics(r[:, None], pos[:, None], rc, float((window[-1] - window[0]).days))[:, 0]
    return {**dict(zip(METRICS, map(float, m))), "final": float(np.prod(1 + r)), "years": float((window[-1] - window[0]).days / 365.25)}
