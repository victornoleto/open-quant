"""The rules of study static-leverage/004 (VTI/VXUS mixes, rolling-window statistics, the premium bootstrap, leadership regimes, the RSIT and
factor-fund stand-ins, the SMA sleeve) on synthetic prices: offline, no market store."""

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


# ---- weights ---------------------------------------------------------------------------------------

def test_every_applied_portfolio_sums_to_one_and_the_overlay_is_seventy_thirty():
    for name, w in C.APPLIED.items():
        assert sum(w.values()) == pytest.approx(1.0), name
    assert C.APPLIED["US_MIRROR"] == {"RSST": 0.5, "SPMO": pytest.approx(1 / 3), "AVUV": pytest.approx(1 / 6)}
    for base, over in (("G60", "G60_GDE30"), ("US_MIRROR", "MIRROR_GDE30")):
        want = {k: 0.7 * v for k, v in C.APPLIED[base].items()} | {"GDE": 0.3}
        assert C.APPLIED[over] == pytest.approx(want)
    assert C.APPLIED["G60"] == {"RSST": 0.30, "SPMO": 0.20, "AVUV": 0.10, "RSIT": 0.15, "IDMO": 0.10, "AVDV": 0.05, "AVEM": 0.10}
    assert C.APPLIED["CURRENT"] == {"RSST": 0.30, "RSIT": 0.15, "GDE": 0.35, "SLEEVE": 0.20}
    assert C.APPLIED["G60_BETA"] == {"RSST": 0.30, "SPY": 0.30, "RSIT": 0.15, "VXUS": 0.25}


def test_the_mixes_put_the_registered_weight_on_the_us_fund():
    assert C.MIXES == {"VTI": 1.0, "M80_20": 0.8, "M60_40": 0.6, "M40_60": 0.4, "M20_80": 0.2, "VXUS": 0.0}


def test_the_ledger_count_is_the_registered_list_of_configurations():
    assert len(C.CONFIGURATIONS) == len(set(C.CONFIGURATIONS)) == C.META["n_trials"] == 14


# ---- month ends and the yearly mix ------------------------------------------------------------------

def test_month_ends_are_the_last_session_of_each_month_and_start_on_the_base_day():
    idx = days(70)
    pos = C.month_ends(idx)
    months = idx.to_period("M")
    assert pos[0] == 0 and pos[-1] == len(idx) - 1 and len(pos) == months.nunique() + 1
    assert all(months[p] != months[p + 1] for p in pos[1:-1])


def test_a_mix_restores_its_weights_at_the_end_of_each_year_and_only_then():
    idx = days(530, "2001-01-01")
    us = pd.Series(np.r_[0.0, np.full(529, 0.002)], idx)
    ex = pd.Series(np.r_[0.0, np.full(529, -0.001)], idx)
    lv = C.mix_levels(us, ex, 0.5, "Y")
    gu, ge = (1 + us).cumprod(), (1 + ex).cumprod()
    first_year = idx.year == 2001
    last2001 = np.flatnonzero(first_year)[-1]
    assert lv.iloc[0] == 1.0
    assert lv[first_year].to_numpy() == pytest.approx((0.5 * gu + 0.5 * ge)[first_year].to_numpy())      # drifts inside the year
    v = lv.iloc[last2001]
    nxt = last2001 + 5
    want = v * (0.5 * gu.iloc[nxt] / gu.iloc[last2001] + 0.5 * ge.iloc[nxt] / ge.iloc[last2001])     # restored 50/50 at the year end
    assert lv.iloc[nxt] == pytest.approx(want)


