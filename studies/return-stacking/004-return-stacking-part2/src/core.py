"""Study return-stacking/004: the sleeve signal and its filters, the position and its cost, the daily target weights of a portfolio with a sleeve (and
its risk-off variants), the rolling-window statistics, the neighbourhood of a grid, the beat-and-fell-less lens, the trend leg, and the
fund series of the leveraged satellites. The fund series of the stacked portfolios (study static-leverage/003, which imports return-stacking/000, static-leverage/002 and static-leverage/000) is loaded
from its file, not copied; the signals come from `oq_tools.signals`.

Everything takes plain series or the `load_prices` frame, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core import sim
from oq_tools.signals.composite import vote
from oq_tools.signals.trend import ma_signal

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
ER = META["costs"]["er"]                                  # % a year, registered before the run
INITIAL = 10_000.0
BASE = {"RSST": 0.40, "GDE": 0.40}                        # the core every sleeve sits beside
SLEEVE_WEIGHT = META["sleeve_rule"]["weight"]
SIGNALS = {k: (v["kind"], v["n"], v["band"]) for k, v in META["signals"].items() if isinstance(v, dict) and "kind" in v}
_GRID = META["signals"]["grid"]
SIGNAL_GRID = [(k, n, b) for k in _GRID["kinds"] for n in _GRID["lookbacks"] for b in _GRID["bands"]]
TRIALS = {"step9": 1, "step11": 10, "step12": 4, "step14": 3, "step15_signals": 3, "step15_prorata": 4, "step16_grid": len(SIGNAL_GRID),
          "step16_filters_sleeve": 2, "step16_portfolio": 5, "final_rule": 2}


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_007():
    """Study static-leverage/003's core (the fund series of RSST, GDE, AVUV, SPMO and UPRO, the expense-ratio rules), under another module name."""
    return _load("core_007", STUDIES / "static-leverage/003-return-stacking-10626-mixes" / "src" / "core.py")


@cache
def load_007_relative():
    """Study static-leverage/003's lens relative to SPY (final wealth, worst point), under another module name."""
    return _load("relative_007", STUDIES / "static-leverage/003-return-stacking-10626-mixes" / "src" / "relative.py")


def load_003():
    return load_007().load_003()


# ---- the signal --------------------------------------------------------------------------------------

def sleeve_state(px: pd.Series, kind: str, n: int, band: float) -> pd.Series:
    """1 while the risk-on state holds: on above (1 + `band`) times the `n`-day average (`kind` "sma" or "ema"), off at or below (1 - `band`)
    times it, held in between, off in the warm-up (`oq_tools.signals.ma_signal`)."""
    return ma_signal(px, n, kind=kind, enter=band, exit=band)


def confirmed(px: pd.Series, n: int = 200, k: int = 3) -> pd.Series:
    """The plain SMA state that only switches after `k` closes in a row on the other side: on when the state was on in each of the last `k`
    sessions, off when it was off in each (`oq_tools.signals.vote` over the state and its lags)."""
    s = sleeve_state(px, "sma", n, 0.0)
    votes = pd.concat([s.shift(i) for i in range(k)], axis=1).fillna(0).astype(int)
    return vote(votes, k, k_exit=1)


def month_end_state(state: pd.Series) -> pd.Series:
    """The state read at the last session of each calendar month and held until the next one (off before the first)."""
    idx = state.index
    last = pd.Series(np.arange(len(idx)), idx).groupby(idx.to_period("M")).max().to_numpy()
    out = pd.Series(np.nan, idx)
    out.iloc[last] = state.iloc[last].astype(float)
    return out.ffill().fillna(0).astype(int)


def position(state: pd.Series, lag: int = 2) -> pd.Series:
    """The asset held on each day for the return: the signal of the close of t acts at the close of t+1, so the new asset earns from t+2
    (`lag` 2, the post's rule); `lag` 1 is a switch at the same close (optimistic), 3 one session later."""
    return state.shift(lag, fill_value=0).astype(int)


def sleeve_returns(on_r: pd.Series, off_r: pd.Series, pos: pd.Series, cost: float) -> pd.Series:
    """Daily returns of the sleeve alone: `on_r` while `pos` is 1, `off_r` while it is 0, `cost` on each of the two legs (2 x `cost`) on the
    day the position switches. The base day (a missing return) is 0."""
    r = on_r.where(pos == 1, off_r).fillna(0.0)
    switch = (pos != pos.shift(1, fill_value=0)).astype(float)
    return r - 2 * cost * switch


def switches_per_year(pos: pd.Series) -> float:
    """Changes of position a year over the span of `pos`."""
    years = (pos.index[-1] - pos.index[0]).days / 365.25
    return float((pos != pos.shift(1)).iloc[1:].sum() / years)


