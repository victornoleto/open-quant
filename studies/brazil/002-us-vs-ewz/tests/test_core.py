"""Rules of study brazil/002, offline: synthetic prices, hand-computed mixes and statistics, the verdicts at the edges of their bars."""

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402


def two_years():
    """Business days from 2020-01-02 to a few sessions into 2022: flat `us` and `br` at 1, the last session of each year in `last`."""
    idx = pd.bdate_range("2020-01-02", "2022-01-10")
    br = pd.Series(1.0, idx)
    last = pd.Series(idx, idx).groupby(idx.year).last()
    return pd.Series(1.0, idx), br, idx, last


# ---- mixes -----------------------------------------------------------------------------------------------

def test_the_yearly_rebalance_returns_to_the_target_on_the_last_session_of_the_year():
    us, br, idx, last = two_years()
    br.loc[last[2020]:] = 2.0                  # Brazil doubles on the last session of year 1 ...
    br.loc[last[2021]:] = 4.0                  # ... and again on the last session of year 2
    # 0.8 + 0.2 x 2 = 1.2, rebalanced at that close to 0.96 / 0.24; then 0.96 + 0.24 x 2 = 1.44
    assert C.mix(us, br, 0.2).iloc[-1] == pytest.approx(1.44)
    assert C.mix(us, br, 0.2, freq="None").iloc[-1] == pytest.approx(0.8 + 0.2 * 4)    # buy and hold: 1.6
    assert C.mix(us, br, 0.2).loc[last[2020]] == pytest.approx(1.2)


def test_the_extremes_reproduce_the_legs_with_no_cost():
    idx = pd.bdate_range("2020-01-02", periods=600)
    rng = np.random.default_rng(0)
    us = pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.01, 600)), idx)
    br = pd.Series(50 * np.cumprod(1 + rng.normal(0.0002, 0.02, 600)), idx)
    assert (C.mix(us, br, 0.0) / (us / us.iloc[0]) - 1).abs().max() < 1e-12
    assert (C.mix(us, br, 1.0) / (br / br.iloc[0]) - 1).abs().max() < 1e-12


def test_the_cost_is_paid_on_the_first_purchase_and_on_the_rebalance_days_only():
    us, br, idx, last = two_years()
    br.loc[last[2020]:] = 2.0                  # drift: the rebalance on the last session of year 1 has something to trade
    free, paid = C.mix(us, br, 0.2), C.mix(us, br, 0.2, cost=0.001)
    ratio = paid / free
    assert ratio.iloc[0] == pytest.approx(1 / 1.001)      # orders are sized so that the fee fits in the portfolio
    before = ratio.loc[:last[2020] - pd.Timedelta(days=1)]
    assert before.nunique() == 1 or (before - before.iloc[0]).abs().max() < 1e-12
    assert ratio.loc[last[2020]] < before.iloc[0]                              # the rebalance trade costs
    assert (ratio.loc[last[2020]:last[2021] - pd.Timedelta(days=1)] - ratio.loc[last[2020]]).abs().max() < 1e-12   # and nothing between rebalances
    pure = C.mix(us, br, 0.0, cost=0.001)                                       # nothing to rebalance at 0%: only the first purchase
    assert (pure / C.mix(us, br, 0.0) - 1 / 1.001).abs().max() < 1e-9


def test_one_session_of_delay_moves_the_rebalance_to_the_next_close():
    us, br, idx, last = two_years()
    nxt = idx[idx.get_loc(last[2020]) + 1]
    br.loc[last[2020]:nxt - pd.Timedelta(days=1)] = 2.0     # Brazil doubles on the last session of year 1 and is back to 1 on the next
    assert C.mix(us, br, 0.2).iloc[-1] == pytest.approx(0.96 + 0.24 * 1.0 / 2 * 1)                     # rebalanced at 2: 0.96 / 0.24 shares worth 0.5 x 0.24 after the fall
    assert C.mix(us, br, 0.2, delay=1).iloc[-1] == pytest.approx(1.0)                                  # rebalanced at the next close, when the drift is gone