def test_a_mix_agrees_with_the_simulator_without_cost():
    from oq_tools.core import sim
    idx = days(900, "2001-01-02")
    rng = np.random.default_rng(3)
    us = pd.Series(np.r_[0.0, rng.normal(0.0004, 0.01, 899)], idx)
    ex = pd.Series(np.r_[0.0, rng.normal(0.0002, 0.012, 899)], idx)
    px = pd.DataFrame({"US": (1 + us).cumprod(), "EX": (1 + ex).cumprod()})
    ends = pd.DatetimeIndex(idx.to_series().groupby(idx.year).max().to_numpy())
    got = sim.simulate(pd.DataFrame({"US": 0.6, "EX": 0.4}, idx), px, px, exec="close", cost=0.0, min_change=0.0, schedule=ends, initial=1.0).gross.equity
    mine = C.mix_levels(us, ex, 0.6, "Y")
    assert mine.to_numpy() == pytest.approx(got.to_numpy(), rel=1e-9)


def test_the_corner_mixes_are_the_funds_themselves():
    idx = days(300)
    rng = np.random.default_rng(1)
    us = pd.Series(np.r_[0.0, rng.normal(0.0004, 0.01, 299)], idx)
    ex = pd.Series(np.r_[0.0, rng.normal(0.0002, 0.012, 299)], idx)
    assert C.mix_levels(us, ex, 1.0, "Y").to_numpy() == pytest.approx((1 + us).cumprod().to_numpy())
    assert C.mix_levels(us, ex, 0.0, "Y").to_numpy() == pytest.approx((1 + ex).cumprod().to_numpy())


# ---- rolling windows --------------------------------------------------------------------------------

def monthly_frame(r_month: np.ndarray, per_month: int = 2):
    """Daily levels with `per_month` sessions a month: flat inside a month, the compounded monthly return on its last session.
    The positions are those of the month ends, the base day first."""
    n = len(r_month) * per_month + 1
    r = np.zeros(n)
    r[per_month::per_month] = r_month
    return pd.Series(np.cumprod(1 + r), pd.date_range("2000-01-01", periods=n, freq="15D")), np.arange(0, n, per_month)


def test_window_stats_cagr_and_sharpe_on_a_path_worked_by_hand():
    level, pos = monthly_frame(np.tile([0.02, 0.0], 18))          # 36 months: +2%, 0%, +2%, ...
    w = C.window_stats(level, pd.Series(1.0, level.index), pos, 1)
    assert len(w) == 36 - 12 + 1
    assert w["cagr"].iloc[0] == pytest.approx(1.02 ** 6 - 1)
    sd = np.std(np.tile([0.02, 0.0], 6), ddof=1)
    assert w["sharpe"].iloc[0] == pytest.approx(0.01 / sd * np.sqrt(12))
    assert w["max_drawdown"].iloc[0] == pytest.approx(0.0)
    assert w.index[0] == level.index[0] and w["end"].iloc[0] == level.index[24]


def test_window_stats_drawdown_is_read_from_the_daily_closes_inside_the_window():
    level, pos = monthly_frame(np.zeros(13), per_month=3)         # flat at month ends
    level.iloc[1] = 0.8                                            # a -20% day inside the first month, recovered by its end
    w = C.window_stats(level, pd.Series(1.0, level.index), pos, 1)
    assert w["max_drawdown"].iloc[0] == pytest.approx(-0.2) and w["max_drawdown"].iloc[1] == pytest.approx(0.0)


def test_window_stats_sharpe_is_in_excess_of_the_cash_level():
    r_m = np.tile([0.03, 0.01], 12)
    level, pos = monthly_frame(r_m)
    cash_r = np.full(24, 0.01)
    cash_level, _ = monthly_frame(cash_r)
    w = C.window_stats(level, cash_level, pos, 1)
    ex = np.tile([0.02, 0.0], 6)
    assert w["sharpe"].iloc[0] == pytest.approx(ex.mean() / ex.std(ddof=1) * np.sqrt(12))


def test_a_horizon_longer_than_the_panel_gives_no_windows():
    level, pos = monthly_frame(np.full(10, 0.01))
    assert C.window_stats(level, pd.Series(1.0, level.index), pos, 1).empty


