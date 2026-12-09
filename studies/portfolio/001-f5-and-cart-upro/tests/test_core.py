"""The rules of study portfolio/001 on synthetic prices: offline, no market store. The simplex and the grids, the weights of the slice portfolios, the vectorised before-tax curves against
study return-stacking/004's simulator, the RSST discount, the secondary criterion and the A / B / C verdict, the paired bootstrap of many cells, the Spearman monotonicity and the annual
re-optimisation."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

F5 = (0.35, 0.30, 0.20, 0.15)


def days(n: int, start: str = "2000-01-03") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def funds(n: int = 900, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    r = rng.normal([0.0004, 0.0003, 0.0005, 0.0006, 0.0008, 0.0002], [0.010, 0.008, 0.012, 0.013, 0.025, 0.004], (n, 6))
    return pd.DataFrame(np.cumprod(1 + r, axis=0), days(n), ["RSST", "GDE", "SPMO", "AVUV", "UPRO", "IEF"])


# ---- the grids -------------------------------------------------------------------------------------

def test_simplex_has_the_registered_1771_cells_that_sum_to_one():
    g = C.simplex(0.05)
    assert g.shape == (1771, 4) == (math.comb(23, 3), 4)
    assert np.allclose(g.sum(axis=1), 1.0) and (g >= 0).all()
    assert len({tuple(np.round(r, 6)) for r in g}) == 1771


def test_simplex_contains_the_named_portfolios_once_each():
    g = C.simplex()
    for w in (F5, (0.40, 0.40, 0.20, 0.0), (0.25, 0.25, 0.25, 0.25), (0.30, 0.30, 0.25, 0.15)):
        assert 0 <= C.cell_index(g, w) < 1771
    with pytest.raises(ValueError, match="not a cell"):
        C.cell_index(g, (0.33, 0.33, 0.33, 0.01))


def test_simplex_edges_and_a_bad_step():
    assert C.simplex(0.5, 2).tolist() == [[0.0, 1.0], [0.5, 0.5], [1.0, 0.0]]
    assert C.simplex(1.0, 3).shape == (3, 3)
    with pytest.raises(ValueError, match="divide 1"):
        C.simplex(0.3)


def test_the_registered_trial_count_is_the_two_grids_plus_two_named():
    assert len(C.simplex()) + len(C.cart_grid()) + 2 == C.META["n_trials"] == 1790


def test_cart_grid_is_17_splits_of_the_80_percent():
    g = C.cart_grid()
    assert len(g) == 17 and g[0] == (0.0, 0.8) and g[-1] == (0.8, 0.0)
    assert (0.40, 0.40) in g and (0.45, 0.35) in g
    assert all(abs(r + d - 0.8) < 1e-12 for r, d in g)


# ---- the weights of the slice portfolios --------------------------------------------------------------

def test_cart_weights_hold_upro_after_the_signal_and_ief_before_it():
    idx = days(6)
    state = pd.Series([0, 0, 1, 1, 0, 0], idx)
    w = C.cart_weights(state, 0.40, 0.40)
    assert np.allclose(w.sum(axis=1), 1.0)
    assert w["UPRO"].tolist() == [0, 0, 0, 0.2, 0.2, 0] and w["IEF"].tolist() == [0.2, 0.2, 0.2, 0, 0, 0.2]
    assert (w["RSST"] == 0.40).all() and (w["GDE"] == 0.40).all()


def test_f4_prot_holds_spmo_when_on_and_ief_when_off():
    idx = days(4)
    w = C.f4_prot_weights(pd.Series([1, 1, 0, 0], idx))
    assert np.allclose(w.sum(axis=1), 1.0)
    assert w["SPMO"].tolist() == [0, 0.25, 0.25, 0] and w["IEF"].tolist() == [0.25, 0, 0, 0.25]
    assert (w["AVUV"] == 0.15).all()


def test_fixed_weights_follow_the_legs():
    w = C.fixed_weights(days(3), C.LEGS, np.array(F5))
    assert w.columns.tolist() == list(C.LEGS) and w.iloc[0].tolist() == list(F5)


# ---- the vectorised curves: the simulator's own arithmetic -------------------------------------------

@pytest.mark.parametrize("freq", ["Y", "M"])
def test_vectorised_curves_equal_the_simulator_on_three_cells(freq):
    f = funds()
    c13 = C.load_013()
    cells = np.array([F5, (0.0, 0.5, 0.5, 0.0), (0.0, 0.0, 0.0, 1.0)])
    sched = c13.load_003().period_ends(f.index, freq)
    pos = f.index.get_indexer(sched)
    got = C.fixed_curves_vectorised(f[list(C.LEGS)].to_numpy(), cells, pos, 0.0005, c13.INITIAL)
    for i, w in enumerate(cells):
        want = c13.portfolio_curve(C.fixed_weights(f.index, C.LEGS, w), f, 0.0005, freq=freq).to_numpy()
        assert np.max(np.abs(got[i] / want - 1)) < 1e-9, (freq, w)


def test_vectorised_curve_without_costs_or_rebalancing_is_the_buy_and_hold_blend():
    f = funds(50)
    lv = f[list(C.LEGS)].to_numpy()
    got = C.fixed_curves_vectorised(lv, np.array([F5]), np.array([], dtype=int), 0.0, 100.0)[0]
    want = 100.0 * (lv / lv[0] * np.array(F5)).sum(axis=1)
    assert np.allclose(got, want, rtol=1e-12)


def test_costs_lower_the_curve_by_the_traded_value():
    f = funds(300)
    lv = f[list(C.LEGS)].to_numpy()
    free = C.fixed_curves_vectorised(lv, np.array([F5]), np.array([100, 200]), 0.0)[0]
    paid = C.fixed_curves_vectorised(lv, np.array([F5]), np.array([100, 200]), 0.0005)[0]
    assert paid[-1] < free[-1]
    assert free[0] == pytest.approx(10_000.0) and paid[0] == pytest.approx(10_000.0 * (1 - 0.0005 + 0.0005 ** 2), rel=1e-12)      # the buy-in pays the fee once; the fees' room stays in cash


def test_monthly_returns_and_stats_of_a_constant_growth_curve():
    idx = days(600)
    lv = pd.Series(100 * 1.0004 ** np.arange(600), idx)
    cash = pd.Series(1.0001 ** np.arange(600), idx)
    pos = np.unique(np.r_[0, pd.Series(np.arange(600), idx).groupby(idx.to_period("M")).max().to_numpy()])
    st = C.cell_stats(lv.to_numpy()[None, :], cash.to_numpy(), pos, (idx[-1] - idx[0]).days)
    assert st["cagr"][0] == pytest.approx((1.0004 ** 599) ** (365.25 / (idx[-1] - idx[0]).days) - 1)
    assert st["max_drawdown"][0] == 0.0 and st["sharpe"][0] > 5              # a flat excess return has a tiny dispersion: a large Sharpe
    ex = C.monthly_returns(lv.to_numpy()[None, :], pos) - C.monthly_returns(cash.to_numpy()[None, :], pos)
    assert ex.shape == (1, len(pos) - 1) and (ex > 0).all()


def test_sharpe_of_is_zero_for_flat_returns_and_known_otherwise():
    assert C.sharpe_of(np.zeros((2, 12))).tolist() == [0.0, 0.0]
    x = np.array([[0.01, -0.01, 0.02, 0.0]])
    assert C.sharpe_of(x)[0] == pytest.approx(x.mean() / x.std(ddof=1) * math.sqrt(12))


# ---- the RSST discount ---------------------------------------------------------------------------------

def test_the_discount_takes_exp_of_pp_off_the_year():
    lv = pd.Series(1.0005 ** np.arange(1008), days(1008))
    for pp in (2, 4):
        d = C.discount_level(lv, pp)
        ratio = (lv.iloc[-1] / lv.iloc[0]) / (d.iloc[-1] / d.iloc[0])
        assert ratio == pytest.approx(math.exp(pp / 100 * 1007 / 252), rel=1e-12)
        year = (lv.iloc[252] / lv.iloc[0]) / (d.iloc[252] / d.iloc[0])
        assert year == pytest.approx(math.exp(pp / 100), rel=1e-12)
    assert C.discount_level(lv, 0) is lv


def test_a_discounted_series_keeps_its_first_value_and_its_noise():
    lv = funds(300)["RSST"]
    d = C.discount_level(lv, 2)
    assert d.iloc[0] == lv.iloc[0] and d.index.equals(lv.index)
    r, rd = lv.pct_change().iloc[1:], d.pct_change().iloc[1:]
    assert np.corrcoef(r, rd)[0, 1] > 0.999999 and (rd < r).all()


def test_long_rsst_is_spy_plus_the_trend_leg_less_cash():
    s, m, c = pd.Series([0.01, 0.02]), pd.Series([0.003, -0.001]), pd.Series([0.0001, 0.0001])
    assert C.long_rsst(s, m, c).tolist() == pytest.approx([0.0129, 0.0189])


# ---- the secondary criterion and the verdict -----------------------------------------------------------

def level(drift: float, seed: int, n: int = 1500, vol: float = 0.01) -> pd.Series:
    r = np.random.default_rng(seed).normal(drift, vol, n)
    return pd.Series(np.cumprod(1 + r), days(n))


def test_excess_ci_passes_for_a_clear_edge_and_fails_for_none():
    b = level(0.0003, 1)
    a = b * np.exp(np.cumsum(np.random.default_rng(9).normal(0.0004, 0.004, len(b))))       # about 0.04% a day of excess, 10% a year, with noise
    hit = C.excess_ci(a, b)
    assert hit["passes"] and hit["low"] > 0 and hit["low"] < hit["excess"] < hit["high"]
    assert 0.05 < hit["excess"] < 0.15
    miss = C.excess_ci(b, b.copy())
    assert miss["excess"] == pytest.approx(0, abs=1e-12) and not miss["passes"]


def test_excess_ci_is_reproducible_and_depends_on_the_seed():
    a, b = level(0.0004, 2), level(0.0003, 3)
    one, two = C.excess_ci(a, b, resamples=300), C.excess_ci(a, b, resamples=300)
    assert one == two
    assert C.excess_ci(a, b, resamples=300, seed=8)["low"] != one["low"]
    assert (one["n"], one["block"], one["seed"]) == (300, 63, 7)


def test_abc_verdict_at_its_edges():
    assert C.abc_verdict(True, {"base": False, "long": False}) == "A"
    assert C.abc_verdict(False, {"base": True, "long": True}) == "B"
    assert C.abc_verdict(False, {"base": True, "long": False}) == "C"
    assert C.abc_verdict(False, {"base": False}) == "C"
    with pytest.raises(ValueError, match="secondary"):
        C.abc_verdict(False, {})


def test_the_one_bar_is_study_015s_and_the_registered_one():
    bar = C.load_015().BAR
    assert C.META["one_bar"]["holds"] == bar["holds"] and C.META["one_bar"]["undoes"] == bar["undoes"]
    assert C.verdict(0.80, -0.40, -0.40) == "holds" and C.verdict(0.79, -0.40, -0.40) == "tie"
    assert C.verdict(0.20, -0.45, -0.40) == "undoes" and C.verdict(0.90, -0.4201, -0.40) == "tie"


# ---- the paired bootstrap of many cells ------------------------------------------------------------------

def test_path_indices_are_reproducible_and_in_range():
    a, b = C.path_indices(60, 5, 12, 0), C.path_indices(60, 5, 12, 0)
    assert a.shape == (5, 60) and (a == b).all() and a.min() >= 0 and a.max() < 60
    assert not (C.path_indices(60, 5, 12, 1) == a).all()


def test_path_cagr_of_a_constant_month_is_its_annual_growth_on_every_path():
    idx = C.path_indices(36, 20, 12, 0)
    g = C.path_cagr(np.full(36, 0.01), idx)
    assert np.allclose(g, 1.01 ** 12 - 1) and g.shape == (20,)
    two = C.path_cagr(np.column_stack([np.full(36, 0.01), np.full(36, 0.02)]), idx)
    assert two.shape == (20, 2) and (two[:, 1] > two[:, 0]).all()


def test_p_better_counts_the_paths_where_a_cell_beats_the_reference():
    cells = np.array([[1.0, 5.0], [3.0, 1.0], [2.0, 2.0], [4.0, 0.0]])
    assert C.p_better(cells, np.array([2.0, 2.0, 2.0, 2.0])).tolist() == [0.5, 0.25]


def test_path_sharpe_orders_a_better_cell_above_a_worse_one():
    rng = np.random.default_rng(0)
    base = rng.normal(0.004, 0.03, 200)
    ex = np.column_stack([base, base + 0.004])
    idx = C.path_indices(200, 50, 12, 0)
    s = C.path_sharpe(ex, idx)
    assert s.shape == (50, 2) and (s[:, 1] > s[:, 0]).all()
    assert C.path_sharpe(np.zeros(200), idx).tolist() == [0.0] * 50


def test_path_max_drawdown_of_a_rise_and_of_a_known_fall():
    idx = np.arange(4)[None, :]
    assert C.path_max_drawdown(np.array([0.1, 0.1, 0.1, 0.1]), idx).tolist() == [0.0]
    dd = C.path_max_drawdown(np.array([0.1, -0.5, 0.2, 0.0]), idx)
    assert dd[0] == pytest.approx(-0.5)
    assert C.path_max_drawdown(np.array([-0.2, 0.0, 0.0, 0.0]), idx)[0] == pytest.approx(-0.2)      # the path starts at 1: the first fall counts


def test_drawdown_cut_is_the_chance_that_c_is_shallower_by_the_points():
    idx = C.path_indices(40, 30, 12, 0)
    c, a = np.full(40, 0.005), np.tile([0.03, -0.08], 20)
    out = C.drawdown_cut(c, a, idx, 0.05)
    assert out["p"] == 1.0 and out["median_cut"] > 0.05
    assert C.drawdown_cut(a, c, idx, 0.05)["p"] == 0.0


def test_spearman_is_one_for_a_monotone_pattern_and_minus_one_for_its_reverse():
    x = np.arange(17.0)
    assert C.spearman(x, x ** 3) == pytest.approx(1.0) and C.spearman(x, -x) == pytest.approx(-1.0)
    assert C.spearman(x, np.where(x < 8, 1.0, 2.0)) < 1.0


# ---- re-optimising every year -----------------------------------------------------------------------------

def month_ends(n: int) -> pd.DatetimeIndex:
    return pd.date_range("2000-01-31", periods=n, freq="ME")


def test_walk_forward_picks_the_best_sharpe_so_far_at_each_december():
    n = 150
    rng = np.random.default_rng(0)
    noise = rng.normal(0, 0.02, n)
    a = noise + np.where(np.arange(n) < 90, 0.02, -0.03)
    b = noise + np.where(np.arange(n) < 90, -0.01, 0.03)
    ex = np.column_stack([a, b, noise])
    picks = C.walk_forward_picks(ex, month_ends(n), min_months=60)
    assert [d.month for d, _ in picks] == [12] * len(picks)
    assert picks[0][0] == pd.Timestamp("2004-12-31") and picks[0][1] == 0              # 60 months of history: a leads
    assert picks[-1][1] == 1 and picks[-1][0] == pd.Timestamp("2011-12-31")             # by 2011 b's later run has overtaken a
    assert {c for _, c in picks} == {0, 1}


def test_walk_forward_needs_the_minimum_history():
    ex = np.random.default_rng(1).normal(0, 0.02, (40, 3))
    assert C.walk_forward_picks(ex, month_ends(40), min_months=60) == []


def test_track_weights_hold_each_pick_until_the_next():
    idx = days(500)
    grid = np.array([[1.0, 0, 0, 0], [0, 1.0, 0, 0]])
    picks = [(idx[10], 0), (idx[260], 1)]
    w = C.track_weights(idx[10:], picks, grid, C.LEGS)
    assert w.index[0] == idx[10] and w.loc[idx[259], "RSST"] == 1.0 and w.loc[idx[260], "GDE"] == 1.0 and w.iloc[-1]["GDE"] == 1.0
    assert np.allclose(w.sum(axis=1), 1.0) and len(w) == 490
