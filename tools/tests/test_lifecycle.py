"""Life Cycle Monte Carlo: invariants of the plan rules."""

import numpy as np
import pytest

import snapshot
from open_quant_tools.features import lifecycle as lc
from open_quant_tools.features import montecarlo as mc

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
