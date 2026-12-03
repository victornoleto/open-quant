"""Life Cycle Monte Carlo: invariants of the plan rules."""

import numpy as np
import pandas as pd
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


def _evaluate(phases_in: list[dict], sims: int = 30, years: float = 6, seed: int = 3, **body) -> tuple[dict, dict]:
    """`lifecycle.evaluate` over synthetic daily returns: (report, raw simulation)."""
    rng = np.random.default_rng(seed)
    T = 4000
    data = {"R": rng.normal(0.0002, 0.02, (T, 2)), "rf": np.full(T, 1e-4), "infl": np.full(T, 1e-4),
            "tickers": ["A", "B"], "index": pd.bdate_range("2000-01-03", periods=T + 1)}
    dyn = any(p.get("transition") for p in phases_in)
    phases = [lc.prepare({"portfolio": TWO, **p}, ["A", "B"], i == len(phases_in) - 1, dyn) for i, p in enumerate(phases_in)]
    n = lc.horizon_days({"phases": phases_in, **body})
    idx = np.array([np.arange(s, s + n) for s in rng.integers(0, T - n, sims)])
    sv = body.get("start_val", 1000.0)
    full = {"start_val": sv, "simulations": sims, "phases": phases_in, **body}
    infl_idx = np.c_[np.ones(sims), np.cumprod(1 + data["infl"][idx], axis=1)]
    sim = lc.simulate(phases, data["R"][idx], infl_idx, sv, n)
    return lc.evaluate(full, data, phases, idx, n, dyn), sim


def _series(rep: dict, group: str) -> dict:
    return {s["key"]: s for g in rep["summary"]["portfolio_success_groups"] if g["key"] == group for s in g["series"]}


def test_static_plan_report_names_counts_and_shortfalls():
    fixed = [{"years": 2, "cashflow_mode": "NO_CASHFLOWS", "name": "Wait"},
             {"years": 4, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 30, "cashflow_freq": "Monthly"}]
    rep, sim = _evaluate(fixed)
    paid, sched = np.maximum(-sim["flows"], 0), sim["scheduled"]
    short = ((sched > 0) & (paid < sched - 1e-9)).any(axis=1)
    assert 0 < short.mean() < 1  # some scenarios run dry
    w = rep["withdrawals"]
    assert w["requested_shortfall_percent"] == pytest.approx(short.mean() * 100)
    assert w["shortfall_percent"] == pytest.approx(short.mean() * 100)
    assert w["fixed_withdrawal_events"] == w["requested_withdrawal_events"] == int((sched[0] > 0).sum()) == 4 * 12
    assert w["policy_initialization_failure_percent"] is None and w["meets_withdrawal_criteria_percent"] is None
    assert w["first_shortfall"] is not None and w["requested_first_shortfall"] is not None
    assert list(_series(rep, "plan")) == ["positive_balance", "fixed_withdrawals_funded"]
    pres = _series(rep, "preservation")
    assert [s["label"] for s in pres.values()] == ["1. Wait", "1. Wait (Inflation Adjusted)", "2. Phase 2",
                                                   "2. Phase 2 (Inflation Adjusted)"]
    assert [p["name"] for p in rep["phases"]] == ["Wait", "Phase 2"]
    assert [p["preservation_eligible_simulations"] for p in rep["phases"]] == [30, 30]  # phase 1 enters on day 0
    assert [p["start_year"] for p in rep["phases"]] == [0, 2] and rep["phases"][1]["end_year"] == 6
    first = [r["withdrawals"]["first_shortfall_day"] for r in rep["scenarios"]["rows"]]
    rows = [int(np.argmin(np.abs(sim["values"][:, -1] - np.percentile(sim["values"][:, -1], q))))
            for _, _, q in lc.mc.SCENARIOS]
    shortdays = (sched > 0) & (paid < sched - 1e-9)
    assert first == [int(np.argmax(shortdays[i])) + 1 if shortdays[i].any() else None for i in rows]


