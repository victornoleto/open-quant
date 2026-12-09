"""The rules of study return-stacking/001 (the risk-parity RSSX, the rebuilt GDE and GDE 100/100, the calibrated financing, the BTC-neutral
stress, the weekly fit against the real fund and the implied bitcoin share) on synthetic prices: offline, no market store."""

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


def frame(n: int, spy=0.0, gold=0.0, btc=0.0, cash=0.0) -> pd.DataFrame:
    """Daily simple returns of SPY, GOLD, BTC and CASH, constant, the first row a missing return."""
    r = pd.DataFrame({"SPY": spy, "GOLD": gold, "BTC": btc, "CASH": cash}, days(n))
    r.iloc[0] = np.nan
    return r


# ---- registered weights and trials -----------------------------------------------------------------

def test_the_portfolios_sum_to_one_and_swap_only_the_slot():
    for name, w in C.PORTFOLIOS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
    assert C.PORTFOLIOS["CUR_GDE"] == {"RSST": 0.30, "RSIT": 0.15, "GDE": 0.35, "SLEEVE": 0.20}
    for name, slot in (("CUR_GDE100", "GDE100"), ("CUR_RSSX", "RSSX"), ("CUR_BTCN", "RSSX_BTCN")):
        assert C.PORTFOLIOS[name] == {"RSST": 0.30, "RSIT": 0.15, slot: 0.35, "SLEEVE": 0.20}
    assert C.PORTFOLIOS["SPLIT_20_15"] == {"RSST": 0.30, "RSIT": 0.15, "GDE": 0.20, "RSSX": 0.15, "SLEEVE": 0.20}
    assert C.PORTFOLIOS["SPLIT_25_10"]["GDE"] + C.PORTFOLIOS["SPLIT_25_10"]["RSSX"] == pytest.approx(0.35)


def test_the_ledger_count_is_the_registered_list_of_configurations():
    assert len(C.CONFIGURATIONS) == len(set(C.CONFIGURATIONS)) == C.META["n_trials"] == 21
    assert set(C.VARIANTS) <= set(C.CONFIGURATIONS) and len(C.VARIANTS) == 8
    assert C.FEES == {"RSSX": 0.0067, "GDE": 0.0020}


# ---- the calendar ------------------------------------------------------------------------------------

def test_the_btc_calendar_carries_the_last_price_so_monday_holds_the_weekend():
    sessions = days(10)                                   # Monday 2020-01-06 to Friday 2020-01-17
    cal = pd.date_range("2020-01-04", "2020-01-19", freq="D")
    btc = pd.Series(np.arange(100.0, 100.0 + len(cal)), cal)
    out = C.align_btc(btc, sessions)
    assert out.loc["2020-01-10"] == btc.loc["2020-01-10"] and out.loc["2020-01-13"] == btc.loc["2020-01-13"]
    r = out.pct_change()
    assert r.loc["2020-01-13"] == pytest.approx(btc.loc["2020-01-13"] / btc.loc["2020-01-10"] - 1)      # the weekend sits on Monday


def test_the_btc_calendar_is_missing_before_the_first_price():
    sessions = days(10)
    btc = pd.Series([50.0, 51.0, 52.0], pd.to_datetime(["2020-01-08", "2020-01-09", "2020-01-10"]))
    out = C.align_btc(btc, sessions)
    assert out.loc[:"2020-01-07"].isna().all() and out.loc["2020-01-08"] == 50.0 and out.loc["2020-01-17"] == 52.0


def test_rebal_days_marks_the_last_session_of_each_week_and_month():
    idx = pd.bdate_range("2020-01-27", "2020-03-06")
    w, m, d = C.rebal_days(idx, "W"), C.rebal_days(idx, "M"), C.rebal_days(idx, "D")
    assert d.all()
    assert all(idx[i].day_of_week == 4 or i == len(idx) - 1 for i in np.flatnonzero(w))   # a Friday (or the last day of the data)
    assert w.sum() == 6 and w[-1]                                                         # six Fridays; the last day of the data (a Friday here) is marked
    marked = idx[np.flatnonzero(m)]
    assert list(marked[:-1]) == [pd.Timestamp("2020-01-31"), pd.Timestamp("2020-02-28")]
    with pytest.raises(ValueError, match="freq"):
        C.rebal_days(idx, "Q")


