"""The rules of study return-stacking/004 (the sleeve signal and its filters, the position and its cost, the target weights of the sleeve with its
risk-off variants, the rolling-window statistics, the neighbourhood of a grid, the beat-and-fell-less lens, the trend leg) on
synthetic prices: offline, no market store."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402


def days(n: int, start: str = "2000-01-03") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def walk(n: int, seed: int = 0, drift: float = 0.0003, vol: float = 0.012) -> pd.Series:
    r = np.random.default_rng(seed).normal(drift, vol, n)
    return pd.Series(100 * np.cumprod(1 + r), days(n))


# ---- the signal ------------------------------------------------------------------------------------

def reference_band(px: pd.Series, n: int, band: float) -> list:
    """The hysteresis written as a loop: on above (1 + band) x SMA, off at or below (1 - band) x SMA, held in between, off in the warm-up."""
    sma, state, out = px.rolling(n).mean(), 0, []
    for p, m in zip(px, sma):
        if np.isnan(m):
            state = 0
        elif p > m * (1 + band):
            state = 1
        elif p <= m * (1 - band):
            state = 0
        out.append(state)
    return out


@pytest.mark.parametrize("band", [0.0, 0.02, 0.05])
def test_the_band_signal_is_the_hysteresis_loop(band):
    px = walk(600, 1)
    got = C.sleeve_state(px, "sma", 50, band)
    assert list(got) == reference_band(px, 50, band)


def test_inside_the_band_the_state_holds_and_far_below_it_turns_it_off():
    # SMA of 2 closes: [nan, 100, 105, 108, 105, 103, 96] against closes [100, 100, 110, 106, 104, 102, 90], a 2% band
    px = pd.Series([100.0, 100.0, 110.0, 106.0, 104.0, 102.0, 90.0], days(7))
    s = C.sleeve_state(px, "sma", 2, 0.02)
    assert list(s.iloc[:2]) == [0, 0]                 # warm-up, then 100 is not above 1.02 x 100
    assert s.iloc[2] == 1                             # 110 > 1.02 x 105
    assert list(s.iloc[3:6]) == [1, 1, 1]             # below the average but above its lower edge: kept
    assert s.iloc[6] == 0                             # 90 <= 0.98 x 96


def test_the_ema_variant_uses_the_registered_span():
    px = walk(400, 2)
    ema = px.ewm(span=125, adjust=False, min_periods=125).mean()
    want = C.sleeve_state(px, "ema", 125, 0.0)
    assert list(want) == [int(p > e) if not np.isnan(e) else 0 for p, e in zip(px, ema)]


def reference_confirm(s: pd.Series, k: int) -> list:
    """The legacy filter: only switch state after k closes in a row on the other side."""
    x, out, state, run = s.to_numpy(), [], 0, 0
    for v in x:
        run = run + 1 if v != state else 0
        if run >= k:
            state, run = int(v), 0
        out.append(state)
    return out


def test_three_closes_in_a_row_is_the_reference_loop():
    px = walk(800, 3)
    plain = C.sleeve_state(px, "sma", 40, 0.0)
    assert list(C.confirmed(px, 40, k=3)) == reference_confirm(plain, 3)
    assert list(C.confirmed(px, 40, k=1)) == list(plain)


def test_the_month_end_check_reads_the_last_session_and_holds():
    idx = days(70)
    s = pd.Series(0, idx)
    s.iloc[10:15] = 1                                 # on in the middle of January, off again before its end
    s.iloc[18:22] = 1                                 # on at the last session of January (idx[20]) and a little after
    ends = pd.Series(np.arange(len(idx)), idx).groupby(idx.to_period("M")).max().to_numpy()
    assert list(ends[:2]) == [20, 41]
    got = C.month_end_state(s)
    assert got.iloc[:20].eq(0).all()                  # nothing before the first month end is known
    assert got.iloc[20:41].eq(1).all()                # read on January's last session and held
    assert got.iloc[41] == s.iloc[41] == 0            # re-read on February's


# ---- the position and the sleeve -------------------------------------------------------------------

def test_the_position_starts_two_sessions_after_the_signal():
    s = pd.Series([0, 0, 1, 1, 1, 0, 0, 0], days(8))
    assert list(C.position(s)) == [0, 0, 0, 0, 1, 1, 1, 0]
    assert list(C.position(s, lag=1)) == [0, 0, 0, 1, 1, 1, 0, 0]
    assert list(C.position(s, lag=0)) == list(s)


def test_the_sleeve_return_is_the_held_asset_less_the_cost_on_both_legs_at_each_switch():
    idx = days(6)
    on_r = pd.Series([np.nan, 0.10, 0.10, 0.10, 0.10, 0.10], idx)
    off_r = pd.Series([np.nan, 0.01, 0.01, 0.01, 0.01, 0.01], idx)
    pos = pd.Series([0, 0, 1, 1, 0, 0], idx)
    r = C.sleeve_returns(on_r, off_r, pos, 0.0005)
    assert r.iloc[0] == 0.0                           # the base day
    assert r.iloc[1] == pytest.approx(0.01)
    assert r.iloc[2] == pytest.approx(0.10 - 0.001)   # switched on: 5 bps each side
    assert r.iloc[3] == pytest.approx(0.10)
    assert r.iloc[4] == pytest.approx(0.01 - 0.001)   # switched off
    assert r.iloc[5] == pytest.approx(0.01)


def test_switches_per_year_counts_changes_of_position():
    idx = pd.bdate_range("2000-01-03", "2001-01-02")
    pos = pd.Series(0, idx)
    pos.iloc[50:100] = 1
    pos.iloc[150:] = 1
    assert C.switches_per_year(pos) == pytest.approx(3 / ((idx[-1] - idx[0]).days / 365.25))


# ---- the target weights ----------------------------------------------------------------------------

def test_sleeve_weights_move_the_whole_sleeve_one_session_after_the_signal():
    idx = days(6)
    state = pd.Series([0, 1, 1, 0, 0, 0], idx)
    w = C.sleeve_weights(state, {"RSST": 0.4, "GDE": 0.4}, 0.2, "UPRO", "IEF")
    assert list(w["UPRO"]) == [0, 0, 0.2, 0.2, 0, 0]  # on at t+1 of the first on signal, off at t+1 of the first off
    assert list(w["IEF"]) == [0.2, 0.2, 0, 0, 0.2, 0.2]
    assert np.allclose(w.sum(axis=1), 1.0)
    assert (w[["RSST", "GDE"]] == 0.4).all().all()


def test_prorata_risk_off_spreads_the_sleeve_over_the_base_in_its_own_ratio():
    idx = days(4)
    state = pd.Series([1, 0, 0, 1], idx)
    w = C.sleeve_weights(state, {"RSST": 0.4, "GDE": 0.4}, 0.2, "UPRO", None, risk_off="prorata")
    assert np.allclose(w.sum(axis=1), 1.0)
    assert list(w["RSST"]) == pytest.approx([0.5, 0.4, 0.5, 0.5])
    assert list(w["UPRO"]) == pytest.approx([0, 0.2, 0, 0])
    uneven = C.sleeve_weights(state, {"RSST": 0.3, "GDE": 0.5}, 0.2, "UPRO", None, risk_off="prorata")
    assert uneven["RSST"].iloc[2] == pytest.approx(0.3 + 0.2 * 3 / 8)
    assert uneven["GDE"].iloc[2] == pytest.approx(0.5 + 0.2 * 5 / 8)


def test_a_fixed_satellite_has_constant_weights():
    w = C.fixed_weights(days(3), {"RSST": 0.4, "GDE": 0.4, "UPRO": 0.2})
    assert (w["UPRO"] == 0.2).all() and w.shape == (3, 3)


def test_the_portfolio_through_the_simulator_matches_a_hand_calculation():
    # three months of 21 sessions; A earns 0 and B gains 10% on the last session of month 1, C gains 5% on the last session of month 2.
    idx = days(63)
    a = pd.Series(1.0, idx)
    b = pd.Series(1.0, idx)
    c = pd.Series(1.0, idx)
    b.iloc[20:] = 1.10
    c.iloc[41:] = 1.05
    px = pd.DataFrame({"A": a, "B": b, "C": c})
    # the target holds A and B half and half; from session 41 on (a switch day) it holds A and C half and half
    w = pd.DataFrame({"A": 0.5, "B": 0.5, "C": 0.0}, idx)
    w.loc[idx[30]:, "B"] = 0.0
    w.loc[idx[30]:, "C"] = 0.5
    eq = C.portfolio_curve(w, px, 0.0)
    ends = C.month_end_positions(idx)
    assert idx[20] == idx[ends[1]]
    # day 20: B +10% inside month 1: 0.5 + 0.55 = 1.05; rebalanced on that close (month end)
    assert eq.iloc[20] == pytest.approx(10_000 * 1.05)
    # day 30: the switch to C, whole portfolio re-set to A 0.5 / C 0.5 (nothing earned in between)
    assert eq.iloc[30] == pytest.approx(10_000 * 1.05)
    # day 41: C +5% on a portfolio holding half in C, the half in A flat
    assert eq.iloc[41] == pytest.approx(10_000 * 1.05 * (0.5 + 0.5 * 1.05))
    # with a cost the switch day pays on the traded value: B sold (half) and C bought (half) at 5 bps a side
    eq_c = C.portfolio_curve(w, px, 0.0005)
    assert eq_c.iloc[30] < eq.iloc[30]


def test_tax_makes_the_after_tax_curve_lower_and_leaves_a_loss_alone():
    idx = days(300)
    rng = np.random.default_rng(5)
    px = pd.DataFrame({"A": 100 * np.cumprod(1 + rng.normal(0.001, 0.01, 300)), "B": 100 * np.cumprod(1 + rng.normal(0.0, 0.01, 300))}, idx)
    w = pd.DataFrame({"A": 0.5, "B": 0.5}, idx)
    gross = C.portfolio_curve(w, px, 0.0005)
    net = C.portfolio_curve(w, px, 0.0005, tax=0.15)
    assert net.iloc[-1] < gross.iloc[-1]
    assert len(net) == len(gross)


# ---- windows ---------------------------------------------------------------------------------------

def test_month_end_positions_hold_the_base_day_and_each_last_session():
    idx = pd.bdate_range("2000-01-03", "2000-04-28")
    pos = C.month_end_positions(idx)
    assert pos[0] == 0
    assert list(idx[pos[1:]].strftime("%Y-%m-%d")) == ["2000-01-31", "2000-02-29", "2000-03-31", "2000-04-28"]


def test_window_stats_recover_a_known_cagr_and_drawdown():
    idx = pd.bdate_range("2000-01-03", "2004-12-31")
    n = len(idx)
    level = pd.Series(1.07 ** (np.arange(n) / 252), idx)
    level.iloc[600:700] *= 0.8                         # one 20% hole inside every 3-year window that covers it, never recovered fully
    pos = C.month_end_positions(idx)
    w = C.window_stats(level, pos, 3)
    assert len(w) == len(pos) - 36
    first = w.iloc[0]
    a, b = pos[0], pos[36]
    assert first["cagr"] == pytest.approx((level.iloc[b] / level.iloc[a]) ** (1 / 3) - 1)
    assert first["max_drawdown"] == pytest.approx(-0.2, abs=0.01)
    assert list(w.columns) == ["end", "cagr", "max_drawdown"]
    assert C.window_stats(level, pos, 10).empty


def test_beat_and_fell_less_counts_windows_with_the_margin_and_the_start():
    starts = pd.to_datetime(["2005-01-31", "2005-02-28", "2012-01-31", "2012-02-29"])
    mk = lambda cagr, dd: pd.DataFrame({"end": starts + pd.DateOffset(years=3), "cagr": cagr, "max_drawdown": dd}, starts)  # noqa: E731
    mix = {3: mk([0.10, 0.10, 0.10, 0.10], [-0.20, -0.20, -0.335, -0.30])}
    spy = {3: mk([0.05, 0.12, 0.05, 0.05], [-0.34, -0.34, -0.337, -0.337])}
    assert C.beat_and_fell_less(mix, spy, {3: 1}, margin=0.0)["share"] == pytest.approx(3 / 4)            # window 2 loses on CAGR
    assert C.beat_and_fell_less(mix, spy, {3: 1}, margin=0.02)["share"] == pytest.approx(2 / 4)           # window 3 is 0.2 pp shallower: below 2 pp
    got = C.beat_and_fell_less(mix, spy, {3: 1}, margin=0.0, start="2010-01-01")
    assert got["share"] == pytest.approx(1.0) and got["n"] == {3: 2}
    two = C.beat_and_fell_less({**mix, 5: mk([0.1] * 4, [-0.5] * 4)}, {**spy, 5: mk([0.05] * 4, [-0.34] * 4)}, {3: 1, 5: 3}, margin=0.0)
    assert two["by_horizon"] == {3: pytest.approx(3 / 4), 5: 0.0}
    assert two["share"] == pytest.approx((3 / 4 * 1 + 0 * 3) / 4)


# ---- the grid --------------------------------------------------------------------------------------

def test_the_neighbourhood_averages_a_cell_with_its_adjacent_cells_diagonals_included():
    g = pd.DataFrame(np.arange(1.0, 10.0).reshape(3, 3), index=[10, 20, 30], columns=[0.0, 0.01, 0.02])
    nb = C.neighborhood(g)
    assert nb.loc[20, 0.01] == pytest.approx(5.0)                  # the centre: the mean of all 9
    assert nb.loc[10, 0.0] == pytest.approx(np.mean([1, 2, 4, 5]))  # a corner: 4 cells
    assert nb.loc[10, 0.01] == pytest.approx(np.mean([1, 2, 3, 4, 5, 6]))  # an edge: 6 cells
    assert list(nb.index) == [10, 20, 30]


def test_the_window_cagr_of_a_grid_cell_is_the_mean_over_entries():
    idx = pd.bdate_range("2000-01-03", "2006-12-29")
    level = pd.Series(1.10 ** (np.arange(len(idx)) / 252), idx)
    pos = C.month_end_positions(idx)
    got = C.mean_window_cagr(level, pos, 3)
    want = np.mean([(level.iloc[pos[s + 36]] / level.iloc[pos[s]]) ** (1 / 3) - 1 for s in range(len(pos) - 36)])
    assert got == pytest.approx(want)
    assert np.isnan(C.mean_window_cagr(level, pos, 20))


# ---- the trend leg ---------------------------------------------------------------------------------

def test_the_trend_leg_is_the_fund_less_the_market_plus_cash_and_correlates_weekly():
    idx = days(300)
    rng = np.random.default_rng(1)
    spy = pd.Series(rng.normal(0, 0.01, 300), idx)
    cash = pd.Series(0.0001, idx)
    leg = rng.normal(0, 0.005, 300)
    fund = pd.Series(leg, idx) + spy - cash
    got = C.trend_leg(fund, spy, cash)
    assert got.to_numpy() == pytest.approx(leg)
    assert C.weekly_correlation(got, got) == pytest.approx(1.0)
    other = pd.Series(rng.normal(0, 0.005, 300), idx)
    assert abs(C.weekly_correlation(got, other)) < 0.5


def test_the_trial_groups_add_up_to_the_registered_count():
    assert sum(C.TRIALS.values()) == C.META["n_trials"] == 162
    assert C.TRIALS["step16_grid"] == len(C.SIGNAL_GRID) == 128
