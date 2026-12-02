"""Properties that must hold for any input, independent of any reference output: conservation, bounds, ordering,
determinism and agreement between tools that compute the same metric. Inputs are drawn by hypothesis (derandomized, few
examples per property: each example is a full simulation)."""

import math

import numpy as np
import pandas as pd
import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from oq_tools.portfolio import analyze
from oq_tools.core import backtest as bt
from oq_tools.optimization import backtest_optimizer as bo, optimizer
from oq_tools.retirement import montecarlo
from oq_tools.portfolio import portfolio_comparison
from oq_tools.core import tickers
from oq_data import store

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (data/README.md)")

FEW = settings(max_examples=10, deadline=None, derandomize=True, suppress_health_check=list(HealthCheck))
MANY = settings(max_examples=200, deadline=None, derandomize=True)
UNIVERSE = ["SPYSIM", "TLTSIM", "GLDSIM", "IEFSIM", "VTISIM", "BNDSIM"]
FREQS = ["None", "Daily", "Weekly", "Monthly", "Quarterly", "Yearly"]


@st.composite
def allocations(draw, min_assets: int = 1, max_assets: int = 4) -> dict:
    names = draw(st.lists(st.sampled_from(UNIVERSE), min_size=min_assets, max_size=max_assets, unique=True))
    raw = [draw(st.integers(1, 20)) for _ in names]
    weights = [round(100 * x / sum(raw), 4) for x in raw]
    weights[-1] = round(100 - sum(weights[:-1]), 4)
    return dict(zip(names, weights))


@st.composite
def windows(draw, min_years: int = 2, max_years: int = 12) -> tuple[str, str]:
    start = draw(st.dates(pd.Timestamp("1988-01-01").date(), pd.Timestamp("2012-12-31").date()))
    years = draw(st.integers(min_years, max_years))
    return start.isoformat(), (pd.Timestamp(start) + pd.DateOffset(years=years)).date().isoformat()


def body(window: tuple[str, str], *ports: dict, **extra) -> dict:
    return {"start_date": window[0], "end_date": window[1], "start_val": 10_000, "adj_inflation": False,
            "benchmark_ticker": "SPYSIM", "cashflow": 0, "cashflow_freq": "Yearly", "cashflow_offset": 0,
            "one_time_cashflows": [], "cashflow_legs": [], "rolling_window": 12, "withdrawal_surface_include": False,
            "target_currency": "USD", "backtests": list(ports), **extra}


def portfolio(allocation: dict, freq: str = "Yearly", **extra) -> dict:
    return {"allocation": allocation, "rebalance_freq": freq, "rebalance_offset": 0, "invest_dividends": True,
            "drag": 0, "absolute_dev": 0, "relative_dev": 0, **extra}


def simulate(window, port, **extra) -> tuple[pd.DataFrame, dict]:
    request = body(window, port, **extra)
    _, px = bt.market(request)
    return px, bt.simulate(px, port, request, px["INFLATION"])


# --- conservation ---

@FEW
@given(st.sampled_from(UNIVERSE), windows(), st.sampled_from(FREQS))
def test_a_single_asset_portfolio_is_the_asset(ticker, window, freq):
    px, sim = simulate(window, portfolio({ticker: 100}, freq))
    expected = 10_000 * px[ticker] / px[ticker].iloc[0]
    assert np.allclose(sim["values"], expected, rtol=1e-12)


@FEW
@given(allocations(min_assets=2), windows(), st.sampled_from(FREQS))
def test_rebalancing_never_creates_or_destroys_money(allocation, window, freq):
    """Without cashflows the portfolio's daily return is a weighted average of its assets' returns, whatever the
    rebalancing rule: it can never be above the best asset or below the worst one of that day."""
    px, sim = simulate(window, portfolio(allocation, freq))
    day = sim["values"].pct_change().to_numpy()[1:]
    assets = px[sim["tickers"]].pct_change().to_numpy()[1:]
    assert (day <= assets.max(axis=1) + 1e-12).all() and (day >= assets.min(axis=1) - 1e-12).all()
    assert np.allclose(np.asarray(sim["weights"]).sum(axis=1), 1.0, atol=1e-12)
    assert np.allclose(sim["values"] / sim["values"].iloc[0], sim["twr"] / sim["twr"].iloc[0], rtol=1e-12)


@FEW
@given(allocations(min_assets=2), windows())
def test_daily_rebalancing_earns_the_target_weighted_return(allocation, window):
    px, sim = simulate(window, portfolio(allocation, "Daily"))
    target = np.array([allocation[t] for t in sim["tickers"]]) / 100
    expected = (px[sim["tickers"]].pct_change().to_numpy()[1:] * target).sum(axis=1)
    assert np.allclose(sim["values"].pct_change().to_numpy()[1:], expected, atol=1e-12)


@FEW
@given(allocations(), windows(), st.sampled_from(FREQS), st.floats(0.01, 1000))
def test_start_value_only_scales_the_result(allocation, window, freq, factor):
    port = portfolio(allocation, freq)
    _, small = simulate(window, port)
    _, large = simulate(window, port, start_val=10_000 * factor)
    assert np.allclose(large["values"], small["values"] * factor, rtol=1e-10)


