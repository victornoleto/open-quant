"""Invalid, unsupported and degenerate inputs of the simulation, optimization and analysis tools. Same contract as
test_input_errors.py: a clear error or the documented empty result, never a number computed from garbage."""

import math

import numpy as np
import pandas as pd
import pytest

from test_input_errors import _body, _raises


def test_monte_carlo_inputs():
    from open_quant_tools.features import montecarlo

    body = _body("montecarlo/one_block_withdraw_fixed")
    _raises(montecarlo.run, body, [({"optimization": {"objective": "MAX_SHARPE"}}, NotImplementedError, "optimization"),
                                   ({"cashflow_mode": "WITHDRAW_X"}, NotImplementedError, "cashflow WITHDRAW_X")])


def test_rebalancing_sensitivity_inputs():
    from open_quant_tools.features import rebalancing_sensitivity as rs

    body = _body("rebalancing_sensitivity/sixty_forty_bands")
    asym = {"absolute_band_sweep": {**body["absolute_band_sweep"], "asymmetric_enabled": True}}
    _raises(rs.run, body, [(asym, NotImplementedError, "asymmetric"), ({"drag": 1}, NotImplementedError, "nominal USD"),
                           ({"adj_inflation": True}, NotImplementedError, "nominal USD"),
                           ({"target_currency": "EUR"}, NotImplementedError, "nominal USD")])
    bands_only = rs.run({**body, "include_calendar": False, "start_date": "2010-01-01"})
    assert {v["variant_type"] for v in bands_only["rows"]} == {"BAND"} and len(bands_only["rows"]) == 4


def test_grid_search_and_what_if_inputs():
    from open_quant_tools.features import grid_search, tactical_what_if as wi

    grid = _body("grid_search/sma_ticker_window")
    with pytest.raises(NotImplementedError, match="USD"):
        grid_search.run({**grid, "base_params": {**grid["base_params"], "target_currency": "EUR"}})
    body = _body("tactical_what_if/sma_three_days")
    pts = body["future_points"]
    _raises(wi.run, body, [
        ({"future_points": pts[::-1]}, ValueError, "increasing"),
        ({"future_points": [{**pts[0], "date": "2019-12-31"}]}, ValueError, "after the base day"),
        ({"future_points": [{**pts[0], "ticker_returns": {}}]}, ValueError, "ticker_returns of"),
    ])


def test_pca_and_total_real_returns_need_common_history():
    from open_quant_tools.features import pca, total_real_returns as trr

    body = _body("pca/corr_monthly")
    _raises(pca.run, body, [({"start_date": "1900-01-01", "end_date": "1900-12-31"}, ValueError, "no data in the window"),
                            ({"start_date": "2019-01-02", "end_date": "2019-02-20"}, ValueError, "not enough returns")])
    with pytest.raises(ValueError, match="no data in the window"):
        trr.run({**_body("total_real_returns/etfs_limited"), "start_date": "1990-01-01", "end_date": "1990-12-31"})


def test_horizon_longer_than_the_history():
    from open_quant_tools.features import dynamic_withdrawal as dw, sequence_risk, swr_calculator, treasury_yields

    with pytest.raises(ValueError, match="shorter than the horizon"):
        sequence_risk.run({**_body("sequence_risk/spy_nominal"), "horizon_years": 60})
    swr = _body("swr_calculator/guardrails")
    with pytest.raises(ValueError, match="shorter than the horizon"):
        swr_calculator.run({**swr, "start_date": "2019-01-01"})
    with pytest.raises(ValueError, match="complete periods"):
        dw.run({**_body("dynamic_withdrawal/leverage_annual"), "start_date": "2020-06-01", "end_date": "2020-12-31"})
    with pytest.raises(ValueError, match="no date"):
        treasury_yields.curve("1800-01-01")


def test_turnover_tax_and_tactical_dca_inputs():
    from open_quant_tools.features import tactical_dca, turnover_tax

    body = _body("turnover_tax/taxes_fifo")
    port = {**body["base_params"]["backtests"][0], "cashflow_allocation": {"withdrawals": "TICKER_ORDER"}}
    with pytest.raises(NotImplementedError, match="current weights"):
        turnover_tax.run({**body, "base_params": {**body["base_params"], "backtests": [port]}})
    dca = _body("tactical_dca/presets")
    strategy = dca["strategies"][0]
    rule = {**strategy["rules"][0], "allocation_mode": "X"}
    with pytest.raises(NotImplementedError, match="FIXED_WEIGHTS"):
        tactical_dca.run({**dca, "strategies": [{**strategy, "rules": [rule, *strategy["rules"][1:]]}]})


