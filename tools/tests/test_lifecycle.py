"""Life Cycle Monte Carlo: invariants of the plan rules."""

import numpy as np
import pytest

import snapshot
from oq_tools.retirement import lifecycle as lc
from oq_tools.retirement import montecarlo as mc

MC = snapshot.request("montecarlo/one_block_withdraw_pct")
PORT = MC["portfolio"]
BASE = {"start_val": 100_000, "simulations": 40, "seed": 5, "min_block_length_years": 2.0,
        "max_block_length_years": 8.0, "block_sampling_method": "WITH_REPLACEMENT"}


def _sim(body, seed=1):
    data = mc.sample(body, [p["portfolio"] for p in body["phases"]])
    dyn = any(p.get("transition") for p in body["phases"])
    phases = [lc.prepare(p, data["tickers"], i == len(body["phases"]) - 1, dyn) for i, p in enumerate(body["phases"])]
    n = lc.horizon_days(body)
    idx = mc.draw(np.random.default_rng(seed), len(data["R"]), n, body)
    infl_idx = np.c_[np.ones(len(idx)), np.cumprod(1 + data["infl"][idx], axis=1)]
    return lc.simulate(phases, data["R"][idx], infl_idx, body["start_val"], n), n


def test_phase_durations_round_up_to_quarter_and_contributions_restart():
    body = {**BASE, "phases": [
        {"years": 2.1, "portfolio": PORT, "cashflow_mode": "CONTRIBUTE_FIXED_AMOUNT", "cashflow_amount": 1000,
         "cashflow_freq": "Monthly"},
        {"years": 5, "portfolio": PORT, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 500,
         "cashflow_freq": "Quarterly"}]}
    sim, n = _sim(body)
    assert n == int(7.25 * 252)
    assert np.all(sim["entry"][:, 1] == int(2.25 * 252)) and np.all(sim["reason"][:, 0] == 1)
    in1 = sim["occupancy"] == 0
    assert np.allclose(np.where(in1, sim["flows"], 0).sum(axis=1), 1000 * (int(2.25 * 252) // 21))
    assert np.all(np.where(~in1, -sim["flows"], 0).sum(axis=1) <= 500 * (5 * 252 // 63) + 1e-6)


def test_goal_already_met_skips_phase():
    body = {**BASE, "horizon_years": 9, "phases": [
        {"years": 3, "portfolio": PORT},
        {"years": 3, "portfolio": PORT, "transition": {"time_rule": "NONE",
                                                       "goal": {"amount": 1, "basis": "NOMINAL"}}},
        {"years": 3, "portfolio": PORT}]}
    sim, n = _sim(body)
    assert np.all(sim["reason"][:, 1] == 5) and np.all(sim["entry"][:, 2] == 3 * 252)


def test_goal_triggers_early_exit():
    body = {**BASE, "horizon_years": 30, "phases": [
        {"years": 20, "portfolio": PORT, "cashflow_mode": "CONTRIBUTE_FIXED_AMOUNT", "cashflow_amount": 2000,
         "cashflow_freq": "Monthly", "transition": {"goal": {"amount": 200_000, "basis": "REAL"}}},
        {"years": 10, "portfolio": PORT}]}
    sim, n = _sim(body)
    assert (sim["reason"][:, 0] == 2).mean() > 0.5 and np.median(sim["exit"][:, 0]) < 20 * 252


def test_policy_entered_with_zero_balance_fails_initialization():
    body = {**BASE, "start_val": 0, "phases": [
        {"years": 2, "portfolio": PORT},
        {"years": 5, "portfolio": PORT, "cashflow_mode": "WITHDRAW_GUARDRAILS", "cashflow_freq": "Monthly",
         "guardrail_policy": {"initial_annual_rate_pct": 4}}]}
    sim, n = _sim(body)
    assert sim["init_fail"][:, 1].all()
    r = lc.run(body)
    assert r["withdrawals"]["policy_initialization_failure_percent"] == 100


def test_retirement_policy_indexes_from_phase_start():
    body = {**BASE, "phases": [
        {"years": 5, "portfolio": PORT, "cashflow_mode": "CONTRIBUTE_FIXED_AMOUNT", "cashflow_amount": 1000,
         "cashflow_freq": "Monthly"},
        {"years": 10, "portfolio": PORT, "cashflow_mode": "WITHDRAW_GUARDRAILS", "cashflow_freq": "Monthly",
         "adjust_cashflows_for_inflation": True,
         "guardrail_policy": {"initial_annual_rate_pct": 4, "upper_deviation_pct": 1e9, "lower_deviation_pct": 100}}]}
    data = mc.sample(body, [PORT])
    phases = [lc.prepare(p, data["tickers"], i == 1, False) for i, p in enumerate(body["phases"])]
    n = lc.horizon_days(body)
    idx = mc.draw(np.random.default_rng(1), len(data["R"]), n, body)
    infl_idx = np.c_[np.ones(len(idx)), np.cumprod(1 + data["infl"][idx], axis=1)]
    sim = lc.simulate(phases, data["R"][idx], infl_idx, body["start_val"], n)
    t0 = 5 * 252
    pay = t0 + np.arange(21, 10 * 252 + 1, 21)  # monthly since entry, indexed only by the phase's inflation
    want = 0.04 * sim["start_value"][:, [1]] / 12 * infl_idx[:, pay] / infl_idx[:, [t0]]
    np.testing.assert_allclose(sim["scheduled"][:, pay - 1], want, rtol=1e-9)
    assert sim["scheduled"][:, t0:].sum() == pytest.approx(want.sum())


# --- defaults and rules the two stored plans do not pin down (each kills mutants that survived them) -----------------

RNG_R = np.random.default_rng(7).normal(0.0003, 0.015, (30, 10 * 252, 2))  # volatile: cuts, raises and refills happen
INFL = np.c_[np.ones(30), np.cumprod(np.full((30, 10 * 252), 1.0001), axis=1)]
TWO = {"allocation": {"A": 60, "B": 40}, "reserve_tickers": ["B"]}


def _plan(phase: dict, port: dict | None = None) -> dict:
    """One-phase plan over synthetic returns (30 scenarios × 10 years, two assets), start value 1,000."""
    f = lc.prepare({"years": 10, "portfolio": port or TWO, **phase}, ["A", "B"], True, False)
    return lc.simulate([f], RNG_R, INFL, 1000.0, RNG_R.shape[1])


def _same(a: dict, b: dict) -> bool:
    return all(np.array_equal(np.asarray(a[k]), np.asarray(b[k]), equal_nan=True) for k in a)


GUARD = {"initial_annual_rate_pct": 5, "review_frequency": "ANNUAL", "upper_deviation_pct": 20,
         "spending_reduction_pct": 10, "disable_cuts_final_years": 0, "lower_deviation_pct": 20,
         "spending_increase_pct": 10}
LEVEL3 = {"initial_annual_rate_pct": 5, "review_frequency": "ANNUAL", "drawdown_threshold_pct": 5, "refill_years": 2}
BANDS = [{"min_real_wealth_multiple": 0, "annual_rate_pct": 3}, {"min_real_wealth_multiple": 1, "annual_rate_pct": 6}]
POLICIES = {"WITHDRAW_GUARDRAILS": ("guardrail_policy", GUARD), "WITHDRAW_LEVEL3": ("level3_policy", LEVEL3),
            "WITHDRAW_WEALTH_BASED": ("wealth_policy", {"bands": BANDS, "review_frequency": "DAILY"})}


@pytest.mark.parametrize("mode", POLICIES)
def test_omitted_policy_settings_take_their_defaults(mode):
    key, full = POLICIES[mode]
    bare = {"bands": BANDS} if "bands" in full else {}
    assert _same(_plan({"cashflow_mode": mode, key: full}), _plan({"cashflow_mode": mode, key: bare}))


@pytest.mark.parametrize("mode, setting, value", [
    ("WITHDRAW_GUARDRAILS", "initial_annual_rate_pct", 6), ("WITHDRAW_GUARDRAILS", "review_frequency", "MONTHLY"),
    ("WITHDRAW_GUARDRAILS", "upper_deviation_pct", 10), ("WITHDRAW_GUARDRAILS", "spending_reduction_pct", 20),
    ("WITHDRAW_GUARDRAILS", "disable_cuts_final_years", 9), ("WITHDRAW_GUARDRAILS", "lower_deviation_pct", 10),
    ("WITHDRAW_GUARDRAILS", "spending_increase_pct", 20), ("WITHDRAW_LEVEL3", "initial_annual_rate_pct", 6),
    ("WITHDRAW_LEVEL3", "review_frequency", "MONTHLY"), ("WITHDRAW_LEVEL3", "drawdown_threshold_pct", 15),
    ("WITHDRAW_LEVEL3", "refill_years", 4), ("WITHDRAW_WEALTH_BASED", "review_frequency", "ANNUAL")])
def test_each_policy_setting_is_read(mode, setting, value):
    key, full = POLICIES[mode]
    assert not _same(_plan({"cashflow_mode": mode, key: full}), _plan({"cashflow_mode": mode, key: {**full, setting: value}}))


def test_portfolio_and_phase_defaults():
    pct = {"cashflow_mode": "WITHDRAW_PERCENT_OF_PORTFOLIO", "cashflow_percent": 0.4}
    assert _same(_plan(pct), _plan({**pct, "cashflow_freq": "Monthly"}, {**TWO, "rebalance_freq": "Yearly", "drag": 0}))
    assert not _same(_plan(pct), _plan({**pct, "cashflow_freq": "Yearly"}))
    assert not _same(_plan(pct), _plan(pct, {**TWO, "drag": 1}))
    assert _same(_plan({}), _plan({"cashflow_mode": "NO_CASHFLOWS"}))
    assert not _same(_plan(pct), _plan({**pct, "cashflow_percent": 0.8}))


def test_prepare_reads_weights_groups_policy_and_exit_rule():
    port = {"allocation": {"A": 100}, "reserve_tickers": ["B"]}
    f = lc.prepare({"years": 1, "portfolio": port, "cashflow_mode": "WITHDRAW_LEVEL3", "level3_policy": LEVEL3},
                   ["A", "B"], True, False)
    assert f["w"].tolist() == [1, 0] and len(f["groups"]) == 1 and f["pol"] is LEVEL3  # an empty reserve is no group
    assert lc.prepare({"years": 1, "portfolio": TWO}, ["A", "B"], True, False)["res"].tolist() == [False, False]
    for mode, (key, pol) in POLICIES.items():
        assert lc.prepare({"years": 1, "portfolio": TWO, "cashflow_mode": mode, key: pol}, ["A", "B"], True, False)["pol"] is pol
    np.testing.assert_allclose(lc.prepare({"years": 1, "portfolio": TWO, "cashflow_mode": "WITHDRAW_LEVEL3"},
                                          ["A", "B"], True, False)["targets"], [[1, 0], [0, 1]])
    goal = {"amount": 1}
    phase = {"years": 1, "portfolio": TWO, "transition": {"goal": goal}}
    assert lc.prepare(phase, ["A"], False, False)["goal"] is None  # transitions only in an advanced plan
    assert lc.prepare(phase, ["A"], False, True)["goal"] is goal and lc.prepare(phase, ["A"], True, True)["goal"] is None
    assert lc.prepare(phase, ["A"], False, True)["end"](10) == 10 + 252  # DURATION by default
    year = {**phase, "transition": {"time_rule": "PLAN_YEAR", "end_year": 3}}
    assert lc.prepare(year, ["A"], False, True)["end"](10) == 3 * 252
    assert lc.prepare({**phase, "transition": {"time_rule": "GOAL_ONLY"}}, ["A"], False, True)["end"](10) == np.inf


def test_goal_basis_and_comparison():
    tot, infl = np.array([150.0]), np.array([2.0])  # 75 in real terms
    assert lc._goal_met({"amount": 100}, tot, infl).tolist() == [False]
    assert lc._goal_met({"amount": 100, "basis": "NOMINAL"}, tot, infl).tolist() == [True]
    assert lc._goal_met({"amount": 100, "comparison": "AT_MOST"}, tot, infl).tolist() == [True]


def test_review_days_and_kinds():
    kk = np.array([1, 2, 252, 253, 505])
    assert lc._review(kk, "ANNUAL").tolist() == [False, False, False, True, True]
    assert lc._review(kk, "ANNUAL", True).tolist() == [True, False, False, True, True]
    assert lc._review(kk, "DAILY").tolist() == [True] * 5
    assert lc._review(np.array([22, 43]), "MONTHLY").tolist() == [True, True]
    assert [lc.kind(m) for m in ("NO_CASHFLOWS", "CONTRIBUTE_FIXED_AMOUNT", "WITHDRAW_LEVEL3")] == [
        "coasting", "accumulation", "withdrawal"]


def test_band_below_the_lowest_minimum_takes_the_lowest_rate():
    pol = {"bands": [{"min_real_wealth_multiple": 1, "annual_rate_pct": 4}, {"min_real_wealth_multiple": 2,
                                                                             "annual_rate_pct": 5}]}
    assert lc._band_rate(pol, np.array([0.5, 1.5, 3])).tolist() == [4, 4, 5]
