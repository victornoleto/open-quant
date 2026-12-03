import numpy as np

from oq_tools.optimization import efficient_frontier as ef

_cache: dict = {}


def test_rolling_label_and_percentile_rule():
    """Axis label of the rolling CAGR objective and the two percentile rules:
    SWR `N·pct//100`, rolling `(N−1)·pct//100`."""
    assert ef.rolling_label(36, 10, False) == "10th Rolling 3y-CAGR"
    assert ef.rolling_label(120, 5, True) == "5th Rolling 10y Excess CAGR"
    assert ef.rolling_label(18, 0, False) == "Min Rolling 1.5y-CAGR"
    assert ef._pick(np.sort(np.arange(100.0))[:, None], 5)[0] == 5.0
    x = np.arange(10.0)[:, None]  # N=10, pct 10: rolling uses index 0, SWR index 1
    assert ef._pick(x, 10, rolling=True)[0] == 0.0 and ef._pick(x, 10)[0] == 1.0


# --- rules the stored frontiers do not pin down (each kills mutants that survived the stored cases) -----------------

from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402

import snapshot  # noqa: E402
from oq_data import store  # noqa: E402

needs_db = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (data/README.md)")
SHORT = {"start_date": "2005-01-01", "end_date": "2010-12-31"}


def test_metrics_keep_undefined_ratios_unless_asked_for_nulls():
    flat = np.ones(30)  # an index that never moves, against a zero cash rate: every ratio is 0/0
    raw, nulls = ef.metrics(flat, 1.0, np.zeros(29)), ef.metrics(flat, 1.0, np.zeros(29), api_nulls=True)
    assert np.isnan(raw["sharpe"]) and nulls["sharpe"] is None and nulls["upi"] is None


def test_withdrawal_rate_counts_every_window_caps_at_100_and_needs_a_full_window():
    days = np.r_[np.full(252, 0.7 ** (1 / 252)), np.full(25 * 252, 1.07 ** (1 / 252))]  # a crash, then 7% a year
    V, infl, n = np.r_[1.0, np.cumprod(days)][:, None], np.ones(len(days) + 1), 20 * 252
    worst = ef.withdrawal_rate(V, infl, 20, 100, "swr")  # confidence 100: the lowest rate over all windows
    first = ef.withdrawal_rate(V[:n + 1], infl[:n + 1], 20, 100, "swr")  # one window: the one starting the crash
    assert worst[0] == first[0] < 100
    assert ef.withdrawal_rate(V[:3] * [[1], [1e6], [1e12]], infl[:3], 1 / 252, 50, "swr")[0] == 100
    assert np.isnan(ef.withdrawal_rate(V[:n], infl[:n], 20, 99, "swr")).all()  # shorter than one window


def test_pick_keeps_the_column_shape_and_reaches_the_top():
    assert ef._pick(np.empty((0, 3)), 10).shape == (3,)
    assert ef._pick(np.arange(10.0)[:, None], 100, rolling=True)[0] == 9.0


def test_nondominated_breaks_a_risk_tie_by_the_higher_return():
    assert ef._nondominated(np.array([[1.0, 1.0], [2.0, 1.0]])).tolist() == [False, True]


def test_thin_ignores_a_column_that_does_not_vary():
    assert ef._thin(np.array([[0.0, 0.0], [0.0, 1.0], [0.0, 2.0], [0.0, 3.0]]), 2).tolist() == [0, 3]


def test_fix_normalizes_and_turns_an_empty_row_into_equal_weights():
    np.testing.assert_allclose(ef._fix(None, np.array([[-1.0, -2.0], [1.0, 3.0]])), [[0.5, 0.5], [0.25, 0.75]])


@pytest.mark.parametrize("limits, constrained", [
    ({}, False), ({"max_weights": [100, 100, 100]}, False), ({"max_holdings": 2}, True),
    ({"min_weight_if_included": 10}, True), ({"min_weights": [10, None, None]}, True),
    ({"max_weights": [50, None, None]}, True)])
def test_space_only_when_a_limit_binds(limits, constrained):
    assert (ef._space(limits, 3) is not None) == constrained


def test_knee_skips_undefined_ratios():
    ev = SimpleNamespace(risk_key="volatility")
    assert ef._knee([{"sharpe": None}, {"sharpe": 1.0}, {"sharpe": 0.5}], [0, 1, 2], ev) == 1
    assert ef._knee([{"sharpe": None}], [0], ev) is None


def test_rolling_label_names():
    assert ef.rolling_label(None, 5, False) == "5th Rolling 10y-CAGR"
    assert ef.rolling_label(13, 25, False) == "25th Rolling 1.08y-CAGR"
    assert ef.rolling_label(1, 1, False) == "1st Rolling 0.08y-CAGR"
    assert ef.rolling_label(120, 50, False) == "5th Rolling 10y-CAGR"  # a percentile without a name falls back