def test_tactical_optimize_inputs():
    from open_quant_tools.features import tactical_optimize as opt

    body = _body("tactical/optimize_cagr")
    first = body["allocations"][0]
    with pytest.raises(ValueError, match="OPTIMIZE needs"):
        opt.resolve({**body, "allocations": [{**first, "optimize_objective": "X"}, *body["allocations"][1:]]})


def test_optimizer_infeasible_constraints():
    from open_quant_tools.features import optimizer

    body = _body("optimizer/sharpe_limits_cash")
    _raises(optimizer.run, body, [
        ({"min_leverage": 2, "max_leverage": 1}, ValueError, "infeasible"),
        ({"min_exposure": [60, 60, None]}, ValueError, "infeasible"),
        ({"min_cagr_constraint": 50}, ValueError, "no feasible portfolio"),
    ])
    parity = _body("optimizer/rp_cagr_volcap")
    _raises(optimizer.run, parity, [
        ({"min_leverage": 2.5, "max_volatility_constraint": 1}, ValueError, "no feasible portfolio"),
        ({"min_cagr_constraint": 50}, ValueError, "no feasible portfolio"),
    ])


def test_js_arithmetic_of_the_leverage_calculator():
    from open_quant_tools.features import letf_calculator as lc

    assert math.isnan(lc._log1p(-2)) and math.isnan(lc._log1p(math.nan)) and lc._log1p(-1) == -math.inf
    assert lc._expm1(1e6) == math.inf
    assert math.isnan(lc._div(0, 0)) and math.isnan(lc._div(math.nan, 0))
    assert lc._div(2, 0.0) == math.inf and lc._div(-2, 0.0) == -math.inf and lc._div(2, -0.0) == -math.inf
    assert lc.format_leverage(3, lc._UNB) == "No finite optimum" and lc.format_leverage(0, 0) == "0×"
    assert lc.format_leverage(-0.001, 0) == "0.00×" and lc.format_leverage(2.5e7, 0) == "2.50e+7×"


def test_policy_reviews_start_after_the_first_full_period():
    from open_quant_tools.features import withdrawal_policies as wp

    assert wp._reviews(5, "DAILY").all()
    monthly = wp._reviews(64, "MONTHLY")
    assert np.flatnonzero(monthly).tolist() == [21, 42, 63]  # days 22, 43, 64: never the first period


def test_analyze_window_shorter_than_the_rolling_window():
    from open_quant_tools.features import analyze

    short = analyze.run({**_body("analyze/etfs_2008"), "start_date": "2023-06-01"})
    charts = short["charts"]  # 7 months against a 60-month window: empty series, and no annual statistics
    assert charts["rolling_corr"][0] == [[], [], [], [], []] and charts["rolling_beta"][4][0] == []
    assert short["annual_return_statistics"][0]["period_count"] == 0 and math.isnan(short["annual_return_statistics"][0]["mean"])


def test_mc_optimizer_uniform_inverse_cdf():
    from open_quant_tools.features import mc_optimizer

    u = np.array([0.0, 0.25, 1.0])
    assert mc_optimizer._ppf({"shape": "UNIFORM", "low": 2, "high": 6}, u).tolist() == [2.0, 3.0, 6.0]


# --- LETF Slippage ---

def _spread_fit(sw: float, sp: float, fr: np.ndarray, leverage: float = 3.0):
    """Synthetic fund that follows the model exactly: daily return = L·x − SW·(L−1)/252·(FR + SP) − ER/252."""
    import types

    from open_quant_tools.features import letf_slippage as ls

    n = len(fr)
    x = np.sin(np.arange(n)) * 1.5
    er = 0.9
    y = leverage * x - sw * (leverage - 1) / 252 * (fr + sp) - er / 252
    fit = types.SimpleNamespace(L=leverage, x=x, y=y, er=er, ue=0.0, fr=fr, sp=0.5, sw=1.1, under="QQQ", fr_code="EFFRX",
                                dates=pd.bdate_range("2015-01-01", periods=n))
    return ls.spread_swap_fit(fit, {"slope": leverage})