@MANY
@given(st.lists(st.floats(0, 1e6), min_size=2, max_size=5), st.floats(-1, 2),
       st.sampled_from(["CURRENT_WEIGHTS", "TARGET_WEIGHTS", "TICKER_ORDER", "REVERSE_ORDER"]))
@example([1.453523799602408, 524285.2909762551], -1.0, "TICKER_ORDER")  # full withdrawal left a rounding residue: NaN
def test_a_cashflow_moves_exactly_its_amount(holdings, fraction, mode):
    hold = np.array(holdings) + 1.0
    names = [f"T{i}" for i in range(len(hold))]
    amount = fraction * hold.sum()  # from a full withdrawal to a contribution of twice the balance
    target = np.full(len(hold), 1 / len(hold))
    out = bt.apply_cashflow(hold, amount, target, names, {"contributions": mode, "withdrawals": mode})
    assert out.sum() == pytest.approx(hold.sum() + amount, rel=1e-9, abs=1e-6)
    if mode != "TARGET_WEIGHTS" or amount >= 0:
        assert (out >= -1e-6).all()  # nothing is sold short to pay a withdrawal


# --- bounds and ordering ---

ORDER = ("min", "p1", "p5", "p10", "p25", "median", "p75", "p90", "p95", "p99", "max")


def percentile_dicts(x) -> list[dict]:
    """Every dictionary in a response that carries a percentile ladder."""
    found = []
    if isinstance(x, dict):
        if {"p5", "p25", "p75", "p95"} <= set(x):
            found.append(x)
        for v in x.values():
            found += percentile_dicts(v)
    elif isinstance(x, list):
        for v in x:
            found += percentile_dicts(v)
    return found


def assert_ladders_ordered(response) -> int:
    ladders = percentile_dicts(response)
    for d in ladders:
        lo = d.get("min", d.get("minimum"))
        hi = d.get("max", d.get("maximum"))
        steps = [lo] + [d[k] for k in ORDER[1:-1] if k in d] + [hi]
        steps = [float(v) for v in steps if v is not None and not (isinstance(v, float) and math.isnan(v))]
        assert all(b >= a - 1e-9 for a, b in zip(steps, steps[1:])), d
    return len(ladders)


@FEW
@given(allocations(), windows(), st.sampled_from(FREQS))
def test_backtest_bounds_and_percentile_order(allocation, window, freq):
    res = bt.run(body(window, portfolio(allocation, freq)))
    for series in res["charts"]["drawdown"][1:]:
        dd = np.array(series, dtype=float)
        assert (dd <= 1e-9).all() and (dd >= -100).all() and dd[0] == 0
    for stats in res["stats"]:
        assert -100 <= stats["max_drawdown"] <= 0 and stats["std"] >= 0 and stats["end_val"] > 0
    weights = np.array(res["allocations"][0][1:], dtype=float)
    assert np.allclose(weights.sum(axis=0), 100, atol=0.02)  # the chart is rounded to 2 places
    assert (weights >= -1e-9).all()
    assert assert_ladders_ordered(res) >= 4


@MANY
@given(st.lists(st.floats(-99, 500), min_size=1, max_size=60))
def test_distribution_summary_is_consistent(returns):
    x = np.array(returns)
    d = bt.distribution(x)
    ladder = [d[k] for k in ORDER]
    assert all(b >= a - 1e-9 for a, b in zip(ladder, ladder[1:]))
    assert d["min"] - 1e-9 <= d["mean"] <= d["max"] + 1e-9 and 0 <= d["positive_pct"] <= 100 and d["std"] >= 0
    assert d["period_count"] == len(x) and d["downside_dev"] >= 0
    assert d["cvar_1"] <= d["cvar_5"] + 1e-9 <= d["cvar_10"] + 2e-9 <= d["mean"] + 3e-9