def test_the_weight_must_be_a_fraction():
    us, br, *_ = two_years()
    with pytest.raises(ValueError, match="fraction between 0 and 1"):
        C.mix(us, br, 1.2)


# ---- the reais lens and the splice -------------------------------------------------------------------------

def test_the_lens_uses_the_last_ptax_up_to_each_session_and_the_ratio_does_not_change():
    idx = pd.bdate_range("2020-01-06", periods=6)
    a, b = pd.Series([1, 1.1, 1.2, 1.3, 1.2, 1.4], idx), pd.Series([1, 0.9, 0.95, 1.0, 1.05, 1.1], idx)
    ptax = pd.Series([4.0, 4.5, 5.0], [idx[0] - pd.Timedelta(days=3), idx[2], idx[4]])
    ba = C.to_brl(a, ptax)
    assert ba.tolist() == pytest.approx([4.0, 4.4, 5.4, 5.85, 6.0, 7.0])   # the 4.0 of Friday holds Monday and Tuesday, the 4.5 Wednesday and Thursday, the 5.0 after
    assert (C.to_brl(a, ptax) / C.to_brl(b, ptax) / (a / b) - 1).abs().max() < 1e-12
    from oq_tools.core.relative import relative_equity
    assert (relative_equity(C.to_brl(a, ptax), C.to_brl(b, ptax)) / relative_equity(a, b) - 1).abs().max() < 1e-12
    with pytest.raises(ValueError, match="PTAX starts"):
        C.to_brl(a, pd.Series([4.0], [idx[3]]))


def test_the_splice_follows_the_old_returns_up_to_the_new_start_and_the_new_ones_after():
    old = pd.Series([100.0, 110.0, 121.0], pd.bdate_range("2020-01-06", periods=3))
    new = pd.Series([50.0, 55.0, 66.0], pd.bdate_range("2020-01-08", periods=3))
    got = C.splice(old, new)
    assert got.index.tolist() == pd.bdate_range("2020-01-06", periods=5).tolist()
    assert got.tolist() == pytest.approx([1.0, 1.1, 1.21, 1.331, 1.5972])
    with pytest.raises(ValueError, match="leave a gap"):
        C.splice(old, pd.Series([1.0, 2.0], pd.bdate_range("2020-02-03", periods=2)))


# ---- month-end statistics ----------------------------------------------------------------------------------

def alternating(months=24, up=0.10, down=-0.10, step=0.005, base="2001-12-31"):
    """A daily curve from `base` whose month-end returns alternate up, down, ...; and a bill curve growing `step` a month."""
    idx = pd.bdate_range(base, "2003-12-31" if months == 24 else None, periods=None if months == 24 else months * 23)
    ends = pd.Series(idx, idx).groupby(idx.to_period("M")).last().iloc[1:]
    lvl, rf = pd.Series(1.0, idx), pd.Series(1.0, idx)
    for k, d in enumerate(ends):
        lvl.loc[d:] = lvl.loc[d] * (1 + (up if k % 2 == 0 else down))
        rf.loc[d:] = rf.loc[d] * (1 + step)
    return lvl, rf


def test_the_statistics_of_a_known_alternating_curve():
    lvl, rf = alternating()
    s = C.monthly_stats(lvl, rf, market=lvl)
    years = 730 / 365.25
    assert s["final"] == pytest.approx(0.99**12) and s["cagr"] == pytest.approx((0.99**12) ** (1 / years) - 1)
    assert s["stdev"] == pytest.approx(np.sqrt(24 / 23 * 0.01) * np.sqrt(12))
    assert (s["best_year"], s["worst_year"]) == pytest.approx((0.99**6 - 1, 0.99**6 - 1))
    assert s["max_dd"] == pytest.approx(0.99**12 / 1.1 - 1)
    sd = np.sqrt(24 / 23 * 0.01)
    assert s["sharpe"] == pytest.approx(-0.005 / sd * np.sqrt(12))
    assert s["sortino"] == pytest.approx(-0.005 / np.sqrt(0.5 * 0.105**2) * np.sqrt(12))
    assert s["market_corr"] == pytest.approx(1.0) and s["months"] == 24 and s["years"] == pytest.approx(years)
    assert C.monthly_stats(lvl)["sharpe"] == pytest.approx(0.0, abs=1e-12)


