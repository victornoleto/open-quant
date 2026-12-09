"""The rules of study trend-sleeve/002 on synthetic prices: offline, no market store. The loaders of studies return-stacking/004, portfolio/000 and trend-sleeve/001, the exit funds (the proxy, its calibration, the splices, the decay, the mix), the
paired monthly difference and its bootstrap, the proxy against the real fund, the profile of the off sessions, the calendar-year concentration and the frozen decision rule."""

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


def rets(n: int = 800, seed: int = 0, mu: float = 0.0003, sd: float = 0.005, start: str = "2000-01-03") -> pd.Series:
    r = pd.Series(np.random.default_rng(seed).normal(mu, sd, n), days(n, start))
    r.iloc[0] = np.nan
    return r


def growth(r: pd.Series) -> float:
    return float(np.log1p(r.dropna()).sum())


# ---- the loaders ---------------------------------------------------------------------------------------

def test_the_loaders_bring_studies_013_015_and_017_without_touching_the_core_module_name():
    before = sys.modules.get("core")
    assert C.load_017().diff_equity is not None and C.load_013().position is not None and C.load_015().cited is not None
    assert C.load_run_013().Setup is not None
    run15 = C.load_run_015()
    assert run15.BASE_F == {"RSST": 0.30, "JPFP": 0.15, "GDE": 0.35} and hasattr(run15, "FS") and hasattr(run15, "long_funds")
    assert sys.modules.get("core") is before


# ---- the exit funds ---------------------------------------------------------------------------------------

def test_levels_start_at_one_and_a_missing_return_is_flat():
    r = pd.Series([np.nan, np.nan, 0.10, -0.10], days(4))
    lv = C.levels(r)
    assert lv.iloc[0] == 1.0 and lv.iloc[1] == 1.0 and lv.iloc[2] == pytest.approx(1.1) and lv.iloc[3] == pytest.approx(0.99)


def test_the_proxy_is_ief_plus_managed_futures_less_cash_less_d_over_252():
    i, m, c = rets(50, 1), rets(50, 2), rets(50, 3, mu=0.0001, sd=0.0)
    got = C.rsbt_model(i, m, c, 0.0252)
    assert np.allclose(got.dropna(), (i + m - c - 0.0001).dropna())


def test_the_calibration_makes_the_proxy_grow_like_the_target():
    model, target = rets(600, 1, mu=0.0004), rets(600, 2, mu=0.0001)
    d = C.calibrate_d(model, target)
    assert growth(C.rsbt_model(model, model * 0, model * 0, d)) == pytest.approx(growth(target), abs=1e-10)
    assert d > 0                                                                 # the model grows faster than the target, so it is charged


def test_the_calibration_gives_zero_when_the_model_is_the_target_and_a_negative_d_when_it_lags():
    t = rets(400, 5)
    assert C.calibrate_d(t, t) == pytest.approx(0.0, abs=1e-9)
    assert C.calibrate_d(t - 0.0004, t) < 0
    assert C.calibrate_d(t.iloc[:300], t.iloc[100:]) == pytest.approx(C.calibrate_d(t.iloc[100:300], t.iloc[100:300]), abs=1e-9)   # only the common sessions count


def test_the_calibration_raises_without_overlap_or_when_no_d_can_close_the_gap():
    a, b = rets(5, 1, start="2000-01-03"), rets(5, 2, start="2010-01-04")
    with pytest.raises(ValueError, match="overlap"):
        C.calibrate_d(a, b)
    with pytest.raises(ValueError, match="too far apart"):
        C.calibrate_d(rets(300, 1, mu=0.0), rets(300, 2, mu=0.02))


def test_mix_returns_half_and_half_is_the_mean_and_other_weights_follow():
    a, b = rets(30, 1), rets(30, 2)
    assert np.allclose(C.mix_returns(a, b).dropna(), ((a + b) / 2).dropna())
    assert np.allclose(C.mix_returns(a, b, 0.25).dropna(), (0.25 * a + 0.75 * b).dropna())


def test_splice_takes_the_first_up_to_the_cut_the_second_after_and_keeps_leading_gaps():
    idx = days(10)
    first = pd.Series([np.nan, np.nan, 1, 2, 3, 4, 5, 6, 7, 8.0], idx) / 100
    second = pd.Series(range(10, 20), idx, dtype=float) / 100
    got = C.splice(first, second, idx[5])
    assert got.iloc[:2].isna().all() and got.iloc[2:6].tolist() == first.iloc[2:6].tolist() and got.iloc[6:].tolist() == second.iloc[6:].tolist()
    bad = first.copy()
    bad.iloc[4] = np.nan
    with pytest.raises(ValueError, match="gap"):
        C.splice(bad, second.where(second.index > idx[5]), idx[5])


