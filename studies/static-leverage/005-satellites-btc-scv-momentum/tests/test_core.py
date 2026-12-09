"""Study static-leverage/005's rules on synthetic series: offline, no database."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402


def idx(n, start="2000-01-03"):
    return pd.bdate_range(start, periods=n)


# ---- the portfolios ----------------------------------------------------------------------------------

def test_weights_sum_to_one_and_the_trial_count_is_the_registered_one():
    for name, w in {**C.WEIGHTS, **C.F5_GRID}.items():
        assert sum(w.values()) == pytest.approx(1.0), name
        assert set(w) <= {*C.LEGS, "SPY"}, name
    assert len(C.CONFIGURATIONS) == len(set(C.CONFIGURATIONS)) == 22 == C.META["n_trials"]
    assert len(C.WEIGHTS) == 16


def test_grid_scales_the_base_pro_rata_and_adds_the_bitcoin():
    w = C.grid(C.BASE, 0.05)
    assert {k: w[k] for k in C.BASE} == {k: pytest.approx(0.2375) for k in C.BASE}
    assert w["BTC"] == 0.05 and sum(w.values()) == pytest.approx(1.0)
    assert C.grid(C.BASE, 0.0) == C.BASE
    assert C.WEIGHTS["B4_BTC5"] == C.grid(C.BASE, 0.05) and "B4_BTC2.5" in C.WEIGHTS and "B4_BTC7.5" in C.WEIGHTS


def test_the_satellite_portfolios_are_the_post_s_readings():
    s = C.WEIGHTS
    assert s["SAT"] == {"NTSX": 0.15, "GDE": 0.25, "RSST": 0.25, "ZROZ": 0.10, "SCV": 0.10, "MOM": 0.10, "BTC": 0.05}
    assert "ZROZ" not in s["SAT_ZROZ"] and s["SAT_ZROZ"]["NTSX"] == 0.25
    assert "BTC" not in s["FAC"] and s["FAC"]["ZROZ"] == 0.15 and s["FAC_PRO"]["GDE"] == 0.20 and s["FAC_ZROZ"]["ZROZ"] == 0.05
    assert s["B4_SCV10"]["NTSX"] == 0.225 and s["B4_MOM10"]["MOM"] == 0.10 and s["F5"]["RSST"] == 0.35


# ---- the parity components ---------------------------------------------------------------------------

def test_b4_components_are_study_005_s_post_components_and_the_drag_is_0_385():
    post = dict(C.load_005().META["parity"]["post_57"]["B4"])
    want_drag = post.pop("drag")
    assert C.components(C.WEIGHTS["B4"]) == pytest.approx(post)
    assert set(C.components(C.WEIGHTS["B4"])) == set(post)
    assert C.drag(C.WEIGHTS["B4"]) == pytest.approx(want_drag) == pytest.approx(0.385)


def test_components_of_the_satellite_portfolio_carry_value_momentum_and_bitcoin():
    c = C.components(C.WEIGHTS["SAT"])
    assert c["VBRSIM"] == pytest.approx(10) and c["MOMP"] == pytest.approx(10) and c["BTC"] == pytest.approx(5)
    assert c["CASHX"] == pytest.approx(-(0.5 * 15 + 25))        # the NTSX financing and the RSST cash leg
    assert C.drag(C.WEIGHTS["SAT"]) == pytest.approx(0.15 * 0.20 + 0.25 * 0.20 + 0.25 * 0.99 + 0.10 * 0.15 + 0.10 * 0.25 + 0.10 * 0.13 + 0.05 * 0.25)
    assert C.components(C.WEIGHTS["SPY"]) == {"SPYSIM": 100.0} and C.drag(C.WEIGHTS["SPY"]) == 0


def test_the_parity_request_is_monthly_with_the_components_and_the_drag():
    req = C.parity_request(C.WEIGHTS["B4"], "2010-07-20", "2026-05-01")
    bt = req["backtests"][0]
    assert bt["rebalance_freq"] == "Monthly" and bt["drag"] == pytest.approx(0.385) and bt["allocation"]["IEFSIM"] == pytest.approx(15)
    assert (req["start_date"], req["end_date"]) == ("2010-07-20", "2026-05-01")


# ---- the legs ------------------------------------------------------------------------------------------

def make_px(n=400, real_from=200, ibit_from=300, seed=0):
    rng = np.random.default_rng(seed)
    days = idx(n, "1999-12-31")
    lv = lambda scale: pd.Series(np.cumprod(1 + rng.normal(0.0003, scale, n)), days)  # noqa: E731
    px = pd.DataFrame({c: lv(0.01) for c in ("SPYSIM", "IEFSIM", "GDESIM", "ZROZSIM", "VBRSIM", "KMLMSIM", "RSSTSIM", "DBMFSIM")})
    px["CASHX"] = pd.Series(np.cumprod(np.full(n, 1.0001)), days)
    for c in ("NTSX", "GDE", "RSST", "ZROZ", "AVUV", "SPMO"):
        px[c] = lv(0.01).where(np.arange(n) >= real_from)
    px["IBIT"] = lv(0.03).where(np.arange(n) >= ibit_from)
    cal = pd.date_range(days[0], days[-1], freq="D")
    px["BTC-USD"] = pd.Series(np.cumprod(1 + rng.normal(0.001, 0.03, len(cal))), cal).reindex(days).where(np.arange(n) >= 20)
    return px, pd.Series(rng.normal(0.0002, 0.006, n), days)


def test_btc_fund_holds_the_weekend_in_monday_and_pays_the_fee_before_the_real_fund():
    days = idx(10, "2024-01-01")                                       # Monday to Friday, then Monday to Friday
    cal = pd.date_range("2023-12-29", "2024-01-14", freq="D")
    btc = pd.Series(np.arange(1, len(cal) + 1, dtype=float) * 100, cal)  # the price rises 100 a day, seven days a week
    ibit = pd.Series([50.0, 51.0, 52.0], days[5:8])                    # the real fund from the second Monday
    lvl = C.btc_fund(btc, ibit, days, 0.0025)
    r = lvl.pct_change()
    monday = days[5]
    friday_price = btc[days[4]]
    # the second Monday's return: from the Friday close to the Monday close (three days of price), less one session of fee
    assert lvl.index[0] == days[0]
    assert r[days[1]] == pytest.approx(btc[days[1]] / btc[days[0]] - 1 - 0.0025 / 252)
    assert btc[days[5]] / friday_price - 1 > r[days[1]]                  # the weekend makes the Monday return larger
    assert r[days[6]] == pytest.approx(51.0 / 50.0 - 1)                 # the real fund's own return, no fee of ours
    assert r[days[5]] == pytest.approx(btc[monday] / friday_price - 1 - 0.0025 / 252)


def test_build_legs_splices_each_real_fund_on_its_stand_in_and_keeps_the_calendar():
    px, mom = make_px()
    legs = C.build_legs(px, mom)
    assert list(legs.columns) == [*C.LEGS, "SPY", "CASH"] and legs.index.equals(px["SPYSIM"].index)
    assert legs["BTC"].isna().sum() == 20 and legs["NTSX"].notna().all()           # bitcoin exists from session 20 on
    real_from = px["GDE"].dropna().index[0]
    got = legs["GDE"].pct_change().loc[real_from + pd.Timedelta(days=1):]
    assert got.to_numpy() == pytest.approx(px["GDE"].pct_change().loc[real_from + pd.Timedelta(days=1):].to_numpy())
    assert legs["SPY"].iloc[0] == 1.0 and legs["SPY"].iloc[-1] == pytest.approx(px["SPYSIM"].iloc[-1] / px["SPYSIM"].iloc[0])
    ibit_from = px["IBIT"].dropna().index[0]
    assert legs["BTC"].pct_change().loc[ibit_from + pd.Timedelta(days=1):].to_numpy() == pytest.approx(px["IBIT"].pct_change().loc[ibit_from + pd.Timedelta(days=1):].to_numpy())


def test_build_legs_options_change_only_the_stand_in_part():
    px, mom = make_px()
    base, alpha, nofee = C.build_legs(px, mom), C.build_legs(px, mom, mom_alpha=True), C.build_legs(px, mom, btc_fee=False)
    ibit_from = px["IBIT"].dropna().index[0]
    assert (base["MOM"] != alpha["MOM"]).any()
    after = base.index > px["SPMO"].dropna().index[0]
    assert base["MOM"].pct_change()[after].to_numpy() == pytest.approx(alpha["MOM"].pct_change()[after].to_numpy())
    assert nofee["BTC"].dropna().iloc[-1] > base["BTC"].dropna().iloc[-1]
    assert nofee["BTC"].pct_change().loc[ibit_from + pd.Timedelta(days=1):].to_numpy() == pytest.approx(base["BTC"].pct_change().loc[ibit_from + pd.Timedelta(days=1):].to_numpy())


def test_on_sessions_fills_one_missing_session_only():
    d = idx(8)
    df = pd.DataFrame({"A": [1, 2, np.nan, 4, 5, np.nan, np.nan, 8.0], "B": 1.0}, d)
    out, filled = C.on_sessions(df)
    assert out["A"].iloc[2] == 2 and out["A"].iloc[5] == 5 and np.isnan(out["A"].iloc[6]) and filled == {"A": [str(d[2].date()), str(d[5].date())]}
    first, _ = C.on_sessions(pd.DataFrame({"A": [np.nan, 2.0, 3.0]}, idx(3)))
    assert np.isnan(first["A"].iloc[0])                                 # nothing before the first price is filled


# ---- simulation and metrics ------------------------------------------------------------------------------

def test_simulate_portfolio_with_equal_legs_is_the_leg_and_costs_lower_it():
    d = idx(120)
    lv = pd.Series(np.cumprod(1 + np.random.default_rng(1).normal(0.001, 0.01, 120)), d)
    levels = pd.DataFrame({"A": lv, "B": lv, "C": lv * 0 + 1.0})
    eq = C.simulate_portfolio({"A": 0.5, "B": 0.5}, levels, 0.0)
    assert (eq / eq.iloc[0]).to_numpy() == pytest.approx((lv / lv.iloc[0]).to_numpy())
    mixed = C.simulate_portfolio({"A": 0.5, "C": 0.5}, levels, 0.0005)
    free = C.simulate_portfolio({"A": 0.5, "C": 0.5}, levels, 0.0)
    assert mixed.iloc[-1] < free.iloc[-1]
    assert not C.simulate_portfolio({"A": 0.5, "C": 0.5}, levels, 0.0, d1=True).equals(free)
    assert not C.simulate_portfolio({"A": 0.5, "C": 0.5}, levels, 0.0, freq="Y").equals(free)


def test_sharpe_monthly_is_the_mean_over_the_deviation_of_the_month_end_returns():
    d = idx(130)                                                          # about six months
    month_end = d.to_series().groupby(d.to_period("M")).tail(1).index
    r = pd.Series(0.0, d)
    rets = np.array([0.02, 0.04, 0.01, 0.03, 0.05, 0.02][: len(month_end)])
    r.loc[month_end] = rets
    level = (1 + r).cumprod()
    cash = pd.Series(1.0, d)
    ex = rets[: len(month_end)]
    want = ex.mean() / ex.std(ddof=1) * np.sqrt(12)
    assert C.sharpe_monthly(level, cash) == pytest.approx(want)
    grown = pd.Series(np.cumprod(np.full(len(d), 1.0005)), d)
    assert C.sharpe_monthly(level, grown) < C.sharpe_monthly(level, cash)    # excess of a growing cash


# ---- bitcoin's role -------------------------------------------------------------------------------------

def test_baur_lucey_recovers_the_slopes_and_the_nested_tail_beta():
    rng = np.random.default_rng(3)
    x = rng.normal(0.0004, 0.01, 60_000)
    q10, q01 = np.quantile(x, 0.10), np.quantile(x, 0.01)
    y = 0.0002 + 0.5 * x + 1.0 * x * (x <= q10) + 2.0 * x * (x <= q01) + rng.normal(0, 0.001, len(x))
    d = idx(len(x), "1900-01-03")
    res = C.baur_lucey(pd.Series(y, d), pd.Series(x, d))
    assert res["coef"]["b"] == pytest.approx(0.5, abs=0.03) and res["coef"]["c10"] == pytest.approx(1.0, abs=0.1) and abs(res["coef"]["c5"]) < 0.15
    assert res["tail_beta"]["1%"]["beta"] == pytest.approx(3.5, abs=0.3) and res["tail_beta"]["10%"]["beta"] == pytest.approx(1.5, abs=0.15)
    assert res["tail_beta"]["1%"]["t"] > 5 and res["n"] == len(x) and res["tail_beta"]["1%"]["cut"] == pytest.approx(q01)


def test_risk_share_sums_to_one_and_follows_the_variance():
    cov = np.diag([0.04, 0.01, 0.01])
    w = np.array([0.5, 0.25, 0.25])
    shares = [C.risk_share(cov, w, i) for i in range(3)]
    assert sum(shares) == pytest.approx(1.0)
    assert shares[0] == pytest.approx(0.25 * 0.04 / (0.25 * 0.04 + 2 * 0.0625 * 0.01))
    corr = np.array([[1, 0.5, 0.2], [0.5, 1, 0.1], [0.2, 0.1, 1]]) * 0.01
    assert sum(C.risk_share(corr, w, i) for i in range(3)) == pytest.approx(1.0)


# ---- the Monte Carlo ------------------------------------------------------------------------------------

def test_mc_paths_have_the_shape_and_repeat_with_the_seed():
    a = C.mc_paths(1000, 30, 200, 21, np.random.default_rng(0))
    b = C.mc_paths(1000, 30, 200, 21, np.random.default_rng(0))
    assert a.shape == (30, 200) and (a == b).all() and a.max() < 1000 and not (a == C.mc_paths(1000, 30, 200, 21, np.random.default_rng(1))).all()


def test_mc_portfolio_with_constant_returns_gives_the_known_cagr():
    R = np.zeros((4, 504, 2))
    R[:, :, 0], R[:, :, 1] = 0.0004, 0.0
    cagr, mdd = C.mc_portfolio(R, np.array([1.0, 0.0]))
    assert cagr == pytest.approx(np.full(4, 1.0004**252 - 1)) and mdd == pytest.approx(np.zeros(4))
    half, _ = C.mc_portfolio(R, np.array([0.5, 0.5]))
    assert half[0] == pytest.approx(1.0002**252 - 1, rel=1e-2)           # rebalanced monthly: about the half return (the winner drifts up between the dates)


def test_tail_stats_reads_the_percentiles_and_the_paired_difference():
    cagr = np.linspace(-0.10, 0.20, 1001)
    mdd = np.linspace(-0.60, -0.10, 1001)
    s = C.tail_stats(cagr, mdd, cagr - 0.01)
    assert s["p5_cagr"] == pytest.approx(-0.085) and s["p50_cagr"] == pytest.approx(0.05) and s["p5_mdd"] == pytest.approx(-0.575)
    assert s["p_mdd40"] == pytest.approx(0.4, abs=0.002) and s["median_diff"] == pytest.approx(0.01) and s["p_ahead"] == 1.0
    assert "median_diff" not in C.tail_stats(cagr, mdd)


def test_crash_overlay_moves_the_stretch_by_log_0_20_in_bitcoin_and_beta_log_0_65_in_stocks():
    R = np.zeros((3, 600, 3))                                              # legs: bitcoin, a stock leg with beta 0.9, ZROZ
    add = np.array([np.log(0.20), 0.9 * np.log(0.65), 0.0]) / 252
    starts = np.array([0, 100, 340])
    out = C.crash_overlay(R, starts, add)
    growth = np.prod(1 + out, axis=1)
    assert growth[:, 0] == pytest.approx(0.20) and growth[:, 1] == pytest.approx(0.65**0.9) and growth[:, 2] == pytest.approx(1.0)
    assert np.prod(1 + out[1, :100, 0]) == 1.0 and np.prod(1 + out[1, 352:, 0]) == 1.0      # nothing outside the 252 sessions
    assert R.sum() == 0                                                    # the input is untouched


def test_death_overlay_takes_bitcoin_to_minus_95_percent_in_63_sessions_then_noise():
    rng = np.random.default_rng(0)
    R = np.full((2000, 600, 2), 0.001)
    starts = np.full(2000, 50)
    out = C.death_overlay(R, starts, 1, rng)
    assert np.prod(1 + out[0, 50:113, 1]) == pytest.approx(0.05) and (out[:, :50, 1] == 0.001).all() and (out[:, :, 0] == 0.001).all()
    noise = np.log1p(out[:, 113:, 1])
    assert noise.mean() == pytest.approx(0.0, abs=0.0005) and noise.std() == pytest.approx(0.30 / np.sqrt(252), rel=0.03)
    assert (R == 0.001).all()


def table(p5, mdd40):
    return {0.0: {"p5_cagr": p5[0], "p_mdd40": mdd40[0]}, 0.025: {"p5_cagr": p5[1], "p_mdd40": mdd40[1]}, 0.05: {"p5_cagr": p5[2], "p_mdd40": mdd40[2]}}


def test_cap_rule_takes_the_largest_weight_that_passes_in_every_scenario():
    ok = {"S2": table([0.05, 0.048, 0.047], [0.10, 0.11, 0.12])}
    res = C.cap_rule(ok, (0.0, 0.025, 0.05), ["S2"], 0.005, 0.05)
    assert res["cap"] == 0.05 and res["passes"] == {0.025: True, 0.05: True}
    two = {**ok, "S4": table([0.05, 0.049, 0.03], [0.10, 0.12, 0.30])}
    res = C.cap_rule(two, (0.0, 0.025, 0.05), ["S2", "S4"], 0.005, 0.05)
    assert res["cap"] == 0.025 and res["passes"] == {0.025: True, 0.05: False}


def test_cap_rule_is_zero_when_no_weight_passes_or_when_the_edge_cases_sit_on_the_bar():
    bad = {"S2": table([0.05, 0.03, 0.02], [0.10, 0.12, 0.13]), "S5": table([0.05, 0.049, 0.048], [0.10, 0.20, 0.25])}
    assert C.cap_rule(bad, (0.0, 0.025, 0.05), ["S2", "S5"], 0.005, 0.05) == {"cap": 0.0, "passes": {0.025: False, 0.05: False}}
    edge = {"S2": table([0.05, 0.045, 0.045], [0.10, 0.15, 0.15])}                 # exactly 0.5 points and 5 points: the bar is inclusive
    assert C.cap_rule(edge, (0.0, 0.025, 0.05), ["S2"], 0.005, 0.05)["cap"] == 0.05
