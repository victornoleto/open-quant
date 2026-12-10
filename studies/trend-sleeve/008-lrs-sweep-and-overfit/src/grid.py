"""Study trend-sleeve/008: the vectorised LRS grid. One matrix of states per (signal, average, lookback) block from
`oq_tools.signals.band_grid` (every tolerance at once, enter = exit), shifted into positions and priced for every (asset,
leverage, gold share) at once: the on fund where the state is on, a daily-rebalanced gold / T-bills mix where it is off. Never a
backtest per cell. The metrics of each cell per era and its daily net returns (for the PBO and the post's rolling score) come out
of `run_grid`; one cell alone is `cell_run`, by the same function.

Everything takes plain arrays or the `load_prices` frame, so the tests run on synthetic prices.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.trend import band_grid

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
CACHE = STUDY / "cache"
COST = META["costs"]["base_bps"] / 10_000
_G = META["grid"]
METRICS = ["CAGR", "VOL", "S", "SORTINO", "MDD", "CALMAR", "TPY", "ON"]
ERAS = ["full", "e1", "e2"]
# the on fund of each (asset, leverage): the funds of the reference site's leverage formula with financing, like study trend-sleeve/000
FUNDS = {("SPY", 2): "SSOSIM", ("SPY", 3): "UPROSIM", ("QQQ", 2): "QLDSIM", ("QQQ", 3): "TQQQSIM"}


@dataclass(frozen=True)
class Axes:
    """The ranges of a grid; the default is the whole registered grid (5,280 cells). Cell order is C order over
    (signal, asset, kind, lookback, tolerance, leverage, gold)."""
    signals: tuple = tuple(_G["signals"])
    assets: tuple = tuple(_G["assets"])
    kinds: tuple = tuple(_G["kinds"])
    lookbacks: tuple = tuple(_G["lookbacks"])
    tols: tuple = tuple(_G["tolerance"])
    levs: tuple = tuple(_G["leverage"])
    golds: tuple = tuple(_G["gold"])

    @property
    def shape(self) -> tuple[int, ...]:
        return (len(self.signals), len(self.assets), len(self.kinds), len(self.lookbacks), len(self.tols), len(self.levs),
                len(self.golds))

    @property
    def n(self) -> int:
        return int(np.prod(self.shape))

    def table(self) -> pd.DataFrame:
        rows = itertools.product(self.signals, self.assets, self.kinds, self.lookbacks, self.tols, self.levs, self.golds)
        return pd.DataFrame(rows, columns=["signal", "asset", "kind", "n", "tol", "lev", "gold"])


FULL = Axes()
assert FULL.n == _G["cells"] == 5280 and FULL.n // len(FULL.assets) // len(FULL.signals) == _G["cells_per_pair"] == 1320
assert META["n_trials"] == FULL.n + 8 + 1 == 5289


def cell_index(axes: Axes, **cell) -> int:
    """Position of a cell (keys: signal, asset, kind, n, tol, lev, gold) in the grid order of `axes`."""
    i = (axes.signals.index(cell["signal"]), axes.assets.index(cell["asset"]), axes.kinds.index(cell["kind"]),
         axes.lookbacks.index(cell["n"]), int(np.argmin(np.abs(np.asarray(axes.tols) - cell["tol"]))),
         axes.levs.index(cell["lev"]), int(np.argmin(np.abs(np.asarray(axes.golds) - cell["gold"]))))
    if not (np.isclose(axes.tols[i[4]], cell["tol"]) and np.isclose(axes.golds[i[6]], cell["gold"])):
        raise ValueError(f"tolerance {cell['tol']} or gold {cell['gold']} is not on the grid {axes.tols} / {axes.golds}")
    return int(np.ravel_multi_index(i, axes.shape))


# ---- the window --------------------------------------------------------------------------------------

@dataclass
class Window:
    """`idx` is the full calendar of the frame, `i0` the position of the window's first day (the base day, return 0) and `T`
    its length."""
    idx: pd.DatetimeIndex
    i0: int
    T: int

    @property
    def dates(self) -> pd.DatetimeIndex:
        return self.idx[self.i0:self.i0 + self.T]


def make_window(frame: pd.DataFrame, start, end) -> Window:
    """The sessions of `frame` in [start, end]; the first one is the base day."""
    idx = frame.index
    sel = idx[(idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(end))]
    if len(sel) < 2:
        raise ValueError(f"the window {start} to {end} holds {len(sel)} sessions of the frame")
    return Window(idx, int(idx.get_loc(sel[0])), len(sel))


def daily_returns(frame: pd.DataFrame, col: str, w: Window) -> np.ndarray:
    """Daily simple returns of `col` over the window (the base day's is 0; a missing price carries the last one)."""
    r = frame[col].ffill().pct_change(fill_method=None).iloc[w.i0:w.i0 + w.T].to_numpy(float)
    r = np.nan_to_num(r)
    r[0] = 0.0
    return r


def first_session_with_history(series: pd.Series, n: int = 300):
    """The first session with `n` sessions of `series` behind it."""
    s = series.dropna()
    if len(s) <= n:
        raise ValueError(f"the series has {len(s)} sessions, fewer than the {n} needed behind the first one")
    return s.index[n]


# ---- the engine --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Spec:
    """How a position is priced. `drag` (a year, on the leveraged fund while on) and `gold_drag` (a year x gold share while out)
    are the post's fixed expense ratios; both 0 in the grid, whose funds carry their own fee. `delay`: 1 decides at the close of
    t, trades at the close of t + 1, earns from t + 2; 0 trades at the same close (the position of a session is the state of
    the previous close); 2 is one more session."""
    funds: dict = field(default_factory=lambda: dict(FUNDS))
    drag: float = 0.0
    gold_drag: float = 0.0
    cost: float = COST
    delay: int = 1
    gold: str = "GLDSIM"
    cash: str = "CASHX"


def block_states(px: pd.Series, kind: str, n: int, tols, full_index: pd.DatetimeIndex) -> np.ndarray:
    """T_full × len(tols) states (0/1) of the symmetric band on the signal's own history (off before it exists)."""
    s = px.dropna()
    out = band_grid(s, n, kind=kind, enters=tols, exits=tols)
    k = len(tols)
    diag = out.to_numpy()[:, [i * k + i for i in range(k)]]
    df = pd.DataFrame(diag, s.index)
    return df.reindex(full_index, fill_value=0).to_numpy(np.int8)


def source_rows(w: Window, delay: int) -> np.ndarray:
    """For each day of the window the row of the state matrix its position comes from."""
    rows = w.i0 + np.arange(w.T) - 1 - delay
    if rows[0] < 0:
        raise ValueError(f"the window starts on day {w.i0} of the calendar: it needs {delay + 1} sessions before it")
    return rows


def net_returns(pos: np.ndarray, r_on: np.ndarray, r_off: np.ndarray, cost: float, legs: float) -> np.ndarray:
    """Daily net returns (T × P) of 0/1 positions (T × P): `r_on` (T) where 1 and `r_off` (T) where 0, `cost` x `legs` per
    switch, on the value traded at the close of the day before the position changes; `legs` is 1 + the gold share (the fund
    and the gold sleeve change hands; the daily rebalance of gold against T-bills while out is free). The base day's return is
    0; an opening position pays the fund (1 side) or the gold sleeve (`legs` - 1 sides) on day 1."""
    pos = np.asarray(pos)
    gross = np.where(pos == 1, r_on[:, None], r_off[:, None])
    nxt = np.vstack([pos[1:], pos[-1:]])
    r = (1 + gross) * (1 - cost * legs * np.abs(nxt.astype(np.int8) - pos.astype(np.int8))) - 1
    r[0] = 0.0
    if len(r) > 1:
        r[1] = np.where(pos[1] == 1, (1 + r[1]) * (1 - cost) - 1, (1 + r[1]) * (1 - cost * (legs - 1)) - 1)
    return r


def metrics(r: np.ndarray, pos: np.ndarray, rc: np.ndarray, days: float) -> dict[str, np.ndarray]:
    """The metrics (METRICS) of the days in `r` (T × P): CAGR from the summed log returns over `days` calendar days, VOL the
    daily standard deviation x sqrt(252), S and SORTINO on the daily excess over `rc` x sqrt(252) (0 for a flat column), MDD the
    deepest daily drawdown, TPY the changes of position a year, ON the share of days on."""
    lg = np.log1p(r)
    ex = r - rc[:, None]
    years = days / 365.25
    cum = np.cumsum(lg, axis=0)
    mdd = np.expm1((cum - np.maximum(np.maximum.accumulate(cum, axis=0), 0)).min(axis=0))
    cagr = np.expm1(lg.sum(axis=0) / years)
    sd = ex.std(axis=0)
    down = np.sqrt((np.minimum(ex, 0) ** 2).mean(axis=0))
    mean = ex.mean(axis=0)
    sharpe = np.divide(mean, sd, out=np.zeros_like(sd), where=sd > 0) * np.sqrt(TRADING_DAYS)
    sortino = np.divide(mean, down, out=np.zeros_like(down), where=down > 0) * np.sqrt(TRADING_DAYS)
    calmar = np.divide(cagr, -mdd, out=np.full_like(cagr, np.nan), where=mdd < 0)
    tpy = np.abs(np.diff(pos.astype(np.int8), axis=0)).sum(axis=0) / years
    return {"CAGR": cagr, "VOL": r.std(axis=0) * np.sqrt(TRADING_DAYS), "S": sharpe, "SORTINO": sortino, "MDD": mdd,
            "CALMAR": calmar, "TPY": tpy, "ON": pos.mean(axis=0)}


def era_bounds(dates: pd.DatetimeIndex, split) -> list[tuple[int, int, float]]:
    """(from, to, calendar days) of the whole window, era 1 (before `split`) and era 2."""
    b = int(np.searchsorted(dates, pd.Timestamp(split)))
    if not 1 < b < len(dates) - 1:
        raise ValueError(f"the era split {split} leaves an era of fewer than 2 sessions in {dates[0]:%Y-%m-%d} to {dates[-1]:%Y-%m-%d}")
    spans = [(0, len(dates)), (0, b), (b, len(dates))]
    return [(a, z, float((dates[z - 1] - dates[a]).days)) for a, z in spans]


@dataclass
class GridResult:
    cells: pd.DataFrame          # one row per cell, the metrics of each era as `S_full`, `CAGR_e1`, ...
    returns: np.ndarray          # T × N float32 daily net returns, the cells in grid order
    dates: pd.DatetimeIndex
    rc: np.ndarray               # daily return of T-bills over the window
    pos: np.ndarray | None = None  # T × N int8, only with keep_pos


def run_grid(frame: pd.DataFrame, w: Window, axes: Axes = FULL, spec: Spec | None = None, *, split=None,
             keep_pos: bool = False) -> GridResult:
    """Every cell of `axes` over the window `w`. `frame` holds the signal series (full history), the on funds of `spec.funds`,
    gold and T-bills."""
    spec = spec or Spec()
    split = META["windows"]["eras"]["split"] if split is None else split
    T, shape = w.T, axes.shape
    S, A, K, L, Tl, V, Gd = shape
    dates = w.dates
    rc = daily_returns(frame, spec.cash, w)
    rg = daily_returns(frame, spec.gold, w)
    off = {g: g * rg + (1 - g) * rc - spec.gold_drag * g / TRADING_DAYS for g in axes.golds}
    on = {}
    for a, lev in itertools.product(axes.assets, axes.levs):
        r = daily_returns(frame, spec.funds[(a, lev)], w)
        on[(a, lev)] = (1 + r) * (1 - spec.drag / TRADING_DAYS) - 1
    rows = source_rows(w, spec.delay)
    eras = era_bounds(dates, split)
    R = np.empty((T, *shape), np.float32)
    P = np.empty((T, *shape), np.int8) if keep_pos else None
    out = {f"{m}_{e}": np.empty(shape, np.float32) for e in ERAS for m in METRICS}
    for si, sig in enumerate(axes.signals):
        for ki, kind in enumerate(axes.kinds):
            for li, n in enumerate(axes.lookbacks):
                state = block_states(frame[sig], kind, n, axes.tols, w.idx)
                pos = state[rows]                                              # T × Tl
                for ai, a in enumerate(axes.assets):
                    for vi, lev in enumerate(axes.levs):
                        for gi, g in enumerate(axes.golds):
                            r = net_returns(pos, on[(a, lev)], off[g], spec.cost, 1 + g)
                            R[:, si, ai, ki, li, :, vi, gi] = r
                            if P is not None:
                                P[:, si, ai, ki, li, :, vi, gi] = pos
                            for ei, (lo, hi, days) in zip(ERAS, eras):
                                m = metrics(r[lo:hi], pos[lo:hi], rc[lo:hi], days)
                                for name in METRICS:
                                    out[f"{name}_{ei}"][si, ai, ki, li, :, vi, gi] = m[name]
    cells = axes.table()
    for name, arr in out.items():
        cells[name] = arr.reshape(-1)
    pos_flat = None if P is None else P.reshape(T, -1)
    return GridResult(cells, R.reshape(T, -1), dates, rc, pos_flat)


def cell_run(frame: pd.DataFrame, w: Window, *, signal: str, asset: str, kind: str, n: int, tol: float, lev: int, gold: float,
             spec: Spec | None = None, **over) -> tuple[np.ndarray, np.ndarray]:
    """Position and net daily returns (both length T) of one cell, by the same function as the grid. `over` replaces fields
    of `spec` (`delay`, `cost`, `drag`...)."""
    spec = replace(spec or Spec(), **over)
    ax = Axes((signal,), (asset,), (kind,), (n,), (tol,), (lev,), (gold,))
    res = run_grid(frame, w, ax, spec, keep_pos=True)
    return res.pos[:, 0], res.returns[:, 0].astype(float)


def summarize(r: np.ndarray, pos: np.ndarray, rc: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    """The metrics of one return series over a window, plus the final wealth and the length in years."""
    m = metrics(r[:, None], pos[:, None], rc, float((dates[-1] - dates[0]).days))
    return {**{k: float(v[0]) for k, v in m.items()}, "final": float(np.prod(1 + r)),
            "years": float((dates[-1] - dates[0]).days / 365.25)}


def curve(r: np.ndarray, dates: pd.DatetimeIndex) -> pd.Series:
    """Equity (1.0 on the base day) of a daily return series."""
    return pd.Series(np.cumprod(1 + np.asarray(r, float)), dates)