def test_the_sortino_is_none_without_a_down_month():
    idx = pd.bdate_range("2001-12-31", "2003-12-31")
    ends = pd.Series(idx, idx).groupby(idx.to_period("M")).last().iloc[1:]
    lvl = pd.Series(1.0, idx)
    for k, d in enumerate(ends):
        lvl.loc[d:] = lvl.loc[d] * (1.01 + 0.001 * (k % 3))
    assert C.monthly_stats(lvl)["sortino"] is None


def test_a_window_with_no_complete_year_raises():
    idx = pd.bdate_range("2020-03-02", "2020-09-30")
    with pytest.raises(ValueError, match="no complete calendar year"):
        C.monthly_stats(pd.Series(np.linspace(1, 2, len(idx)), idx))


def test_annual_returns_run_from_the_base_day_and_end_with_the_year_to_date():
    lvl, _ = alternating()
    assert C.annual_returns(lvl).to_dict() == pytest.approx({2002: 0.99**6 - 1, 2003: 0.99**6 - 1})
    idx = pd.bdate_range("2020-07-01", "2021-03-31")
    ends = pd.Series(idx, idx).groupby(idx.to_period("M")).last()
    cur = pd.Series(1.0, idx)
    for d in ends:
        cur.loc[d:] = cur.loc[d] * 1.1
    got = C.annual_returns(cur)
    assert got.to_dict() == pytest.approx({2020: 1.1**5 - 1, 2021: 1.1**3 - 1})    # the base is July's month end: five month ends after it in 2020, three in 2021


def test_the_correlation_and_its_rolling_version_read_the_monthly_returns():
    lvl, _ = alternating()
    inv = 1 / lvl
    assert C.correlation(lvl, lvl) == pytest.approx(1.0) and C.correlation(lvl, inv) < -0.99
    roll = C.rolling_correlation(lvl, lvl, months=12)
    assert len(roll) == 24 - 12 + 1 and roll.round(9).eq(1.0).all()


# ---- losing windows ----------------------------------------------------------------------------------------

def test_the_loss_share_counts_the_windows_that_end_below_where_they_began():
    idx = pd.bdate_range("2020-01-02", periods=700)
    walk = pd.Series(100 * np.cumprod(1 + np.random.default_rng(1).normal(0, 0.01, 700)), idx)
    v = walk.to_numpy()
    assert C.loss_share(walk, 1) == pytest.approx(float((v[252:] / v[:-252] < 1).mean()))
    assert C.loss_share(pd.Series(np.linspace(1, 3, 700), idx), 1) == 0.0
    assert C.loss_share(pd.Series(np.linspace(3, 1, 700), idx), 1) == 1.0
    with pytest.raises(ValueError, match="do not cover one window"):
        C.loss_share(walk, 3)


def test_the_minimizing_weight_is_the_lowest_on_a_tie():
    assert C.min_loss_weight({0.0: 0.10, 0.1: 0.05, 0.2: 0.05, 0.3: 0.07}) == 0.1
    assert C.min_loss_weight({0.0: 0.10, 0.1: 0.0566, 0.2: 0.0566 + 1e-14}) == 0.1
    assert C.min_loss_weight({0.0: 0.01, 0.5: 0.02}) == 0.0


# ---- the verdicts at the edges of the bars -----------------------------------------------------------------

def parts():
    post = C.META["post_parity"]["portfolios"]
    return {"parity": {k: {"cagr": post[k]["cagr"], "max_dd": post[k]["max_dd"]} for k in ("EWZ", "US", "MIX_80_20")},
            "video": {"acc_mix": 7.1, "acc_us": 5.0, "acc_ewz": 3.0, "neg5_mix": 0.0566, "min_weight": 0.2},
            "p_gt1": 0.6, "neg5_mix": 0.02, "neg5_us": 0.05, "corr_usd": 0.6, "corr_brl": 0.3, "min_weight_usd": 0.2, "min_weight_brl": 0.1,
            "cagr_gap_2015": -0.005, "passed_required": 3}