def test_letf_slippage_spread_and_swap_fit_modes():
    from open_quant_tools.features import letf_slippage as ls

    rising = np.linspace(0.5, 4.0, 400)  # financing rate that moves enough to fit SW and the spread together
    both = _spread_fit(1.2, 0.5, rising)
    assert both["mode"] == "estimated" and both["fitted_swap_exposure_factor"] == pytest.approx(1.2)
    assert both["fitted_borrowing_spread"] == pytest.approx(0.5) and both["rmse_daily"] < 1e-12
    capped = _spread_fit(2.0, 0.5, rising)  # SW above the upper bound: capped, and the spread absorbs the average gap
    assert capped["fitted_swap_exposure_factor"] == ls.SW_BOUNDS[1] and capped["fitted_borrowing_spread"] > 0.5
    floored = _spread_fit(0.5, 0.5, rising)  # SW below the lower bound would need a negative spread: refused
    assert floored["fitted_swap_exposure_factor"] == ls.SW_BOUNDS[0] and floored["fitted_borrowing_spread"] == 0.0
    flat = np.full(400, 2.0) + np.linspace(0, 0.1, 400)
    fixed = _spread_fit(1.1, 0.7, flat)
    assert fixed["mode"] == "fixed_swap_low_variability" and fixed["fitted_swap_exposure_factor"] == ls.FIXED_SW
    assert fixed["fitted_borrowing_spread"] == pytest.approx(0.7)
    cheap = _spread_fit(1.0, 0.0, flat)  # cheaper than SW 1.1 with no spread: the spread stays at 0
    assert cheap["fitted_borrowing_spread"] == 0.0
    with pytest.raises(NotImplementedError, match="252 observations"):
        ls.run({**_body("letf_slippage/tqqq_rising"), "start_date": "2019-06-01"})


# --- Efficient Frontier and Backtest Optimizer ---

def test_frontier_objectives_without_a_stored_case_still_form_a_frontier():
    from open_quant_tools.features import efficient_frontier as ef

    body = {**_body("efficient_frontier/rolling_cagr"), "start_date": "2005-01-01", "end_date": "2010-12-31"}
    assert np.isnan(ef._pick(np.empty((0, 3)), 10)).all()
    for change, key in (({"return_objective": "Maximize Rolling Excess CAGR Tail", "rolling_cagr_window_months": 12},
                         "rolling_excess_cagr"),
                        ({"return_objective": "Maximize CAGR", "risk_objective": "Minimize Avg Drawdown"}, "cagr")):
        pts = ef.run({**body, **change})["points"]
        risk, ret = [p["risk"] for p in pts], [p[key] for p in pts]
        assert len(pts) > 5 and all(b >= a - 1e-9 for a, b in zip(risk, risk[1:])) and ret[-1] > ret[0]
    with pytest.raises(ValueError, match="shorter than the rolling window"):  # 36 months of window, 2 years of history
        ef.run({**body, "start_date": "2009-01-01"})


def test_backtest_optimizer_infeasible_weight_limits():
    from open_quant_tools.features import backtest_optimizer as bo

    body = _body("backtest_optimizer/sharpe_limits")
    _raises(bo.run, body, [({"min_weights": [50, 40, 30, None]}, ValueError, "infeasible"),
                           ({"min_weights": [10, 10, 10, None], "max_holdings": 2}, ValueError, "infeasible")])
    _raises(bo.run, body, [({"max_weights": [50, 30, 0, 0]}, ValueError, "do not add up to 100%"),
                           ({"max_weights": [40, 40, 40, 40], "max_holdings": 2}, ValueError, "do not add up to 100%")])


def test_backtest_optimizer_projection_and_refinement_edges():
    from open_quant_tools.features import backtest_optimizer as bo

    space = bo.Space({"min_weight_if_included": 10}, 3)
    assert space.project(np.zeros(3)).tolist() == [1.0, 0.0, 0.0]  # nothing to rank: the first asset takes it all
    quadratic = lambda W: -((W - 0.25) ** 2).sum(axis=1)
    alone, value = bo._refine(bo.Space({}, 1), np.array([1.0]), quadratic)  # one asset: nowhere to move
    assert alone.tolist() == [1.0] and value == pytest.approx(-0.5625)
    pinned = bo.Space({"min_weights": [50, 50], "max_weights": [50, 50]}, 2)  # every move leaves the limits
    w, _ = bo._refine(pinned, np.array([0.5, 0.5]), quadratic)
    assert w.tolist() == [0.5, 0.5]