# ---- the target weights ------------------------------------------------------------------------------

def fixed_weights(index: pd.DatetimeIndex, weights: dict) -> pd.DataFrame:
    return pd.DataFrame({k: float(v) for k, v in weights.items()}, index)


def sleeve_weights(state: pd.Series, base: dict, weight: float, on: str, off: str | None, risk_off: str = "asset", lag: int = 1) -> pd.DataFrame:
    """Daily target weights of the portfolio `base` plus a sleeve of `weight`: the asset `on` while the state of `lag` sessions earlier is 1
    (`lag` 1: signal at the close of t, the weights of t+1, the trade at the close of t+1), the asset `off` while it is 0. `risk_off`
    "prorata" sends the sleeve to the assets of `base` in their own ratio instead of to `off`."""
    held = state.shift(lag, fill_value=0).astype(float)
    w = pd.DataFrame({k: pd.Series(float(v), state.index) for k, v in base.items()})
    w[on] = weight * held
    if risk_off == "prorata":
        total = sum(base.values())
        for k, v in base.items():
            w[k] = w[k] + weight * (1 - held) * v / total
    else:
        w[off] = weight * (1 - held)
    return w


# ---- the portfolio -----------------------------------------------------------------------------------

def month_end_positions(index: pd.DatetimeIndex) -> np.ndarray:
    """Positions of the base day and of the last session of each calendar month of `index`."""
    last = pd.Series(np.arange(len(index)), index).groupby(index.to_period("M")).max().to_numpy()
    return np.unique(np.r_[0, last])


def portfolio_curve(weights: pd.DataFrame, funds: pd.DataFrame, cost: float, *, tax: float = 0.0, freq: str = "M", d1: bool = False) -> pd.Series:
    """Equity of the target `weights` (daily) over the `funds` levels: traded at the close of each day the target moves (a switch day takes the
    whole portfolio to target) and at the close of the last session of each `freq` period ("Y", "M", "D"), `d1` one session later, `cost` per side on the
    traded value. With `tax` the account pays that share of each year's realised gain (average cost, on the first session of the next year,
    the final sale deferred): the `net` curve of the simulator."""
    cols = [c for c in weights.columns if (weights[c] != 0).any()]
    px = funds[cols]
    p3 = load_003()
    schedule = p3.period_ends(px.index, freq)
    if d1:
        schedule = p3.next_session(px.index, schedule)
    res = sim.simulate(weights[cols], px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, tax_rate=tax, initial=INITIAL)
    return (res.net if tax else res.gross).equity


# ---- rolling windows ---------------------------------------------------------------------------------

def window_stats(level: pd.Series, pos: np.ndarray, years: int) -> pd.DataFrame:
    """The windows of `years` entering at each month end (`pos`, positions into the daily `level`): the CAGR of the end levels and the maximum
    drawdown of the daily closes inside the window. Indexed by the start date, with the end date."""
    n = 12 * years
    count = len(pos) - n
    if count < 1:
        return pd.DataFrame(columns=["end", "cagr", "max_drawdown"])
    d = level.to_numpy(float)
    cagr = (d[pos[n:]] / d[pos[:count]]) ** (1 / years) - 1
    dd = np.empty(count)
    for i in range(count):
        x = d[pos[i]:pos[i + n] + 1]
        dd[i] = (x / np.maximum.accumulate(x)).min() - 1
    return pd.DataFrame({"end": level.index[pos[n:]], "cagr": cagr, "max_drawdown": dd}, level.index[pos[:count]])


def mean_window_cagr(level: pd.Series, pos: np.ndarray, years: int) -> float:
    """The mean CAGR over the windows of `years` entering at each month end (NaN when no window fits)."""
    n = 12 * years
    if len(pos) <= n:
        return float("nan")
    d = level.to_numpy(float)
    return float(((d[pos[n:]] / d[pos[:len(pos) - n]]) ** (1 / years) - 1).mean())


def beat_and_fell_less(mix: dict, spy: dict, weights: dict, *, margin: float = 0.0, start=None) -> dict:
    """The weighted share of windows in which the mix both ends ahead of SPY (CAGR above) and falls less: its maximum drawdown inside the
    window is shallower than SPY's by more than `margin` (a fraction). `mix` and `spy` map each horizon (years) to `window_stats`; `weights`
    maps each horizon to its weight (its length); `start` keeps the windows entering on or after that date."""
    by, n = {}, {}
    for h in weights:
        m, s = mix[h], spy[h]
        if not m.index.equals(s.index):
            raise ValueError(f"the windows of {h} years do not share their entries: align the mix and SPY first")
        keep = np.ones(len(m), bool) if start is None else m.index >= pd.Timestamp(start)
        ok = (m["cagr"].to_numpy(float) > s["cagr"].to_numpy(float)) & (m["max_drawdown"].to_numpy(float) > s["max_drawdown"].to_numpy(float) + margin)
        n[h] = int(keep.sum())
        by[h] = float(ok[keep].mean()) if n[h] else float("nan")
    w = {h: weights[h] for h in weights if n[h]}
    share = sum(w[h] * by[h] for h in w) / sum(w.values()) if w else float("nan")
    return {"share": float(share), "by_horizon": by, "n": n}


