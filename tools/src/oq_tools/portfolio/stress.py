"""Portfolio stress by joint stationary bootstrap: fixed weights or allocators refitted inside every path.

Why this and not `oq_tools.retirement.montecarlo`: that simulator draws blocks of uniform length and cannot refit an
allocator on the path it is walking. Here the blocks are Politis–Romano (geometric length, the same indices for
every column, so the correlation inside a block survives), drawn by `validation.bootstrap.stationary_indices`, and a
target can be a weight dict or an `optimization.allocators` function that is called on the trailing `lookback` rows of
the path at each rebalance.

Paths are independent and seeded by `SeedSequence(seed).spawn(n_paths)[i]`, so path `i` is the same whatever subset
of paths is asked for. The engine is serial; the caller parallelises by handing out ranges (`paths=range(a, b)`).
Every target of one call walks the same paths, which pairs the comparison between targets.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Callable

import numpy as np
import pandas as pd

from oq_tools.validation.bootstrap import stationary_indices

Allocator = Callable[[pd.DataFrame], pd.Series]
Target = Mapping[str, float] | Allocator
PERIODS = 252
_FLAT = 1e-12  # a daily standard deviation below this is a flat curve, not a Sharpe of 1e14


def _check_panel(r: pd.DataFrame, lookback: int, cost: float) -> None:
    if not np.isfinite(r.to_numpy(float)).all():
        raise ValueError("stress: the panel holds NaN or inf; cut it to the sessions every column has")
    if cost < 0:
        raise ValueError(f"stress: cost must be >= 0, got {cost}")
    if lookback < 2:
        raise ValueError(f"stress: lookback must be >= 2 rows, got {lookback}")


def _fixed(r: pd.DataFrame, target: Mapping[str, float]) -> np.ndarray:
    w = pd.Series(target, dtype=float)
    if set(w.index) != set(r.columns):
        raise ValueError(f"stress: weight columns {sorted(w.index)} differ from panel columns {sorted(r.columns)}")
    if (w < 0).any() or abs(w.sum() - 1) > 1e-8:
        raise ValueError(f"stress: weights must be >= 0 and sum to 1 (they sum to {w.sum():.6f})")
    return w.reindex(r.columns).to_numpy()


def _ends(index: pd.DatetimeIndex, rebalance: str, offset: int) -> np.ndarray:
    """Positions of the rebalance sessions: the last session of each `rebalance` period, `offset` sessions later."""
    last = index.to_series().resample(rebalance).last().dropna()
    ends = index.get_indexer(last) + offset
    return ends[ends < len(index)]


def _walk(R: np.ndarray, cols: pd.Index, ends: np.ndarray, target: np.ndarray | Allocator, lookback: int,
          cost: float) -> tuple[np.ndarray, np.ndarray]:
    """Daily NAV (the initial 1 not included) and the target weights of each rebalance of one path.

    Starts invested at the target (equal weight for an allocator, no entry cost); between rebalances the weights
    drift; at the close of each rebalance session it trades back to the target and pays `cost` per side on the
    turnover. An allocator sees the `lookback` rows up to that close, inclusive; before it has that many, equal weight.
    """
    fixed = None if callable(target) else target
    ew = np.full(R.shape[1], 1 / R.shape[1])
    w = ew if fixed is None else fixed
    nav = np.empty(len(R))
    value, start, targets = 1.0, 0, []
    for end in ends:
        growth = np.cumprod(1 + R[start:end + 1], axis=0)
        seg = value * (growth @ w)
        nav[start:end + 1] = seg
        value = seg[-1]
        drift = w * growth[-1] / (growth[-1] @ w)
        if fixed is not None:
            new = fixed
        elif end + 1 >= lookback:
            new = target(pd.DataFrame(R[end + 1 - lookback:end + 1], columns=cols)).reindex(cols).to_numpy(float)
        else:
            new = ew
        value *= 1 - np.abs(new - drift).sum() * cost
        nav[end] = value
        targets.append(new)
        w, start = new, end + 1
    if start < len(R):  # sessions after the last rebalance (only when the schedule is shifted by `offset`)
        nav[start:] = value * (np.cumprod(1 + R[start:], axis=0) @ w)
    return nav, np.array(targets)


def simulate(r: pd.DataFrame, target: Target, *, rebalance: str = "ME", lookback: int = PERIODS,
             cost: float = 0.0005, offset: int = 0) -> tuple[pd.Series, pd.DataFrame]:
    """One walk over the rows of `r` (simple daily returns): the NAV without the initial 1, and the target weights of
    each rebalance (indexed by its date).

    `cost` is a fraction per side of the traded value; `offset` moves every rebalance that many sessions after the
    end of its period (1 = the D+1 execution)."""
    _check_panel(r, lookback, cost)
    if offset < 0:
        raise ValueError(f"stress: offset must be >= 0, got {offset}")
    if callable(target):
        if lookback >= len(r):
            raise ValueError(f"stress: lookback {lookback} is not below the {len(r)} rows of the panel: "
                             "the allocator would never be called")
        w = target
    else:
        w = _fixed(r, target)
    ends = _ends(r.index, rebalance, offset)
    nav, targets = _walk(r.to_numpy(float), r.columns, ends, w, lookback, cost)
    return pd.Series(nav, index=r.index), pd.DataFrame(targets, index=r.index[ends], columns=r.columns)


def path_metrics(nav: np.ndarray | pd.Series, periods: int = PERIODS) -> dict[str, float]:
    """CAGR, maximum drawdown and Sharpe (mean over standard deviation of the daily returns, risk-free 0) of a NAV
    that starts at 1 on the day before its first value."""
    eq = np.concatenate([[1.0], np.asarray(nav, dtype=float)])
    ret = eq[1:] / eq[:-1] - 1
    sd = ret.std(ddof=1)
    return {"cagr": float(eq[-1] ** (periods / (len(eq) - 1)) - 1),
            "mdd": float((eq / np.maximum.accumulate(eq)).min() - 1),
            "sharpe": float(ret.mean() / sd * np.sqrt(periods)) if sd > _FLAT else 0.0}


def stress(r: pd.DataFrame, targets: Mapping[str, Target], *, n_paths: int, block_mean: float = 21,
           rebalance: str = "ME", lookback: int = PERIODS, cost: float = 0.0005, offset: int = 0, seed: int = 0,
           paths: Iterable[int] | None = None) -> pd.DataFrame:
    """One row per (config, path): `cagr`, `mdd`, `sharpe` and, for an allocator, `w_<column>` (its mean target weight).

    Path `i` resamples the rows of `r` with the stationary bootstrap seeded by `SeedSequence(seed).spawn(n_paths)[i]`;
    `paths` limits the call to some of the `n_paths` indices (same rows as the full call). All targets see the same
    path, so `path` pairs them. Each path has as many rows as the panel."""
    _check_panel(r, lookback, cost)
    if block_mean < 1:
        raise ValueError(f"stress: block_mean must be >= 1 session, got {block_mean}")
    if offset < 0:
        raise ValueError(f"stress: offset must be >= 0, got {offset}")
    if not targets:
        raise ValueError("stress: no targets given")
    prepared = {}
    for name, t in targets.items():
        if callable(t) and lookback >= len(r):
            raise ValueError(f"stress: lookback {lookback} is not below the {len(r)} rows of the panel: "
                             f"the allocator {name!r} would never be called")
        prepared[name] = t if callable(t) else _fixed(r, t)
    ends = _ends(r.index, rebalance, offset)
    values, cols = r.to_numpy(float), r.columns
    seeds = np.random.SeedSequence(seed).spawn(n_paths)
    wanted = range(n_paths) if paths is None else paths
    rows = []
    for i in wanted:
        idx = stationary_indices(len(values), len(values), block_mean, np.random.default_rng(seeds[i]))
        path = values[idx]
        for name, t in prepared.items():
            nav, tgts = _walk(path, cols, ends, t, lookback, cost)
            row = {"config": name, "path": i, **path_metrics(nav)}
            if callable(t):
                row |= {f"w_{c}": float(x) for c, x in zip(cols, tgts.mean(axis=0))}
            rows.append(row)
    return pd.DataFrame(rows)
