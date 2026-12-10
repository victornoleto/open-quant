"""Study trend-sleeve/008: what the study decides on top of `oq_tools` and `grid.py`. The post #83 score rebuilt (rolling windows of whole
calendar years, differences against buy-and-hold, winsorised, weighted by length), the Spearman checks of the "ranking until 2010",
the era and neighbour measures, and the legacy's EQ5 portfolio (five legs, each switched by its own average) run through the
share simulator with the 15% tax.

Everything takes plain arrays or the `load_prices` frame, so the tests run on synthetic prices.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

import grid as G
from oq_tools.core import sim
from oq_tools.signals.trend import ma_signal

SCORE = G.META["post_score"]
LENGTHS = (5, 10, 15, 20, 25, 30)
WEIGHTS = {"CALMAR": 0.5, "SORTINO": 0.35, "S": 0.15}   # post #83: 0.5 Calmar, 0.35 Sortino, 0.15 Sharpe
EQ = G.META["eq5"]
# YAML 1.1 reads the key `on` as the boolean True: put it back so a leg is {signal, kind, n, on, on_2x}
# (and `off` as False)
EQ = {**{{True: "on", False: "off"}.get(k, k): v for k, v in EQ.items()},
      "legs": {k: {{True: "on"}.get(a, a): b for a, b in v.items()} for k, v in EQ["legs"].items()}}


# ---- the post's rolling score -------------------------------------------------------------------------

def last_full_year(dates: pd.DatetimeIndex) -> int:
    """The last calendar year the window covers to its end (the year before, when the data stops before late December)."""
    d = dates[-1]
    return int(d.year if (d.month == 12 and d.day >= 24) else d.year - 1)


def window_bounds(dates: pd.DatetimeIndex, lengths=LENGTHS) -> list[tuple[int, int, int, int]]:
    """(length in years, first year, from row, to row exclusive) of every window of whole calendar years: one starting on each
    January from the first full year of the data, ending by the last full year."""
    years = dates.year.to_numpy()
    first = int(years[0]) if dates[0].month == 1 and dates[0].day <= 7 else int(years[0]) + 1
    last = last_full_year(dates)
    out = []
    for length in lengths:
        for y in range(first, last - length + 2):
            a = int(np.searchsorted(years, y, side="left"))
            z = int(np.searchsorted(years, y + length - 1, side="right"))
            out.append((length, y, a, z))
    return out


def _winsorize(d: np.ndarray, axis: int) -> np.ndarray:
    lo, hi = np.nanpercentile(d, [5, 95], axis=axis, keepdims=True)
    return np.clip(d, lo, hi)


def rolling_diffs(R: np.ndarray, bh: np.ndarray, rc: np.ndarray, dates: pd.DatetimeIndex, lengths=LENGTHS) -> list[dict]:
    """Per window: the difference of Calmar, Sortino and Sharpe (excess over T-bills) between every column of `R` (T × N) and the
    buy-and-hold return series `bh`, `d` (N × 3, WEIGHTS order). The window's first return is part of it."""
    out = []
    dummy = np.zeros((2, R.shape[1] + 1), np.int8)
    for length, y, a, z in window_bounds(dates, lengths):
        r = np.concatenate([R[a:z].astype(float), bh[a:z, None]], axis=1)
        m = G.metrics(r, dummy, rc[a:z], float((dates[z - 1] - dates[a]).days))
        d = np.stack([m[k][:-1] - m[k][-1] for k in WEIGHTS], axis=1)
        out.append({"length": length, "start": y, "end": y + length - 1, "d": d})
    return out


def score(diffs: list[dict], *, keep=lambda rec: True, winsor: str = "cells") -> np.ndarray:
    """The post's final score of every column: per window the differences are winsorised at the 5th and 95th percentile (`cells`:
    across the columns of the window, the registered choice; `windows`: across the windows of the length, per column), averaged
    within each window length, combined 0.5 / 0.35 / 0.15, and the lengths averaged weighted by their years."""
    if winsor not in ("cells", "windows"):
        raise ValueError(f"winsor must be 'cells' or 'windows': got {winsor!r}")
    num, den = 0.0, 0.0
    for length in sorted({r["length"] for r in diffs}):
        recs = [r for r in diffs if r["length"] == length and keep(r)]
        if not recs:
            continue
        stack = np.stack([r["d"] for r in recs])                                   # windows × N × 3
        stack = _winsorize(stack, 1) if winsor == "cells" else _winsorize(stack, 0)
        mean = np.nanmean(stack, axis=0)                                          # N × 3
        s = sum(w * mean[:, i] for i, w in enumerate(WEIGHTS.values()))
        num = num + length * s
        den += length
    if den == 0:
        raise ValueError("no window is kept: the score has nothing to average")
    return num / den


def spearman(a, b) -> float:
    """Spearman rank correlation (average ranks for ties); NaN pairs are dropped."""
    s = pd.DataFrame({"a": np.asarray(a, float), "b": np.asarray(b, float)}).dropna()
    if len(s) < 3:
        raise ValueError("Spearman needs at least 3 pairs")
    return float(np.corrcoef(s["a"].rank().to_numpy(), s["b"].rank().to_numpy())[0, 1])