def test_policy_plan_report_and_criteria():
    guard = {**GUARD, "fail_after_cuts": 2, "upper_deviation_pct": 5}
    plan = [{"years": 1, "cashflow_mode": "CONTRIBUTE_FIXED_AMOUNT", "cashflow_amount": 10, "cashflow_freq": "Monthly",
             "transition": {"goal": {"amount": 1e9}}},
            {"years": 5, "cashflow_mode": "WITHDRAW_GUARDRAILS", "guardrail_policy": guard}]
    rep, sim = _evaluate(plan)
    breach = sim["breach"].any(axis=1)
    assert 0 < breach.mean() < 1
    w = rep["withdrawals"]
    assert w["cut_limit_failure_percent"] == pytest.approx(breach.mean() * 100)
    assert w["event_count_basis"] == "ALL_SIMULATIONS" and w["policy_initialization_failure_percent"] == 0
    assert list(_series(rep, "plan")) == ["positive_balance", "entered_withdrawals_funded", "withdrawal_criteria"]
    prog = rep["phases"][1]["progression"]
    assert prog["entered"] + prog["skipped"] + prog["never_reached"] == 30 and prog["entered"] == 30
    assert prog["withdrawal_events"] == int(np.where(sim["occupancy"] == 1, sim["scheduled"] > 0, False).sum())
    assert rep["phases"][1]["cut_limit_failures"] == int(sim["breach"][:, 1].sum())
    crit = [r["withdrawals"]["meets_withdrawal_criteria"] for r in rep["scenarios"]["rows"]]
    assert set(crit) <= {True, False} and None not in crit
    occ = rep["phase_occupancy"]
    assert len(occ) == 2 and occ[0]["values"][0] == 100 and occ[1]["values"][-1] == 100


def test_static_policy_plan_labels_requested_withdrawals():
    plan = [{"years": 3, "cashflow_mode": "WITHDRAW_LEVEL3", "level3_policy": LEVEL3}]
    rep, _ = _evaluate(plan)
    assert list(_series(rep, "plan")) == ["positive_balance", "requested_withdrawals_funded"]
    assert _series(rep, "plan")["requested_withdrawals_funded"]["label"] == "Requested withdrawals fully funded"


def test_report_helpers():
    assert lc._pct(np.array([[True], [False]]), np.array([[True], [False]])).tolist() == [100.0]  # one valid scenario
    assert np.isnan(lc._pct(np.array([[True]]), np.array([[False]]))[0])
    assert lc._ps(np.array([0, 21]), np.array([np.nan, 5.0]))["values"] == [None, 5.0]
    assert lc._goal_met({"amount": 10, "basis": "NOMINAL"}, np.array([10.0]), np.ones(1))[0]
    assert lc._goal_met({"amount": 10, "basis": "NOMINAL", "comparison": "AT_MOST"}, np.array([10.0]), np.ones(1))[0]
    # a shortfall below one unit, an initialization failure on entering a phase, and failure that never clears
    sim = {"values": np.zeros((2, 5)), "flows": -np.array([[0.2, 0, 0, 0], [0, 0, 0, 0]]),
           "scheduled": np.array([[0.5, 0, 0, 0], [0, 0, 0, 0]]), "init_fail": np.array([[False], [True]]),
           "entry": np.array([[0], [3]])}
    ctx = lc._ctx(sim, [{}], None, 4)
    assert ctx["short"][0, 0] and not ctx["short"][1].any()
    assert ctx["failed"].tolist() == [[False, True, True, True, True], [False, False, False, True, True]]
    first = lc._ctx({**sim, "flows": np.zeros((2, 4)), "entry": np.array([[0], [0]])}, [{}], None, 4)
    assert first["failed"][1].tolist() == [False, True, True, True, True]  # failing on entry at day 0 counts from day 1


def _fixed_r(daily: float | tuple, sims: int = 2, years: float = 3) -> np.ndarray:
    return np.broadcast_to(np.asarray(daily, float), (sims, int(years * 252), 2)).copy()