# --- Dividend Portfolio Analyzer ---

def test_dividend_match_mode_edges():
    from open_quant_tools.features import dividend_analyzer as da

    body = _body("dividend_analyzer/tlt_match_qqqsim")
    other = lambda **change: {**body, "comparison": {**body["comparison"],
                                                     "portfolio": {**body["comparison"]["portfolio"], **change}}}
    with pytest.raises(NotImplementedError, match="MATCH"):
        da.run({**body, "target_currency": "EUR"})
    assert da.run({**body, "start_date": "1990-01-01"})["limiting_ticker"] == "TLT"
    mix = {"QQQSIM": 60, "TLTSIM": 40}
    drift, daily, yearly = (da.run(other(allocation=mix, rebalance_freq=f))["performance"] for f in ("None", "Daily", "Yearly"))
    ends = [float(p["comparison_ending_price_value"] if "comparison_ending_price_value" in p else p["ending_price_value"])
            for p in (drift, daily, yearly)]
    assert all(e > 0 for e in ends)


# --- 9Sig ---

def _nine_sig(**change) -> dict:
    body = _body("nine_sig/plain")
    return {**body, "portfolios": [{**body["portfolios"][0], **change}]}


def _ledger(res: dict) -> list[dict]:
    return res["portfolio_results"][0]["runs"]["no_cashflow"]["review_ledger"]


def test_nine_sig_review_edges():
    from open_quant_tools.features import nine_sig as ns

    quarterly, daily = _ledger(ns.run(_nine_sig())), _ledger(ns.run(_nine_sig(review_frequency="Daily")))
    assert len(daily) > 50 * len(quarterly)  # one review per session
    # nothing in the risky asset and no growth to chase: every review is a no-trade
    idle = _ledger(ns.run(_nine_sig(initial_risky_weight_pct=0, initial_reserve_weight_pct=100)))
    assert {reason for row in idle for reason in row["reasons"]} == {"NO_TRADE"}
    assert all(row["executed_trade"] == 0 for row in idle)
    # a spike reset that is already at its target weight sells nothing
    spike = {**_body("nine_sig/plain")["portfolios"][0]["spike"], "enabled": True, "gain_pct": 0, "reset_risky_weight_pct": 0}
    at_target = _ledger(ns.run(_nine_sig(initial_risky_weight_pct=0, initial_reserve_weight_pct=100, spike=spike)))
    assert all("SPIKE_RESET" not in row["reasons"] and row["executed_trade"] == 0 for row in at_target)


def test_nine_sig_target_stays_flat_after_the_last_review_of_the_data():
    from open_quant_tools.features import nine_sig as ns

    body = _nine_sig()
    res = ns.run({**body, "parameters": {**body["parameters"], "start_date": "2025-01-01", "end_date": "2030-01-01"}})
    run = res["portfolio_results"][0]["runs"]["no_cashflow"]
    last_review = _ledger(res)[-1]["date"]
    dates, target = run["targets"][0], run["targets"][2]
    after = [t for d, t in zip(dates, target) if pd.Timestamp(d, unit="s") > pd.Timestamp(last_review)]
    assert len(after) > 5 and len(set(after)) == 1  # no next review to grow toward


def test_nine_sig_compares_with_a_regular_portfolio_of_two_assets():
    from open_quant_tools.features import nine_sig as ns

    body = _body("nine_sig/plain")
    regular = {"id": "reg", "name": "mix", "kind": "REGULAR", "parameters": {
        "allocation": {"QQQSIM": 60, "BNDSIM": 40}, "invest_dividends": True, "rebalance_freq": "Yearly",
        "rebalance_offset": 0, "drag": 0, "absolute_dev": 0, "relative_dev": 0}}
    res = ns.run({**body, "portfolios": [body["portfolios"][0], regular]})
    assert [r["kind"] for r in res["portfolio_results"]] == ["GROWTH_TARGET", "REGULAR"] and not res["errors"]


# --- Lifecycle and Safe Withdrawal Rate ---

