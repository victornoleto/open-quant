"""The vectorised grid engine against the simulator it stands in for, and the grids' sizes: synthetic prices, offline."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import sweep as S  # noqa: E402

from oq_tools.core import sim  # noqa: E402
from oq_tools.core.backtest import stats  # noqa: E402

N_DAYS = 700
IDX = pd.bdate_range("1999-12-31", periods=N_DAYS)


def levels(seed: int, k: int = 4) -> pd.DataFrame:
    r = np.random.default_rng(seed).normal(0.0004, 0.01, (N_DAYS, k))
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), IDX, list("ABCDEFGH")[:k])


def cash() -> pd.Series:
    return pd.Series(np.cumprod(np.full(N_DAYS, 1.0001)), IDX)


def test_grid_sizes_sums_and_steps():
    for k, size in ((1, 1), (2, 21), (3, 231), (4, 1771), (5, 10626), (6, 53130)):
        g = S.grid(k)
        assert g.shape == (size, k)
        assert np.allclose(g.sum(1), 1) and (g >= 0).all()
        assert np.allclose(g * 20, np.rint(g * 20))
        assert len(np.unique(g, axis=0)) == size


def test_grid_contains_the_named_corners():
    g = S.grid(3)
    for row in ([1, 0, 0], [0, 0, 1], [0.4, 0.35, 0.25]):
        assert (np.abs(g - np.array(row)).sum(1) < 1e-12).any()


def test_month_ends_are_the_last_session_of_each_month():
    ends = S.month_ends(IDX)
    assert IDX[ends[0]] == pd.Timestamp("1999-12-31") and ends[-1] == N_DAYS - 1
    assert (IDX[ends[:-1]].month != IDX[ends[:-1] + 1].month).all()


@pytest.mark.parametrize("cost", [0.0, 0.0005])
def test_sweep_equals_the_simulator(cost):
    G, c = levels(1), cash()
    ends = S.month_ends(IDX)
    rf = np.r_[0.0, c.pct_change().to_numpy()[1:]]
    W = np.vstack([S.grid(4, 0.25)[::9][:6], [[0.3, 0.3, 0.2, 0.1]], [[0.0, 0.0, 1.0, 0.0]]])      # the 8th sums to 1, the 7th to 0.9
    res = S.sweep(W, G.to_numpy(), ends, rf, cost, chunk=3)
    dates = IDX[np.unique(np.r_[0, ends])]
    st = S.stats_at(res, dates)
    for i, w in enumerate(W):
        frame = pd.DataFrame(np.tile(w, (N_DAYS, 1)), IDX, G.columns)
        eq = sim.simulate(frame, G, G, exec="close", cost=cost, min_change=0.0, schedule=IDX[ends], initial=1.0).gross.equity
        np.testing.assert_allclose(res["eq"][i], eq.loc[dates].to_numpy(), rtol=1e-11)
        ref = stats(eq, float(eq.iloc[-1]), c.pct_change().to_numpy()[1:], float(eq.iloc[0]))
        assert st["cagr"][i] == pytest.approx(ref["cagr"] / 100, abs=1e-10)
        assert st["max_drawdown"][i] == pytest.approx(ref["max_drawdown"] / 100, abs=1e-10)
        assert st["sharpe"][i] == pytest.approx(ref["sharpe"], abs=1e-9)


def test_the_chunk_size_does_not_change_the_result():
    G, c = levels(2), cash()
    ends = S.month_ends(IDX)
    rf = np.r_[0.0, c.pct_change().to_numpy()[1:]]
    W = S.grid(4, 0.2)
    a, b = S.sweep(W, G.to_numpy(), ends, rf, 0.0005, chunk=7), S.sweep(W, G.to_numpy(), ends, rf, 0.0005, chunk=10_000)
    for k in ("eq", "ex1", "ex2", "dd"):
        np.testing.assert_array_equal(a[k], b[k])


def test_running_statistics_at_an_earlier_month_end_match_the_simulator():
    G, c = levels(3), cash()
    ends = S.month_ends(IDX)
    rf = np.r_[0.0, c.pct_change().to_numpy()[1:]]
    w = np.array([[0.4, 0.3, 0.2, 0.1]])
    res = S.sweep(w, G.to_numpy(), ends, rf, 0.0005)
    pos = np.unique(np.r_[0, ends])
    dates = IDX[pos]
    j = 10
    frame = pd.DataFrame(np.tile(w[0], (N_DAYS, 1)), IDX, G.columns)
    eq = sim.simulate(frame, G, G, exec="close", cost=0.0005, min_change=0.0, schedule=IDX[ends], initial=1.0).gross.equity.iloc[:pos[j] + 1]
    ref = stats(eq, float(eq.iloc[-1]), c.pct_change().to_numpy()[1:pos[j] + 1], float(eq.iloc[0]))
    got = S.stats_at(res, dates, j)
    assert got["cagr"][0] == pytest.approx(ref["cagr"] / 100, abs=1e-10)
    assert got["max_drawdown"][0] == pytest.approx(ref["max_drawdown"] / 100, abs=1e-10)
    assert got["sharpe"][0] == pytest.approx(ref["sharpe"], abs=1e-9)
