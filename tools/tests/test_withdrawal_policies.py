"""Adaptive withdrawal policies: invariants of the documented rules."""

import numpy as np
import pytest

import snapshot
from oq_tools.retirement import montecarlo as mc

BASE = {**snapshot.request("montecarlo/one_block_withdraw_pct"),
        "simulations": 60, "years": 20.0, "min_block_length_years": 2.0, "max_block_length_years": 10.0,
        "cashflow_freq": "Monthly", "adjust_cashflows_for_inflation": True, "cashflow_percent": None, "start_val": 1_000_000, "seed": 3}


def _real_annual(body):
    """Real withdrawals per year of each scenario and % of fully funded scenarios."""
    r = mc.run(body)
    rows = r["scenarios"]["rows"]
    return r, [np.array(x["withdrawals"]["real_annual_withdrawals"]["values"]) for x in rows]


def test_time_based_follows_schedule():
    body = {**BASE, "cashflow_mode": "WITHDRAW_TIME_BASED",
            "time_policy": {"phases": [{"end_year": 5, "annual_rate_pct": 6}, {"end_year": 20, "annual_rate_pct": 3}]}}
    r, annual = _real_annual(body)
    expected = np.r_[[60_000] * 5, [30_000] * 15]
    for a, row in zip(annual, r["scenarios"]["rows"]):
        if row["withdrawals"]["first_shortfall_day"] is None:
            np.testing.assert_allclose(a, expected, rtol=1e-9)


def test_wealth_bands_stay_within_rates():
    body = {**BASE, "cashflow_mode": "WITHDRAW_WEALTH_BASED",
            "wealth_policy": {"review_frequency": "ANNUAL", "bands": [
                {"min_real_wealth_multiple": 0, "annual_rate_pct": 3},
                {"min_real_wealth_multiple": 1, "annual_rate_pct": 4},
                {"min_real_wealth_multiple": 2, "annual_rate_pct": 6}]}}
    r, annual = _real_annual(body)
    for a in annual:  # yearly review: each year has a single rate, one of the bands (year 1 = the 1x band)
        assert a[0] == pytest.approx(40_000)
        for x in a:
            assert min(abs(x - v) for v in (30_000, 40_000, 60_000)) < 1e-6 or x < 30_000


def test_guardrails_without_triggers_is_constant_real_spending():
    body = {**BASE, "cashflow_mode": "WITHDRAW_GUARDRAILS",
            "guardrail_policy": {"initial_annual_rate_pct": 4, "review_frequency": "ANNUAL",
                                 "upper_deviation_pct": 1e9, "spending_reduction_pct": 10,
                                 "disable_cuts_final_years": 0, "lower_deviation_pct": 100,
                                 "spending_increase_pct": 10}}
    r, annual = _real_annual(body)
    for a in annual:
        np.testing.assert_allclose(a, 40_000, rtol=1e-9)
    assert all(x["withdrawals"]["spending_cut_count"] == 0 for x in r["scenarios"]["rows"])


def test_guardrails_cut_and_raise_in_steps():
    body = {**BASE, "cashflow_mode": "WITHDRAW_GUARDRAILS",
            "guardrail_policy": {"initial_annual_rate_pct": 5, "review_frequency": "ANNUAL",
                                 "upper_deviation_pct": 20, "spending_reduction_pct": 10,
                                 "disable_cuts_final_years": 0, "lower_deviation_pct": 20,
                                 "spending_increase_pct": 10}}
    r, annual = _real_annual(body)
    for a, row in zip(annual, r["scenarios"]["rows"]):
        if row["withdrawals"]["first_shortfall_day"] is not None:
            continue
        assert a[0] == pytest.approx(50_000)
        ratio = a[1:] / a[:-1]  # at most one change per yearly review: ×0.9, ×1 or ×1.1
        assert np.all(np.min(np.abs(ratio[:, None] - [0.9, 1.0, 1.1]), axis=1) < 1e-9)
        changes = int(np.sum(np.abs(ratio - 1) > 1e-9))
        assert changes == row["withdrawals"]["spending_cut_count"] + row["withdrawals"]["spending_increase_count"]


def test_level3_funds_fixed_real_spending():
    body = {**BASE, "cashflow_mode": "WITHDRAW_LEVEL3",
            "level3_policy": {"initial_annual_rate_pct": 4, "review_frequency": "ANNUAL",
                              "drawdown_threshold_pct": 5, "refill_years": 2},
            "portfolio": {**BASE["portfolio"], "reserve_tickers": ["BNDSIM"]}}
    r, annual = _real_annual(body)
    for a, row in zip(annual, r["scenarios"]["rows"]):
        if row["withdrawals"]["first_shortfall_day"] is None:
            np.testing.assert_allclose(a, 40_000, rtol=1e-9)