def _det(phases_in: list[dict], R: np.ndarray, sv: float = 1000.0, infl_idx=None, port: dict | None = None) -> dict:
    """prepare + simulate over given returns (two assets A/B)."""
    dyn = any(p.get("transition") for p in phases_in)
    phases = [lc.prepare({"portfolio": port or TWO, **p}, ["A", "B"], i == len(phases_in) - 1, dyn)
              for i, p in enumerate(phases_in)]
    sims, n, _ = R.shape
    infl_idx = np.ones((sims, n + 1)) if infl_idx is None else infl_idx
    return lc.simulate(phases, R, infl_idx, sv, n)


def test_portfolio_and_phase_settings_reach_the_simulation():
    one = [{"years": 3, "cashflow_mode": "NO_CASHFLOWS"}]
    dragged = _det(one, _fixed_r(0.001), port={**TWO, "drag": 2.52})
    assert np.allclose(dragged["values"], _det(one, _fixed_r(0.001 - 0.0001))["values"])  # 2.52% a year = 0.01% a day
    monthly = lc.prepare({"years": 1, "portfolio": {**TWO, "rebalance_freq": "Monthly"}}, ["A", "B"], True, False)
    assert monthly["reb"] == 21 and lc.prepare({"years": 1, "portfolio": TWO}, ["A", "B"], True, False)["reb"] == 252
    # percent of the portfolio: 1% of the balance on each monthly day
    sim = _det([{"years": 3, "cashflow_mode": "WITHDRAW_PERCENT_OF_PORTFOLIO", "cashflow_percent": 2}], _fixed_r(0.0005))
    paid = -sim["flows"][0]
    assert np.array_equal(np.nonzero(paid)[0] + 1, np.arange(21, 3 * 252 + 1, 21))
    assert paid[20] == pytest.approx(sim["values"][0, 21] / 0.98 * 0.02)
    for mode in ("WITHDRAW_PERCENT_OF_PORTFOLIO", "WITHDRAW_FIXED_AMOUNT"):  # no percent / amount given: nothing moves
        assert not _det([{"years": 3, "cashflow_mode": mode}], _fixed_r(0.0005))["flows"].any()
    # time-based: nothing after the last policy phase
    tb = _det([{"years": 3, "cashflow_mode": "WITHDRAW_TIME_BASED",
                "time_policy": {"phases": [{"end_year": 1, "annual_rate_pct": 4}]}}], _fixed_r(0.0005))
    assert tb["scheduled"][0, :252].sum() > 0 and tb["scheduled"][0, 253:].sum() == 0
    # contributions into an empty portfolio go in at the target weights
    c = _det([{"years": 3, "cashflow_mode": "CONTRIBUTE_FIXED_AMOUNT", "cashflow_amount": 100}], _fixed_r((0.001, 0.0)),
             sv=0.0)
    assert c["values"][0, 21] == pytest.approx(100) and c["values"][0, 22] == pytest.approx(60 * 1.001 + 40)


def test_simultaneous_exit_by_time_and_goal():
    R = _fixed_r(-0.001, sims=1, years=2)
    v = 1000 * 0.999 ** np.arange(505)
    goal = {"amount": (v[251] + v[252]) / 2, "comparison": "AT_MOST", "basis": "NOMINAL"}
    plan = [{"years": 1, "cashflow_mode": "NO_CASHFLOWS", "transition": {"goal": goal}},
            {"years": 1, "cashflow_mode": "NO_CASHFLOWS"}]
    sim = _det(plan, R)
    assert sim["reason"][0, 0] == 3 and sim["exit"][0, 0] == 252
    later = _det([{**plan[0], "transition": {"goal": {**goal, "amount": v[300]}}}, plan[1]], R)
    assert later["reason"][0, 0] == 1  # time first
    sooner = _det([{**plan[0], "transition": {"goal": {**goal, "amount": v[100] * (1 + 1e-12)}}}, plan[1]], R)
    assert sooner["reason"][0, 0] == 2 and sooner["exit"][0, 0] == 100