def make_exit(n: int = 700, **over) -> tuple[pd.DatetimeIndex, dict, pd.DataFrame]:
    idx = days(n, "1999-12-31")
    kw = dict(ief=rets(n, 1, start="1999-12-31"), cash=rets(n, 2, mu=0.0001, sd=0.0, start="1999-12-31"), kmlm=rets(n, 3, start="1999-12-31"),
              dbmf_sim=rets(n, 4, start="1999-12-31").where(idx >= "2000-01-04"), dbmf_real=rets(n, 5, start="1999-12-31").where(idx >= "2001-01-02"),
              rsbt_real=rets(n, 6, start="1999-12-31").where(idx >= "2001-06-01"), dbmf_cut=pd.Timestamp("2001-01-01"), rsbt_cut=pd.Timestamp("2001-05-31"),
              er_dbmf=0.0252, decay=0.0252, rsbt_d=0.0126)
    kw.update(over)
    return idx, kw, C.exit_returns(idx, **kw)


def test_exit_returns_has_the_seven_exits_and_missing_before_the_first_return():
    idx, kw, r = make_exit()
    assert tuple(r.columns) == C.EXITS == ("IEF", "KMLM", "DBMF", "RSBT", "RSBT_DECAY", "IEF_KMLM", "CASH")
    assert r["DBMF"].iloc[:2].isna().all() and r["DBMF"].iloc[2:].notna().all()                 # no DBMFSIM return before 2000-01-04 (its first price is 2000-01-03)
    assert r["IEF"].equals(kw["ief"]) and r["CASH"].equals(kw["cash"]) and r["KMLM"].equals(kw["kmlm"])


def test_dbmf_pays_the_expense_ratio_before_the_real_fund_and_is_the_real_fund_after():
    idx, kw, r = make_exit()
    pre = idx[(idx >= "2000-01-04") & (idx <= "2001-01-01")]
    assert np.allclose(r.loc[pre, "DBMF"], kw["dbmf_sim"].loc[pre] - 0.0001)
    post = idx[idx > "2001-01-01"]
    assert r.loc[post, "DBMF"].equals(kw["dbmf_real"].loc[post])


def test_rsbt_is_the_proxy_before_the_launch_and_the_real_fund_after_and_decays_two_percent():
    idx, kw, r = make_exit()
    mf = kw["kmlm"].where(idx <= "2000-01-03", kw["dbmf_sim"])
    pre = idx[(idx >= "2000-01-04") & (idx <= "2001-05-31")]
    assert np.allclose(r.loc[pre, "RSBT"], (kw["ief"] + mf - kw["cash"] - 0.00005).loc[pre])      # the managed-futures leg is KMLMSIM to 2000-01-03 and DBMFSIM as it is after
    post = idx[idx > "2001-05-31"]
    assert r.loc[post, "RSBT"].equals(kw["rsbt_real"].loc[post])
    lv, lvd = C.levels(r["RSBT"]), C.levels(r["RSBT_DECAY"])
    years = (len(idx) - 1) / 252
    assert (lvd.iloc[-1] / lv.iloc[-1]) == pytest.approx(np.exp(-0.0252 * years), rel=5e-3)     # a decay of 2.52% a year over the sample (the registered 2% scaled to the test)
    assert np.allclose(r["IEF_KMLM"].dropna(), ((kw["ief"] + kw["kmlm"]) / 2).dropna())


def test_available_needs_a_return_in_the_first_sessions_of_the_ruler():
    idx, _, r = make_exit()
    assert C.available(r["DBMF"]) and C.available(r["IEF"].fillna(0.0))
    late = r["DBMF"].where(idx >= idx[9])
    assert not C.available(late) and C.available(late, max_gap=9)
    assert not C.available(pd.Series(np.nan, idx))


# ---- the paired difference ---------------------------------------------------------------------------------

def curve(daily: float, n: int = 520) -> pd.Series:
    return pd.Series(100.0 * (1 + daily) ** np.arange(n), days(n))


def test_the_monthly_difference_of_a_curve_with_itself_is_zero_and_the_gain_follows_the_growth_gap():
    a = curve(0.001)
    assert np.allclose(C.log_diff_monthly(a, a), 0.0)
    b = curve(0.0005)
    d = C.log_diff_monthly(a, b)
    assert len(d) > 20 and d.sum() == pytest.approx(np.log(a.iloc[-1] / b.iloc[-1]) - np.log(a.iloc[0] / b.iloc[0]), abs=1e-9)
    assert C.delta_annual(np.full(24, 0.01)) == pytest.approx(np.expm1(0.12))
    with pytest.raises(ValueError, match="same sessions"):
        C.log_diff_monthly(a, b.iloc[1:])


