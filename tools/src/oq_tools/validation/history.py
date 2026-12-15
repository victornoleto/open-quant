"""Does today's signal depend on how much history it was computed on? A backtest feeds a rule decades of prices, a live
run may feed it two years: recursive averages (EMA, Wilder's RSI, VIDYA) and held states (bands, dip machines) can then
give another answer for the same day. The idea is freqtrade's `recursive-analysis`; the code is our own.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd


def history_sensitivity(data: pd.Series | pd.DataFrame, signal: Callable, lengths: Sequence[int], *, checks: int = 250,
                        tol: float = 1e-9) -> pd.DataFrame:
    """On each of the last `checks` sessions, `signal` computed on the last `n` sessions of `data` alone against `signal`
    computed on all of it, for each `n` in `lengths`.

    `signal` takes `data` (or a slice of it) and returns a Series or DataFrame on the same index; it must not look ahead.
    One row per length: `checks`, `changed` (sessions that differ by more than `tol` in any column; missing on one side
    only counts), `max_diff` (the largest difference where both exist) and `last_changed` (the latest such session). A
    length with no change is enough for those sessions only: a held state can be older than any of them."""
    if checks < 1 or min(lengths) < 1:
        raise ValueError(f"checks and every length must be at least 1, got checks {checks} and lengths {list(lengths)}")
    need = max(lengths) + checks - 1
    if len(data) < need:
        raise ValueError(f"data has {len(data)} sessions and the longest length with {checks} checks needs {need}: "
                         "pass a shorter length or fewer checks")
    out = signal(data)
    if not out.index.equals(data.index):
        raise ValueError("signal must return values on the index of the data it receives")
    full = pd.DataFrame(out).to_numpy(float)
    rows = []
    for n in lengths:
        ends = range(len(data) - checks, len(data))
        short = np.array([pd.DataFrame(signal(data.iloc[t + 1 - n:t + 1])).to_numpy(float)[-1] for t in ends])
        want = full[-checks:]
        diff = np.abs(short - want)
        changed = ((diff > tol) | (np.isnan(short) != np.isnan(want))).any(axis=1)
        rows.append({"checks": checks, "changed": int(changed.sum()), "max_diff": float(np.nanmax(diff, initial=0.0)),
                     "last_changed": data.index[-checks:][changed].max() if changed.any() else pd.NaT})
    return pd.DataFrame(rows, pd.Index(lengths, name="sessions"))
