"""Adaptive withdrawal policies: invariants of the documented rules."""

import numpy as np
import pytest

import snapshot
from open_quant_tools.features import montecarlo as mc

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
