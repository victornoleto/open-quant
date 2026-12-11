"""The rules of the study on synthetic prices, offline: levered bands, the k solve, the mix, the paired bootstrap, the break-even premium and its closed form, the synthetic carry,
the Monte Carlo engines and the parity labels."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402

RNG = np.random.default_rng(0)


def daily(n=2000, mu=0.0004, sd=0.01, seed=1):
    return np.random.default_rng(seed).normal(mu, sd, n)


def frame(n=1500):
    """SPY, SSO (exactly 2x daily), UPRO (3x), CASH and IEF returns on business days, and their price levels (the first row is the base day)."""
    idx = pd.bdate_range("2010-01-04", periods=n)
    spy = daily(n)
    cash = np.full(n, 0.00005)
    r = {"SPY": spy, "SSO": 2 * spy - cash, "UPRO": 3 * spy - 2 * cash, "CASH": cash, "IEF": daily(n, 0.0001, 0.003, 5)}
    cols = list(r)
    R = np.column_stack([r[c] for c in cols])
    return idx, cols, R, C.levels_from(R)


# ---- the levered S&P ---------------------------------------------------------------------------------

def test_lev_bands():
    assert C.lev_alloc(0.4) == {"SPY": 0.4, "CASH": 0.6}
    assert C.lev_alloc(1.0) == {"SPY": 1.0, "CASH": 0.0}
    assert C.lev_alloc(2.0) == {"SPY": 0.0, "SSO": 1.0}
    assert C.lev_alloc(1.13) == pytest.approx({"SPY": 0.87, "SSO": 0.13})
    assert C.lev_alloc(2.5) == {"SSO": 0.5, "UPRO": 0.5}
    assert C.lev_alloc(3.0) == {"SSO": 0.0, "UPRO": 1.0}
    assert C.lev_alloc(1.5, "SSO/CASH") == {"SSO": 0.75, "CASH": 0.25}
    assert C.lev_alloc(1.0, "SSO/IEF") == {"SSO": 0.5, "IEF": 0.5}
    assert C.lev_alloc(2.5, "SSO/IEF") == {"SSO": 0.5, "UPRO": 0.5}


@pytest.mark.parametrize("k, mode", [(-0.1, "SPY/SSO"), (3.1, "SPY/SSO"), (1.0, "bogus")])
def test_lev_rejects_bad_input(k, mode):
    with pytest.raises(ValueError):
        C.lev_alloc(k, mode)


def test_lev_one_is_spy_and_lev_two_is_sso():
    idx, cols, R, L = frame()
    pos = C.month_end_pos(idx)
    for k, col in ((1.0, "SPY"), (2.0, "SSO")):
        eq = C.mix_equity(L, C.weight_row(C.lev_alloc(k), cols), pos, 0.0)[0]
        assert np.allclose(eq, L[:, cols.index(col)] / L[0, cols.index(col)], rtol=1e-9)


def test_bisection_hits_the_target_volatility_and_drawdown():
    idx, cols, R, L = frame()
    pos = C.month_end_pos(idx)
    eq = C.mix_equity(L, C.weight_row(C.lev_alloc(1.37), cols), pos)
    assert C.match_k(L, cols, pos, float(C.vol_rows(eq)[0])) == pytest.approx(1.37, abs=1e-6)
    assert C.match_k(L, cols, pos, float(C.mdd_rows(eq)[0]), stat="mdd") == pytest.approx(1.37, abs=1e-6)
    eq2 = C.mix_equity(L, C.weight_row(C.lev_alloc(1.37, "SSO/CASH"), cols), pos)
    assert C.match_k(L, cols, pos, float(C.vol_rows(eq2)[0]), "SSO/CASH") == pytest.approx(1.37, abs=1e-6)


def test_bisection_reports_a_target_out_of_reach():
    idx, cols, R, L = frame()
    with pytest.raises(ValueError, match="outside what LEV"):
        C.match_k(L, cols, C.month_end_pos(idx), 5.0)


def test_month_end_positions_and_d_plus_1():
    idx = pd.bdate_range("2020-01-01", periods=70)
    pos, d1 = C.month_end_pos(idx), C.month_end_pos(idx, d1=True)
    assert pos[0] == 0 and d1[0] == 0 and len(d1) == len(pos)
    assert (d1[1:-1] == pos[1:-1] + 1).all() and d1[-1] == len(idx) - 1


# ---- metrics and the bootstrap -----------------------------------------------------------------------

def test_metrics_of_a_known_curve():
    idx = pd.bdate_range("2000-01-03", periods=3001)
    lv = pd.Series(1.001 ** np.arange(3001), idx)
    m = C.metrics(lv, pd.Series(0.0, idx))
    assert m["cagr"] == pytest.approx(1.001**252 - 1) and m["max_drawdown"] == 0 and m["underwater_years"] == 0 and m["ulcer"] == 0
    assert m["worst_10y"] == pytest.approx(1.001**252 - 1) and m["worst_10y_end"] is not None
    short = C.metrics(lv.iloc[:200], pd.Series(0.0, idx[:200]))
    assert short["worst_10y"] is None and short["worst_10y_end"] is None


def test_underwater_and_drawdown():
    x = np.array([1.0, 1.1, 1.0, 0.9, 1.05, 1.2])
    assert C.underwater_years(x) == pytest.approx(3 / 252)
    m = C.metrics(pd.Series(x, pd.bdate_range("2020-01-01", periods=6)), pd.Series(0.0, pd.bdate_range("2020-01-01", periods=6)))
    assert m["max_drawdown"] == pytest.approx(0.9 / 1.1 - 1)


def test_bootstrap_is_paired_reproducible_and_detects_a_planted_edge():
    boot = C.Boot(resamples=400, block=21, seed=7)
    assert boot.idx(500) is boot.idx(500) and np.array_equal(boot.idx(500), C.Boot(400, 21, 7).idx(500))
    base = np.cumprod(1 + daily(1500, seed=3))
    same = C.compare(base, base, boot)
    assert same["d_cagr"] == 0 and same["ci_low"] == same["ci_high"] == 0 and C.verdict(same) == "tie"
    up = C.compare(base * 1.0005 ** np.arange(1500), base, boot)
    assert up["p_win"] == 1.0 and up["ci_low"] > 0 and C.verdict(up) == "beats"
    down = C.compare(base, base * 1.0005 ** np.arange(1500), boot)
    assert down["ci_high"] < 0 and C.verdict(down) == "loses" and down["median_excess"] < 0


def test_decomposition_is_the_second_order_identity():
    rs = daily(5000, 0.0003, 0.002, 4)
    d = C.decomposition(2 * rs, rs)
    assert d["approx"] == pytest.approx(d["realized"], abs=2e-4) and d["gap"] == pytest.approx(d["approx"] - d["realized"])
    assert d["drag"] < 0 < d["premium"]                              # doubling the exposure doubles the premium and quadruples the variance


# ---- the break-even premium --------------------------------------------------------------------------

def test_the_planted_premium_is_recovered_and_the_closed_form_agrees():
    n = 12000
    spy = daily(n, 0.0004, 0.01, 11)
    cash = np.full(n, 0.0001)
    sso, upro = 2 * spy - cash, 3 * spy - 2 * cash
    leg0 = daily(n, 0.0, 0.004, 12)
    leg0 = leg0 - leg0.mean()
    cols = {"SPY": spy, "SSO": sso, "UPRO": upro, "CASH": cash}
    k, lev_r = C.lev_k_daily(cols, (spy + leg0).std() * np.sqrt(252))
    assert 1.0 < k < 1.2 and lev_r.std() * np.sqrt(252) == pytest.approx((spy + leg0).std() * np.sqrt(252), rel=1e-6)
    d_split, d_lev = C.premium_curves(spy, cash, leg0, lev_r)
    cf = C.closed_form(spy, cash, leg0, lev_r)
    assert d_lev.shape == (len(C.GRID),) and (np.diff(d_lev) > 0).all() and (np.diff(d_split) > 0).all()
    hist_lev, hist_split = C.crossing(C.GRID, d_lev), C.crossing(C.GRID, d_split)
    assert hist_lev["value"] == pytest.approx(cf["lev"], abs=0.003)
    assert cf["split"] < C.GRID[0] and hist_split == {"value": C.GRID[0], "bound": "below"}      # the stack wins even at the grid's lowest premium: the break-even is off the grid
    # a leg that really earns the premium found ties the levered S&P: the stack's growth equals the LEV's
    mu = hist_lev["value"]
    assert abs(C.growth(spy + leg0 + mu / 252) - C.growth(lev_r)) < 5e-4


def test_leg_block_summarises_the_crossings():
    n = 3000
    spy = daily(n, 0.0004, 0.01, 21)
    cash = np.full(n, 0.0001)
    out = C.leg_block(spy, cash, 2 * spy - cash, 3 * spy - 2 * cash, daily(n, 0.0001, 0.004, 22), paths=20, block=21, seed=7)
    assert set(out) == {"mu_realized", "k_lev", "vol_stack", "corr_spy_leg", "split", "lev"}
    assert set(out["lev"]) == {"hist", "boot_median", "boot_p95", "closed"} and out["lev"]["hist"]["value"] is not None
    assert out["mu_realized"] == pytest.approx(0.0252, abs=0.03)


def test_summarize_without_a_historical_path():
    d_boot = np.tile(np.linspace(-1, 1, len(C.GRID))[:, None], (1, 30))
    out = C.summarize_curves(None, d_boot, 0.01)
    assert out["hist"] is None and out["boot_median"]["value"] == pytest.approx(C.GRID[len(C.GRID) // 2 - 0], abs=0.01) and out["closed"] == 0.01


def test_crossing_flags_the_ends():
    g = np.array([0.0, 1.0, 2.0])
    assert C.crossing(g, np.array([1.0, 2.0, 3.0]))["bound"] == "below"
    assert C.crossing(g, np.array([-3.0, -2.0, -1.0]))["bound"] == "above"
    assert C.crossing(g, np.array([-1.0, -0.5, 1.0]))["value"] == pytest.approx(4 / 3)


# ---- the synthetic carry -----------------------------------------------------------------------------

def test_carry_fit_recovers_planted_betas_and_the_leg_has_the_asked_mean():
    n = 1500
    idx = pd.bdate_range("2023-01-02", periods=n)
    spy, cash = pd.Series(daily(n, 0.0004, 0.01, 31), idx), pd.Series(0.0001, idx)
    trend = pd.Series(daily(n, 0.0, 0.004, 32), idx)
    rsst = spy + trend
    carry = 0.3 * (spy - cash) + 0.5 * trend + pd.Series(daily(n, 0.0, 0.002, 33), idx)
    fit = C.carry_fit(pd.DataFrame({"RSSY": spy + carry, "RSST": rsst, "SPY": spy, "CASH": cash}))
    assert fit["coef"]["exc"] == pytest.approx(0.3, abs=0.08) and fit["coef"]["trend"] == pytest.approx(0.5, abs=0.08)
    assert fit["vol_daily"] == pytest.approx(carry.std(ddof=1), rel=1e-9) and abs(fit["resid"].mean()) < 1e-12 and fit["n_weeks"] > 100
    base = C.carry_base(fit, (spy - cash).to_numpy(), trend.to_numpy(), seeds=5, seed=7)
    assert base.shape == (n, 5) and np.allclose(base.mean(axis=0), 0, atol=1e-12)
    assert np.array_equal(base, C.carry_base(fit, (spy - cash).to_numpy(), trend.to_numpy(), seeds=5, seed=7))
    leg = C.carry_leg(base, 0.03)
    assert np.allclose(leg.mean(axis=0) * 252, 0.03 - C.FEE["RSSY"])
    assert np.allclose(base.std(axis=0, ddof=1), fit["vol_daily"], rtol=1e-6)         # every seed has the real leg's volatility


# ---- Monte Carlo -------------------------------------------------------------------------------------

def test_part_b_known_cases_and_summary():
    X = np.column_stack([daily(4000, 0.0004, 0.01, 41), np.full(4000, 0.0002)])           # SPY and a flat-return cash
    W = np.array([[1.0, 0.0], [0.0, 1.0], [0.5, 0.5]])
    res = C.mc_part_b(X, W, years=2, paths=60, block=21, seed=7, chunk=25)
    assert res["cagr"].shape == (3, 60) and np.allclose(res["cagr"][1], 1.0002**252 - 1) and (res["mdd"][1] == 0).all()
    assert (res["mdd"] <= 0).all()
    again = C.mc_part_b(X, W, years=2, paths=60, block=21, seed=7, chunk=60)
    assert np.allclose(res["cagr"], again["cagr"])
    out = C.part_b_summary(res, ["SPY", "CASH", "MIX"])
    assert out["CASH"]["p_loss"] == 0 and out["SPY"]["p_beat_spy"] == 0 and out["MIX"]["cagr_p5"] <= out["MIX"]["cagr_median"] <= out["MIX"]["cagr_p95"]
    assert set(out["SPY"]) == {"cagr_median", "cagr_p5", "cagr_p95", "p_beat_spy", "p_loss", "mdd_median", "p_mdd_40", "p_mdd_60"}


def prims(n=3000, seed=51):
    g = np.random.default_rng(seed)
    return np.column_stack([g.normal(0.0004, 0.01, n), np.full(n, 0.0001), g.normal(0.0001, 0.003, n), g.normal(0.0002, 0.008, n)])      # SPYG, CASH, LT, GLDG


def test_letf_costs_and_derive_reproduce_the_funds():
    p = prims()
    sso = 2 * p[:, 0] - p[:, 1] - 0.0197 / 252
    upro = 3 * p[:, 0] - 2 * p[:, 1] - 0.0312 / 252
    cst = C.letf_costs(p[:, 0], p[:, 1], sso, upro)
    assert cst["c2"] == pytest.approx(0.0197) and cst["c3"] == pytest.approx(0.0312) and cst["corr_sso"] == pytest.approx(1.0)
    v = C.derive(p[None], cst)[0]
    names = list(C.VEHICLES)
    assert np.allclose(v[:, names.index("SSO")], sso) and np.allclose(v[:, names.index("UPRO")], upro)
    assert np.allclose(v[:, names.index("SPY")], p[:, 0] - C.FEE["SPY"] / 252)
    assert np.allclose(v[:, names.index("RSST")], v[:, 0] + p[:, 2]) and np.allclose(v[:, names.index("TREND1X")], p[:, 1] + p[:, 2])
    gde = 0.9 * p[:, 0] + 0.9 * p[:, 3] - 0.8 * (p[:, 1] + C.SPREAD / 252) - C.FEE["GDE"] / 252
    assert np.allclose(v[:, names.index("GDE")], gde)


def test_derive_financing_draw_changes_only_stack_costs():
    p = prims()[None]
    cst = {"c2": 0.02, "c3": 0.03}
    base = C.derive(p, cst)
    hi = C.derive(p, cst, fin=np.array([[C.SPREAD + 0.01]]), lmult=np.array([[2.0]]))
    n = list(C.VEHICLES)
    assert np.allclose(hi[..., n.index("SPY")], base[..., n.index("SPY")])
    assert np.allclose(base[..., n.index("RSST")] - hi[..., n.index("RSST")], 0.01 / 252)
    assert np.allclose(base[..., n.index("SSO")] - hi[..., n.index("SSO")], 0.02 / 252)
    assert np.allclose(base[..., n.index("GDE")] - hi[..., n.index("GDE")], 0.8 * 0.01 / 252)
    crash = C.derive(np.array([[[-1.5, 0.0, 0.0, 0.0]]]), cst)
    assert (crash >= -0.99).all()


def test_recenter_sets_the_net_premia():
    p = prims()
    q = C.recenter(p, 0.0, 0.0)
    assert q[:, 2].mean() * 252 == pytest.approx(0.0)
    assert ((q[:, 3] - q[:, 1]).mean() * 252 - (C.SPREAD + C.FEE["GDE"])) == pytest.approx(0.0, abs=1e-9)
    q2 = C.recenter(p, 0.018, 0.0281)
    assert q2[:, 2].mean() * 252 == pytest.approx(0.018) and (q2[:, 3] - q2[:, 1]).mean() * 252 - (C.SPREAD + C.FEE["GDE"]) == pytest.approx(0.0281)
    assert np.allclose(p[:, 0], q[:, 0]) and np.allclose(q[:, 2] - p[:, 2], q[:, 2].mean() - p[:, 2].mean())


def test_mix_paths_matches_the_single_path_engine():
    g = np.random.default_rng(61)
    R = g.normal(0.0004, 0.01, (3, 300, 3))
    W = np.array([[1.0, 0.0, 0.0], [0.5, 0.3, 0.2], [0.0, 0.7, 0.3]])
    eq = C.mix_paths(R, W, step=21, cost=0.0005)
    assert eq.shape == (3, 3, 301)
    for s in range(3):
        lv = np.vstack([np.ones((1, 3)), np.cumprod(1 + R[s], axis=0)])
        ref = C.mix_equity(lv, W, np.arange(21, 300, 21), 0.0005)
        assert np.allclose(eq[s], ref, rtol=1e-5)        # the single-path engine leaves the fee on the fee (cost squared, 2.5e-7) in cash
    st = C.path_stats(eq, 300 / 252)
    assert st["cagr"].shape == (3, 3) and (st["mdd"] <= 0).all() and np.allclose(st["cagr"], eq[:, :, -1] ** (252 / 300) - 1)


def test_part_c_summary_pairs_and_percentiles():
    eq = np.ones((50, 3, 11))
    eq[:, 1, -1] = np.linspace(1.0, 1.5, 50)
    eq[:, 2, -1] = 1.2
    eq[:25, 2, 5] = 0.5
    s = C.part_c_summary(C.path_stats(eq, 1.0), ["SPY", "A", "B"], pairs=(("A", "B"),))
    assert s["pairs"]["A > B"]["p"] == pytest.approx((np.linspace(1.0, 1.5, 50) > 1.2).mean())
    assert s["ports"]["B"]["p_mdd_40"] == 0.5 and s["ports"]["B"]["p_mdd_60"] == 0 and s["ports"]["A"]["p_beat_spy"] == pytest.approx(49 / 50)
    assert s["ports"]["A"]["cagr"]["p5"] < s["ports"]["A"]["cagr"]["p95"]


def test_parametric_samplers_follow_their_models():
    p = prims(6000)
    for j, sd in ((0, 0.006), (2, 0.002), (3, 0.005)):
        p[:, j] = 0.0002 + sd * np.random.default_rng(70 + j).standard_t(3, 6000)        # fat tails everywhere: the fit must find a small df
    base = C.param_base(p)
    assert len(base["df_by_asset"]) == 3 and base["df"] == pytest.approx(np.median(base["df_by_asset"]))
    assert base["mu_ann"][2] == pytest.approx(0.5 * base["hist_ann"][2])             # trend toward zero
    rng = np.random.default_rng(71)
    assert base["df"] < 8
    t = C.sample_t(base, 500, 40, rng)
    assert t.shape == (40, 500, 4) and np.allclose(t[..., 1], np.expm1(base["cash_log"]))
    from scipy.stats import kurtosis
    assert kurtosis(np.log1p(t[..., 0]).ravel()) > 0.5                                # fat tails: df is small
    big = C.sample_t({**base, "df": 5.0}, 2000, 60, np.random.default_rng(73))                # the t keeps the sample's variance, not df / (df - 2) times it
    lg = np.log1p(big[..., [0, 3, 2]]).reshape(-1, 3)
    assert np.allclose(lg.std(axis=0), np.sqrt(np.diag(base["cov"])), rtol=0.1)
    with pytest.raises(ValueError, match="more than 2 degrees"):
        C.sample_t({**base, "df": 2.0}, 10, 2, rng)
    boot = C.bootstrap_primitives(p, 300, 8, 21, np.random.default_rng(72))
    assert boot.shape == (8, 300, 4)


def test_hmm_primitives_and_the_likelier_crash():
    g = np.random.default_rng(81)
    state = (g.random(4000) < 0.15).astype(int)                                      # a rare second regime with a worse S&P and a higher volatility
    spyg = np.where(state, g.normal(-0.004, 0.02, 4000), g.normal(0.0008, 0.008, 4000))
    p = np.column_stack([spyg, np.full(4000, 0.0001), g.normal(0.0, 0.003, 4000), g.normal(0.0002, 0.007, 4000)])
    base = C.param_base(p)
    hmm = C.fit_hmm(p, seed=3, n_init=1)
    assert hmm["means"].shape == (3, 3) and hmm["means"][0, 0] < hmm["means"][1, 0] < hmm["means"][2, 0] and np.isclose(hmm["pi"].sum(), 1.0)
    a = C.sample_hmm_primitives(base, hmm, 400, 60, np.random.default_rng(5))
    b = C.sample_hmm_primitives(base, hmm, 400, 60, np.random.default_rng(5), crash_factor=2.0)
    assert a.shape == (60, 400, 4) and (np.log1p(a[..., 0]).mean() - base["mu"][0]) == pytest.approx(0, abs=0.003)
    assert b[..., 0].mean() < a[..., 0].mean()                                       # twice the chance of the crash lowers the mean of the S&P


# ---- episodes and parity -----------------------------------------------------------------------------

def test_episode_return_and_coverage():
    lv = pd.Series([1.0, 2.0, 3.0, 4.0], pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07"]))
    assert C.episode_return(lv, "2020-01-03", "2020-01-07") == pytest.approx(1.0)
    assert C.episode_return(lv, "2019-12-31", "2020-01-07") is None and C.episode_return(lv, "2020-01-03", "2020-02-01") is None
    assert C.episode_return(pd.Series(dtype=float), "2020-01-03", "2020-01-07") is None


def test_parity_label():
    assert C.parity_label(0.082, 0.0841, 0.003)["within"] is True
    c = C.parity_label(0.082, 0.09, 0.003)
    assert c["within"] is False and c["diff"] == pytest.approx(0.008)


def test_sibling_cores_load_without_replacing_this_core():
    assert C.load_001().gde and C.load_003().synthetic_carry and C.load_p001().fixed_curves_vectorised
    me = sys.modules["core"]
    run = C.load_p001_run()
    assert hasattr(run, "FS") and sys.modules["core"] is me
