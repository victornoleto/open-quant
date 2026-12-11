"""Study static-leverage/006's rules on synthetic series: offline, no database."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402


def idx(n, start="2000-01-03"):
    return pd.bdate_range(start, periods=n)


def constant_windows(r: float, years: int, windows: int = 3, infl: float = 0.0):
    """Windows of a constant daily return `r` over `years`, with a constant daily inflation `infl`."""
    n = C.TRADING_DAYS * years
    R = np.full((windows, n, 1), r)
    level = (1 + infl) ** np.arange(n + 1)
    return R, np.tile(level, (windows, 1))


# ---- the post's calculator -----------------------------------------------------------------------

def test_calculator_reproduces_the_posts_first_cells():
    assert C.calculator_table(10_000, 2_000, 0.0645, 2) == [pytest.approx(36_193.00, abs=0.005), pytest.approx(64_075.45, abs=0.01)]
    assert C.calculator_table(10_000, 1_000, 0.0845, 1)[0] == pytest.approx(23_859.00, abs=0.005)


def test_sheet_rounds_to_the_cent_every_year_and_stays_within_cents_of_the_closed_form():
    sheet, closed = C.sheet_table(10_000, 1_000, 0.0845, 20), C.calculator_table(10_000, 1_000, 0.0845, 20)
    assert sheet[0] == 23_859.00 and sheet[1] == 38_889.09
    assert all(round(v, 2) == v for v in sheet)
    assert max(abs(a - b) for a, b in zip(sheet, closed)) < 0.10


def test_breakeven_rate_makes_the_two_plans_tie():
    r = C.breakeven_rate(20, 0.0645, (10_000, 1_000), (10_000, 2_000))
    from oq_tools.calculators import tvm
    assert tvm.future_value(10_000, r, 12_000, 20, 1, True) == pytest.approx(tvm.future_value(10_000, 0.0645, 24_000, 20, 1, True), rel=1e-9)
    assert 0.0645 < r < 0.12                       # the post: 12% already passes the 6.45% saver in year 19


def test_breakeven_rate_names_the_plans_when_no_return_ties():
    with pytest.raises(ValueError, match="no return"):
        C.breakeven_rate(1, 0.0645, (0, 1), (10_000_000, 1_000))


def test_first_ahead_year_is_one_based_and_none_when_never():
    assert C.first_ahead_year([1, 2, 5, 9], [3, 3, 3, 3]) == 3
    assert C.first_ahead_year([1, 2], [3, 3]) is None


# ---- windows -------------------------------------------------------------------------------------

def test_window_starts_take_the_first_session_of_each_month_and_respect_n_and_the_offset():
    index = pd.bdate_range("2000-01-03", "2000-06-30")
    starts = C.window_starts(index, 22)
    assert [index[s].strftime("%Y-%m-%d") for s in starts] == ["2000-01-03", "2000-02-01", "2000-03-01", "2000-04-03", "2000-05-01"]   # June's first session leaves 21 sessions after it, fewer than 22
    d1 = C.window_starts(index, 22, offset=1)
    assert [index[s].strftime("%Y-%m-%d") for s in d1] == ["2000-01-04", "2000-02-02", "2000-03-02", "2000-04-04", "2000-05-02"]
    assert (starts + 22 <= len(index) - 1).all()


def test_stack_windows_holds_the_returns_after_each_start():
    r = np.arange(10, dtype=float)                 # return of session t is t
    w = C.stack_windows(r, np.array([0, 3]), 4)
    assert w.shape == (2, 4, 1)
    assert w[0, :, 0].tolist() == [1, 2, 3, 4] and w[1, :, 0].tolist() == [4, 5, 6, 7]


def test_inflation_index_is_one_on_day_zero():
    level = np.array([2.0, 2.0, 4.0, 4.0, 8.0, 8.0])
    out = C.inflation_index(level, np.array([0, 2]), 3)
    assert out.tolist() == [[1.0, 1.0, 2.0, 2.0], [1.0, 1.0, 2.0, 2.0]]


# ---- the savings paths ---------------------------------------------------------------------------

def test_constant_return_matches_the_closed_form_of_a_monthly_annuity():
    r = 0.0003
    R, infl = constant_windows(r, 2)
    u = C.unit_paths(R, infl, 2)
    k = np.arange(0, 12 * 2 + 1)
    g = (1 + r) ** C.FLOW_DAYS
    assert u["a"][0] == pytest.approx(g ** k, rel=1e-12)
    assert u["b"][0] == pytest.approx((g ** k - 1) / (g - 1), rel=1e-9)         # the contribution of day 21 j grows 21 (k - j) days


def test_constant_inflation_leaves_the_real_wealth_of_the_corrected_contribution_as_without_inflation():
    nominal, i = 0.0004, 0.0001
    real = (1 + nominal) / (1 + i) - 1
    R, infl = constant_windows(nominal, 2, infl=i)
    R0, infl0 = constant_windows(real, 2)
    u, u0 = C.unit_paths(R, infl, 2), C.unit_paths(R0, infl0, 2)
    assert u["a"] == pytest.approx(u0["a"], rel=1e-9) and u["b"] == pytest.approx(u0["b"], rel=1e-9)


def test_the_final_wealth_is_linear_in_the_deposit_and_the_contribution():
    rng = np.random.default_rng(0)
    R = rng.normal(0.0004, 0.01, (4, C.TRADING_DAYS * 2, 1))
    infl = np.cumprod(np.hstack([np.ones((4, 1)), 1 + rng.normal(0.0001, 0.0002, (4, C.TRADING_DAYS * 2))]), axis=1)
    direct = C._real_wealth(R, infl, 2, 0.0, 10_000.0, 1_000.0)[:, ::C.FLOW_DAYS]
    combo = C.saver(C.unit_paths(R, infl, 2), 10_000.0, 1_000.0, cost=0.0)
    assert np.abs(direct - combo).max() / np.abs(direct).max() <= 1e-9


def test_the_extra_drag_lowers_the_wealth_and_the_deposit_cost_scales_it():
    R, infl = constant_windows(0.0003, 1)
    base, dragged = C.unit_paths(R, infl, 1), C.unit_paths(R, infl, 1, drag=2.0)
    assert (dragged["b"][:, -1] < base["b"][:, -1]).all()
    assert C.saver(base, 10_000, 1_000, cost=0.0005) == pytest.approx(0.9995 * C.saver(base, 10_000, 1_000, cost=0.0))


def test_multiplier_is_the_ratio_of_the_unit_contribution_paths():
    x, spy = {"b": np.array([[0.0, 10.0], [0.0, 30.0]])}, {"b": np.array([[0.0, 5.0], [0.0, 10.0]])}
    assert C.multiplier(x, spy).tolist() == [2.0, 3.0]          # X's unit contribution grows 2x and 3x as much: the SPY saver must put in 2x and 3x as much to tie
    assert C.multiplier(spy, x).tolist() == [0.5, 1 / 3]


def test_twr_cagr_of_a_constant_return_net_of_drag_and_inflation():
    R, infl = constant_windows(0.0004, 2)
    expect = ((1 + 0.0004 - 2.0 / 100 / 252) ** (2 * 252)) ** (1 / 2) - 1
    assert C.twr_cagr(R, infl, 2, drag=2.0) == pytest.approx([expect] * 3)


def test_irr_of_a_constant_return_is_the_return():
    r = 0.0003
    R, infl = constant_windows(r, 3)
    u = C.unit_paths(R, infl, 3)
    final = C.saver(u, 10_000, 1_000, cost=0.0)[:, -1]
    assert C.irr(final, 10_000, 1_000, 3) == pytest.approx([100 * ((1 + r) ** 252 - 1)] * 3, abs=1e-6)


# ---- comparing savers ----------------------------------------------------------------------------

def test_compare_counts_ahead_and_never_ahead_on_three_hand_made_windows():
    a = np.array([[1.0, 1.0, 3.0], [1.0, 2.0, 2.0], [1.0, 0.5, 0.9]])
    b = np.array([[1.0, 2.0, 2.0], [1.0, 1.0, 3.0], [1.0, 1.0, 1.0]])
    out = C.compare(a, b)
    assert out["n_windows"] == 3
    assert out["share_a_ahead"] == pytest.approx(1 / 3)           # only the first window ends with a >= b
    assert out["share_never_ahead"] == pytest.approx(1 / 3)       # only the third never has a above b at a month end
    assert out["ratio_median"] == pytest.approx(0.9) and out["ratio_p5"] < out["ratio_median"] < out["ratio_p95"]


def test_a_tie_at_the_end_counts_as_ahead_and_the_start_does_not_count_as_ahead():
    a, b = np.array([[1.0, 2.0]]), np.array([[1.0, 2.0]])
    out = C.compare(a, b)
    assert out["share_a_ahead"] == 1.0 and out["share_never_ahead"] == 1.0


def test_quantiles_are_p5_median_p95():
    assert C.quantiles(np.arange(101.0)) == {"p5": 5.0, "median": 50.0, "p95": 95.0}


# ---- vehicles ------------------------------------------------------------------------------------

def synthetic_prices(n=600):
    """A frame with every column study static-leverage/000's `build_funds` and the vehicles' chains read."""
    rng = np.random.default_rng(1)
    index = idx(n)
    walk = lambda mu, s: pd.Series(100 * np.cumprod(1 + rng.normal(mu, s, n)), index)
    sim = {c: walk(0.0003, 0.01) for c in ("SPYSIM", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "SSOSIM", "KMLMSIM")}
    sim["CASHX"] = walk(0.0001, 0.0001)
    real = {c: walk(0.0003, 0.01).iloc[300:] for c in ("NTSX", "GDE", "KMLM", "SSO", "ZROZ", "GLD")}
    return pd.DataFrame({**sim, **real, "UPRO?CHAIN": walk(0.0006, 0.03)})


def test_ntsx_gde_level_starts_at_one_and_a_single_fund_weight_gives_that_fund():
    px = synthetic_prices()
    level = C.ntsx_gde_level(px)
    assert level.iloc[0] == 1.0 and level.index.is_monotonic_increasing and level.notna().all()
    only = C.ntsx_gde_level(px, cost=0.0, weights={"NTSX": 1.0})
    funds = C.load_003().build_funds(px)["NTSX"].dropna()
    assert only.iloc[-1] / only.iloc[0] == pytest.approx(funds.iloc[-1] / funds.iloc[0], rel=1e-9)
    assert not np.allclose(C.ntsx_gde_level(px, cost=0.0, weights={"NTSX": 0.67, "GDE": 0.33}).iloc[-1], only.iloc[-1])


def test_vehicle_levels_puts_every_chain_on_the_sessions_of_spy():
    px = synthetic_prices()
    out = C.vehicle_levels(px, {"SPY": "SPYSIM", "SPY3X": "UPRO?CHAIN", "NTSX_GDE": "none"})
    assert list(out) == ["SPY", "SPY3X", "NTSX_GDE"]
    assert out.index.equals(px["SPYSIM"].index)
    assert out["SPY3X"].equals(px["UPRO?CHAIN"])


def test_carry_forward_fills_the_splice_session_and_leaves_the_leading_gap():
    levels = pd.DataFrame({"X": [np.nan, 1.0, np.nan, 3.0], "Y": [1.0, 2.0, 3.0, 4.0]}, idx(4))
    filled, gaps = C.carry_forward(levels)
    assert filled["X"].tolist()[1:] == [1.0, 1.0, 3.0] and np.isnan(filled["X"].iloc[0])
    assert gaps == {"X": 1, "Y": 0}


def test_registered_vehicles_savers_and_trials_are_consistent():
    assert set(C.ER) == set(C.META["vehicles"]) and len(C.META["vehicles"]) == C.META["n_trials"] == 6
    assert C.COST == pytest.approx(0.0005)
    assert C.META["savers"]["B"]["monthly"] == 2 * C.META["savers"]["A"]["monthly"]
