"""Study portfolio/001: the rules of F5 (35 RSST / 30 GDE / 20 SPMO / 15 AVUV, fixed weights, rebalanced yearly) against CART-UPRO (40 RSST / 40 GDE / a 20% SMA200 +-2% slice,
UPRO / IEF, rebalanced monthly), the weight simplex, the RSST / GDE grid and the legacy's A / B / C verdict. Study return-stacking/004's code (the signal, the position, the target weights of a
slice, the portfolio curve, the rolling windows) and study portfolio/000's (the one bar, `cited`) are loaded from their files, never copied and never edited; the signals come from
`oq_tools.signals`.

What lives here is new and small: the simplex and its vectorised before-tax curves (exact against the simulator), the RSST discount, the secondary criterion and the A / B / C
verdict, the annual re-optimisation, the paired bootstrap of many cells at once and the Spearman monotonicity.

Everything takes plain arrays or series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from functools import cache
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.validation.bootstrap import stationary_indices

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
LEGS = ("RSST", "GDE", "SPMO", "AVUV")
INITIAL = 10_000.0


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_015():
    """Study portfolio/000's core (the one bar, `cited`, the information ratio, `levels`), under another module name; it also loads study return-stacking/004's code."""
    return _load("core_015", STUDIES / "portfolio/000-return-stacking-final-portfolio" / "src" / "core.py")


def load_013():
    """Study return-stacking/004's core (the signal, the position, the target weights of a slice, the portfolio curve, the windows)."""
    return load_015().load_013()


def load_run_013():
    """Study return-stacking/004's run (`Setup`, `head`, `cagr_bootstrap`, `lens`, `build`)."""
    return load_015().load_run_013()


def verdict(p: float, mdd_c: float, mdd_a: float) -> str:
    """The one bar of study portfolio/000 (the rule registered in this study's meta.yaml, unchanged), for growth decisions: "holds", "tie" or "undoes"."""
    return load_015().verdict(p, mdd_c, mdd_a, "growth")


# ---- the weights -------------------------------------------------------------------------------------

def simplex(step: float = 0.05, legs: int = len(LEGS)) -> np.ndarray:
    """Every weight vector of `legs` legs from 0 to 1 in steps of `step` that sums to 1: C(1 / step + legs - 1, legs - 1) rows (1,771 for 5% and four legs), in lexicographic order."""
    units = round(1 / step)
    if abs(units * step - 1) > 1e-9:
        raise ValueError(f"the step must divide 1, got {step}")
    rows = [c + (units - sum(c),) for c in product(range(units + 1), repeat=legs - 1) if sum(c) <= units]
    return np.array(rows, dtype=float) / units


def cell_index(grid: np.ndarray, weights: tuple[float, ...]) -> int:
    """The row of `grid` that holds `weights` (to 1e-9); raises when the vector is not a cell."""
    hit = np.flatnonzero(np.abs(grid - np.asarray(weights, dtype=float)).max(axis=1) < 1e-9)
    if hit.size != 1:
        raise ValueError(f"{weights} is not a cell of the grid ({hit.size} matches)")
    return int(hit[0])


def cart_grid(rsst_from: int = 0, rsst_to: int = 80, step: int = 5, total: int = 80) -> list[tuple[float, float]]:
    """The RSST / GDE splits of the 80% that is not the slice, as fractions: RSST from `rsst_from` to `rsst_to` points, GDE the rest (17 cells for 0 to 80 in steps of 5)."""
    return [(r / 100, (total - r) / 100) for r in range(rsst_from, rsst_to + 1, step)]


def slice_weights(state: pd.Series, base: dict, weight: float, on: str, off: str, lag: int = 1) -> pd.DataFrame:
    """Daily target weights of `base` plus a slice of `weight`: `on` while the state of `lag` sessions earlier is 1, `off` while it is 0 (study return-stacking/004's `sleeve_weights`)."""
    return load_013().sleeve_weights(state, base, weight, on, off, "asset", lag)


def cart_weights(state: pd.Series, rsst: float, gde: float, lag: int = 1) -> pd.DataFrame:
    """The target weights of CART-UPRO: `rsst` RSST and `gde` GDE, plus the 20% slice (UPRO while the signal is on, IEF while it is off)."""
    return slice_weights(state, {"RSST": rsst, "GDE": gde}, 0.20, "UPRO", "IEF", lag)


def f4_prot_weights(state: pd.Series, lag: int = 1) -> pd.DataFrame:
    """The legacy's protection of F4 (30 RSST / 30 GDE / 25 SPMO / 15 AVUV): the 25% of SPMO is held as IEF while the signal is off."""
    return slice_weights(state, {"RSST": 0.30, "GDE": 0.30, "AVUV": 0.15}, 0.25, "SPMO", "IEF", lag)


def fixed_weights(index: pd.DatetimeIndex, legs: tuple[str, ...], w: np.ndarray) -> pd.DataFrame:
    """Constant daily target weights of one cell of a grid."""
    return load_013().fixed_weights(index, {k: float(v) for k, v in zip(legs, w)})


# ---- the vectorised before-tax curves ----------------------------------------------------------------