def test_the_wealth_ratio_is_the_ratio_of_the_growth_factors():
    a, b, years = 0.07, 0.05, 10
    assert C.wealth_ratio(a, b, years) == pytest.approx(((1 + a) ** years) / ((1 + b) ** years))
    assert C.wealth_ratio(a, a, years) == pytest.approx(1.0)


def test_scoreboard_cells_count_the_share_above_and_the_quantiles():
    s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    out = C.share_above(s, pd.Series([2.0, 2.0, 2.0, 2.0, 2.0]))
    assert out == pytest.approx(0.6)
    q = C.distribution(s)
    assert q["median"] == 3.0 and q["worst"] == 1.0 and q["best"] == 5.0 and q["p10"] == pytest.approx(1.4) and q["p90"] == pytest.approx(4.6)


# ---- the premium bootstrap --------------------------------------------------------------------------

def test_a_constant_gap_gives_a_degenerate_interval_and_p_zero():
    gap = pd.Series(np.full(120, 0.002))
    out = C.premium_bootstrap(gap, 12, 500, 0)
    assert out["premium"] == pytest.approx(0.024)
    assert out["ci_low"] == pytest.approx(0.024) and out["ci_high"] == pytest.approx(0.024)
    assert out["p"] == 0.0


def test_a_gap_with_mean_zero_has_p_one_and_the_interval_straddles_zero():
    rng = np.random.default_rng(7)
    g = rng.normal(0.0, 0.03, 240)
    gap = pd.Series(g - g.mean())
    out = C.premium_bootstrap(gap, 12, 2000, 0)
    assert out["p"] >= 0.99 and out["premium"] == pytest.approx(0.0, abs=1e-12)
    assert out["ci_low"] < 0 < out["ci_high"]


def test_the_bootstrap_is_reproducible_with_a_seed_and_reports_the_years_needed():
    rng = np.random.default_rng(11)
    gap = pd.Series(rng.normal(0.002, 0.03, 300))
    a, b = C.premium_bootstrap(gap, 12, 800, 5), C.premium_bootstrap(gap, 12, 800, 5)
    assert a == b and C.premium_bootstrap(gap, 12, 800, 6) != a
    mu, sd = 12 * gap.mean(), gap.std(ddof=1) * np.sqrt(12)
    assert a["years_needed"] == pytest.approx((1.96 * sd / mu) ** 2)
    assert a["n_months"] == 300


def test_the_two_sided_p_is_the_share_of_centred_resamples_at_least_as_far_as_the_mean():
    rng = np.random.default_rng(2)
    gap = pd.Series(rng.normal(0.004, 0.03, 200))
    out = C.premium_bootstrap(gap, 12, 1000, 0)
    assert 0.0 <= out["p"] <= 1.0
    far = C.premium_bootstrap(gap + 0.05, 12, 1000, 0)
    assert far["p"] < out["p"]


# ---- leadership regimes -----------------------------------------------------------------------------

def test_regimes_keep_runs_of_at_least_min_starts_with_the_same_sign():
    gap = pd.Series(np.r_[np.full(13, 0.01), np.full(5, -0.02), np.full(12, 0.03), np.full(20, -0.04), np.full(11, 0.05)],
                    pd.date_range("2000-01-31", periods=61, freq="ME"))
    out = C.regimes(gap, 12)
    assert [(r["n"], r["sign"]) for r in out] == [(13, 1), (12, 1), (20, -1)]
    assert out[0]["start"] == gap.index[0] and out[0]["end"] == gap.index[12]
    assert out[2]["mean"] == pytest.approx(-0.04)
    assert C.regimes(gap, 21) == []


# ---- stand-in funds ---------------------------------------------------------------------------------

def test_rsit_is_the_ex_us_base_under_the_trend_leg_of_rsst():
    idx = days(4)
    vxus = pd.Series([np.nan, 0.010, -0.020, 0.005], idx)
    rsst = pd.Series([np.nan, 0.015, -0.010, 0.012], idx)
    spy = pd.Series([np.nan, 0.012, -0.015, 0.008], idx)
    got = C.rsit_proxy(vxus, rsst, spy)
    assert got.iloc[1:].to_numpy() == pytest.approx([0.013, -0.015, 0.009])