def _success_groups(res: dict) -> dict:
    return {g["key"]: [s["key"] for s in g["series"]] for g in res["summary"]["portfolio_success_groups"]}


def test_lifecycle_phase_modes_without_a_stored_case():
    from open_quant_tools.features import lifecycle as lc

    body = _body("lifecycle/accumulate_coast_withdraw")
    accumulate, coast, withdraw = body["phases"]
    pct = lc.run({**body, "phases": [accumulate, coast, {**withdraw, "cashflow_mode": "WITHDRAW_PERCENT_OF_PORTFOLIO",
                                                         "cashflow_percent": 4}]})
    paid = pct["withdrawals"]["total"]
    assert pct["errors"] == [] and paid is not None
    # a percentage of the balance never empties it, and it is not a "requested withdrawal" to be funded
    assert "fixed_withdrawals_funded" not in _success_groups(pct)["plan"]
    only_saving = lc.run({**body, "phases": [{**accumulate, "years": 20}]})
    assert list(_success_groups(only_saving)) == ["plan", "profit"]  # nothing to preserve without a withdrawal phase
    goal = _body("lifecycle/goal_guardrails")
    phase = goal["phases"][1]
    lenient = lc.run({**goal, "phases": [goal["phases"][0], {**phase, "guardrail_policy": {**phase["guardrail_policy"],
                                                                                         "fail_after_cuts": None}}]})
    assert "withdrawal_criteria" not in _success_groups(lenient)["plan"]
    assert "withdrawal_criteria" in _success_groups(lc.run(goal))["plan"]


def test_swr_calculator_portfolio_shapes():
    from open_quant_tools.features import swr_calculator as sw

    level3 = _body("swr_calculator/level3")
    port = level3["portfolios"][0]
    all_reserve = sw.run({**level3, "portfolios": [{**port, "reserveTickers": ["SPYSIM", "TLTSIM"]}]})
    assert all_reserve["errors"] == []  # an empty growth sleeve is skipped, not divided by zero
    safe = _body("swr_calculator/safe_rate")
    bands = {**safe["portfolios"][0], "rebalanceBandMode": "ASYMMETRIC", "absoluteDevBelow": 5, "absoluteDevAbove": 10}
    assert sw._portfolio(bands)["absolute_dev_below"] == 5 and sw._portfolio(bands)["relative_dev_above"] == 0
    assert "absolute_dev_below" not in sw._portfolio(safe["portfolios"][0])


# --- Turnover, Walk-Forward, Monte Carlo ---

def test_turnover_report_skips_tickers_without_sales():
    from open_quant_tools.features import turnover_tax as tt

    body = _body("turnover_tax/taxes_fifo")
    port = {**body["base_params"]["backtests"][0], "allocation": {"SPY": 60, "TLT": 40, "GLD": 0}}
    res = tt.run({**body, "base_params": {**body["base_params"], "backtests": [port]}})
    assert [row["ticker"] for row in res["turnover_taxes"]["by_ticker"]] == ["SPY", "TLT"]


def test_walk_forward_without_rebalancing_between_optimizations():
    from open_quant_tools.features import walk_forward as wf

    body = _body("walk_forward/invvol_quarterly")
    monthly, never = wf.run(body), wf.run({**body, "rebalance_freq": "None"})
    assert never["latest_weights"] == monthly["latest_weights"]  # same optimization, different drift between them
    assert never["requested_start_date"] == monthly["requested_start_date"]


def test_monte_carlo_balance_helper_without_a_paid_ledger():
    from open_quant_tools.features import montecarlo as mc

    R = np.zeros((2, 3, 1))
    flow = np.array([[0.0, -40.0, -100.0], [0.0, 10.0, 0.0]])
    values = mc.values(R, np.array([1.0]), None, 100.0, flow)
    assert np.allclose(values, [[100.0, 100.0, 60.0, 0.0], [100.0, 100.0, 110.0, 110.0]])  # never below zero


# --- LETF Calculator contours ---