def fixed_curves_vectorised(levels: np.ndarray, W: np.ndarray, rebal_pos: np.ndarray, cost: float, initial: float = INITIAL) -> np.ndarray:
    """Equity (cells x sessions) of the fixed target weights `W` (cells x legs) over the fund `levels` (sessions x legs): bought at the close of the first session and taken back to
    target at the close of each session of `rebal_pos`, `cost` per side on the traded value, no tax. It is the simulator's own arithmetic (study return-stacking/004's `portfolio_curve` with
    `tax` 0: the room for the fees in the target value, a sell before a buy, the cash left by the fees stays in cash), run for every cell at once: between two rebalances every holding
    is a fixed number of shares, so the equity is the cash plus the shares times the levels."""
    levels = np.asarray(levels, dtype=float)
    W = np.asarray(W, dtype=float)
    n_cells, n_days = W.shape[0], levels.shape[0]
    sh = np.zeros_like(W)
    cash = np.full(n_cells, float(initial))
    eq = np.empty((n_cells, n_days))
    marks = sorted({0, *(int(p) for p in rebal_pos if 0 < p < n_days)})

    def rebalance(px: np.ndarray) -> None:
        nonlocal sh, cash
        val = sh * px
        total = cash + val.sum(axis=1)
        tv = W * total[:, None]
        tv = W * (total - np.abs(tv - val).sum(axis=1) * cost)[:, None]
        delta = tv - val
        sell = np.where(delta < -1e-8, np.minimum(sh, -delta / px), 0.0)
        cash = cash + (sell * px).sum(axis=1) * (1 - cost)
        sh = sh - sell
        buy = np.where(delta > 1e-8, delta / px, 0.0)
        cash = cash - (buy * px).sum(axis=1) * (1 + cost)
        sh = sh + buy

    for a, b in zip(marks, [*marks[1:], n_days]):
        rebalance(levels[a])
        eq[:, a:b] = cash[:, None] + sh @ levels[a:b].T
    return eq


def monthly_returns(levels: np.ndarray, pos: np.ndarray) -> np.ndarray:
    """Simple monthly returns (cells x months) of the daily `levels` (cells x sessions) read at the positions `pos` (the base day and each month end)."""
    x = np.asarray(levels, dtype=float)[..., pos]
    return x[..., 1:] / x[..., :-1] - 1


def cell_stats(levels: np.ndarray, cash: np.ndarray, pos: np.ndarray, days: float) -> dict[str, np.ndarray]:
    """Per cell: the CAGR over `days` calendar days, the maximum drawdown of the daily closes and the post's Sharpe (monthly returns less the T-bill's, times the square root of 12)."""
    lv = np.asarray(levels, dtype=float)
    cagr = (lv[:, -1] / lv[:, 0]) ** (365.25 / days) - 1
    mdd = np.array([(row / np.maximum.accumulate(row)).min() - 1 for row in lv])
    ex = monthly_returns(lv, pos) - monthly_returns(np.asarray(cash, dtype=float)[None, :], pos)
    return {"cagr": cagr, "max_drawdown": mdd, "sharpe": sharpe_of(ex)}


def sharpe_of(excess: np.ndarray) -> np.ndarray:
    """Annualised Sharpe of monthly excess returns (rows are cells, the last axis is the months): mean over the sample standard deviation, times the square root of 12; 0 where flat."""
    x = np.asarray(excess, dtype=float)
    sd = x.std(axis=-1, ddof=1)
    return np.divide(x.mean(axis=-1), sd, out=np.zeros_like(sd), where=sd > 1e-12) * math.sqrt(12)


# ---- the RSST discount and the long trend leg --------------------------------------------------------

def rsst_discount(r: pd.Series, pp: float) -> pd.Series:
    """Daily returns of a series that gives up `pp` points a year: (1 + r) x exp(-pp / 100 / 252) - 1, so that over 252 sessions the level ratio is exactly exp(-pp / 100)."""
    return (1 + r) * math.exp(-pp / 100 / TRADING_DAYS) - 1


def discount_level(level: pd.Series, pp: float) -> pd.Series:
    """The level series of `level` with `pp` points a year taken off (0 returns it as it is), from the same first value."""
    if pp == 0:
        return level
    r = rsst_discount(level.pct_change().iloc[1:], pp)
    return pd.concat([level.iloc[:1], level.iloc[0] * (1 + r).cumprod()])


def long_rsst(spy: pd.Series, kmlm: pd.Series, cash: pd.Series) -> pd.Series:
    """Daily returns of the trend leg before RSSTSIM exists: SPY + managed futures - cash (100 / 100 / -100)."""
    return spy + kmlm - cash


# ---- the secondary criterion and the A / B / C verdict ----------------------------------------------

