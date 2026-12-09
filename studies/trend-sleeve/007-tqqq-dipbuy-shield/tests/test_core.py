"""The rules of study trend-sleeve/007 on synthetic data (offline): the grid and the three selection criteria, what each state holds, the page's fills and synthetic fund, the path engine's columns, scenarios and decisions,
and that the engine's decisions are the oq_tools states, causal, and independent of the number of workers."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.signals.composite import dip_shield  # noqa: E402


def days(n, start="2000-01-03"):
    return pd.bdate_range(start, periods=n)


def walk(n=700, seed=0, vol=0.012):
    return pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0.0004, vol, n))), days(n))


def states(trend, dip=None, shield=None, half=None):
    n = len(trend)
    z = [0] * n
    return pd.DataFrame({"trend": trend, "dip": dip or z, "shield": shield or z, "half": half or z}, days(n))


# ---- the grid and the three criteria ------------------------------------------------------------------------------------

def test_the_grid_has_243_cells_and_the_defaults_are_in_it():
    assert len(C.GRID) == 243 == len(set(C.GRID)) and C.DEFAULT in C.GRID and C.ADOPTED in C.GRID
    assert C.cell_params("4|30|40|2|50") == {"band": 0.04, "rsi_buy": 30.0, "vol": 0.4, "stop": 0.02, "rising": 50}
    assert C.band_of("3|30|50|2|50") == 3
    with pytest.raises(ValueError, match="band\\|rsi\\|vol\\|stop\\|roc"):
        C.cell_params("4|30")


def test_neighbours_are_one_step_on_one_axis():
    assert sorted(C.neighbours("3|30|50|2|50")) == sorted(["2|30|50|2|50", "4|30|50|2|50", "3|25|50|2|50", "3|35|50|2|50", "3|30|40|2|50", "3|30|60|2|50", "3|30|50|1|50", "3|30|50|3|50", "3|30|50|2|25", "3|30|50|2|100"])
    assert len(C.neighbours("2|25|40|1|25")) == 5                       # a corner has one neighbour on each axis
    assert "2|25|40|1|25" not in C.neighbours("2|25|40|1|25")


def test_the_centre_is_the_cell_whose_neighbours_do_best():
    cagr = {c: 0.10 for c in C.GRID}
    for n in C.neighbours("3|30|50|2|50"):
        cagr[n] = 0.30                                                   # every neighbour of the default is high, the default itself is not
    assert C.centre_cell(cagr) == "3|30|50|2|50"
    assert C.centre_cell({"3|30|50|2|50": 0.1, "4|30|50|2|50": 0.2}) in C.GRID


def test_holdout_filter_and_its_fallback():
    ratio = {"a": 0.5, "b": 0.7, "c": 0.9}
    assert C.holdout_pick({"a": 0.95, "b": 0.92, "c": 0.5}, ratio, 0.90) == ("b", False)      # only a and b pass the filter, b has the larger ratio
    assert C.holdout_pick({"a": 0.5, "b": 0.6, "c": 0.7}, ratio, 0.90) == ("c", True)         # none passes: the largest ratio, and the fallback is flagged


def test_robust_pick_by_mean_rank_with_the_drawdown_tie_break():
    m = {"w10": {"a": 0.30, "b": 0.20, "c": 0.10}, "w20": {"a": 0.10, "b": 0.20, "c": 0.30}, "mc": {"a": 0.2, "b": 0.3, "c": 0.1}}
    cell, ranks = C.rank_pick(m, {"a": -0.8, "b": -0.9, "c": -0.7})
    assert cell == "b" and ranks["b"] == pytest.approx((2 + 2 + 1) / 3) and ranks["a"] == pytest.approx((1 + 3 + 2) / 3)
    tie = {"x": {"a": 1.0, "b": 1.0}}                                     # the same average rank: the shallower drawdown wins
    assert C.rank_pick(tie, {"a": -0.9, "b": -0.6})[0] == "b"


# ---- what each state holds ---------------------------------------------------------------------------------------------

def test_weights_of_each_state_and_the_shield_over_the_trend():
    #            trend on, dip, off, off, trend+shield, trend+panic, off+shield, dip+panic
    st = states([1, 0, 0, 0, 1, 1, 0, 0], dip=[0, 1, 0, 0, 0, 0, 0, 1], shield=[0, 0, 0, 0, 1, 1, 1, 1], half=[0, 0, 0, 0, 0, 1, 0, 1])
    w = C.dip_weights(st, on="TQQQ", protect="IEF")
    assert w["TQQQ"].tolist() == [1, 1, 0, 0, 0, 0.5, 0, 0.5] and w["IEF"].tolist() == [0, 0, 1, 1, 1, 0.5, 1, 0.5]
    assert (w.sum(axis=1) == 1).all()
    ablate = {"SMA": [1, 0, 0, 0, 1, 1, 0, 0], "SHIELD": [1, 0, 0, 0, 0, 0.5, 0, 0.5], "DIP": [1, 1, 0, 0, 1, 1, 0, 1]}
    for mode, want in ablate.items():
        assert C.dip_weights(st, on="TQQQ", protect="CASH", mode=mode)["TQQQ"].tolist() == want, mode
    with pytest.raises(ValueError, match="unknown mode"):
        C.dip_weights(st, on="TQQQ", protect="CASH", mode="X")


def test_the_macro_exit_holds_the_1x_fund_only_while_off_and_calm():
    st = states([1, 0, 0, 0, 0], shield=[0, 0, 0, 1, 0])
    alarm = pd.Series([0, 0, 1, 0, 1], st.index)
    w = C.dip_weights(st, on="TQQQ", protect="IEF", alarm=alarm, x1="QQQ")
    assert w["TQQQ"].tolist() == [1, 0, 0, 0, 0] and w["QQQ"].tolist() == [0, 1, 0, 0, 0]       # off and calm: QQQ; the alarm and the shield: IEF
    assert w["IEF"].tolist() == [0, 0, 1, 1, 1] and (w.sum(axis=1) == 1).all()
    with pytest.raises(ValueError, match="together"):
        C.dip_weights(st, on="TQQQ", protect="IEF", alarm=alarm)
    same = C.dip_weights(st, on="TQQQ", protect="TQQQ")                                          # protect == on: the columns add up
    assert same["TQQQ"].tolist() == [1] * 5


def test_the_page_holds_the_fund_until_the_sma_exists():
    st = states([0] * 250)                                                                        # a flat series never turns on
    w = C.page_weight(st)
    assert w[:199].tolist() == [1.0] * 199 and w[199:].tolist() == [0.0] * 51                      # the SMA200 exists from the 200th close
    assert C.page_weight(states([0] * 250, shield=[1] * 250), "FULL")[0] == 0.0                   # the shield still wins in the warm-up
    assert C.sma_ready(5, 3).tolist() == [False, False, True, True, True]


def test_states_of_matches_dip_shield_and_no_roc_drops_the_filter():
    px = walk(500, 4, 0.02)
    cell = "3|35|40|2|100"
    pd.testing.assert_frame_equal(C.states_of(px, cell), dip_shield(px, **C.cell_params(cell)))
    pd.testing.assert_frame_equal(C.states_of(px, cell, no_roc=True), dip_shield(px, **{**C.cell_params(cell), "rising": 0}))


# ---- the page ------------------------------------------------------------------------------------------------------------

def test_fill_next_close_by_hand():
    # a weight decided at t earns from t+2 (NEXT), one session later than CLOSE; 10 bps a side on the change of the weight that earns
    w = np.array([1.0, 1.0, 0.0, 0.0, 1.0])
    on = np.array([0.0, 0.10, 0.10, 0.10, 0.10])
    cash = np.array([0.0, 0.01, 0.01, 0.01, 0.01])
    nxt = C.fill_returns(w, on, cash, "NEXT", 0.001)
    assert nxt == pytest.approx([0.0, 0.10, 0.10, 0.10, 0.01 - 0.002])                            # the exit decided at t=2 acts at t=4, one session after CLOSE
    close = C.fill_returns(w, on, cash, "CLOSE", 0.001)
    assert close == pytest.approx([0.0, 0.10, 0.10, 0.01 - 0.002, 0.01])
    with pytest.raises(ValueError, match="unknown fill"):
        C.fill_returns(w, on, cash, "MID", 0.0)
    with pytest.raises(ValueError, match="gap and the intraday"):
        C.fill_returns(w, on, cash, "OPEN", 0.0)


def test_fill_at_the_open_splits_the_day():
    w = np.array([1.0, 1.0, 0.0, 0.0])
    gap, intra = np.array([0, 0.02, 0.02, 0.02]), np.array([0, 0.03, 0.03, 0.03])
    cash = np.array([0.0, 0.001, 0.001, 0.001])
    out = C.fill_returns(w, intra * 0 + 0.05, cash, "OPEN", 0.0, gap, intra)
    # t=2: a2 = w[0] = 1 earns the gap, a1 = w[1] = 1 the intraday; t=3: a2 = w[1] = 1 the gap, a1 = w[2] = 0 the cash only
    assert out[2] == pytest.approx(1.02 * 1.03 - 1) and out[3] == pytest.approx(1.02 * 1.001 - 1)


def test_page_synthetic_fund_and_cash():
    ndx = pd.Series([100.0, 101.0, 90.0, 91.0], days(4))
    irx = pd.Series([5.0, np.nan, 4.0, 6.0], days(4))
    s = C.page_synthetic(ndx, irx)
    rf = np.array([0.04, 0.05, 0.04, 0.04])                                                       # the first day 4%, then the previous ^IRX, a missing one counting 4.0
    assert s["cash"].to_numpy() == pytest.approx(rf / 252)
    want = 3 * (101 / 100 - 1 + 0.008 / 252) - (0.0088 + 2 * (rf[1] + 0.0045)) / 252
    assert s["fund"].iloc[1] == pytest.approx(want) and s["fund"].iloc[0] == 0.0
    crash = C.page_synthetic(pd.Series([100.0, 50.0], days(2)), pd.Series([4.0, 4.0], days(2)))
    assert crash["fund"].iloc[1] == -0.95                                                         # the daily floor


def test_page_real_uses_the_adjusted_scale_and_the_open():
    t = pd.DataFrame({"o": [10.0, 10.5, 11.0], "c": [10.0, 11.0, 12.0], "adj_c": [5.0, 5.5, 6.6]}, days(3))
    irx = pd.Series([4.0, np.nan, 5.0], days(3))
    r = C.page_real(t, irx)
    assert r["fund"].tolist() == pytest.approx([0.0, 0.10, 0.2]) and r["gap"].iloc[1] == pytest.approx(5.25 / 5.0 - 1) and r["intra"].iloc[1] == pytest.approx(5.5 / 5.25 - 1)
    assert r["cash"].tolist() == pytest.approx([0.0, 0.04 / 252, 0.04 / 252])                     # the previous day's rate, carried over the missing one


def test_nav_cagr_mdd():
    r = pd.Series([0.1, -0.5, 0.0], pd.to_datetime(["2020-01-01", "2020-01-02", "2021-01-01"]))
    cagr, mdd = C.nav_cagr_mdd(r)
    assert mdd == pytest.approx(-0.5) and cagr == pytest.approx(0.55 ** (365.25 / 366) - 1)


# ---- the path engine's columns and scenarios -----------------------------------------------------------------------------

def levels(n=40):
    idx = days(n)
    rng = np.random.default_rng(1)
    cols = {k: 100 * np.cumprod(1 + rng.normal(0.0004, s, n)) for k, s in (("QQQ", 0.012), ("QLD", 0.024), ("TQQQ", 0.036), ("SPY", 0.01), ("SSO", 0.02), ("UPRO", 0.03), ("IEF", 0.004), ("ZROZ", 0.008))}
    cols["CASH"] = 100 * np.cumprod(np.full(n, 1.0001))
    return pd.DataFrame(cols, idx)


def test_sample_frame_columns_cash_fill_and_alarm():
    lv = levels()
    lv.loc[lv.index[:10], "IEF"] = np.nan                                                          # IEF starts later: cash before it
    alarm = pd.Series(0, lv.index[5:])                                                             # an alarm that starts later counts as on
    r = C.sample_frame(lv, "NDX", alarm, lv.index[2], lv.index[-1])
    assert list(r) == list(C.SAMPLE) and r.index[0] == lv.index[2]
    assert r["X3"].iloc[3] == pytest.approx(lv["TQQQ"].iloc[5] / lv["TQQQ"].iloc[4] - 1) and r["IEF"].iloc[0] == r["CASH"].iloc[0]
    assert r["ALARM"].iloc[0] == 1.0 and r["ALARM"].iloc[-1] == 0.0
    spx = C.sample_frame(lv, "SPX", alarm, lv.index[2], lv.index[-1])
    assert spx["X3"].iloc[3] == pytest.approx(lv["UPRO"].iloc[5] / lv["UPRO"].iloc[4] - 1)
    with pytest.raises(ValueError, match="'NDX' or 'SPX'"):
        C.sample_frame(lv, "EU", alarm, lv.index[2], lv.index[-1])
    with pytest.raises(ValueError, match="no session"):
        C.sample_frame(lv, "NDX", alarm, "2030-01-01", "2030-02-01")


def test_expand_derives_the_half_legs_after_the_shift():
    r = C.sample_frame(levels(), "NDX", pd.Series(0, levels().index), "2000-01-04", "2030-01-01")
    S = r.to_numpy(np.float32)[None]
    R = C.expand(S)
    assert R.shape == (1, len(r), 13) and R[0, :, C.ALARM].tolist() == r["ALARM"].tolist()
    assert R[0, 3, C.HC3] == pytest.approx(0.5 * (r["X3"].iloc[3] + r["CASH"].iloc[3])) and R[0, 3, C.HI2] == pytest.approx(0.5 * (r["X2"].iloc[3] + r["IEF"].iloc[3]))
    cut = C.shifted_frame(r, "NDX", idx=-0.0252)
    Rc = C.expand(cut.to_numpy(np.float32)[None])
    assert Rc[0, 3, C.HC3] == pytest.approx(0.5 * (r["X3"].iloc[3] - 3 * 0.0001 + r["CASH"].iloc[3]), abs=1e-6)       # the half leg carries the shifted fund


def test_scenario_shifts_on_the_two_universes():
    r = pd.DataFrame({"X1": [0.01] * 3, "X2": [0.02] * 3, "X3": [0.03] * 3, "SPY": [0.005] * 3, "UPRO": [0.015] * 3, "IEF": 0.0, "CASH": 0.0, "ZROZ": 0.0, "ALARM": 0.0}, days(3))
    n = C.shifted_frame(r, "NDX", idx=-0.252, lev=0.252)
    assert n["X1"].iloc[0] == pytest.approx(0.01 - 0.001) and n["X2"].iloc[0] == pytest.approx(0.02 - 0.002 - 0.001) and n["X3"].iloc[0] == pytest.approx(0.03 - 0.003 - 0.002)
    assert n["SPY"].iloc[0] == 0.005 and n["UPRO"].iloc[0] == pytest.approx(0.015 - 0.002)
    s = C.shifted_frame(r, "SPX", idx=-0.252)
    assert s["X1"].iloc[0] == pytest.approx(0.01 - 0.001)
    assert s["SPY"].iloc[0] == pytest.approx(0.005 - 0.001) and s["UPRO"].iloc[0] == pytest.approx(0.015 - 0.003) and s["X3"].iloc[0] == pytest.approx(0.03 - 0.003)
    with pytest.raises(ValueError, match="'NDX' or 'SPX'"):
        C.shifted_frame(r, "EU")
    sc = C.scenario_frames(r, "NDX")
    assert list(sc) == ["b63", "b21", "b252", "b756", "cut", "fin"] and sc["b21"][1] == 21 and sc["cut"][1] == 63
    assert sc["cut"][0]["X1"].mean() == pytest.approx(r["SPY"].mean())                             # the Nasdaq's mean is moved to the S&P's
    assert C.scenario_frames(r, "SPX")["cut"][0]["X1"].iloc[0] == pytest.approx(0.01 - 0.02 / 252)
    flat = C.ief_flat(r.assign(IEF=[0.001, 0.002, 0.003], CASH=0.001))
    assert flat["IEF"].mean() == pytest.approx(flat["CASH"].mean())


# ---- the decisions of the engine -----------------------------------------------------------------------------------------

def test_codes_dip_by_hand():
    trend, dip, shield, half = (np.array([r]) for r in ([1, 0, 0, 0, 1, 1, 0], [0, 1, 0, 0, 0, 0, 0], [0, 0, 0, 0, 1, 1, 1], [0, 0, 0, 0, 0, 1, 0]))
    alarm = np.array([[0, 0, 0, 1, 0, 0, 0]])
    cash = C.codes_dip(trend, dip, shield, half, alarm, x=C.X3, protect="CASH", macro=False)
    assert cash[0].tolist() == [C.X3, C.X3, C.CASH, C.CASH, C.CASH, C.HC3, C.CASH]
    macro = C.codes_dip(trend, dip, shield, half, alarm, x=C.X3, protect="IEF", macro=True)
    assert macro[0].tolist() == [C.X3, C.X3, C.X1, C.IEF, C.IEF, C.HI3, C.IEF]                      # off and calm: the 1x fund; the alarm and the shield: IEF; the panic: the half leg
    assert C.codes_dip(trend, dip, shield, half, alarm, x=C.X2, protect="IEF", macro=False)[0][5] == C.HI2
    with pytest.raises(ValueError, match="x must be X2 or X3"):
        C.codes_dip(trend, dip, shield, half, alarm, x=C.X1, protect="CASH", macro=False)


def paths(P=3, T=700, seed=2):
    rng = np.random.default_rng(seed)
    vol = rng.uniform(0.008, 0.03, P)[:, None]
    S = np.empty((P, T, 9), np.float32)
    for k, scale in enumerate((1.0, 2.0, 3.0, 1.0, 3.0, 0.3, 0.0, 0.5)):
        S[:, :, k] = rng.normal(0.0003 * scale, 1.0, (P, T)) * vol * scale if scale else 0.0001
    S[:, :, 3] = S[:, :, 0]
    S[:, :, 8] = (rng.random((P, T)) < 0.3).astype(np.float32)
    return C.expand(S)


SPECS = {"X3_BH": ("bh", C.X3), "SMA_X3": ("sma", C.X3, C.IEF, "x1"), "TAT-SMA200": ("sma", C.UPRO, C.IEF, "spy"), "MACRO": ("macro_sma",), "DIP": ("dip", C.DEFAULT, C.X3, "CASH", False),
         "ADOPTED": ("dip", C.ADOPTED, C.X3, "IEF", True), "OCTA": ("octa", C.X3)}


def test_make_codes_are_the_oq_tools_states_path_by_path():
    R = paths()
    codes = C.make_codes(R, SPECS)
    assert set(codes) == set(SPECS) and all(v.shape == R.shape[:2] and v.dtype == np.int8 for v in codes.values())
    assert (codes["X3_BH"] == C.X3).all()
    for p in range(R.shape[0]):
        lvl = pd.Series(np.cumprod(1.0 + R[p, :, C.X1].astype(np.float64)))
        st = dip_shield(lvl, **C.cell_params(C.DEFAULT))
        want = C.codes_dip(st["trend"].to_numpy()[None], st["dip"].to_numpy()[None], st["shield"].to_numpy()[None], st["half"].to_numpy()[None], R[p:p + 1, :, C.ALARM], x=C.X3, protect="CASH", macro=False)[0]
        assert (codes["DIP"][p] == want).all()
    assert set(np.unique(codes["OCTA"])) <= {C.X3, C.ZROZ} and set(np.unique(codes["MACRO"])) <= {C.UPRO, C.SPY, C.IEF}
    with pytest.raises(ValueError, match="unknown strategy kind"):
        C.make_codes(R, {"x": ("nope",)})


def test_the_decisions_do_not_look_ahead():
    R = paths(P=2, T=640, seed=6)
    full = C.make_codes(R, SPECS)
    for t in (300, 450, 600):
        cut = C.make_codes(R[:, :t + 1], SPECS)
        for k in SPECS:
            assert (cut[k][:, t] == full[k][:, t]).all(), (k, t)


def test_run_specs_account_of_a_flat_path_and_of_a_buy_and_hold():
    R = np.zeros((2, 300, 13), np.float32)
    flat = C.run_specs(R, {"X3_BH": ("bh", C.X3)}, [40])
    assert flat[("X3_BH", 40, "liq")] == pytest.approx([1 - C.COST] * 2) and flat[("X3_BH", 40, "mdd")] == pytest.approx([-C.COST] * 2)            # the entry cost is the only drawdown
    R[:, :, C.X3] = 0.001
    grow = C.run_specs(R, {"X3_BH": ("bh", C.X3)}, [40])
    assert grow[("X3_BH", 40, "liq")][0] == pytest.approx((1 - C.COST) * 1.001 ** 39 - 0.15 * ((1 - C.COST) * 1.001 ** 39 - (1 - C.COST)), rel=1e-4)   # the 15% tax on the whole gain at the liquidation


def test_scenario_is_reproducible_and_does_not_depend_on_the_chunking_seed_order():
    rows = np.random.default_rng(9).normal(0.0004, 0.01, (900, 9)).astype(np.float32)
    rows[:, 8] = 0.0
    kw = {"paths": 4, "chunk": 2, "T": C.WARM + 300, "marks": (300,)}
    specs = {"X3_BH": ("bh", C.X3), "DIP": ("dip", C.DEFAULT, C.X3, "CASH", False)}
    a = C.run_scenario(rows, 63, specs, **kw)
    b = C.run_scenario(rows, 63, specs, **kw)
    assert all((a[k] == b[k]).all() for k in a) and len(a[("DIP", 300, "liq")]) == 4
    c = C.run_scenario(rows, 63, specs, **kw, seed=1)
    assert not (c[("DIP", 300, "liq")] == a[("DIP", 300, "liq")]).all()
    with pytest.raises(ValueError, match="multiple of chunk"):
        C.run_scenario(rows, 63, specs, paths=5, chunk=2, T=C.WARM + 300, marks=(300,))


def test_scenario_with_two_workers_gives_the_same_numbers():
    rows = np.random.default_rng(9).normal(0.0004, 0.01, (900, 9)).astype(np.float32)
    rows[:, 8] = 0.0
    kw = {"paths": 4, "chunk": 2, "T": C.WARM + 300, "marks": (300,)}
    one = C.run_scenario(rows, 63, {"X3_BH": ("bh", C.X3)}, **kw)
    two = C.run_scenario(rows, 63, {"X3_BH": ("bh", C.X3)}, **kw, workers=2)
    assert all((one[k] == two[k]).all() for k in one)


def test_history_windows_cut_the_whole_history_by_window():
    n = 252 * 2 + 60
    idx = days(n)
    rng = np.random.default_rng(3)
    S = pd.DataFrame(rng.normal(0.0004, 0.01, (n, 9)), idx, columns=list(C.SAMPLE))
    S["ALARM"] = 0.0
    win = C.history_windows(S, {"X3_BH": ("bh", C.X3), "DIP": ("dip", C.DEFAULT, C.X3, "CASH", False)}, 1)
    assert win["n"] == 252 and len(win["dates"]) == len(range(252, n - 252 + 1, 21)) and win["dates"][0] == idx[252] and win["ends"][0] == idx[252 + 251]
    liq = win["res"][("X3_BH", 252, "liq")]
    first = (1 - C.COST) * np.prod(1 + S["X3"].to_numpy()[253:252 + 252])                          # the window earns from the session after the entry; before tax
    assert len(liq) == len(win["dates"]) and liq[0] < first * 1.0001
    assert C.history_windows(S, {"X3_BH": ("bh", C.X3)}, 5) is None                                # no window of 5 years fits
