"""Guards and fallbacks inside the engines that no stored request reaches."""

import math

import numpy as np
import pytest

import snapshot
from oq_data import store
from oq_tools.optimization import backtest_optimizer as bo
from oq_tools.optimization import efficient_frontier, walk_forward as wf
from oq_tools.letf import letf_analysis
from oq_tools.valuation import sp500_market

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (data/README.md)")


def test_frontier_refuses_what_it_does_not_model():
    body = snapshot.request("efficient_frontier/swr")
    for patch in ({"withdrawal_projection": "CAGR"}, {"risk_objective": "Maximize SWR"}, {"adj_inflation": True},
                  {"target_currency": "BRL"}, {"rebalance_freq": "Monthly"}, {"absolute_dev": 5.0}):
        with pytest.raises(NotImplementedError):
            efficient_frontier.Evaluator({**body, **patch})


def test_leveraged_fund_analysis_needs_leverage_above_one_in_usd():
    body = snapshot.request("letf_analysis/qqq_3x")
    with pytest.raises(NotImplementedError):
        letf_analysis.Market({**body, "target_currency": "BRL"})
    with pytest.raises(ValueError):
        letf_analysis.Market({**body, "leverage": 1})


def test_infeasible_window_carries_the_previous_target(monkeypatch):
    """A window without a feasible portfolio inherits the previous target (`status: previous`, with the reason); when
    it is the first window there is nothing to inherit and the error goes up."""
    body = snapshot.request("walk_forward/sharpe_search")
    prices = wf.prices(body)
    windows = wf.schedule(body, prices)
    real, calls = bo.optimize, []

    def flaky(request, evaluator, **kwargs):
        calls.append(request["seed"])
        if len(calls) == 2:
            raise ValueError("no feasible portfolio")
        return real(request, evaluator, **kwargs)

    monkeypatch.setattr(bo, "optimize", flaky)
    weights, info = wf.decide(body, prices, windows)
    np.testing.assert_array_equal(weights[1], weights[0])
    assert [i["status"] for i in info] == ["optimized", "previous", "optimized"]
    assert info[1]["reason"] == "no feasible portfolio" and info[1]["objective_value"] is None
    assert calls == [42, 43, 44]  # the seed of window i is seed + i

    def never(request, evaluator, **kwargs):
        raise ValueError("no feasible portfolio")

    monkeypatch.setattr(bo, "optimize", never)
    with pytest.raises(ValueError):
        wf.decide(body, prices, windows)


def test_histogram_skips_values_that_are_not_finite():
    assert sp500_market.count_by_bin([0.5, math.nan, 1.5, math.inf], [0, 1, 2]) == [1, 1]
    assert sp500_market.count_by_bin([1.0], [0]) == []