def excess_ci(a: pd.Series, b: pd.Series, *, block: int = 63, resamples: int = 5000, seed: int = 7, level: float = 0.90) -> dict:
    """Annualised excess of the level series `a` over `b`, expm1(252 x the mean of the daily difference of log returns), and the stationary-bootstrap interval of `level` (mean block
    `block` sessions, `resamples` paths, a seed): `low` and `high` are the percentiles (1 - level) / 2 and (1 + level) / 2; the criterion passes when `low` is above zero."""
    d = (np.log(a).diff() - np.log(b).diff()).dropna().to_numpy(float)
    rng = np.random.default_rng(seed)
    means = np.empty(resamples)
    for i in range(resamples):                      # one path at a time: 5,000 x 6,700 indices at once would be hundreds of megabytes
        means[i] = d[stationary_indices(len(d), len(d), block, rng)].mean()
    boot = np.expm1(TRADING_DAYS * means)
    lo, hi = np.percentile(boot, [100 * (1 - level) / 2, 100 * (1 + level) / 2])
    return {"excess": float(np.expm1(TRADING_DAYS * d.mean())), "low": float(lo), "high": float(hi), "passes": bool(lo > 0), "n": int(resamples), "block": int(block), "seed": int(seed)}


def abc_verdict(gates_pass: bool, secondary: dict[str, bool]) -> str:
    """The legacy's verdict: "A" when the required gates pass; "B" when they fail and the secondary criterion holds in every rebuilt window; "C" otherwise."""
    if not secondary:
        raise ValueError("the verdict needs the secondary criterion of at least one window")
    if gates_pass:
        return "A"
    return "B" if all(secondary.values()) else "C"


# ---- the bootstrap of many cells at once -------------------------------------------------------------

def path_indices(n: int, paths: int, mean_block: float, seed: int) -> np.ndarray:
    """`paths` stationary-bootstrap index vectors of length `n` (months), drawn one after the other from one generator: the same draws as study return-stacking/004's `cagr_bootstrap` for the same seed."""
    rng = np.random.default_rng(seed)
    return np.stack([stationary_indices(n, n, mean_block, rng) for _ in range(paths)])


def path_cagr(r: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """Annualised growth (12 months) of each bootstrap path of the monthly returns `r` (months x cells, or months): paths x cells."""
    x = np.log1p(np.asarray(r, dtype=float))[idx]
    return np.exp(x.sum(axis=1) * 12 / idx.shape[1]) - 1


def path_sharpe(excess: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """Annualised Sharpe of each bootstrap path of the monthly excess returns (months x cells, or months): paths x cells."""
    y = np.asarray(excess, dtype=float)[idx]
    sd = y.std(axis=1, ddof=1)
    return np.divide(y.mean(axis=1), sd, out=np.zeros_like(sd), where=sd > 1e-12) * math.sqrt(12)


def p_better(stat_cells: np.ndarray, stat_ref: np.ndarray) -> np.ndarray:
    """Share of paths in which each cell's statistic is above the reference's: `stat_cells` paths x cells, `stat_ref` paths."""
    return (stat_cells > np.asarray(stat_ref)[:, None]).mean(axis=0)


def path_max_drawdown(r: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """Maximum drawdown of each bootstrap path of the monthly returns `r` (months), the path starting at 1: a vector of paths (negative fractions)."""
    lv = np.cumprod(1 + np.asarray(r, dtype=float)[idx], axis=1)
    lv = np.concatenate([np.ones((lv.shape[0], 1)), lv], axis=1)
    return (lv / np.maximum.accumulate(lv, axis=1)).min(axis=1) - 1


def drawdown_cut(r_c: np.ndarray, r_a: np.ndarray, idx: np.ndarray, points: float) -> dict:
    """The chance, over the same paths, that C's maximum drawdown is at least `points` (a fraction) shallower than A's, and the median cut."""
    cut = path_max_drawdown(r_c, idx) - path_max_drawdown(r_a, idx)
    return {"p": float((cut >= points - 1e-12).mean()), "median_cut": float(np.median(cut))}


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Spearman rank correlation of two equal-length vectors (ties get the average rank)."""
    return float(pd.Series(np.asarray(x, dtype=float)).corr(pd.Series(np.asarray(y, dtype=float)), method="spearman"))


# ---- re-optimising every year ------------------------------------------------------------------------

def walk_forward_picks(excess: np.ndarray, month_ends: pd.DatetimeIndex, min_months: int = 60) -> list[tuple[pd.Timestamp, int]]:
    """For each December month end with at least `min_months` months of history, the cell (a column of `excess`, months x cells, monthly returns in excess of T-bills) with the best
    Sharpe over every month up to and including that December: (the month end, the column). The cell is held from that close until the next December's."""
    picks = []
    for i, d in enumerate(month_ends):
        if d.month != 12 or i + 1 < min_months:
            continue
        s = sharpe_of(excess[: i + 1].T)
        picks.append((d, int(np.argmax(s))))
    return picks


def track_weights(index: pd.DatetimeIndex, picks: list[tuple[pd.Timestamp, int]], grid: np.ndarray, legs: tuple[str, ...]) -> pd.DataFrame:
    """Daily target weights of the re-optimised track on `index` (which starts on the first pick's date): the cell of each pick from that session until the next pick's."""
    w = pd.DataFrame(np.nan, index, list(legs))
    for d, c in picks:
        w.loc[d] = grid[c]
    return w.ffill().dropna()