# ---- the grid ----------------------------------------------------------------------------------------

def neighborhood(grid: pd.DataFrame) -> pd.DataFrame:
    """The mean of each cell with its adjacent cells (one row and one column either way, diagonals included; fewer at the edges)."""
    a = grid.to_numpy(float)
    out = np.empty_like(a)
    for i in range(a.shape[0]):
        for j in range(a.shape[1]):
            out[i, j] = a[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2].mean()
    return pd.DataFrame(out, grid.index, grid.columns)


# ---- the trend leg -----------------------------------------------------------------------------------

def trend_leg(fund: pd.Series, spy: pd.Series, cash: pd.Series) -> pd.Series:
    """Daily returns of the trend leg of a fund that stacks the S&P 500 and a trend program: r(fund) - r(SPY) + r(cash)."""
    return fund - spy + cash


def weekly_correlation(a: pd.Series, b: pd.Series) -> float:
    """Correlation of the weekly (Friday) compounded returns of two daily return series on their common sessions."""
    d = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    w = (1 + d).resample("W-FRI").prod() - 1
    return float(w["a"].corr(w["b"]))


# ---- the fund series ---------------------------------------------------------------------------------

EXTRA = {"TQQQ": "TQQQSIM", "TECL": "TECLSIM", "IEF": "IEFSIM"}


def extra_er_rules(px: pd.DataFrame) -> dict:
    """Study static-leverage/002's expense-ratio rule for the funds added here (TQQQ, TECL, IEF), on their simulated series."""
    s5 = load_007().load_005()
    return {f: s5.er_rule(px[f].dropna(), px[s].dropna(), ER[f]) for f, s in EXTRA.items()}


def build_funds(px: pd.DataFrame, mom: pd.Series, er_pre: dict, spmo_fit: dict | None = None, spmo_alpha: bool = True) -> pd.DataFrame:
    """Study static-leverage/003's eleven fund series plus TQQQ, TECL and IEF (each real fund from its launch on its simulated series less the expense ratio
    `er_pre[fund]` before it) and the 1x indices QQQ (QQQSIM) and XLK (XLKSIM), on the sessions study static-leverage/003's funds share (1 on the first)."""
    c7, p3 = load_007(), load_003()
    base = c7.build_funds(px, mom, er_pre, spmo_fit, spmo_alpha)
    idx = base.index
    extra = {f: p3.splice(px[f].dropna(), p3.less_er(px[s].dropna().pct_change(), er_pre.get(f, 0.0) / 100)) for f, s in EXTRA.items()}
    extra["QQQ"], extra["XLK"] = px["QQQSIM"].dropna(), px["XLKSIM"].dropna()
    for f, s in extra.items():
        s = s.reindex(idx).ffill()
        base[f] = s / s.iloc[0]
    if base.isna().any().any():
        raise ValueError(f"the funds have gaps: {base.isna().sum()[base.isna().sum() > 0].to_dict()}")
    return base


def long_frame(px: pd.DataFrame, upro_er: bool = True, start: str | None = None) -> pd.DataFrame:
    """The long history of the sleeve alone, daily levels: SPY (SPYSIM), CASH (CASHX), UPRO (the real fund on UPROSIM less its expense ratio
    before launch; `upro_er` False keeps UPROSIM as it is, the post's 3x simulation) and IEF (the real fund on IEFSIM less its ratio; NaN
    before 1962), from `start` (the first session on or after it) to the last common session."""
    p3 = load_003()
    sim_upro = px["UPROSIM"].dropna()
    upro = p3.splice(px["UPRO"].dropna(), p3.less_er(sim_upro.pct_change(), ER["UPRO"] / 100)) if upro_er else sim_upro
    ief = p3.splice(px["IEF"].dropna(), p3.less_er(px["IEFSIM"].dropna().pct_change(), ER["IEF"] / 100))
    f = pd.DataFrame({"SPY": px["SPYSIM"], "CASH": px["CASHX"], "UPRO": upro, "IEF": ief}).sort_index()
    f = f.loc[:, :].dropna(subset=["SPY", "CASH", "UPRO"])
    return f if start is None else f.loc[f.index >= pd.Timestamp(start)]


def n_trials() -> int:
    return int(sum(TRIALS.values()))
