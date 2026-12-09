"""The rules of study trend-sleeve/006 on synthetic data: offline, no market store. The path engine (it matches the common simulator, the tax is paid on the first session of the next year, a loss does not offset across years, a switch
trades one session late, the mix rebalances every 252 sessions), the states (no look-ahead, rule 08's thresholds, the legacy AR(1)), the historical windows, the Monte Carlo (the same seed gives the same paths whatever
the number of workers, the HMM recovers a synthetic chain, the crash row still sums to 1, the shift of the mean), the Kelly arithmetic by hand and the rotation weights."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.core import sim  # noqa: E402
from oq_tools.signals.trend import ar1_signal  # noqa: E402


def days(n: int, start: str = "2000-01-03") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def panel(n: int, seed: int = 0, mu: float = 0.0005, vol: float = 0.012) -> np.ndarray:
    """Returns of the six vehicles (1 path x n sessions x 6): the 2x and 3x are exact multiples, SPY is 0.8 of the index and IEF is a calm asset."""
    rng = np.random.default_rng(seed)
    x = rng.normal(mu, vol, n)
    x[0] = 0.0
    return np.stack([x, 2 * x, 3 * x, 0.8 * x, 2.4 * x, rng.normal(0.0002, 0.004, n)], axis=1)[None]


# ---- the loaders and the legs ---------------------------------------------------------------------------------

def test_the_loaders_bring_the_earlier_studies():
    assert C.load_021().leg_levels is not None and C.load_020().octa_state is not None and C.load_019().curve is not None and C.load_018().p_beats is not None
    assert C.load_017().diff_equity is not None and C.load_015().cited is not None and C.load_013().position is not None
    assert C.load_run_013().Setup is not None and C.load_run_015().BASE_F is not None


def test_the_legs_take_the_expense_ratio_before_the_launch_and_the_real_fund_after():
    idx = days(600, "1999-01-04")
    rng = np.random.default_rng(1)
    base = lambda: pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.01, len(idx))), idx)  # noqa: E731
    cols = {"SPYSIM": base(), "QQQSIM": base(), "CASHX": pd.Series(np.cumprod(np.full(len(idx), 1.0001)), idx)}
    for fund, sim_name in C.SIM_OF.items():
        cols[sim_name] = base()
        cols[fund] = cols[sim_name].iloc[300:] * 1.0     # the real fund from the 300th session on
    for ticker in C.MOD12.values():
        cols[ticker] = base()
    lv = C.leg_levels(pd.DataFrame(cols))
    assert list(lv.columns) == list(C.LEGS)
    r_sim = cols["TQQQSIM"].pct_change()
    r_leg = lv["TQQQ"].pct_change()
    assert (r_leg.iloc[5] - (r_sim.iloc[5] - C.ER_PRE["TQQQ"] / 252)) == pytest.approx(0.0, abs=1e-12)       # before the launch: the simulation less the ratio
    assert (r_leg.iloc[-1] - cols["TQQQ"].pct_change().iloc[-1]) == pytest.approx(0.0, abs=1e-12)               # after: the real fund
    assert lv["SPY"].equals(cols["SPYSIM"] / cols["SPYSIM"].iloc[0]) or lv["SPY"].pct_change().iloc[3] == pytest.approx(cols["SPYSIM"].pct_change().iloc[3])


def test_returns_pick_the_vehicles_of_each_universe_and_fill_ief_with_cash():
    idx = days(40, "1940-01-02")
    lv = pd.DataFrame({c: np.cumprod(np.full(40, 1.0 + 0.001 * (i + 1))) for i, c in enumerate(C.LEGS)}, idx)
    lv["IEF"] = np.where(np.arange(40) < 20, np.nan, lv["IEF"])
    nd = C.returns(lv, "NDX", "1940-01-02", "1940-02-20")
    assert nd["X1"].iloc[0] == pytest.approx(lv["QQQ"].pct_change().iloc[1]) and nd["X3"].iloc[0] == pytest.approx(lv["TQQQ"].pct_change().iloc[1])
    sp = C.returns(lv, "SPX", "1940-01-02", "1940-02-20")
    assert sp["X1"].iloc[0] == pytest.approx(lv["SPY"].pct_change().iloc[1]) and sp["X3"].iloc[0] == pytest.approx(lv["UPRO"].pct_change().iloc[1])
    assert sp["IEF"].iloc[0] == pytest.approx(sp["CASH"].iloc[0]) and len(sp) == len(nd)                    # IEF is cash while IEFSIM does not exist
    with pytest.raises(ValueError, match="universe must be"):
        C.returns(lv, "EU", "1940-01-02", "1940-02-20")
    with pytest.raises(ValueError, match="no session"):
        C.returns(lv, "NDX", "1950-01-02", "1950-02-20")


# ---- the states -----------------------------------------------------------------------------------------------

def test_rule_08_is_on_above_one_off_below_a_half_and_held_between():
    rng = np.random.default_rng(2)
    px = pd.Series(100 * np.cumprod(1 + rng.normal(0.0006, 0.008, 1500)), days(1500))
    got = C.stretched_state(px)
    dz = (px / px.rolling(200).mean() - 1) / (np.log(px).diff().rolling(252).std() * np.sqrt(252))
    ref, cur = [], 0
    for v in dz:
        if v > 1.0:
            cur = 1
        elif v < 0.5:
            cur = 0
        ref.append(cur)
    assert (got.to_numpy() == np.array(ref)).all() and 0 < got.mean() < 1                              # it moves, in both directions
    assert got.iloc[:252].sum() == 0                                                                  # off until the volatility exists


def test_no_state_changes_at_t_when_the_path_is_cut_at_t():
    R = panel(C.WARM + 700, seed=5)
    x1 = np.cumprod(1 + R[0, :, C.X1])
    spy = np.cumprod(1 + R[0, :, C.SPY])
    full = C.codes_of(C.path_states(x1, spy))
    for t in (300, 450, 600, 800):
        cut = C.codes_of(C.path_states(x1[: t + 1], spy[: t + 1]))
        assert all(int(cut[s][t]) == int(full[s][t]) for s in full)


def test_the_codes_of_each_strategy():
    st = {k: np.array([0, 1, 1, 0]) for k in ("sma", "aroon", "spy")}
    st["ext"] = np.array([0, 0, 1, 0])
    c = C.codes_of(st)
    assert list(c["TAT-NDX200"]) == [C.IEF, C.X3, C.X3, C.IEF] and list(c["SMA_X2"]) == [C.IEF, C.X2, C.X2, C.IEF] and list(c["AROON_X3"]) == [C.IEF, C.X3, C.X3, C.IEF]
    assert list(c["R08"]) == [C.IEF, C.X3, C.X1, C.IEF]                                                # stretched: back to the 1x fund
    assert list(c["TAT-SMA200"]) == [C.IEF, C.UPRO, C.UPRO, C.IEF] and set(c["X1_BH"]) == {C.X1} and set(c["SPY_BH"]) == {C.SPY}


def test_the_legacy_ar1_of_a_30_return_window_is_29_pairs():
    """The legacy computed the AR(1) over a window of 30 returns with 29 pairs: that is `ar1_signal(px, 29)`, not 31 as the registered note says."""
    rng = np.random.default_rng(1)
    px = pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.01, 600)), days(600))

    def legacy(window):
        a, b = window[:-1], window[1:]
        return 0.0 if a.std() == 0 or b.std() == 0 else float(np.corrcoef(a, b)[0, 1])

    r = px.pct_change().dropna()
    leg = (r.rolling(30, min_periods=30).apply(legacy, raw=True) > 0).astype(int)
    mask = r.rolling(30).count() == 30
    assert (ar1_signal(px, 29).reindex(leg.index)[mask] == leg[mask]).all()
    assert (ar1_signal(px, 31).reindex(leg.index)[mask] != leg[mask]).any()


# ---- the account ----------------------------------------------------------------------------------------------

def test_the_engine_matches_the_common_simulator_within_the_legacys_tolerance():
    n = C.WARM + 2520
    R = panel(n, seed=3)
    dates = days(n)
    px = pd.Series(100 * np.cumprod(1 + R[0, :, C.X1]), dates)
    on = (px > px.rolling(100).mean()).astype(int).to_numpy()
    code = np.where(on == 1, C.X3, C.IEF).astype(np.int8)[None]
    yr = dates.year.to_numpy()[C.WARM:]
    ny = np.zeros(len(yr), bool)
    ny[1:] = yr[1:] != yr[:-1]
    out = C.run_single(R, code, [len(yr)], newyear=ny)[len(yr)]
    closes = pd.DataFrame({"X3": np.cumprod(1 + R[0, :, C.X3]), "IEF": np.cumprod(1 + R[0, :, C.IEF])}, dates)
    w = pd.DataFrame(0.0, dates, ["X3", "IEF"])
    for t in range(C.WARM - 1, n - 1):                        # decided at the close of t, traded at the close of t + 1
        w.iloc[t + 1, 0 if code[0, t] == C.X3 else 1] = 1.0
    res = sim.simulate(w, closes, closes, start=dates[C.WARM], exec="close", cost=C.COST, rebalance="on_change", min_change=0.0, tax_rate=C.TAX, initial=1.0)
    years = len(yr) / 252
    cagr_engine, cagr_sim = out["liq"][0] ** (1 / years) - 1, res.net.liquidation_after_tax ** (1 / years) - 1
    assert abs(cagr_engine - cagr_sim) < 0.002 and out["liq"][0] <= out["raw"][0] + 1e-12


def test_held_never_selling_pays_the_tax_only_at_the_final_liquidation():
    n = C.WARM + 400
    R = np.zeros((1, n, 6))
    R[0, :, C.X3] = 0.002
    code = np.full((1, n), C.X3, np.int8)
    out = C.run_single(R, code, [399])[399]
    start = 1 - C.COST
    final = start * 1.002 ** 398                               # the return of session 1 to 398: the mark is read after session 398
    assert out["raw"][0] == pytest.approx(final, rel=1e-9)                                  # nothing realised, so no tax has been paid
    assert out["liq"][0] == pytest.approx(final - C.TAX * (final - start), rel=1e-9)


def test_the_tax_of_a_year_is_paid_on_the_first_session_of_the_next_and_a_loss_does_not_carry():
    n = C.WARM + 300
    R = np.zeros((1, n, 6))
    R[0, C.WARM + 1:C.WARM + 51, C.X3] = 0.01                  # a gain in the first year ...
    code = np.full((1, n), C.IEF, np.int8)
    code[0, C.WARM - 1:C.WARM + 49] = C.X3                    # held in X3 for 50 sessions, then sold into IEF
    ny = np.zeros(300, bool)
    ny[200] = True                                           # the next tax year starts on session 200
    out = C.run_single(R, code, [250], newyear=ny, keep=True)
    nav = out["nav"][0]
    gain_before = nav[199]
    assert nav[200] == pytest.approx(gain_before - C.TAX * (gain_before - (1 - C.COST)), rel=1e-3)                       # 15% of the gain realised by the sale
    assert nav[200] < nav[199]                                # the tax leaves on the first session of the year
    # a loss in a later year does not give the tax back
    R2 = R.copy()
    R2[0, C.WARM + 210:C.WARM + 230, C.IEF] = -0.01
    out2 = C.run_single(R2, code, [250], newyear=ny, keep=True)
    assert out2["nav"][0][200] == pytest.approx(nav[200])     # the same payment: the later loss is not carried back


def test_the_tax_due_never_exceeds_the_wealth_and_the_wealth_is_never_negative():
    # a gain realised by a sale, then the asset held collapses: the tax due on the year's gain is more than what is left
    n = C.WARM + 300
    R = np.zeros((1, n, 6))
    R[0, C.WARM + 1, C.X3] = 1.0                               # +100% in session 1
    R[0, C.WARM + 60, C.IEF] = -1.0                            # the position is wiped out after the sale into IEF
    code = np.full((1, n), C.IEF, np.int8)
    code[0, C.WARM - 1:C.WARM + 10] = C.X3                    # X3 for the first sessions, then sold
    ny = np.zeros(300, bool)
    ny[200] = True
    with np.errstate(all="raise"):                            # a wealth of exactly zero must not divide by itself
        out = C.run_single(R, code, [250], newyear=ny, keep=True)
    assert (out["nav"][0] >= 0).all()
    assert out[250]["raw"][0] >= 0 and out[250]["liq"][0] >= 0
    raw, liq = C._snap(np.array([0.01]), np.array([1.0]), np.array([2.0]))
    assert raw[0] == 0.0 and liq[0] == 0.0                     # the account cannot go below zero


def test_a_switch_trades_one_session_after_the_decision_and_costs_both_sides():
    n = C.WARM + 20
    R = np.zeros((1, n, 6))
    R[0, :, C.X3] = 0.0
    R[0, :, C.IEF] = 0.001
    code = np.full((1, n), C.X3, np.int8)
    code[0, C.WARM + 4:] = C.IEF                              # decided at the close of session WARM + 4
    nav = C.run_single(R, code, [10], keep=True)["nav"][0]
    # the switch happens on the close of session WARM + 5 (engine day 5): nothing earned before, and the first IEF return is on day 6
    assert nav[4] == pytest.approx(1 - C.COST) and nav[5] == pytest.approx((1 - C.COST) * (1 - 2 * C.COST))
    assert nav[6] == pytest.approx(nav[5] * 1.001)


def test_the_mix_rebalances_every_252_sessions_and_the_contribution_is_invested():
    n = C.WARM + 600
    R = np.zeros((1, n, 6))
    R[0, :, C.X3] = 0.002
    R[0, :, C.IEF] = 0.0
    out = C.run_mix(R, [C.X3, C.IEF], [0.5, 0.5], [599])
    assert 0.5 < out[599]["raw"][0] / ((1 - C.COST) * (0.5 * 1.002 ** 598 + 0.5)) < 1.5     # a mix of the two, not all in one
    flat = C.run_mix(np.zeros((1, n, 6)), [C.X3, C.IEF], [0.5, 0.5], [599])
    assert flat[599]["raw"][0] == pytest.approx(1 - C.COST, rel=1e-9)                       # no return: only the entry cost
    with_c = C.run_single(np.zeros((1, n, 6)), np.full((1, n), C.IEF, np.int8), [43], contrib=0.01, every=21)[43]["raw"][0]
    assert with_c == pytest.approx((1 - C.COST) + 2 * 0.01 * (1 - C.COST), rel=1e-9)         # two contributions by session 42


def test_too_short_a_path_is_refused():
    with pytest.raises(ValueError, match="at least"):
        C.run_single(np.zeros((1, C.WARM + 1, 6)), np.zeros((1, C.WARM + 1), np.int8), [1])


# ---- the historical windows -----------------------------------------------------------------------------------

def test_the_windows_enter_every_21_sessions_after_the_warm_up_and_follow_the_calendar_year():
    n = 1100
    idx = days(n, "2000-01-03")
    r = pd.DataFrame(panel(n, seed=7)[0], idx, columns=list(C.COLS))
    w = C.history_windows(r, 1)
    expected = np.arange(C.WARM, n - 252 + 1, 21)
    assert list(w["dates"]) == list(idx[expected]) and w["n"] == 252
    assert set(w["res"]) == set(C.STRATS) and w["res"]["X1_BH"][252]["liq"].shape == (len(expected),)
    assert C.history_windows(r, 5) is None                                                    # no window of 5 years in 1,100 sessions
    s = C.summarize_mark(w["res"], 1, 252, dates=w["dates"])
    assert s["X1_BH"]["p_beat_x1"] == 0.0 and s["X1_BH"]["ratio_median"] == pytest.approx(1.0) and "worst_entry" in s["X3_BH"]


# ---- the Monte Carlo ------------------------------------------------------------------------------------------

def test_the_same_seed_gives_the_same_paths_whatever_the_number_of_workers():
    r = pd.DataFrame(panel(900, seed=1)[0], columns=list(C.COLS)).iloc[1:]
    spec = ("boot", r.to_numpy(np.float32), 21)
    a = C.run_scenario(spec, paths=4, chunk=2, T=C.WARM + 40, workers=1, marks=(30,))
    b = C.run_scenario(spec, paths=4, chunk=2, T=C.WARM + 40, workers=2, marks=(30,))
    assert a.keys() == b.keys() and all(np.array_equal(a[k], b[k]) for k in a)
    other = C.run_scenario(spec, paths=4, chunk=2, T=C.WARM + 40, workers=1, seed=1, marks=(30,))
    assert not np.array_equal(a[("X3_BH", 30, "liq")], other[("X3_BH", 30, "liq")])
    with pytest.raises(ValueError, match="multiple of chunk"):
        C.run_scenario(spec, paths=5, chunk=2, T=C.WARM + 40)


def test_the_bootstrap_resamples_the_rows_together():
    h = panel(400, seed=2)[0].astype(np.float32)
    p = C.boot(h, 3, 300, 21, 0)
    assert p.shape == (3, 300, 6)
    rows = {tuple(x) for x in h}
    assert all(tuple(x) in rows for x in p[0])                                                  # every simulated row is a row of the sample


def test_the_shifts_move_the_mean_of_each_leg_by_its_leverage():
    r = pd.DataFrame(panel(300, seed=4)[0], columns=list(C.COLS))
    s = C.shifted(r, idx=0.0252)                                                                # 1 basis point a day
    d = s - r
    assert d["X1"].iloc[0] == pytest.approx(0.0001) and d["X2"].iloc[0] == pytest.approx(0.0002) and d["X3"].iloc[0] == pytest.approx(0.0003) and d["UPRO"].iloc[0] == 0.0
    c = C.shifted(r, lev=0.0252)
    assert (c - r)["X2"].iloc[0] == pytest.approx(-0.0001) and (c - r)["X3"].iloc[0] == pytest.approx(-0.0002) and (c - r)["UPRO"].iloc[0] == pytest.approx(-0.0002)


def test_the_crash_row_doubles_and_the_rows_still_sum_to_one():
    t = np.array([[0.9, 0.07, 0.03], [0.03, 0.95, 0.02], [0.01, 0.02, 0.97]])
    d = C.crash_doubled(t)
    assert d.sum(axis=1) == pytest.approx(np.ones(3)) and d[1, 0] == pytest.approx(0.06) and d[2, 0] == pytest.approx(0.02) and (d[0] == t[0]).all()
    assert C.stationary(d)[0] > C.stationary(t)[0]
    with pytest.raises(ValueError, match="cannot be doubled"):
        C.crash_doubled(np.array([[0.5, 0.5], [0.6, 0.4]]))


def test_the_hmm_recovers_a_synthetic_chain():
    rng = np.random.default_rng(0)
    trans = np.array([[0.95, 0.05], [0.08, 0.92]])
    means = np.array([[-0.004, -0.004, 0.0002], [0.001, 0.0008, 0.0002]])
    sd = np.array([[0.03, 0.025, 0.004], [0.008, 0.006, 0.004]])
    s, rows = 1, []
    for _ in range(3000):
        s = rng.choice(2, p=trans[s])
        rows.append(rng.normal(means[s], sd[s]))
    r = pd.DataFrame(np.expm1(np.array(rows)), columns=list(C.PRIM))
    h = C.fit_hmm(r, n_states=2, n_init=2, n_iter=60)
    assert h["trans"].sum(axis=1) == pytest.approx(np.ones(2)) and h["means"][0, 0] < h["means"][1, 0]                       # crash first
    assert h["trans"][0, 0] == pytest.approx(0.95, abs=0.04) and h["trans"][1, 1] == pytest.approx(0.92, abs=0.04)
    assert h["means"][0, 0] == pytest.approx(-0.004, abs=0.002) and np.sqrt(h["covs"][0][0, 0]) == pytest.approx(0.03, abs=0.004)
    p = C.hmm_paths({"cash": 0.0001, "c": {2: 0.01, 3: 0.02, "u": 0.02}}, h, 4, 300, 1)
    assert p.shape == (4, 300, 6) and np.isfinite(p).all() and p.min() >= -0.99
    p2 = C.hmm_paths({"cash": 0.0001, "c": {2: 0.01, 3: 0.02, "u": 0.02}}, h, 4, 300, 1, crash2=True)
    assert p2.shape == p.shape


def test_the_student_t_paths_derive_the_leveraged_funds_and_floor_returns():
    r = pd.DataFrame(panel(500, seed=6)[0], columns=list(C.COLS))
    r["CASH"] = 0.0001
    b = C.param(r.iloc[1:])
    assert set(b["c"]) == {2, 3, "u"} and b["cov"].shape == (3, 3)
    p = C.t_paths(b, 5, 200, 0)
    assert p.shape == (5, 200, 6) and p.min() >= -0.99
    assert C.make_paths(("t", b), 2, 50, 1).shape == (2, 50, 6)
    with pytest.raises(ValueError, match="unknown scenario"):
        C.make_paths(("x",), 1, 1, 0)


def test_the_scenarios_are_the_eleven_of_the_meta():
    r = pd.DataFrame(panel(500, seed=8)[0], columns=list(C.COLS)).iloc[1:]
    r["CASH"] = 0.0001
    spx = r.copy()
    h = {"trans": np.array([[0.9, 0.05, 0.05], [0.03, 0.95, 0.02], [0.01, 0.02, 0.97]]), "means": np.zeros((3, 3)), "covs": np.stack([np.eye(3) * 1e-4] * 3)}
    sc, info = C.scenarios(r, spx, h)
    assert list(sc) == ["C1", "C2a", "C2b", "C3", "C4a", "C4b", "C5a", "C5b", "C6", "C7", "E1"] and set(sc) - set(C.META["monte_carlo"]["scenarios"]) == set()
    assert {k for k, (_, contrib) in sc.items() if contrib} == {"C1", "C3", "C4a"} and sc["C2a"][0][2] == 21 and sc["C2b"][0][2] == 252 and sc["E1"][0][2] == 756
    assert info["hmm"]["pi_crash2"][0] > info["hmm"]["pi"][0]


def test_the_summary_reads_the_paired_probabilities_and_the_invested_capital():
    R = np.concatenate([panel(C.WARM + 300, seed=s) for s in range(6)])
    res = C.run_all(R, [100, 250])
    s = C.summarize_mark(res, 1, 250, contrib=0.0)
    assert 0.0 <= s["p_r08_beats_tat"] <= 1.0 and 0.0 <= s["p_aroon3_beats_tat"] <= 1.0 and s["invested"] == 1.0
    assert s["X1_BH"]["p_beat_x1"] == 0.0 and s["X3_BH"]["years_below_p95"] >= s["X3_BH"]["years_below_median"] and s["X3_BH"]["mdd_worst"] <= s["X3_BH"]["mdd_median"]
    c = C.run_all(R, [250], contrib=0.01)
    sc = C.summarize_mark(c, 1, 250, contrib=0.01)
    assert sc["invested"] == pytest.approx(1 + 0.01 * (249 // 21)) and sc["X1_BH"]["cagr_median"] is None


def test_the_scenario_summary_has_one_entry_per_horizon():
    n = C.T_MC
    R = panel(n, seed=9)
    R = np.concatenate([R, panel(n, seed=10)])
    res = C.run_all(R, C.MARKS.values())
    flat = {(s, m, k): v for s, d in res.items() for m, x in d.items() for k, v in x.items()}
    out = C.summarize_scenario(flat)
    assert set(out) == {10, 20, 30} and out[20]["X1_BH"]["ratio_median"] == pytest.approx(1.0) and out[10]["invested"] == 1.0


# ---- the Kelly arithmetic -------------------------------------------------------------------------------------

def test_kelly_by_hand():
    x = np.tile([0.02, 0.0], 500)
    r = pd.DataFrame({"X1": x, "X2": 2 * x, "X3": 3 * x, "CASH": 0.0})
    k = C.kelly(r)
    mu, sigma = 0.01 * 252, x.std(ddof=1) * np.sqrt(252)
    assert k["mu_excess"] == pytest.approx(mu) and k["sigma"] == pytest.approx(sigma) and k["k_star"] == pytest.approx(mu / sigma ** 2)
    assert k["g_formula"][1] == pytest.approx(mu - sigma ** 2 / 2) and k["g_formula"][2] == pytest.approx(2 * mu - 2 * sigma ** 2) and k["cost"][2] == pytest.approx(0.0)
    assert k["g_realized"][1] == pytest.approx(np.log1p(x).mean() * 252)
    assert k["sigma_breakeven_3x_vs_1x"] == pytest.approx(np.sqrt(2 * mu / 4))


# ---- the rotation rules ---------------------------------------------------------------------------------------

def sims(n: int = 3200, seed: int = 0) -> dict:
    cal = days(n, "1990-01-02")
    rng = np.random.default_rng(seed)
    mk = lambda mu, vol: pd.Series(100 * np.cumprod(1 + rng.normal(mu, vol, n)), cal)  # noqa: E731
    return {"cal": cal, "spy": mk(0.0004, 0.01), "qqq": mk(0.0005, 0.012), "qld": mk(0.001, 0.024), "zroz": mk(0.0002, 0.011)}


def test_quad_k2_is_two_of_four_and_off_until_the_sma250_exists():
    s = sims()
    q = C.quad_state(s["qld"])
    votes = pd.DataFrame({"a": s["qld"] > s["qld"].rolling(250).mean(), "b": s["qld"] > s["qld"].rolling(100).mean(), "c": s["qld"].pct_change().rolling(21).std() * np.sqrt(252) < 0.40,
                          "d": ar1_signal(s["qld"], 29) > 0})
    assert (q.to_numpy()[300:] == (votes.sum(axis=1) >= 2).astype(int).to_numpy()[300:]).all() and q.iloc[:249].sum() == 0 and 0 < q.mean() < 1


def test_the_rearm_does_not_count_the_warm_up_as_a_long_off():
    # the legacy gate ignored the sessions before every vote was ready: a state that is on from the first ready session is not a return after a crash
    idx = days(600)
    quad = pd.Series(0, idx)
    quad.iloc[249:] = 1
    up = C.rearm_state(quad, 35, 60)
    assert up.index.equals(idx) and int(up.sum()) == 0
    # a real crash after the warm-up does arm it: 40 sessions off, then on
    quad.iloc[300:340] = 0
    up = C.rearm_state(quad, 35, 60)
    assert int(up.iloc[340:400].sum()) == 60 and int(up.iloc[:340].sum()) == 0


def test_the_rotation_weights_add_to_one_and_the_rearm_opens_only_after_a_long_off():
    s = sims()
    kw = {k: s[k] for k in ("spy", "qqq", "qld", "zroz")}
    for rule in C.ROTATION:
        w = C.decided_weights(rule, s["cal"], **kw)
        assert (w.sum(axis=1) - 1).abs().max() < 1e-12 and (w >= 0).all().all()
    quad = C.quad_state(s["qld"])
    assert set(C.decided_weights("QUAD_K2", s["cal"], **kw).columns) == {"QLD", "ZROZ"} and set(C.decided_weights("OCTA_K6_TQQQ", s["cal"], **kw).columns) == {"TQQQ", "ZROZ"}
    assert set(C.decided_weights("LRS_UPRO", s["cal"], **kw).columns) == {"UPRO", "CASH"}
    r = C.decided_weights("REARM_T20D120", s["cal"], **kw)
    up = r["TQQQ12"] > 0
    assert up.any() and set(r.columns) == {"TQQQ12", "QLD12", "ZROZ", "CASH"}
    first = r.index[up.to_numpy().argmax()]
    off_before = (quad.loc[:first].iloc[::-1].iloc[1:] == 0).to_numpy()
    run = 0
    for o in off_before:
        if not o:
            break
        run += 1
    assert run >= 20 or quad.loc[first] == 1                                                    # the first window opens at a return to on after at least 20 sessions off
    assert r.loc[quad == 0, ["TQQQ12", "QLD12"]].sum().sum() == 0                              # nothing in the 1.2x legs while the state is off
    with pytest.raises(ValueError, match="unknown rotation rule"):
        C.decided_weights("X", s["cal"], **kw)


def test_the_candidates_hold_tqqq_while_on_and_ief_while_off_and_rule_08_drops_to_qqq_when_stretched():
    s = sims()
    st = C.candidate_states(s["cal"], qqq=s["qqq"])
    for name in C.HORIZON_CANDIDATES:
        w = C.candidate_weights(name, st)
        assert (w.sum(axis=1) - 1).abs().max() < 1e-12
    w08 = C.candidate_weights("R08", st)
    assert (w08["QQQ"] > 0).any() and (w08.loc[st["ext"] == 1, "TQQQ"] == 0).all()
    assert C.candidate_weights("TAT-NDX200", st)["TQQQ"].equals(st["sma"].astype(float))
    with pytest.raises(ValueError, match="unknown candidate"):
        C.candidate_weights("X", st)