def test_p_beats_is_near_one_for_a_positive_difference_near_zero_for_a_negative_one_and_one_per_column():
    rng = np.random.default_rng(0)
    pos, neg = 0.01 + rng.normal(0, 0.002, 200), -0.01 + rng.normal(0, 0.002, 200)
    assert C.p_beats(pos, paths=500) > 0.99 and C.p_beats(neg, paths=500) < 0.01
    both = C.p_beats(np.column_stack([pos, neg]), paths=500)
    assert both.shape == (2,) and both[0] > 0.99 and both[1] < 0.01
    assert C.p_beats(pos, paths=300, seed=1) == C.p_beats(pos, paths=300, seed=1)


# ---- the proxy against the real fund -----------------------------------------------------------------------

def test_monthly_returns_compound_the_daily_ones():
    r = pd.Series(0.01, days(45))
    m = C.monthly_returns(r)
    assert m.iloc[1] == pytest.approx(1.01 ** 21 - 1)                                           # February 2000 has 21 sessions
    assert m.index.dtype == "period[M]"


def test_fidelity_is_perfect_for_the_same_series_and_low_for_independent_ones():
    a = rets(700, 1)
    same = C.fidelity(a, a)
    assert same["corr"] == pytest.approx(1.0) and same["te"] == pytest.approx(0.0, abs=1e-12) and same["months"] > 20
    far = C.fidelity(a, rets(700, 2))
    assert abs(far["corr"]) < 0.6 and far["te"] > 0.0
    assert C.fidelity(a, a, start="2001-01-02")["from"] >= "2001-01-02"
    with pytest.raises(ValueError, match="three full months"):
        C.fidelity(a.iloc[:30], a.iloc[:30])


# ---- the off sessions and the calendar years ------------------------------------------------------------------

def test_the_off_profile_counts_only_sessions_on_which_the_exit_is_held():
    idx = days(8)
    held = pd.Series([1, 1, 0, 0, 1, 0, 0, 1], idx)
    r = pd.Series([0.5, 0.5, 0.01, 0.01, -0.9, 0.01, 0.01, 0.5], idx)
    p = C.off_profile(held, {"X": r})
    assert p["off_share"] == 0.5 and p["off_days"] == 4 and p["X"]["days"] == 4
    assert p["X"]["ann"] == pytest.approx(1.01 ** 252 - 1)


def test_year_diffs_and_the_top_years_share():
    idx = pd.bdate_range("2019-12-31", "2024-12-31")
    n = len(idx)
    la = pd.Series(np.linspace(0, 1, n), idx)
    a, b = np.exp(la), pd.Series(1.0, idx)
    yd = C.year_diffs(a, b)
    assert list(yd.index) == [2019, 2020, 2021, 2022, 2023, 2024] and yd.sum() == pytest.approx(1.0) and (yd >= 0).all()
    t = C.top_k_share(pd.Series([0.30, 0.20, 0.10, -0.25, -0.20, 0.05], range(2000, 2006)), 3)
    assert t["years"] == [2000, 2001, 2002] and t["top"] == pytest.approx(0.60) and t["total"] == pytest.approx(0.20) and t["exceeds"]
    assert C.top_k_share(pd.Series([0.1, 0.1, 0.1, 0.1], range(4)), 3)["exceeds"] is False


# ---- the decision rule ----------------------------------------------------------------------------------------

RULE = {"spa_p_below": 0.05, "p_primary_min": 0.95, "p_long_min": 0.80, "mdd_worse_max": 0.03, "switches_per_year_max": 3, "required_gates_passed": 5}
GOOD = {"spa_p": 0.01, "p_primary": 0.97, "p_long": 0.85, "mdd_gap": -0.01, "switches_per_year": 1.5, "required_passed": 5}


def test_decide_swaps_only_when_every_clause_holds_and_names_the_clause_that_fails():
    assert C.decide(GOOD, RULE) == {"swap": True, "clauses": {k: True for k in ("spa", "p_primary", "p_long", "drawdown", "switches", "gates")}, "failed": []}
    for field, bad, clause in (("spa_p", 0.05, "spa"), ("p_primary", 0.949, "p_primary"), ("p_long", 0.79, "p_long"), ("mdd_gap", -0.031, "drawdown"), ("switches_per_year", 3.1, "switches"),
                               ("required_passed", 4, "gates")):
        out = C.decide({**GOOD, field: bad}, RULE)
        assert not out["swap"] and out["failed"] == [clause], field


def test_decide_does_not_penalise_a_challenger_with_no_history_on_the_long_ruler():
    assert C.decide({**GOOD, "p_long": None}, RULE)["swap"]