@needs_db
def test_frontier_refuses_each_unmodelled_option_with_its_reason():
    body = snapshot.request("efficient_frontier/swr")
    for patch, reason in (({"rebalance_freq": "Monthly"}, "only daily rebalancing, nominal"),
                          ({"relative_dev": 5.0}, "rebalancing bands"),
                          ({"target_currency": "BRL"}, "currency other than USD"),
                          ({"withdrawal_projection": "LOOP"}, r"withdrawal projection \(CAGR/LOOP\)"),
                          ({"risk_objective": "Maximize SWR"}, "'Maximize SWR' as the risk axis")):
        with pytest.raises(NotImplementedError, match=f"^frontier: {reason}$"):
            ef.Evaluator({**body, **patch})


@needs_db
def test_evaluator_defaults():
    body = {**snapshot.request("efficient_frontier/rolling_cagr"), **SHORT, "borrow_spread_pct": None}
    rolling = ef.Evaluator({**body, "rolling_cagr_window_months": None, "rolling_cagr_percentile": None,
                            "start_date": "1990-01-01"})
    assert (rolling.rwindow, rolling.rpct, rolling.spread) == (2520, 5, 0)
    assert ef.Evaluator({**body, "rolling_cagr_window_months": 12, "rolling_cagr_percentile": 0}).rpct == 0
    swr = ef.Evaluator({**body, "return_objective": "Maximize SWR", "withdrawal_confidence": None,
                        "withdrawal_years": None})
    assert ef._return_label(swr) == "99% SWR (20y)"


@needs_db
def test_rolling_window_may_take_the_whole_history():
    body = {**snapshot.request("efficient_frontier/rolling_cagr"), **SHORT, "rolling_cagr_window_months": 1}
    end = ef.Evaluator(body).index[21].strftime("%Y-%m-%d")  # 22 sessions: 21 returns, one 21-session window
    assert len(ef.Evaluator({**body, "end_date": end}).rets) == 21


@needs_db
def test_rolling_excess_cagr_of_cash_is_zero():
    ev = ef.Evaluator({**snapshot.request("efficient_frontier/rolling_cagr"), **SHORT, "rolling_cagr_percentile": 100,
                       "return_objective": "Maximize Rolling Excess CAGR Tail", "rolling_cagr_window_months": 24})
    cash = ev.twr(ev.cash)[:, None]  # an index of cash alone, starting at 1 like every portfolio index
    assert ev._return_value(cash, "rolling_excess_cagr")[0] == pytest.approx(0, abs=1e-12)  # the best window too


def test_evolve_ranks_an_undefined_return_below_every_other():
    class Ev:  # portfolios mostly in the first asset have no defined return; every risk is the same
        def objectives(self, W, e=None):
            return np.c_[np.where(W[:, 0] > 0.5, np.nan, -5.0), np.ones(len(W))]

    for gens in (0, 1):  # the final selection, and the selection inside a generation
        W, _, _ = ef._evolve(Ev(), None, np.random.default_rng(0), np.eye(2), None, None, gens=gens, kids_n=20)
        assert (W[:, 0] < 0.5).all()


@needs_db
def test_pwr_frontier_reads_inflation_and_names_its_axis():
    body = {**snapshot.request("efficient_frontier/swr"), **SHORT, "start_date": "1990-01-01",
            "return_objective": "Maximize PWR", "withdrawal_years": 5, "n_points": 10}
    r, ev = ef.run(body), ef.Evaluator(body)
    assert r["return_axis_label"].endswith("PWR (5y)")
    p = r["points"][0]
    twr = ev.twr(ev.rets @ (np.array(p["weights"]) / 100))[:, None]
    assert p["pwr"] == pytest.approx(ef.withdrawal_rate(twr, ev.infl, 5, ev.confidence, "pwr")[0], rel=1e-12)


@needs_db
def test_frontier_defaults_to_80_points_and_unit_exposure():
    body = {**snapshot.request("efficient_frontier/no_leverage"), **SHORT, "n_points": None}
    assert sum(p["cash_weight"] == 0 for p in ef.run(body)["points"]) == 80
    over = ef.run({**body, "n_points": 5, "include_cash_overlay": True, "allow_leverage": True, "max_leverage": None})
    assert all(p["cash_weight"] >= -1e-9 for p in over["points"])  # no max_leverage: exposure stays at most 1


@needs_db
def test_overlay_respects_the_weight_limits():
    body = {**snapshot.request("efficient_frontier/no_leverage"), **SHORT, "n_points": 5,
            "include_cash_overlay": True, "max_weights": [None, None, None, 40]}  # gold led 2005-2010: the cap binds
    shares = [p["weights"][3] / (100 - p["cash_weight"]) for p in ef.run(body)["points"] if p["cash_weight"] < 100]
    assert max(shares) <= 0.4 + 1e-9 and max(shares) > 0.39