def test_contour_lines_on_grids_the_page_tables_never_produce():
    from open_quant_tools.features import letf_calculator as lc

    nan = math.nan
    row = lambda left, mid, right: [left] + [mid] * 9 + [right]
    # a level that enters and leaves through the sides between two rows, while the middle of the grid never reaches it
    sides = lc._crossings([row(-1, -1, -1), row(1, -1, 1)], [0, 0], 0)
    assert [[(p["x"], p["y"]) for p in line] for line in sides] == [[(0, 0.5), (10, 0.5)]]
    # a single crossing followed by a row without values is a point, not a line
    assert lc._crossings([row(-1, -1, 1), [nan] * 11], [0, 0], 0) == []
    assert lc.run_optimal({"expense": 1e9, "ffr": 3, "spread": 0.5, "swap": 1.05}) == {"table": None, "selection": None}


# --- Tactical optimize, grid search, optimizers ---

def test_tactical_optimize_needs_days_in_the_allocation():
    from open_quant_tools.features import tactical_optimize as opt

    body = _body("tactical/optimize_sharpe")
    signal = body["signals"][0]
    never = {**signal, "indicator_2": {**signal["indicator_2"], "type": "Value", "value": 1e12}}  # price never above it
    with pytest.raises(ValueError, match="no active days"):
        opt.resolve({**body, "signals": [never]})


def test_optimizer_without_volatility_or_return_constraints():
    from open_quant_tools.features import optimizer

    body = _body("optimizer/sharpe_limits_cash")
    capped = optimizer.run(body)
    free = optimizer.run({**body, "max_volatility_constraint": None, "min_cagr_constraint": None})
    # the stored caps (volatility 100%, CAGR 0%) never bind: dropping them leaves the same portfolio
    assert free["weights"] == pytest.approx(capped["weights"], abs=1e-6)


def test_tactical_dca_day_without_a_matching_rule_buys_nothing():
    from open_quant_tools.features import tactical_dca

    body = _body("tactical_dca/presets")
    ladder = body["strategies"][-1]
    assert ladder["rules"][-1]["name"] == "Hold reserve"
    with_hold = tactical_dca.run({**body, "strategies": [ladder]})["rows"][-1]
    without = tactical_dca.run({**body, "strategies": [{**ladder, "rules": ladder["rules"][:-1]}]})["rows"][-1]
    assert without["purchase_count"] == with_hold["purchase_count"] and without["end_val"] == with_hold["end_val"]


def test_mc_optimizer_short_frontier_is_returned_whole():
    from open_quant_tools.features import mc_optimizer as mco

    body = _body("mc_optimizer/sampled_corr_deps_frontier")
    scenarios = mco.sample(body)
    small = mco.optimize(body, scenarios, generations=3, pop=12)["front"]  # a population below the 80-point cap
    exposures, first, second = small
    assert 1 <= len(exposures) < mco.FRONTIER_POINTS and len(first) == len(second) == len(exposures)
    assert (np.diff(first) >= 0).all()  # ordered by the first objective, nothing resampled


def test_grid_search_starts_every_combination_on_the_latest_first_day():
    from open_quant_tools.features import grid_search as gs

    body = _body("grid_search/sma_ticker_window")
    base = body["base_params"]
    signal = base["signals"][0]
    own = {**signal, "indicator_1": {**signal["indicator_1"], "ticker": "Y"},
           "indicator_2": {**signal["indicator_2"], "ticker": "Y"}}  # the moving average of the swept ticker itself
    res = gs.run({**body, "base_params": {**base, "start_date": "1885-01-01", "signals": [own]}})
    starts = {row["strategy_start_date"] for row in res["rows"]}
    assert len(res["rows"]) == 4 and len(starts) == 1  # the 200-day average of the youngest ticker sets the start
    alone = gs.run({**body, "base_params": {**base, "start_date": "1885-01-01", "signals": [own]},
                    "variables": [{"name": "X", "values": [50]}, {"name": "Y", "values": ["GLDSIM"]}]})
    assert alone["rows"][0]["strategy_start_date"] < starts.pop()


def test_leverage_curve_stops_once_the_fund_is_wiped_out():
    from open_quant_tools.features import letf_analysis as la

    body = {**_body("letf_analysis/spy_crisis_3x"), "underlying_ticker": "QQQ", "start_date": "2000-03-01", "end_date": "2002-10-01"}
    res = la.run(body)
    levers, cagr = res["leverage_cagr_chart"][0], res["leverage_cagr_chart"][1]
    assert max(levers) < la.MAX_LEVERAGE and min(cagr) < la.STOP_CAGR  # the scan ends at the first wiped-out point
    assert res["optimal_leverage"] == 0.0
