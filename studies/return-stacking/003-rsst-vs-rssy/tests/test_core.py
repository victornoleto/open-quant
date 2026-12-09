"""Study return-stacking/003's rules on synthetic series: offline, no database."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402

from oq_tools.core import sim  # noqa: E402


def idx(n, start="2000-01-03"):
    return pd.bdate_range(start, periods=n)


# ---- the registered portfolios and ledger ------------------------------------------------------------

def test_portfolios_sum_to_one_and_the_trial_count_is_the_registered_one():
    for name, w in C.WEIGHTS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
    assert len(C.WEIGHTS) == 11 and len(C.CONFIGURATIONS) == len(set(C.CONFIGURATIONS)) == 35 == C.META["n_trials"]
    assert len(C.MU_GRID) == 23 and C.MU_GRID[0] == -0.03 and C.MU_GRID[-1] == 0.08 and np.diff(C.MU_GRID) == pytest.approx(0.005)
    assert C.WEIGHTS["F5_RSSY17"] == {"GDE": 0.30, "MOM": 0.20, "SCV": 0.15, "RSST": 0.175, "RSSY": 0.175}
    assert C.WEIGHTS["MIX50_50"] == {"RSST": 0.5, "RSSY": 0.5} and C.WEIGHTS["F5"] == {"GDE": 0.30, "MOM": 0.20, "SCV": 0.15, "RSST": 0.35}


# ---- the vectorised book against the engine -----------------------------------------------------------

def _paths(n=700, seeds=3, seed=1):
    rng = np.random.default_rng(seed)
    common = 100 * np.cumprod(1 + rng.normal(0.0006, 0.01, n))
    other = 100 * np.cumprod(1 + rng.normal(0.0004, 0.012, n))
    syn = 100 * np.cumprod(1 + rng.normal(0.0008, 0.015, (n, seeds)), axis=0)
    return common, other, syn


def _engine(levels, weights, dates, schedule, cost, tax):
    names = [f"A{k}" for k in range(len(levels))]
    px = pd.DataFrame(dict(zip(names, levels)), dates)
    w = pd.DataFrame(dict(zip(names, weights)), dates)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, tax_rate=tax)


@pytest.mark.parametrize("freq,d1,tax", [("M", False, 0.0), ("Y", True, 0.15), ("Y", False, 0.15)])
def test_the_vectorised_book_is_the_engine_path_by_path(freq, d1, tax):
    n = 700
    dates = idx(n, "2019-03-01")
    common, other, syn = _paths(n)
    weights = [0.3, 0.2, 0.5]
    sched = C.rebalance_dates(dates, freq, d1)
    out = C.book([common, other, syn], weights, dates, sched, 0.0005, tax_rate=tax, path=True)
    for s in range(syn.shape[1]):
        res = _engine([common, other, syn[:, s]], weights, dates, sched, 0.0005, tax)
        net = res.net
        assert out["equity"][-1, s] == pytest.approx(net.equity.iloc[-1], rel=1e-9)
        assert out["liquidation"][s] == pytest.approx(net.liquidation_after_tax, rel=1e-9)
        assert out["tax_paid"][s] == pytest.approx(float(net.taxes.loc[~net.taxes["pending"], "tax"].sum()), rel=1e-9, abs=1e-9)
        assert out["equity"][:, s] == pytest.approx(net.equity.to_numpy(), rel=1e-9)
    assert (out["tax_paid"] > 0).all() == (tax > 0)


def test_book_stats_are_those_of_the_equity_path():
    n = 500
    dates = idx(n)
    common, other, syn = _paths(n, seeds=2)
    rf = np.full(n, 0.0001)
    out = C.book([common, syn], [0.5, 0.5], dates, C.rebalance_dates(dates, "M", False), 0.0005, rf=rf, path=True)
    for s in range(2):
        eq = pd.Series(out["equity"][:, s], dates)
        r = eq.pct_change().dropna()
        assert out["vol"][s] == pytest.approx(r.std(ddof=1) * np.sqrt(252))
        assert out["mdd"][s] == pytest.approx((eq / eq.cummax() - 1).min())
        ex = r - 0.0001
        assert out["sharpe"][s] == pytest.approx(ex.mean() / ex.std(ddof=1) * np.sqrt(252))
        assert out["cagr"][s] == pytest.approx((out["liquidation"][s] / 10_000) ** (365.25 / (dates[-1] - dates[0]).days) - 1)      # the liquidation value, net of the exit fee


def test_a_zero_weight_leg_changes_nothing():
    n = 300
    dates = idx(n)
    common, other, syn = _paths(n, seeds=2)
    a = C.book([common, syn], [1.0, 0.0], dates, C.rebalance_dates(dates, "M", False), 0.0005)
    b = C.book([common], [1.0], dates, C.rebalance_dates(dates, "M", False), 0.0005)
    assert a["equity_final"] == pytest.approx(np.repeat(b["equity_final"], 2), rel=1e-12)


# ---- the synthetic carry ------------------------------------------------------------------------------

def test_scaled_noise_gives_the_leg_the_target_volatility_and_premium_sets_the_mean():
    rng = np.random.default_rng(3)
    T = 1500
    x = rng.normal(0, 0.003, T)
    resid = rng.normal(0, 0.010, 400)
    target = 0.0075
    e0 = C.synthetic_carry(x, resid, target, 20, 21, seed=7)
    assert e0.shape == (T, 20)
    assert e0.std(axis=0, ddof=1) == pytest.approx(np.full(20, target), rel=1e-9)
    assert e0.mean(axis=0) == pytest.approx(np.zeros(20), abs=1e-15)
    c = C.carry_at(e0, 0.032, 0.0099)
    assert 252 * c.mean(axis=0) == pytest.approx(np.full(20, 0.032 - 0.0099), abs=1e-12)
    assert c.std(axis=0, ddof=1) == pytest.approx(e0.std(axis=0, ddof=1))
    again = C.synthetic_carry(x, resid, target, 20, 21, seed=7)
    assert np.array_equal(e0, again)                                       # the same noise at every premium
    assert not np.array_equal(e0[:, 0], e0[:, 1])


def test_normal_noise_and_an_impossible_volatility():
    rng = np.random.default_rng(4)
    x = rng.normal(0, 0.003, 800)
    resid = rng.normal(0, 0.01, 200)
    e = C.synthetic_carry(x, resid, 0.006, 5, 21, seed=1, normal=True)
    assert e.std(axis=0, ddof=1) == pytest.approx(np.full(5, 0.006), rel=1e-9)
    with pytest.raises(ValueError, match="volatility"):
        C.synthetic_carry(x * 100, resid, 0.0001, 5, 21, seed=1)


def test_ols_recovers_the_betas_and_the_residuals_are_demeaned():
    rng = np.random.default_rng(5)
    a, b = rng.normal(0, 1, 400), rng.normal(0, 1, 400)
    y = 0.02 - 0.2 * a + 0.05 * b + rng.normal(0, 0.1, 400)
    fit = C.ols(pd.Series(y), pd.DataFrame({"a": a, "b": b}))
    assert fit["coef"]["a"] == pytest.approx(-0.2, abs=0.03) and fit["coef"]["b"] == pytest.approx(0.05, abs=0.03) and fit["coef"]["const"] == pytest.approx(0.02, abs=0.02)
    res = C.residuals(pd.Series(y), pd.DataFrame({"a": a, "b": b}), fit["coef"])
    assert res.mean() == pytest.approx(0.0, abs=1e-12)
    assert C.beta(pd.Series(2 * a), pd.Series(a)) == pytest.approx(2.0)


# ---- the break-even premium ---------------------------------------------------------------------------

def test_crossing_interpolates_linearly_and_flags_the_ends():
    g = np.array([0.0, 1.0, 2.0, 3.0])
    assert C.crossing(g, np.array([-2.0, -1.0, 1.0, 3.0]))["value"] == pytest.approx(1.5)
    assert C.crossing(g, np.array([0.1, 0.2, 0.3, 0.4]))["bound"] == "below" and C.crossing(g, np.array([0.1, 0.2, 0.3, 0.4]))["value"] == 0.0
    assert C.crossing(g, np.array([-3.0, -2.0, -1.0, -0.5]))["bound"] == "above" and C.crossing(g, np.array([-3.0, -2.0, -1.0, -0.5]))["value"] is None
    assert C.crossing(g, np.array([0.5, 0.6, 0.97, 1.0]), 0.95)["value"] == pytest.approx(1.0 + (0.95 - 0.6) / (0.97 - 0.6))


def test_the_closed_form_matches_a_case_solved_by_hand():
    # SPY flat, trend a constant d, carry noise of variance v: R = d, 50/50 = d/2 + c/2; g = 252 (m - var/2)
    d, v, fee = 0.0001, 0.00004, 0.0099
    rng = np.random.default_rng(6)
    noise = rng.normal(0, np.sqrt(v), 4000)
    noise = (noise - noise.mean()) / noise.std(ddof=1) * np.sqrt(v)
    mu = C.closed_form_mu(np.zeros(4000), np.full(4000, d), noise[:, None], fee, 0.0)
    assert mu == pytest.approx(fee + 252 * d + 63 * v, rel=1e-9)            # fee + 2 x 252 (d - (d/2 - v/8)) = fee + 252 d + 63 v


def test_trend_premium_is_the_mean_less_haircut_plus_the_fee():
    t = np.full(500, 0.0002)
    assert C.trend_premium(t, 0.02, 0.0099) == pytest.approx(252 * 0.0002 - 0.02 + 0.0099)


# ---- the proxy ------------------------------------------------------------------------------------------

def test_aqr_scale_and_premium_follow_the_registered_convention():
    rng = np.random.default_rng(7)
    m = pd.Series(rng.normal(0.004, 0.02, 240), pd.period_range("2000-01", periods=240, freq="M"))
    y = C.aqr_scale(m)
    assert y.std(ddof=1) * np.sqrt(12) == pytest.approx(0.10)
    assert C.aqr_premium(y, "2010-01") == pytest.approx(12 * y.loc["2010-01":].mean())
    assert C.aqr_premium(y, "2000-01") == pytest.approx(12 * y.mean())


def test_risk_parity_weights_are_inverse_volatility_and_wait_for_the_history():
    rng = np.random.default_rng(8)
    n = 120
    cols = pd.DataFrame({"low": rng.normal(0, 0.01, n), "high": rng.normal(0, 0.02, n), "late": np.r_[np.full(60, np.nan), rng.normal(0, 0.02, n - 60)]},
                        pd.period_range("2000-01", periods=n, freq="M"))
    w = C.rp_weights(cols, 36)
    row = w.iloc[50]
    assert row["late"] == 0.0 and row["low"] + row["high"] == pytest.approx(1.0) and row["low"] / row["high"] == pytest.approx(
        cols["high"].iloc[14:50].std(ddof=1) / cols["low"].iloc[14:50].std(ddof=1))
    assert w.iloc[:36].isna().all(axis=None)                                  # no class has a window yet
    assert w.iloc[100]["late"] > 0 and w.iloc[100].sum() == pytest.approx(1.0)


def test_the_risk_parity_composite_is_scaled_causally_to_ten_percent():
    rng = np.random.default_rng(9)
    n = 400
    cols = pd.DataFrame(rng.normal(0.002, 0.03, (n, 3)), pd.period_range("1990-01", periods=n, freq="M"), columns=list("abc"))
    r = C.risk_parity_carry(cols, 36, 0.10).dropna()
    assert r.index[0] == cols.index[72]                                       # 36 months for the weights, 36 more for the scale
    assert r.iloc[60:].std(ddof=1) * np.sqrt(12) == pytest.approx(0.10, rel=0.35)
    cols2 = cols.copy()
    cols2.iloc[-1] = 9.0                       # a shock in the last month cannot change an earlier month: causal
    r2 = C.risk_parity_carry(cols2, 36, 0.10).dropna()
    assert r2.iloc[:-1].to_numpy() == pytest.approx(r.iloc[:-1].to_numpy())


# ---- legs, episodes, correlations ------------------------------------------------------------------------

def test_legs_compound_and_weekly_returns_are_friday_to_friday():
    d = pd.bdate_range("2024-05-29", periods=15)
    lv = pd.Series(np.arange(1, 16, dtype=float), d)
    w = C.weekly(lv)
    assert w.index[0] == pd.Timestamp("2024-06-07") and w.iloc[0] == pytest.approx(lv.loc["2024-06-07"] / lv.loc["2024-05-31"] - 1)
    leg = C.leg(pd.Series([0.01, 0.02, -0.01], d[:3]), pd.Series([0.0, 0.01, 0.0], d[:3]))
    assert leg.tolist() == pytest.approx([0.01, 0.01, -0.01])
    assert C.compounded(leg, "2024-05-29", "2024-05-31") == pytest.approx(1.01 * 0.99 - 1)        # the day after the first close to the second close


def test_drawdown_episodes_are_found_by_rule():
    d = idx(40)
    v = np.r_[np.linspace(100, 110, 10), np.linspace(108, 98, 6), np.linspace(100, 115, 10), np.linspace(114, 110, 5), np.linspace(112, 120, 9)]
    lv = pd.Series(v, d)
    eps = C.drawdown_episodes(lv, 0.08)
    assert len(eps) == 1 and eps[0]["peak"] == d[9] and eps[0]["trough"] == d[15] and eps[0]["depth"] == pytest.approx(98 / 110 - 1)
    assert len(C.drawdown_episodes(lv, 0.04)) == 2
    assert C.drawdown_episodes(lv, 0.50) == []


def test_correlation_interval_of_a_series_with_itself_is_one_and_of_noise_covers_zero():
    rng = np.random.default_rng(10)
    a = pd.Series(rng.normal(size=300), pd.bdate_range("2020-01-01", periods=300))
    out = C.corr_ci(a, a, 4, 200, 7)
    assert out["corr"] == pytest.approx(1.0) and out["ci_low"] == pytest.approx(1.0)
    b = pd.Series(rng.normal(size=300), a.index)
    n = C.corr_ci(a, b, 4, 500, 7)
    assert n["ci_low"] < 0.0 < n["ci_high"] and n["ci_low"] < n["corr"] < n["ci_high"]
    assert C.corr_ci(a, b, 4, 500, 7) == n


def test_paired_stat_ci_of_sharpe_difference():
    rng = np.random.default_rng(11)
    idx_ = pd.bdate_range("2020-01-01", periods=500)
    a = pd.Series(rng.normal(0.0008, 0.01, 500), idx_)
    out = C.sharpe_diff_ci(a, a, 21, 300, 7)
    assert out["diff"] == 0.0 and out["ci_low"] == 0.0 and out["ci_high"] == 0.0
    b = pd.Series(rng.normal(0.0, 0.01, 500), idx_)
    o = C.sharpe_diff_ci(a, b, 21, 400, 7)
    assert o["ci_low"] < o["diff"] < o["ci_high"] and o["diff"] == pytest.approx(C.sharpe_daily(a) - C.sharpe_daily(b))


def test_the_beta_leg_takes_the_cash_off_the_unfunded_part():
    d = pd.bdate_range("2020-01-01", periods=300)
    rng = np.random.default_rng(12)
    spy = pd.Series(rng.normal(0.0004, 0.01, 300), d)
    cash = pd.Series(0.0001, d)
    fund = cash + 1.3 * (spy - cash) + rng.normal(0, 0.001, 300)
    b, leg = C.beta_leg(fund, spy, cash)
    assert b == pytest.approx(1.3, abs=0.03) and leg.std() < 0.002


# ---- the rule and the claims -------------------------------------------------------------------------------

def test_the_decision_rule_needs_all_three_conditions():
    assert C.decision(0.99, 0.001, 0.09)["verdict"] == "split"
    assert C.decision(0.99, -0.0035, 0.09) == {"c1": True, "c2": False, "c3": True, "verdict": "keep_rsst"}
    assert C.decision(0.90, 0.001, 0.09)["verdict"] == "keep_rsst" and C.decision(0.99, 0.001, 0.60)["c3"] is False
    assert C.decision(0.95, 0.0, 0.499)["verdict"] == "split"


def test_claim_rules():
    assert C.claim_a1(0.564, 0.486, 0.5706, 0.4848, 0.01) is True and C.claim_a1(0.50, 0.486, 0.5706, 0.4848, 0.01) is False
    assert C.claim_a2(-0.21, 0.09, -0.01, 0.30, 0.50) is True and C.claim_a2(-0.21, 0.09, 0.02, 0.30, 0.50) is False and C.claim_a2(0.4, 0.6, -0.1, 0.30, 0.50) is False
    assert C.claim_a3(-0.22, [0.001, -0.054, 0.015, -0.06, 0.214], 0.30) is True and C.claim_a3(-0.22, [-0.01, -0.05, -0.01, 0.2], 0.30) is False
    assert C.claim_a4(-0.069, -0.117, -0.074, 0.158, 0.177, 0.0) is True and C.claim_a4(-0.08, -0.117, -0.074, 0.158, 0.177, 0.0) is False
    assert C.claim_a5(-0.189, -0.24, 0.0, 0.30) is True and C.claim_a5(0.1, -0.24, 0.0, 0.30) is False
    assert C.claim_a6(-0.53, 0.80) is True and C.claim_a6(0.1, 0.8) is False
    assert C.claim_a7(-0.267) is True and C.claim_a7(0.01) is False
    assert C.claim_a8(0.01, 0.4) is True and C.claim_a8(-0.33, 0.39) is False


def test_parity_label():
    assert C.label(0.134, 0.136, 0.005) == "within" and C.label(0.134, 0.16, 0.005) == "outside"


def test_monthly_leg_rolling_correlation_and_cagr_gap():
    d = pd.bdate_range("2024-05-29", periods=60)
    r = pd.Series(0.001, d)
    m = C.monthly_leg(r)
    assert m.index[0] == pd.Period("2024-05") and m.iloc[1] == pytest.approx(1.001 ** 20 - 1)      # June 2024 has 20 weekdays
    a = pd.Series(np.random.default_rng(13).normal(size=60), d)
    assert C.rolling_corr(a, a, 10).eq(1.0).all() and len(C.rolling_corr(a, a, 10)) == 51
    hi = pd.Series(np.random.default_rng(14).normal(0.002, 0.01, 400), pd.bdate_range("2020-01-01", periods=400))
    out = C.cagr_diff_ci(hi, hi - 0.0005, 21, 300, 7)
    assert out["diff"] > 0 and out["ci_low"] > 0 and out["p_better"] == 1.0


def test_the_slice_legs_come_from_study_011_and_the_rules_exist():
    assert callable(C.load_011().build_legs) and callable(C.load_003().period_ends)
    assert C.HAIRCUTS == (0.0, 0.02) and C.MAIN_HAIRCUT == 0.02 and C.FEE == pytest.approx(0.0099)
    dates = pd.bdate_range("2021-01-01", periods=300)
    assert C.rebalance_dates(dates, "M", False)[0] == pd.Timestamp("2021-01-29")
    assert C.rebalance_dates(dates, "M", True)[0] == pd.Timestamp("2021-02-01")
    assert C.levels_from(np.array([0.5, 0.1, 0.1]))[-1] == pytest.approx(1.21)