# ---- the risk-parity weight --------------------------------------------------------------------------

def test_the_weight_is_inverse_to_volatility_in_numbers_worked_by_hand():
    n = 40
    g = pd.Series(np.tile([0.01, -0.01], n // 2), days(n))
    b = 4 * g                                             # bitcoin four times as volatile as gold
    w = C.invvol_weight(g, b, 10)
    assert w.iloc[20] == pytest.approx(0.20)              # (1/4) / (1 + 1/4)
    assert w.iloc[:10].isna().all()                       # no weight until 10 returns exist, up to the previous close
    w2 = C.invvol_weight(g, 1.6 * g, 10)
    assert w2.iloc[20] == pytest.approx((1 / 1.6) / (1 + 1 / 1.6))     # 1.6 times as volatile: 38.5%


def test_the_weight_uses_returns_up_to_the_previous_close_only():
    n = 40
    rng = np.random.default_rng(1)
    g = pd.Series(rng.normal(0, 0.01, n), days(n))
    b = pd.Series(rng.normal(0, 0.04, n), days(n))
    base = C.invvol_weight(g, b, 20)
    b2 = b.copy()
    b2.iloc[30] = 0.9                                     # a crash on day 30 cannot move the weight set on day 30
    moved = C.invvol_weight(g, b2, 20)
    assert moved.iloc[30] == base.iloc[30] and moved.iloc[31] != base.iloc[31]


# ---- the stacked fund --------------------------------------------------------------------------------

def test_daily_rebalancing_with_constant_weights_is_the_weighted_sum_less_the_fee():
    r = frame(30, spy=0.001, gold=0.0005, cash=0.0001)
    fee = 0.0067
    nav = C.stacked(r, {"SPY": 0.9, "GOLD": 0.9, "CASH": -0.8}, 0.0, fee, "D")
    day = (1 + 0.9 * 0.001 + 0.9 * 0.0005 - 0.8 * 0.0001) * (1 - fee / 252) - 1
    assert nav.iloc[0] == 1.0 and len(nav) == 29                                  # the first row has no return: the fund starts on the second
    assert nav.iloc[1] == pytest.approx(1 + day)                                  # the fee is charged on the whole position
    assert nav.iloc[-1] == pytest.approx((1 + day) ** 28)


def test_the_positions_drift_between_rebalances_on_a_path_worked_by_hand():
    idx = pd.bdate_range("2020-01-06", periods=10)         # Monday to Friday, then the next week
    r = pd.DataFrame({"A": [0.0, 0.10, 0.10, 0.10, 0.10, 0.10, 0.0, 0.0, 0.0, 0.0], "B": 0.0}, idx)
    # 50/50, rebalanced weekly (Friday close): a week of +10% on A and 0 on B, the weights drift inside it
    nav = C.stacked(r.rename(columns={"A": "SPY", "B": "GOLD"}), {"SPY": 0.5, "GOLD": 0.5}, 0.0, 0.0, "W")
    a, b = 0.5, 0.5
    for _ in range(4):                                     # Tuesday to Friday: four days of +10% on A
        a *= 1.1
    assert nav.iloc[4] == pytest.approx(a + b)
    assert nav.iloc[4] > 1.0 + 0.5 * 0.1 * 4               # drifted: compounding on the growing leg, not a constant weight
    # restored at the Friday close; Monday's +10% hits 50% of the NAV (not 50%·1.1^4 / NAV)
    assert nav.iloc[5] == pytest.approx(nav.iloc[4] * (1 + 0.5 * 0.10))


def test_the_spread_is_charged_on_the_negative_cash_leg_only():
    r = frame(30, spy=0.001, cash=0.0001)
    r["GOLD"] = 0.0
    w = {"SPY": 1.0, "GOLD": 1.0, "CASH": -1.0}                                  # dollars that sum to one: 100% S&P, 100% gold, 100% borrowed
    flat = C.stacked(r, w, 0.0, 0.0, "D")
    paid = C.stacked(r, w, 0.0252, 0.0, "D")
    assert flat.iloc[1] == pytest.approx(1 + 0.001 - 0.0001)
    assert paid.iloc[1] == pytest.approx(1 + 0.001 - (0.0001 + 0.0252 / 252))   # spread 2.52% a year = 0.0001 a session
    unlevered = C.stacked(r, {"SPY": 1.0}, 0.0252, 0.0, "D")
    assert unlevered.iloc[1] == pytest.approx(1.001)                              # no cash leg, no spread


def test_a_stacked_fund_starts_on_the_first_session_with_every_return_and_weight():
    r = frame(20, spy=0.001, gold=0.0, btc=0.002, cash=0.0)
    r.loc[r.index[:5], "BTC"] = np.nan                     # bitcoin has no history for the first five rows
    nav = C.stacked(r, {"SPY": 1.0, "BTC": 0.2, "CASH": -0.2}, 0.0, 0.0, "D")
    assert nav.index[0] == r.index[5] and nav.iloc[0] == 1.0 and len(nav) == 15


def test_the_gde_and_the_gde100_use_their_weights_and_the_gde_fee():
    r = frame(30, spy=0.001, gold=0.0005, cash=0.0001)
    g = C.gde(r, 0.0)
    manual = C.stacked(r, {"SPY": 0.9, "GOLD": 0.9, "CASH": -0.8}, 0.0, 0.0020, "D")
    assert g.to_numpy() == pytest.approx(manual.to_numpy())
    g100 = C.gde(r, 0.0, lev=1.0)
    assert g100.to_numpy() == pytest.approx(C.stacked(r, {"SPY": 1.0, "GOLD": 1.0, "CASH": -1.0}, 0.0, 0.0020, "D").to_numpy())


def test_the_rssx_puts_the_risk_parity_weight_on_bitcoin_and_the_rest_on_gold():
    n = 80
    rng = np.random.default_rng(2)
    r = pd.DataFrame({"SPY": rng.normal(0.0005, 0.01, n), "GOLD": rng.normal(0.0003, 0.005, n), "BTC": rng.normal(0.001, 0.02, n), "CASH": 0.0001}, days(n))
    r.iloc[0] = np.nan
    nav, w = C.rssx(r, 0.0, n=20, freq="D", fee=0.0)
    assert w.index.equals(r.index) and w.iloc[:20].isna().all()
    first = w.first_valid_index()
    t = r.index.get_loc(first)
    want = 1 + r["SPY"].iloc[t + 1] + (1 - w[first]) * r["GOLD"].iloc[t + 1] + w[first] * r["BTC"].iloc[t + 1] - r["CASH"].iloc[t + 1]
    assert nav.iloc[1] / nav.iloc[0] == pytest.approx(want)      # the weight set at the close of day t earns day t + 1 (daily rebalancing, no fee)
    assert nav.index[0] == first


def test_the_fixed_80_20_rssx_has_the_fixed_weights():
    r = frame(30, spy=0.001, gold=0.0005, btc=0.003, cash=0.0001)
    nav = C.rssx_fixed(r, 0.0, 0.0, "D")
    day = 1 + 0.001 + 0.8 * 0.0005 + 0.2 * 0.003 - 0.0001
    assert nav.iloc[1] == pytest.approx(day)


# ---- the bitcoin stress ------------------------------------------------------------------------------

def test_btc_neutral_keeps_the_deviation_and_matches_the_mean_log_return_of_gold():
    rng = np.random.default_rng(3)
    idx = days(300)
    btc = pd.Series(rng.normal(0.004, 0.03, 300), idx)
    gold = pd.Series(rng.normal(0.0004, 0.01, 300), idx)
    out = C.btc_neutral(btc, gold)
    lo, lg, lb = np.log1p(out), np.log1p(gold), np.log1p(btc)
    assert lo.mean() == pytest.approx(lg.mean())
    assert lo.std() == pytest.approx(lb.std())             # same volatility of the log returns
    assert (lo - lb).nunique() == 1 or np.ptp((lo - lb).to_numpy()) < 1e-12      # a constant shift of the log returns, the path is the same


def test_btc_neutral_leaves_missing_returns_missing_and_uses_the_common_window():
    idx = days(100)
    btc = pd.Series(0.003, idx)
    btc.iloc[:30] = np.nan
    gold = pd.Series(0.0005, idx)
    out = C.btc_neutral(btc, gold)
    assert out.iloc[:30].isna().all() and np.log1p(out.iloc[30:]).mean() == pytest.approx(np.log1p(0.0005))


# ---- calibration, fit, regression, bootstrap ---------------------------------------------------------

def test_the_calibration_recovers_a_known_spread():
    r = frame(400, spy=0.0006, gold=0.0004, cash=0.00015)
    known = 0.0090
    real = C.gde(r, known)
    got = C.calibrate_spread(lambda s: C.gde(r, s), real, np.round(np.arange(0.0, 0.0201, 0.0005), 4))
    assert got["spread"] == pytest.approx(known) and abs(got["gap"]) < 1e-9
    assert len(got["grid"]) == 41 and got["grid"][0]["gap"] > 0 > got["grid"][-1]["gap"]      # a higher spread lowers the CAGR monotonically


def test_the_weekly_fit_of_a_series_with_itself_is_perfect_and_a_drag_shows_as_a_gap():
    rng = np.random.default_rng(4)
    idx = days(300)
    real = pd.Series((1 + pd.Series(rng.normal(0.0005, 0.01, 300), idx)).cumprod())
    same = C.weekly_fit(real, real)
    assert same["corr"] == pytest.approx(1.0) and same["te"] == pytest.approx(0.0) and same["gap"] == pytest.approx(0.0)
    drag = real * (1 + 0.02) ** (np.arange(300) / 252)                              # a smooth +2% a year (a gap of CAGRs scales with the level)
    fit = C.weekly_fit(drag, real)
    assert fit["gap"] == pytest.approx((1 + C._cagr(real)) * 0.0207, rel=0.05) and fit["corr"] > 0.999 and fit["n_weeks"] > 50


def test_the_implied_bitcoin_share_recovers_known_betas():
    rng = np.random.default_rng(5)
    w = pd.DataFrame(rng.normal(0, 0.02, (80, 3)), columns=["SPY", "GLD", "IBIT"])
    w["RSSX"] = 0.001 + 0.96 * w["SPY"] + 0.72 * w["GLD"] + 0.31 * w["IBIT"]
    got = C.implied_btc_share(w)
    assert (got["b_spy"], got["b_gold"], got["b_btc"]) == pytest.approx((0.96, 0.72, 0.31))
    assert got["btc_share"] == pytest.approx(0.31 / (0.72 + 0.31)) and got["r2"] == pytest.approx(1.0) and got["alpha"] == pytest.approx(0.001)


def test_the_cagr_bootstrap_of_a_constant_edge_is_certain_and_reproducible():
    rng = np.random.default_rng(6)
    b = pd.Series(rng.normal(0.0004, 0.01, 500), days(500))
    a = b + 0.0005
    got = C.cagr_diff_bootstrap(a, b, 63, 400, 0)
    assert got["p_better"] == 1.0 and got["ci_low"] > 0 and got["diff"] > 0
    assert C.cagr_diff_bootstrap(a, b, 63, 400, 0) == got                             # the seed fixes it
    assert C.cagr_diff_bootstrap(a, a, 63, 400, 0)["p_better"] == 0.0 and C.cagr_diff_bootstrap(a, a, 63, 400, 0)["diff"] == 0.0


def test_the_share_error_reads_the_model_at_each_published_date_and_averages_the_absolute_gap():
    model = pd.Series([0.10, 0.20, 0.30, 0.40], pd.to_datetime(["2025-01-01", "2025-02-01", "2025-03-01", "2025-04-01"]))
    dates = ["2025-02-15", "2025-04-10"]                                              # as of the last date on or before each
    assert C.share_error(model, dates, [0.25, 0.30]) == pytest.approx((0.05 + 0.10) / 2)