def test_wealth_bands_ignore_the_level_of_the_inflation_index():
    R = RNG_R[:, :3 * 252]
    plan = [{"years": 3, "cashflow_mode": "WITHDRAW_WEALTH_BASED", "wealth_policy": {"bands": BANDS}}]
    infl = INFL[:, :3 * 252 + 1]
    a, b = _det(plan, R, infl_idx=infl), _det(plan, R, infl_idx=infl * 2)
    assert np.allclose(a["flows"], b["flows"])


def test_level3_review_frequency_is_read():
    l3 = lambda **kw: _plan({"cashflow_mode": "WITHDRAW_LEVEL3", "level3_policy": {**LEVEL3, **kw}})
    assert not _same(l3(review_frequency="MONTHLY"), l3())
    # monthly reviews: a 1/12-year window is one period (the whole shortfall at once), a 1-year window is twelve
    assert not _same(l3(review_frequency="MONTHLY", refill_years=1 / 12), l3(review_frequency="MONTHLY", refill_years=1))


def test_report_does_not_depend_on_the_money_scale():
    """The same plan in units and in hundredths of a thousandth: every count and percentage agrees."""
    def plans(k):
        return [[{"years": 2, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 30 * k},
                 {"years": 4, "cashflow_mode": "WITHDRAW_GUARDRAILS", "guardrail_policy": {**GUARD, "fail_after_cuts": 2}}],
                [{"years": 1, "cashflow_mode": "CONTRIBUTE_FIXED_AMOUNT", "cashflow_amount": 10 * k,
                  "transition": {"goal": {"amount": 1e9}}},
                 {"years": 5, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 25 * k}],
                [{"years": 2.25, "cashflow_mode": "WITHDRAW_PERCENT_OF_PORTFOLIO", "cashflow_percent": 1},
                 {"years": 2, "cashflow_mode": "NO_CASHFLOWS"}]]
    for big, small in zip(plans(1), plans(1e-5)):
        a, _ = _evaluate(big)
        b, _ = _evaluate(small, start_val=1000 * 1e-5)
        pick = lambda r: (r["withdrawals"]["requested_withdrawal_events"], r["withdrawals"]["requested_shortfall_percent"],
                          [s["path_series"]["values"] for g in r["summary"]["portfolio_success_groups"] for s in g["series"]],
                          [p["preservation_eligible_simulations"] for p in r["phases"]],
                          [p["progression"] and (p["progression"]["withdrawal_events"], p["progression"]["preservation_percent"],
                                                 p["progression"]["funded_given_entry_percent"]) for p in r["phases"]],
                          [len(x["withdrawals"]["annualized_withdrawals"]["years"]) for x in r["scenarios"]["rows"]])
        assert pick(a) == pick(b)


def test_skipped_and_unreached_phases():
    never = {"time_rule": "GOAL_ONLY", "goal": {"amount": 1e12}}
    plan = [{"years": 1, "cashflow_mode": "NO_CASHFLOWS", "transition": {"goal": {"amount": 0}}},
            {"years": 1, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 5, "transition": never},
            {"years": 4, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 5}]
    rep, sim = _evaluate(plan)
    p0, p2 = rep["phases"][0], rep["phases"][2]
    assert (sim["reason"][:, 0] == 5).all() and p0["progression"]["skipped"] == 30 and p0["progression"]["entered"] == 0
    assert p2["progression"]["never_reached"] == 30 and p0["preservation_eligible_simulations"] == 0
    assert all(x is None for d in p0["distributions"]["metrics"] for x in d["values"])  # never ran: no metrics
    assert all([s["phase_index"] for s in phases] == [1] for phases in rep["scenario_phases"].values())
    funded = _series(rep, "plan")["entered_withdrawals_funded"]["path_series"]["values"]
    assert set(funded) == {0}  # the last withdrawal phase is never entered
    # a skipped withdrawal phase is never "entered", even if a later one is
    rep, _ = _evaluate([{"years": 1, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 5,
                         "transition": {"goal": {"amount": 0}}},
                        {"years": 5, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 5}])
    assert set(_series(rep, "plan")["entered_withdrawals_funded"]["path_series"]["values"]) == {0}