def test_a_beta_fund_is_real_from_its_start_and_the_base_less_its_ratio_before():
    idx = days(10)
    base = pd.Series(np.r_[np.nan, np.full(9, 0.001)], idx)
    real = pd.Series(100 * 1.01 ** np.arange(10), idx)
    cut = C.beta_fund(real, base, 0.36, start=idx[4]).pct_change()
    assert cut.loc[idx[1]:idx[4]].to_numpy() == pytest.approx(0.001 - 0.0036 / 252)          # the launch day still carries the base's return
    assert cut.loc[idx[5]:].to_numpy() == pytest.approx(0.01)
    whole = C.beta_fund(real, base, 0.36).pct_change()
    assert whole.dropna().to_numpy() == pytest.approx(0.01)                                  # real from its first date: no base left


# ---- the SMA sleeve ---------------------------------------------------------------------------------

def sleeve_inputs(path):
    idx = days(len(path))
    spy = pd.Series(path, idx)
    upro = pd.Series(0.01, idx)
    ief = pd.Series(0.001, idx)
    return spy, upro, ief


def test_the_sleeve_state_has_hysteresis_and_acts_the_session_after_the_signal():
    # a flat 100 for 5 sessions, a jump to 110 (above the 2% band: on), a dip to 100 (inside the band of the average: held), a fall to 80 (below: off)
    path = np.r_[np.full(5, 100.0), 110.0, 104.0, 104.0, 80.0, 80.0, 80.0]
    spy, upro, ief = sleeve_inputs(path)
    signal = C.sleeve_state(spy, 3, 0.02)
    assert signal.dtype == bool
    assert bool(signal.iloc[5]) is True and bool(signal.iloc[6]) is True            # held while 104 sits between SMA*0.98 and SMA*1.02
    assert bool(signal.iloc[8]) is False
    r = C.sleeve_returns(spy, upro, ief, 3, 0.02, 0.0005)
    assert r.iloc[5] == pytest.approx(0.001 - 0.0)                                   # the jump day itself: still off (the signal acts next session)
    assert r.iloc[6] == pytest.approx(0.01 - 2 * 0.0005)                              # on, and the switch costs 2 x 5 bps
    assert r.iloc[7] == pytest.approx(0.01)                                          # held on, no cost
    assert r.iloc[9] == pytest.approx(0.001 - 2 * 0.0005)                            # off the session after the fall, switch cost again
    assert r.iloc[10] == pytest.approx(0.001)


def test_the_sleeve_pays_only_on_switches():
    rng = np.random.default_rng(5)
    path = 100 * np.cumprod(1 + rng.normal(0.0003, 0.012, 400))
    spy, upro, ief = sleeve_inputs(path)
    free = C.sleeve_returns(spy, upro, ief, 20, 0.02, 0.0)
    paid = C.sleeve_returns(spy, upro, ief, 20, 0.02, 0.0005)
    diff = (free - paid).dropna()
    switches = int((diff > 1e-12).sum())
    assert switches > 0 and diff[diff > 1e-12].to_numpy() == pytest.approx(0.001)
    assert diff[diff <= 1e-12].abs().sum() == pytest.approx(0.0, abs=1e-12)


# ---- the CAPE join and the modules of the earlier studies -------------------------------------------

def test_the_cape_is_joined_on_the_start_month():
    cape = pd.Series([10.0, 20.0, 30.0], pd.DatetimeIndex(["2000-01-01", "2000-02-01", "2000-03-01"]))
    starts = pd.DatetimeIndex(["2000-01-31", "2000-02-29", "2000-03-31"])
    assert C.cape_at(cape, starts).tolist() == [10.0, 20.0, 30.0]


def test_the_rules_of_studies_004_and_007_load_from_their_files():
    assert callable(C.load_004().build_vt) and callable(C.load_007().build_funds)