@MANY
@given(st.lists(st.lists(st.floats(0, 100), min_size=3, max_size=3), min_size=2, max_size=5), st.integers(30, 400))
def test_glidepath_weights_stay_between_their_anchors(rows, sessions):
    rows = [[w + 1 for w in row] for row in rows]
    anchors = [{"date": "", "weights": [100 * w / sum(row) for w in row]} for row in rows]
    index = pd.bdate_range("2010-01-04", periods=sessions)
    for k, anchor in enumerate(anchors[1:-1], start=1):
        anchor["date"] = index[k * (sessions - 1) // (len(anchors) - 1)].strftime("%Y-%m-%d")
    w = bt.glide_weights(index, {"columns": [0, 1, 2], "anchors": anchors})
    all_anchors = np.array([a["weights"] for a in anchors]) / 100
    assert np.allclose(w.sum(axis=1), 1.0) and np.allclose(w[0], all_anchors[0]) and np.allclose(w[-1], all_anchors[-1])
    assert (w >= all_anchors.min(axis=0) - 1e-12).all() and (w <= all_anchors.max(axis=0) + 1e-12).all()


@MANY
@given(st.integers(2, 6), st.integers(0, 10_000))
def test_risk_parity_equalizes_risk_contributions(k, seed):
    rng = np.random.default_rng(seed)
    a = rng.normal(size=(k + 3, k))
    scale = rng.uniform(0.5, 2, size=k)  # volatilities; the correlations come from the random factors
    cov = scale[:, None] * (a.T @ a / (k + 3) + np.eye(k) * 1e-3) * scale[None, :]
    w = optimizer.erc(cov)
    contribution = w * (cov @ w)
    assert w.sum() == pytest.approx(1) and (w > 0).all()
    assert np.allclose(contribution, contribution.mean(), rtol=1e-5)


# --- determinism ---

MC = {"portfolio_count": 1, "start_date": "", "end_date": "2020-12-31", "years": 5.0, "simulations": 40, "start_val": 100_000,
      "target_currency": "USD", "min_block_length_years": 1.0, "max_block_length_years": 2.0,
      "block_sampling_method": "WITH_REPLACEMENT", "cashflow_mode": "WITHDRAW_FIXED_AMOUNT", "cashflow_amount": 4000,
      "cashflow_percent": None, "cashflow_freq": "Yearly", "adjust_cashflows_for_inflation": True, "portfolio_2": None,
      "optimization": None, "level3_policy": None, "time_policy": None, "wealth_policy": None, "guardrail_policy": None}


@settings(max_examples=5, deadline=None, derandomize=True, suppress_health_check=list(HealthCheck))
@given(allocations(min_assets=2, max_assets=3), st.integers(1, 2**31 - 2))
def test_monte_carlo_is_a_function_of_its_seed(allocation, seed):
    port = {"reserve_tickers": [], "name": "p", **portfolio(allocation)}
    first = montecarlo.run({**MC, "portfolio": port, "seed": seed})
    again = montecarlo.run({**MC, "portfolio": port, "seed": seed})
    other = montecarlo.run({**MC, "portfolio": port, "seed": seed + 1})
    assert first == again or _same(first, again)
    assert not _same(first["summary"], other["summary"])
    assert first["seed_used"] == seed and assert_ladders_ordered(first) > 0


def _same(a, b) -> bool:
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return isinstance(b, (list, tuple)) and len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and math.isnan(a):
        return isinstance(b, float) and math.isnan(b)
    return a == b


# --- the same metric in different tools ---

@settings(max_examples=6, deadline=None, derandomize=True, suppress_health_check=list(HealthCheck))
@given(allocations(min_assets=3, max_assets=3), windows(min_years=3, max_years=8))
def test_tools_agree_on_the_metrics_they_share(allocation, window):
    names = list(allocation)
    port = portfolio(allocation, "Daily")
    single = bt.run(body(window, port))
    reference = single["stats"][0]
    # Portfolio Comparison: the same portfolio twice
    compared = portfolio_comparison.run(body(window, port, port))["backtest_results"]["stats"]
    # Backtest Optimizer: the evaluator behind the optimizer, at these weights
    evaluator = bo.Evaluator({"tickers": names, "start_date": window[0], "end_date": window[1], "rebalance_freq": "Daily",
                              "objective": "Maximize CAGR", "start_val": 10_000})
    weights = np.array([allocation[t] for t in names]) / 100
    optimized = {k: float(v[0]) for k, v in evaluator.vector_metrics(weights[None]).items()}
    for key in ("cagr", "max_drawdown", "sharpe", "sortino", "calmar", "ulcer_index"):
        assert compared[0][key] == pytest.approx(reference[key], rel=1e-12), key
        assert compared[1][key] == pytest.approx(reference[key], rel=1e-12), key
    for key, mine in (("cagr", "cagr"), ("max_drawdown", "max_drawdown"), ("std", "volatility")):
        if mine in optimized:
            assert abs(optimized[mine]) == pytest.approx(abs(reference[key]), rel=1e-9), key
    # Asset Analyzer: each ticker on its own is a 100% portfolio
    alone = analyze.run({"tickers": " ".join(names), "start_date": window[0], "end_date": window[1], "start_val": 10_000,
                         "adj_inflation": False, "rolling_window": 12, "corr_rolling_window": 12, "target_currency": "USD"})
    for k, ticker in enumerate(names):
        solo = bt.run(body(window, portfolio({ticker: 100}, "None"), benchmark_ticker=names[0]))["stats"][0]
        assert alone["stats"][k]["cagr"] == pytest.approx(solo["cagr"], rel=1e-9)
        assert alone["stats"][k]["max_drawdown"] == pytest.approx(solo["max_drawdown"], rel=1e-9)


@FEW
@given(st.sampled_from(UNIVERSE))
def test_leverage_of_one_is_the_ticker_itself(ticker):
    base, same = tickers.series(ticker), tickers.series(f"{ticker}?L=1")
    assert np.allclose(same.pct_change().dropna(), base.pct_change().dropna().reindex(same.index[1:]), atol=1e-12)