def test_depleted_scenarios_entering_policy_phases():
    plan = [{"years": 1, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 85},
            {"years": 2, "cashflow_mode": "WITHDRAW_GUARDRAILS", "guardrail_policy": GUARD},
            {"years": 3, "cashflow_mode": "WITHDRAW_WEALTH_BASED", "wealth_policy": {"bands": BANDS}}]
    rep, sim = _evaluate(plan)
    dead = sim["init_fail"][:, 1]
    assert 0 < dead.mean() < 1 and np.isfinite(sim["flows"]).all()
    assert rep["withdrawals"]["policy_initialization_failure_percent"] == pytest.approx(
        sim["init_fail"].any(axis=1).mean() * 100)
    assert (sim["cuts"][dead, 1] == 0).all()  # nothing left: no cut is counted
    assert rep["phases"][1]["preservation_eligible_simulations"] == int((sim["start_value"][:, 1] > 0).sum())
    v, grid = sim["values"], np.arange(0, lc.horizon_days({"phases": plan}) + 1, lc.M)
    pos = _series(rep, "plan")["positive_balance"]["path_series"]["values"]
    assert pos == pytest.approx((v[:, grid] > 0).mean(axis=0) * 100)
    e0, e1 = int(sim["entry"][0, 1]), int(sim["exit"][0, 1])
    days, start = np.arange(e0, e1 + 1, lc.M), sim["start_value"][:, 1]
    keep = (v[:, days] >= start[:, None])[start > 0].mean(axis=0) * 100
    assert _series(rep, "preservation")["preservation_phase_2_nominal"]["path_series"]["values"] == pytest.approx(keep)
    rel = (1 + 1e-4) ** (days - e0)  # the helper's constant inflation
    keep_r = (v[:, days] / rel >= start[:, None])[start > 0].mean(axis=0) * 100
    assert _series(rep, "preservation")["preservation_phase_2_real"]["path_series"]["values"] == pytest.approx(keep_r)
    rows = rep["scenarios"]["rows"]
    picks = [int(np.argmin(np.abs(v[:, -1] - np.percentile(v[:, -1], q)))) for _, _, q in lc.mc.SCENARIOS]
    assert [len(r["withdrawals"]["annualized_withdrawals"]["years"]) for r in rows] == \
        [int(((sim["scheduled"][i] > 0) | (sim["flows"][i] < 0)).sum()) for i in picks]


def test_horizon_currency_and_criteria():
    rep, _ = _evaluate([{"years": 1, "cashflow_mode": "NO_CASHFLOWS"}, {"years": 2, "cashflow_mode": "NO_CASHFLOWS"}],
                       horizon_years=5, target_currency="EUR")
    assert rep["horizon_years"] == 5 and rep["phases"][-1]["end_year"] == 5 and rep["target_currency"] == "EUR"
    assert rep["withdrawals"]["requested_shortfall_percent"] is None
    guard = {**GUARD, "fail_after_cuts": 2, "upper_deviation_pct": 5}
    plan = [{"years": 1, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 80},
            {"years": 5, "cashflow_mode": "WITHDRAW_GUARDRAILS", "guardrail_policy": guard}]
    for dyn in (False, True):
        steps = [{**plan[0], **({"transition": {"goal": {"amount": 1e9}}} if dyn else {})}, plan[1]]
        rep, sim = _evaluate(steps)
        phases = [lc.prepare({"portfolio": TWO, **p}, ["A", "B"], i == 1, dyn) for i, p in enumerate(steps)]
        ctx = lc._ctx(sim, phases, None, None)
        ok = ~ctx["failed"][:, -1] & ~sim["breach"].any(axis=1)
        assert 0 < ok.mean() < 1
        assert rep["withdrawals"]["meets_withdrawal_criteria_percent"] == pytest.approx(ok.mean() * 100)
        v = sim["values"]
        picks = [int(np.argmin(np.abs(v[:, -1] - np.percentile(v[:, -1], q)))) for _, _, q in lc.mc.SCENARIOS]
        assert [r["withdrawals"]["meets_withdrawal_criteria"] for r in rep["scenarios"]["rows"]] == [bool(ok[i]) for i in picks]
        short = ctx["short"].any(axis=1)
        first = np.argmax(ctx["short"], axis=1)[short] / 252
        block = rep["withdrawals"]["requested_first_shortfall"]
        assert (block["key"], block["label"], block["format"]) == ("first_shortfall", "First shortfall year", "years")
        assert block["mean"] == pytest.approx(first.mean())
        if not dyn:
            assert rep["withdrawals"]["first_shortfall"] == block