def verdict(change=None):
    p = copy.deepcopy(parts())
    for path, v in (change or {}).items():
        d = p
        *head, leaf = path.split(".")
        for k in head:
            d = d[k]
        d[leaf] = v
    return C.verdicts(p)


def test_every_hypothesis_passes_on_the_passing_parts():
    assert {h: v["pass"] for h, v in verdict().items()} == dict.fromkeys(("H1", "H2", "H3", "H4", "H5", "H6", "H7"), True)


def test_the_registered_bars_are_the_ones_the_verdicts_read():
    assert C.BARS["h1"] == {"cagr_abs_max": 0.0030, "max_dd_abs_max": 0.030} and C.BARS["h3"]["p_gt1_min"] == 0.50 and C.BARS["h7"] == {"max_passed_required": 4}
    assert C.META["n_trials"] == 21 and C.META["family"] == "us-vs-ex-us-equity" and C.META["validation"]["dsr"]["ledger_rows"] == 66


def test_h1_edges():
    post = C.META["post_parity"]["portfolios"]
    assert verdict({"parity.US.cagr": post["US"]["cagr"] + 0.0030})["H1"]["pass"] and not verdict({"parity.US.cagr": post["US"]["cagr"] - 0.0031})["H1"]["pass"]
    assert verdict({"parity.EWZ.max_dd": post["EWZ"]["max_dd"] + 0.030})["H1"]["pass"] and not verdict({"parity.EWZ.max_dd": post["EWZ"]["max_dd"] - 0.0301})["H1"]["pass"]
    assert not verdict({"parity.MIX_80_20.cagr": post["MIX_80_20"]["cagr"] + 0.0031})["H1"]["pass"]


def test_h2_edges():
    assert not verdict({"video.acc_mix": 5.0})["H2"]["pass"] and not verdict({"video.acc_mix": 3.0})["H2"]["a"]
    assert verdict({"video.acc_mix": 5.01})["H2"]["pass"]
    assert verdict({"video.neg5_mix": 0.0266})["H2"]["pass"] and verdict({"video.neg5_mix": 0.0866})["H2"]["pass"]
    assert not verdict({"video.neg5_mix": 0.0265})["H2"]["b"] and not verdict({"video.neg5_mix": 0.0867})["H2"]["b"]
    assert verdict({"video.min_weight": 0.1})["H2"]["pass"] and verdict({"video.min_weight": 0.3})["H2"]["pass"]
    assert not verdict({"video.min_weight": 0.0})["H2"]["c"] and not verdict({"video.min_weight": 0.4})["H2"]["c"]


def test_h3_h4_h6_h7_edges():
    assert verdict({"p_gt1": 0.50})["H3"]["pass"] and not verdict({"p_gt1": 0.499})["H3"]["pass"]
    assert verdict({"neg5_mix": 0.05})["H4"]["pass"] and not verdict({"neg5_mix": 0.0501})["H4"]["pass"]
    assert not verdict({"cagr_gap_2015": 0.0})["H6"]["pass"] and not verdict({"cagr_gap_2015": 0.001})["H6"]["pass"] and verdict({"cagr_gap_2015": -1e-9})["H6"]["pass"]
    assert verdict({"passed_required": 4})["H7"]["pass"] and not verdict({"passed_required": 5})["H7"]["pass"]


def test_h5_needs_both_halves():
    assert verdict({"corr_brl": 0.4})["H5"]["pass"] and not verdict({"corr_brl": 0.41})["H5"]["a"]
    assert verdict({"min_weight_brl": 0.2})["H5"]["pass"] and not verdict({"min_weight_brl": 0.3})["H5"]["b"]
    assert not verdict({"corr_brl": 0.5, "min_weight_brl": 0.1})["H5"]["pass"]
