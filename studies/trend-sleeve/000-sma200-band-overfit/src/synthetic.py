"""Study trend-sleeve/000: 1,000 synthetic histories by a circular block bootstrap of the joint daily rows (signal index, the index the 3x fund
tracks, EFFRX financing and CASHX), the 3x fund built by the reference site's formula in `oq_tools.core.tickers.levered`, and on each
history the 289-cell entry x exit plane of the SMA200 (or the author's 25 cells). It measures how much the best band moves with luck.
"""

from __future__ import annotations

from multiprocessing import get_context

import numpy as np
import pandas as pd

import grid as G
from oq_tools.core.tickers import levered

BLOCK = G.META["synthetic"]["block"]
WARM = G.META["synthetic"]["warmup"]
REPS = G.META["synthetic"]["histories"]
SW, SP = 1.1, 0.4
PLANE = [(e, x) for e in G.BANDS for x in G.BANDS]
AUTHOR = [(e / 100, x / 100) for e in range(6) for x in range(2, 6)] + [(0.0, 0.0)]
ANCHORS = {"+4/-3": (0.04, 0.03), "+-2%": (0.02, 0.02)}


def circular_blocks(n_rows: int, length: int, rng: np.random.Generator) -> np.ndarray:
    """Row indices of one history: blocks of BLOCK consecutive rows from random starts, wrapping around."""
    starts = rng.integers(0, n_rows, int(np.ceil(length / BLOCK)))
    return ((starts[:, None] + np.arange(BLOCK)[None]).ravel()[:length]) % n_rows


def leveraged(r_index: np.ndarray, fr: np.ndarray, lev: float = 3.0) -> np.ndarray:
    """Daily return of the `lev`x fund: the formula, less 0.5% a year of expense per unit of leverage above 1, floored at -100%."""
    expense = 0.5 * (lev - 1) / 100 / G.TRADING_DAYS
    return np.clip(levered(r_index, lev, SW, SP, fr) - expense, -1.0, None)


def case_setup(rows: pd.DataFrame, take: np.ndarray, off_is_index: bool, length: int) -> G.Setup:
    """A history from the joint `rows` (columns: sig, idx_on, fr, cash) at the row indices `take`: prices start at 1, the 3x fund is the
    formula on `idx_on`, the off asset is T-bills or the `idx_on` index itself; the window starts after WARM sessions."""
    r = rows.to_numpy(float)[take]
    r[0] = 0.0
    sig, idx_on, fr, cash = r[:, 0], r[:, 1], r[:, 2], r[:, 3]
    calendar = pd.bdate_range("1900-01-01", periods=length)
    px = np.cumprod(1 + sig)
    r_on = leveraged(idx_on, fr)
    r_off = idx_on if off_is_index else cash
    return G.Setup(calendar, px, r_on[WARM:], r_off[WARM:], cash[WARM:], WARM, 2 if off_is_index else 1)


def plane_stats(setup: G.Setup, cells: list[tuple[float, float]]) -> tuple[np.ndarray, np.ndarray]:
    """G and S of each (enter, exit) of `cells` (k = 1, daily, SMA200)."""
    enters, exits = sorted({c[0] for c in cells}), sorted({c[1] for c in cells})
    _, r = G.plane_run(setup, enters, exits)
    col = [enters.index(e) * len(exits) + exits.index(x) for e, x in cells]
    r = r[:, col]
    ex = r - setup.rc[:, None]
    return np.log1p(r).mean(axis=0) * G.TRADING_DAYS, ex.mean(axis=0) / ex.std(axis=0) * np.sqrt(G.TRADING_DAYS)


_CTX: dict = {}


def _one(h: int) -> tuple[np.ndarray, np.ndarray]:
    c = _CTX
    rng = np.random.default_rng(10_000 + h)
    take = circular_blocks(len(c["rows"]), c["length"] + WARM, rng)
    return plane_stats(case_setup(c["rows"], take, c["off_is_index"], c["length"] + WARM), c["cells"])


def simulate(rows: pd.DataFrame, cells: list, off_is_index: bool, length: int, reps: int = REPS, workers: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """G and S (reps x cells) of the cells on `reps` histories of `length` sessions after the warm-up."""
    _CTX.update(rows=rows, cells=cells, off_is_index=off_is_index, length=length)
    if workers > 1:
        with get_context("fork").Pool(workers) as pool:
            parts = pool.map(_one, range(reps))
    else:
        parts = [_one(h) for h in range(reps)]
    return np.array([g for g, _ in parts]), np.array([s for _, s in parts])


def analyse(cells: list, sim_g: np.ndarray, sim_s: np.ndarray, real_g: np.ndarray, real_s: np.ndarray) -> dict:
    """Per statistic: how often the best of the plane beats the plain SMA200 by at least the real edge of an anchor, how often the
    anchor is the argmax, its median rank, and where the argmax lands."""
    j00 = cells.index((0.0, 0.0))
    out = {"histories": int(len(sim_g)), "cells": len(cells)}
    for m, sim, real in (("G", sim_g, real_g), ("S", sim_s, real_s)):
        best = sim.argmax(axis=1)
        d_max = sim.max(axis=1) - sim[:, j00]
        out[m] = {"real_argmax": list(cells[int(real.argmax())]),
                  "argmax_enter_iqr": [float(np.quantile([cells[b][0] for b in best], q)) for q in (.25, .75)],
                  "argmax_exit_iqr": [float(np.quantile([cells[b][1] for b in best], q)) for q in (.25, .75)],
                  "argmax_top": pd.Series([f"{cells[b][0] * 100:g}/{cells[b][1] * 100:g}" for b in best]).value_counts().head(10).to_dict()}
        for name, cell in ANCHORS.items():
            if cell not in cells:
                continue
            j = cells.index(cell)
            edge = float(real[j] - real[j00])
            out[m][name] = {"real_edge_vs_0_0": edge, "real_rank": int((real >= real[j]).sum()),
                            "p_search_beats_edge": float((d_max >= edge).mean()), "p_cell_is_argmax": float((best == j).mean()),
                            "sim_rank_median": float(np.median((sim >= sim[:, [j]]).sum(axis=1))),
                            "sim_edge_median": float(np.median(sim[:, j] - sim[:, j00]))}
    return out
