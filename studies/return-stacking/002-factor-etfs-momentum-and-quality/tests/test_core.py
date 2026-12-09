"""The rules of study return-stacking/002 (factor proxies before launch, active-return families, the 2026 crash, factor t-statistics, two-fund
blends) on synthetic prices: offline, no market store."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402


def days(n: int, start: str = "2020-01-06") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def level(r, start: str = "2020-01-06") -> pd.Series:
    """A level series (1 on the first day) from daily returns, the first row the base day."""
    r = np.asarray(r, float)
    return pd.Series(np.r_[1.0, np.cumprod(1 + r)], days(len(r) + 1, start))


# ---- registered lists and weights --------------------------------------------------------------------

def test_the_blends_sum_to_one_and_use_registered_legs():
    for name, w in C.BLENDS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
    assert C.BLENDS["BLEND_SM"] == {"SPMO": 0.5, "MTUM": 0.5}
    assert C.BLENDS["BLEND_QQ"] == {"SPHQ": 0.5, "QUAL": 0.5}
    assert C.BLENDS["BLEND_MQ"] == {"SPMO": 0.5, "QUAL": 0.5}
    assert C.BLENDS["BLEND_MV"] == {"SPMO": 0.5, "AVUV": 0.5}


def test_the_ledger_count_is_the_registered_list_of_configurations():
    assert len(C.CONFIGURATIONS) == len(set(C.CONFIGURATIONS)) == C.META["n_trials"] == 18
    assert len(C.MOMENTUM) == 8 and len(C.QUALITY) == 4
    assert {"SPY", "GARP", *C.BLENDS} <= set(C.CONFIGURATIONS)
    assert C.ER == {"SPMO": 0.0013, "MTUM": 0.0015, "QUAL": 0.0015, "SPHQ": 0.0015}
    assert C.FACTOR_OF == {"SPMO": "MOM", "MTUM": "MOM", "QUAL": "RMW", "SPHQ": "RMW"}


# ---- the proxy before launch -------------------------------------------------------------------------

def test_the_fit_recovers_beta_and_the_proxy_charges_the_expense_ratio():
    n = 400
    rng = np.random.default_rng(1)
    f = pd.Series(rng.normal(0, 0.006, n + 1), days(n + 1))
    spy_r = rng.normal(0.0004, 0.01, n)
    spy = level(spy_r)
    fund = spy * 0 + np.r_[1.0, np.cumprod(1 + spy_r + 0.5 * f.iloc[1:].to_numpy())]
    fit = C.fit(spy, fund, f, "2020-01-07", "2022-12-31")
    assert fit["beta"] == pytest.approx(0.5, abs=1e-9) and fit["alpha_day"] == pytest.approx(0.0, abs=1e-12)
    real = fund.iloc[200:] / fund.iloc[200]
    px = C.proxy_fund(spy, real, f, fit["beta"], er=0.0015)
    assert px.index[0] == spy.index[0] and px.iloc[0] == 1.0
    before = px.loc[:real.index[0]].pct_change().dropna()
    want = spy.pct_change().loc[before.index] + 0.5 * f.loc[before.index] - 0.0015 / 252
    assert before.to_numpy() == pytest.approx(want.to_numpy())


def test_with_alpha_the_proxy_adds_the_fitted_intercept_and_no_extra_fee():
    n = 60
    f = pd.Series(0.001, days(n + 1))
    spy = level(np.full(n, 0.0005))
    real = spy.iloc[30:] / spy.iloc[30]
    base = C.proxy_fund(spy, real, f, beta=1.0, er=0.001)
    alpha = C.proxy_fund(spy, real, f, beta=1.0, er=0.0, alpha_day=0.0002)
    d = (alpha.pct_change() - base.pct_change()).loc[:real.index[0]].dropna()
    assert d.to_numpy() == pytest.approx(0.0002 + 0.001 / 252)


def test_the_real_fund_replaces_the_proxy_from_its_first_session():
    n = 50
    f = pd.Series(0.0, days(n + 1))
    spy = level(np.full(n, 0.001))
    real = pd.Series(np.cumprod(np.full(21, 1.01)) * 5, spy.index[30:])
    px = C.proxy_fund(spy, real, f, beta=1.0, er=0.0)
    after = px.loc[real.index[0]:].pct_change().dropna()
    assert after.to_numpy() == pytest.approx(0.01)


def test_a_missing_factor_day_before_the_launch_is_an_error_not_a_silent_gap():
    n = 50
    f = pd.Series(0.0, days(n + 1)).drop(days(n + 1)[10])
    spy = level(np.full(n, 0.001))
    real = spy.iloc[30:] / spy.iloc[30]
    with pytest.raises(ValueError, match="factor"):
        C.proxy_fund(spy, real, f, beta=1.0, er=0.0)


# ---- the active return and the families --------------------------------------------------------------

def test_active_weekly_is_the_weekly_return_of_the_fund_less_the_spys():
    idx = pd.bdate_range("2020-01-06", periods=15)                     # three Monday to Friday weeks
    fund = pd.Series(np.r_[np.ones(5) * 100, np.ones(5) * 110, np.ones(5) * 99], idx)
    spy = pd.Series(np.r_[np.ones(5) * 100, np.ones(5) * 105, np.ones(5) * 105], idx)
    a = C.active_weekly(fund, spy)
    assert a.tolist() == pytest.approx([0.10 - 0.05, 99 / 110 - 1 - 0.0])


def test_family_corr_means_the_pairs_within_and_between_the_groups():
    names = ["A", "B", "C", "D", "E"]
    m = pd.DataFrame(np.eye(5), names, names)
    for a, b, v in (("A", "B", 0.9), ("D", "E", 0.7), ("A", "C", 0.5), ("B", "C", 0.6), ("A", "D", 0.1), ("A", "E", 0.2),
                    ("B", "D", 0.3), ("B", "E", 0.4), ("C", "D", 0.0), ("C", "E", 0.1)):
        m.loc[a, b] = m.loc[b, a] = v
    out = C.family_corr(m, [["A", "B", "C"], ["D", "E"]])
    assert out["within"] == pytest.approx((0.9 + 0.5 + 0.6 + 0.7) / 4)
    assert out["between"] == pytest.approx((0.1 + 0.2 + 0.3 + 0.4 + 0.0 + 0.1) / 6)
    assert out["n_within"] == 4 and out["n_between"] == 6


def test_top_partner_names_the_highest_correlation_of_a_fund():
    m = pd.DataFrame([[1, .9, .5], [.9, 1, .2], [.5, .2, 1]], list("ABC"), list("ABC"))
    assert C.top_partner(m, "A") == "B" and C.top_partner(m, "C") == "A"


# ---- the crash ---------------------------------------------------------------------------------------

def test_crash_fall_is_the_low_of_the_window_over_the_peak_of_the_peak_month():
    idx = pd.to_datetime(["2026-06-10", "2026-06-20", "2026-07-02", "2026-07-25", "2026-07-30", "2026-11-05", "2026-11-12"])
    px = pd.Series([100, 120, 130, 90, 96, 80, 99.0], idx)
    peak = ("2026-06-01", "2026-06-30")
    assert C.crash_fall(px, peak, ("2026-07-20", "2026-07-31")) == pytest.approx(1 - 90 / 120)
    assert C.crash_fall(px, peak, ("2026-11-02", "2026-11-13")) == pytest.approx(1 - 80 / 120)


# ---- windows, calendar, drawdown -----------------------------------------------------------------------

def test_rolling_cagr_diff_on_constant_growth_and_the_share_behind():
    a, b = level(np.full(600, 0.0004)), level(np.full(600, 0.0003))
    d = C.rolling_cagr_diff(a, b, 1)
    assert len(d) == 601 - 252 and d.to_numpy() == pytest.approx(1.0004 ** 252 - 1.0003 ** 252)
    assert C.share_behind(a, b, 1) == 0.0 and C.share_behind(b, a, 1) == 1.0


def test_calendar_diff_subtracts_the_year_returns():
    idx = pd.to_datetime(["2020-06-30", "2020-12-31", "2021-12-31", "2022-06-30"])
    a, b = pd.Series([1.0, 1.1, 1.21, 1.331], idx), pd.Series([1.0, 1.0, 1.0, 1.0], idx)
    d = C.calendar_diff(a, b)
    assert d.to_dict() == pytest.approx({2020: 0.1, 2021: 0.1, 2022: 0.1})


def test_recovery_years_counts_from_the_peak_to_the_new_high_or_to_the_end():
    idx = pd.date_range("2020-01-01", periods=5, freq="365D")
    out = C.recovery_years(pd.Series([1.0, 2.0, 1.0, 1.5, 2.0], idx))
    assert out["recovered"] and out["years"] == pytest.approx((idx[4] - idx[1]).days / 365.25) and out["max_drawdown"] == pytest.approx(-0.5)
    out = C.recovery_years(pd.Series([1.0, 2.0, 1.0, 1.5, 1.9], idx))
    assert not out["recovered"] and out["years"] == pytest.approx((idx[4] - idx[1]).days / 365.25)


def test_longest_underwater_is_the_longest_stretch_between_two_highs():
    idx = pd.date_range("2020-01-01", periods=7, freq="365D")
    out = C.longest_underwater(pd.Series([1.0, 2.0, 1.0, 1.5, 2.0, 2.5, 1.0], idx))
    assert out["years"] == pytest.approx((idx[4] - idx[1]).days / 365.25) and out["peak"] == str(idx[1].date()) and out["recovered"]
    out = C.longest_underwater(pd.Series([1.0, 2.0, 1.0, 1.5, 1.9, 1.0, 1.0], idx))
    assert out["years"] == pytest.approx((idx[6] - idx[1]).days / 365.25) and not out["recovered"]


def test_worst_window_is_the_lowest_annualised_return_of_the_windows():
    r = np.r_[np.full(252, 0.001), np.full(252, -0.001), np.full(252, 0.001)]
    eq = level(r)
    assert C.worst_window(eq, 1) == pytest.approx(0.999 ** 252 - 1)


# ---- factors ---------------------------------------------------------------------------------------------

def test_monthly_composes_the_daily_percent_and_the_t_statistic_uses_the_months():
    idx = pd.bdate_range("2020-01-01", "2020-12-31")
    daily = pd.Series(0.1, idx)                                         # 0.1% a day
    m = C.monthly_pct(daily)
    assert len(m) == 12 and m.iloc[0] == pytest.approx(((1.001) ** 23 - 1) * 100)
    rng = np.random.default_rng(0)
    months = pd.Series(1.0 + rng.normal(0, 2.0, 400), pd.period_range("1990-01", periods=400, freq="M"))
    t = C.factor_t(months)
    assert t["n"] == 400 and t["mean"] == pytest.approx(months.mean())
    assert t["t"] == pytest.approx(months.mean() / (months.std(ddof=1) / np.sqrt(400)))
    assert t["annual_mean"] == pytest.approx(12 * months.mean())


def test_droughts_count_the_rolling_windows_with_a_negative_mean():
    s = pd.Series([1.0] * 12 + [-1.0] * 12 + [1.0] * 12, pd.period_range("2000-01", periods=36, freq="M"))
    out = C.factor_droughts(s, 1)
    assert out["n_windows"] == 25 and out["share_negative"] == pytest.approx(sum(s.rolling(12).mean().dropna() < 0) / 25)
    assert out["share_negative"] > 0


def test_exposures_recover_the_betas_of_a_regression_with_an_intercept():
    rng = np.random.default_rng(2)
    X = pd.DataFrame(rng.normal(0, 0.01, (500, 2)), days(500), columns=["MOM", "RMW"])
    y = 0.0002 + 0.6 * X["MOM"] - 0.3 * X["RMW"] + rng.normal(0, 0.0001, 500)
    out = C.exposures(y, X)
    assert out["beta"]["MOM"] == pytest.approx(0.6, abs=0.02) and out["beta"]["RMW"] == pytest.approx(-0.3, abs=0.02)
    assert out["alpha_per_year"] == pytest.approx(0.0002 * 252, abs=0.005) and out["r2"] > 0.9 and out["n"] == 500
    assert abs(out["t"]["MOM"]) > 10


# ---- the bootstrap -----------------------------------------------------------------------------------------

def test_the_bootstrap_of_a_constant_gap_is_certain_and_repeats_with_the_seed():
    a = pd.Series(0.0006, days(300))
    b = pd.Series(0.0004, days(300))
    out = C.cagr_diff_bootstrap(a, b, 63, 200, 0)
    assert out["p_better"] == 1.0 and out["diff"] == pytest.approx(1.0006 ** 252 - 1.0004 ** 252)
    assert C.cagr_diff_bootstrap(a, b, 63, 200, 0) == out