def test_progression_counts_follow_their_definitions():
    goal = {"transition": {"goal": {"amount": 1e9}}}
    plan = [{"years": 1, "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 85, **goal},
            {"years": 2, "cashflow_mode": "WITHDRAW_GUARDRAILS", "guardrail_policy": GUARD, **goal},
            {"years": 3, "cashflow_mode": "WITHDRAW_WEALTH_BASED", "wealth_policy": {"bands": BANDS}}]
    rep, sim = _evaluate(plan)
    phases = [lc.prepare({"portfolio": TWO, **p}, ["A", "B"], i == 2, True) for i, p in enumerate(plan)]
    ctx = lc._ctx(sim, phases, None, None)
    for p in (0, 1):
        prog = rep["phases"][p]["progression"]
        reason, entry, exit_ = sim["reason"][:, p], sim["entry"][:, p], sim["exit"][:, p]
        entered = (entry >= 0) & (reason != 5)
        done = entered & np.isin(reason, (1, 2, 3))
        in_p = sim["occupancy"] == p
        has_pay = (np.where(in_p, sim["scheduled"], 0) > 0).any(axis=1)
        short = np.where(in_p, ctx["short"], False).any(axis=1)
        fail = sim["init_fail"][:, p]
        eligible = entered & (has_pay | fail)
        funded = eligible & ~short & ~fail
        assert 0 < funded.sum() < eligible.sum()
        assert prog["time_exits"] == int((reason == 1).sum()) and done.sum() == int((reason == 1).sum())
        assert prog["exit_years"]["mean"] == pytest.approx((exit_[done] / 252).mean())
        assert prog["entries_without_payment"] == int((entered & ~has_pay).sum())
        assert prog["funded_given_entry_percent"] == pytest.approx(funded.sum() / eligible.sum() * 100)
        sv0, ev = sim["start_value"][:, p], sim["end_value"][:, p]
        ok = entered & (sv0 > 0)
        assert prog["preservation_percent"] == pytest.approx((ev[ok] >= sv0[ok]).mean() * 100)


def test_one_session_phase_metrics():
    R = _fixed_r(0.001, sims=1, years=2)
    v = 1000 * 1.001 ** np.arange(505)
    plan = [{"years": 1, "cashflow_mode": "NO_CASHFLOWS",
             "transition": {"goal": {"amount": v[1] * (1 - 1e-12), "basis": "NOMINAL"}}},
            {"years": 1, "cashflow_mode": "NO_CASHFLOWS"}]
    sim = _det(plan, R)
    assert sim["exit"][0, 0] == 1
    phases = [lc.prepare({"portfolio": TWO, **p}, ["A", "B"], i == 1, True) for i, p in enumerate(plan)]
    infl = np.ones((1, R.shape[1] + 1))
    nom, _ = lc._phase_metrics(sim, 0, lc._ctx(sim, phases, None, None), infl)
    assert nom["cagr"][0] == pytest.approx((1.001 ** 252 - 1) * 100)  # one session, annualized over 1/252 of a year