# --- direct calls: rules a stored Monte Carlo request does not pin down -----------------------------------------------

from oq_tools.retirement import withdrawal_policies as wp  # noqa: E402

TIME_4PCT = {"cashflow_mode": "WITHDRAW_TIME_BASED", "adjust_cashflows_for_inflation": True,
             "time_policy": {"phases": [{"end_year": 2, "annual_rate_pct": 4}]}}


def _simulate(body: dict, R: np.ndarray, port: dict | None = None) -> dict:
    """A policy over hand-made daily returns `R` (scenarios × days × assets), flat inflation, start value 1,000."""
    port = port or {"allocation": {"A": 100}, "rebalance_freq": "Yearly"}
    reb = mc.REBALANCE_DAYS.get(port.get("rebalance_freq"))
    infl = np.ones((R.shape[0], R.shape[1] + 1))
    return wp.simulate({"start_val": 1000.0, **body}, port, R, reb, infl, ["A", "B"][:R.shape[2]])


def test_policy_pays_at_the_cashflow_frequency():
    flat = np.zeros((1, 252, 1))
    monthly, yearly = (_simulate({**TIME_4PCT, "cashflow_freq": f}, flat)["paid"][0] for f in ("Monthly", "Yearly"))
    assert np.count_nonzero(monthly) == 12 and np.count_nonzero(yearly) == 1
    assert monthly.sum() == pytest.approx(40) and yearly.sum() == pytest.approx(40)


def test_policy_rebalances_like_the_monte_carlo_portfolio():
    """Without `rebalance_freq` the Monte Carlo portfolio never rebalances, and its policy path neither."""
    R = np.zeros((1, 504, 2))
    R[0, ::2, 0], R[0, 1::2, 0] = 0.01, -0.0099  # A zigzags, B is flat: rebalancing changes the end value
    body = {**TIME_4PCT, "cashflow_freq": "Monthly", "time_policy": {"phases": [{"end_year": 2, "annual_rate_pct": 0}]}}
    yearly = _simulate(body, R, {"allocation": {"A": 50, "B": 50}, "rebalance_freq": "Yearly"})["values"][0, -1]
    never = _simulate(body, R, {"allocation": {"A": 50, "B": 50}})["values"][0, -1]
    buy_and_hold = 500 * np.prod(1 + R[0, :, 0]) + 500
    assert never == pytest.approx(buy_and_hold, rel=1e-12) and yearly != pytest.approx(never, rel=1e-12)


def test_cut_limit_day_is_the_day_the_limit_is_reached_even_the_last_one():
    body = {"cashflow_mode": "WITHDRAW_GUARDRAILS", "cashflow_freq": "Daily", "adjust_cashflows_for_inflation": True,
            "guardrail_policy": {"initial_annual_rate_pct": 5, "review_frequency": "DAILY", "upper_deviation_pct": 20,
                                 "spending_reduction_pct": 10, "disable_cuts_final_years": 0,
                                 "lower_deviation_pct": 99, "spending_increase_pct": 10, "fail_after_cuts": 1}}
    R = np.zeros((2, 3, 1))
    R[0, 2, 0] = -0.5  # scenario 0 halves on the last day: one cut, which is the limit; scenario 1 never cuts
    s = _simulate(body, R)
    assert s["cuts"].tolist() == [1, 0]
    assert s["first_cut_limit_day"].tolist() == [3, -1]


def test_take_empties_the_preferred_group_then_the_other_pro_rata():
    h = np.array([[0.5, 1.0, 3.0]])
    out = wp._take(h, np.array([[True, False, False]]), np.array([2.0]))
    np.testing.assert_allclose(out, [[0.0, 1.0 - 0.375, 3.0 - 1.125]])  # 0.5 from A, then 1.5 split 1:3


def test_shift_moves_value_pro_rata_into_the_destination_targets():
    src, dst = np.array([True, True, False]), np.array([False, False, True])
    targets = [np.array([0.5, 0.5, 0.0]), np.array([0.0, 0.0, 1.0])]
    h = np.array([[0.4, 0.4, 0.0], [0.0, 0.0, 1.0]])  # second scenario: nothing left at the source
    out = wp._shift(h, src, dst, np.array([0.2, 0.0]), targets)
    np.testing.assert_allclose(out, [[0.3, 0.3, 0.2], [0.0, 0.0, 1.0]])
