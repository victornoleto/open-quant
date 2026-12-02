"""Options the engines do not implement must raise, never return a number computed without them."""

import pytest

import snapshot
from oq_tools.optimization import backtest_optimizer, efficient_frontier
from oq_tools.tactical import dual_signal, multi_tree, signal, tactical
from oq_tools.core.validate import reject_unsupported
from oq_tools.calculators import tvm


def _body(name: str) -> dict:
    return snapshot.request(name)


def test_reject_unsupported_accepts_default_and_unset_values():
    reject_unsupported("tool", {"a": 1, "b": None, "c": [], "d": ""}, {"a": 1, "b": 2, "c": [1], "d": "x", "e": 5})
    with pytest.raises(NotImplementedError, match="tool: option a=2"):
        reject_unsupported("tool", {"a": 2}, {"a": 1})


@pytest.mark.parametrize("change", [{"trading_freq": "Monthly"}, {"trading_offset": 3}, {"target_currency": "EUR"},
                                    {"combined_signals": [{"name": "c"}]}, {"aggregate_derived_signals": [{"name": "a"}]}])
def test_tactical_body_options(change):
    with pytest.raises(NotImplementedError, match=next(iter(change))):
        tactical.run({**_body("tactical/sma_tolerance"), **change})


@pytest.mark.parametrize("change", [{"use_total_return": False}, {"tolerance_mode": "ASYMMETRIC"}, {"tolerance_below": 1},
                                    {"tolerance_above": 1}, {"tolerance_basis": "ATR"}, {"confirmation_days_true": 3},
                                    {"confirmation_days_false": 2}])
def test_tactical_signal_options(change):
    body = _body("tactical/sma_tolerance")
    body = {**body, "signals": [{**body["signals"][0], **change}] + body["signals"][1:]}
    with pytest.raises(NotImplementedError, match=next(iter(change))):
        tactical.run(body)


def test_signal_tools_reject_price_return_and_currency():
    s = _body("signal/daily_1990")
    with pytest.raises(NotImplementedError, match="use_total_return"):
        signal.run({**s, "signals": [{**s["signals"][0], "use_total_return": False}]})
    with pytest.raises(NotImplementedError, match="target_currency"):
        signal.run({**s, "target_currency": "EUR"})
    d = _body("dual_signal/median_vol_winrate")
    with pytest.raises(NotImplementedError, match="use_total_return"):
        dual_signal.run({**d, "signal_y": {**d["signal_y"], "use_total_return": False}})
    with pytest.raises(NotImplementedError, match="target_currency"):
        dual_signal.run({**d, "target_currency": "EUR"})
    m = _body("multi_tree/mae_arith")
    with pytest.raises(NotImplementedError, match="use_total_return"):
        multi_tree.run({**m, "signals": [{**m["signals"][0], "use_total_return": False}] + m["signals"][1:]})
    with pytest.raises(NotImplementedError, match="target_currency"):
        multi_tree.run({**m, "target_currency": "EUR"})


def test_tvm_sampling_options():
    body = _body("tvm/lower_cagr")
    with pytest.raises(NotImplementedError, match="sample_min"):
        tvm.run({**body, "sample_min": 1})
    with pytest.raises(NotImplementedError, match="sample_max"):
        tvm.run({**body, "sample_max": 9})
    with pytest.raises(NotImplementedError, match="c_levels"):
        tvm.run({**body, "c_levels": None})


@pytest.mark.parametrize("toggle", ["cashflows_enabled", "rebalancing_bands_enabled", "weight_limits_enabled"])
def test_backtest_optimizer_toggles(toggle):
    with pytest.raises(NotImplementedError, match=toggle):
        backtest_optimizer.run({**_body("backtest_optimizer/invvol_monthly"), toggle: False})


@pytest.mark.parametrize("toggle", ["rebalancing_bands_enabled", "weight_limits_enabled"])
def test_efficient_frontier_toggles(toggle):
    with pytest.raises(NotImplementedError, match=toggle):
        efficient_frontier.run({**_body("efficient_frontier/leverage_spread"), toggle: False})