def rank_of(values: np.ndarray, index: int) -> int:
    """1-based rank of `values[index]` (largest first; ties share the better rank)."""
    return int((values > values[index]).sum() + 1)


# ---- neighbours ---------------------------------------------------------------------------------------

def neighbours(axes: G.Axes, cell: dict) -> list[int]:
    """The cells one step away in lookback and in tolerance (same signal, asset, average, leverage and gold), at most 8."""
    i_n, i_t = axes.lookbacks.index(cell["n"]), int(np.argmin(np.abs(np.asarray(axes.tols) - cell["tol"])))
    out = []
    for dn in (-1, 0, 1):
        for dt in (-1, 0, 1):
            if (dn, dt) == (0, 0) or not (0 <= i_n + dn < len(axes.lookbacks) and 0 <= i_t + dt < len(axes.tols)):
                continue
            out.append(G.cell_index(axes, **{**cell, "n": axes.lookbacks[i_n + dn], "tol": axes.tols[i_t + dt]}))
    return out


# ---- the EQ5 portfolio --------------------------------------------------------------------------------

@dataclass(frozen=True)
class EqVariant:
    name: str
    legs: tuple          # leg names (keys of meta eq5.legs)
    lev: int             # 3 or 2: the on fund of the leg


def eq_variants() -> dict[str, EqVariant]:
    legs = tuple(EQ["legs"])
    out = {"EQ5_3x": EqVariant("EQ5_3x", legs, 3), "EQ5_2x": EqVariant("EQ5_2x", legs, 2),
           "EQ4_3x": EqVariant("EQ4_3x", tuple(x for x in legs if x != "QQQ"), 3)}
    out.update({f"{leg} leg": EqVariant(f"{leg} leg", (leg,), 3) for leg in legs})
    return out


def leg_position(frame: pd.DataFrame, leg: str, w: G.Window, delay: int = 1) -> np.ndarray:
    """Position (T, 0/1) of a leg: the state of its plain average (no tolerance), on the signal's own history, read `delay` + 1
    sessions back like the grid."""
    spec = EQ["legs"][leg]
    s = frame[spec["signal"]].dropna()
    state = ma_signal(s, int(spec["n"]), kind=spec["kind"]).reindex(w.idx, fill_value=0).to_numpy(np.int8)
    return state[G.source_rows(w, delay)]


def month_ends(dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The last session of each calendar month of the window, but the last one of the window."""
    key = dates.year * 12 + dates.month
    last = np.r_[np.flatnonzero(np.diff(key)), len(dates) - 1]
    return dates[last[:-1]]


def eq_weights(frame: pd.DataFrame, w: G.Window, v: EqVariant, delay: int = 1) -> pd.DataFrame:
    """Target weights (window × funds), decided at each close for the next session: 1 / number of legs on the on fund of a leg
    where its average is on, on its off fund where it is off."""
    share = 1.0 / len(v.legs)
    cols: dict[str, np.ndarray] = {}
    for leg in v.legs:
        pos = leg_position(frame, leg, w, delay)
        nxt = np.r_[pos[1:], pos[-1]].astype(float)          # decided at this close, held through the next session
        spec = EQ["legs"][leg]
        on = spec["on"] if v.lev == 3 else spec["on_2x"]
        off = EQ["off"][leg]
        cols[on] = cols.get(on, 0.0) + nxt * share
        cols[off] = cols.get(off, 0.0) + (1 - nxt) * share
    return pd.DataFrame(cols, w.dates)


def eq_run(frame: pd.DataFrame, w: G.Window, v: EqVariant, *, cost: float = G.COST, tax_rate: float = 0.0,
           delay: int = 1) -> sim.SimResult:
    """The variant through the share simulator: trades at the close, on every change of target and on the last session of each
    month (the monthly rebalance to equal weights); average cost, the tax on the first session of the next year."""
    wts = eq_weights(frame, w, v, delay)
    px = frame[list(wts.columns)].loc[w.dates]
    return sim.simulate(wts, px, px, exec="close", cost=cost, min_change=0.0, tax_rate=tax_rate,
                        schedule=month_ends(w.dates))


def eq_cagr(equity: pd.Series) -> float:
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    return float((equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1)


def eq_summary(res: sim.SimResult, rc: pd.Series | None = None) -> dict:
    """CAGR, drawdown and Sharpe before and after tax, and the CAGR of the liquidation value."""
    from oq_tools.validation.sharpe import sharpe

    g, n = res.gross.equity, res.net.equity
    years = (g.index[-1] - g.index[0]).days / 365.25
    return {"cagr_gross": eq_cagr(g), "cagr_net": eq_cagr(n), "mdd_gross": float((g / g.cummax() - 1).min()),
            "mdd_net": float((n / n.cummax() - 1).min()), "sharpe_gross": sharpe(g.pct_change().dropna()),
            "sharpe_net": sharpe(n.pct_change().dropna()),
            "liquidation_cagr": float((res.net.liquidation_after_tax / n.iloc[0]) ** (1 / years) - 1),
            "final_gross": float(g.iloc[-1] / g.iloc[0]), "final_net": float(n.iloc[-1] / n.iloc[0])}
