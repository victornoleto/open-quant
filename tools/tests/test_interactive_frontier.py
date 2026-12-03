"""Interactive Frontier: the seed from history and the parametric frontier solver."""


import pytest

from oq_tools.optimization import interactive_frontier as inf


def test_seed_labels_and_cash():
    got = inf.run({"tickers": ["spysim", "cashx"], "start_date": "2000-01-01", "end_date": "2003-12-31"})
    assert got["assumptions"]["tickers"] == ["SPYSIM", "CASHX"]  # cash keeps the label that was typed
    assert got["assumptions"]["volatility"][-1] == 0 and got["assumptions"]["correlation_matrix"][0][-1] == 0
    assert got["cash_mode"] == "exclude" and got["borrowing_spread"] == 0.0


def test_seed_only_supports_usd():
    with pytest.raises(NotImplementedError):
        inf.run({"tickers": ["SPYSIM"], "target_currency": "BRL"})


def test_frontier_validation():
    base = {"tickers": ["A", "B"], "cagr": [5, 6], "volatility": [10, 12], "correlation_matrix": [[1, 0], [0, 1]]}
    for patch, msg in [({"tickers": ["A", "a"]}, "appears twice"), ({"cagr": [5]}, "in ticker order"), ({"cagr": [5, -100]}, "CAGR"),
                       ({"volatility": [5, -1]}, "Each volatility"), ({"cash_mode": "x"}, "exclude, include or borrow"),
                       ({"max_cash_short": 901}, "cash short"), ({"borrowing_spread": 101}, "spread"),
                       ({"target_volatility": -1}, "Target"), ({"correlation_matrix": [[1, 0.5], [0, 1]]}, "must equal B with A"),
                       ({"correlation_matrix": [[1, 0], [0, 0.9]]}, "correlation 1 with itself")]:
        with pytest.raises(ValueError, match=msg):
            inf.frontier({**base, **patch})


# --- branches the worker cases do not reach ---

def _params(tickers, cagr, vol, corr, **kw):
    n = len(tickers)
    return {"tickers": tickers, "cagr": cagr, "volatility": vol,
            "correlation_matrix": [[1.0 if i == j else corr for j in range(n)] for i in range(n)], **kw}


def test_js_math_helpers():
    import math

    assert inf._hypot(0, 0) == 0 and inf._hypot(math.inf, 1) == math.inf and inf._hypot(3, 4) == 5
    assert inf._sign(-2) == -1 and inf._sign(3) == 1 and inf._sign(0) == 0 and math.isnan(inf._sign(math.nan))
    assert inf.sharpe({"cagr": 5, "volatility": 10}, None) is None and inf.sharpe({"cagr": 5, "volatility": 0}, 3) is None
    assert inf.sharpe({"cagr": 5, "volatility": 10}, 3) == (5 - 3 + 100 / 200) / 10


def test_frontier_validation_of_shape_and_cash():
    base = _params(["A", "B"], [5, 6], [10, 12], 0)
    bad = "Use 1 to 15 assets, plus at most one cash asset."
    for patch, msg in [({"tickers": []}, bad), ({"tickers": ["A", " "]}, bad), ({"tickers": ["CASHX", "TBILL"]}, bad),
                       ({"correlation_matrix": [[1, 0]]}, "one row and one column"),
                       ({"correlation_matrix": [[1, 2], [2, 1]]}, "Each correlation: -1 to 1"),
                       ({"n_points": 5}, "Frontier points"), ({"cash_mode": "borrow"}, "needs a CASHX or TBILL")]:
        with pytest.raises(ValueError, match=msg):
            inf.frontier({**base, **patch})
    with pytest.raises(ValueError, match=bad):
        inf.frontier(_params(["A"], [5], [10], 0))  # a single asset has to be cash
    with pytest.raises(ValueError, match="at least one other asset"):
        inf.frontier(_params(["CASHX"], [3], [0], 0, cash_mode="exclude"))
    with pytest.raises(ValueError, match="positive semidefinite"):
        inf.frontier(_params(["A", "B", "C"], [5, 6, 7], [10, 12, 14], -0.9))


def test_nondominated_keeps_the_higher_cagr_among_equal_volatility():
    pts = [{"volatility": 10, "cagr": 4}, {"volatility": 10 + inf.VOL_TOL / 2, "cagr": 5}, {"volatility": 12, "cagr": 4.5}]
    assert inf.nondominated(pts) == [pts[1]]


def test_refine_leaves_degenerate_inputs_unchanged():
    one = [1.0, 0.0]
    assert inf.refine(one, [[1, 0], [0, 1]], [0, 0]) is one  # a single active position
    flat = [0.5, 0.5]
    assert inf.refine(flat, [[1, 1], [1, 1]], [0, 0]) is flat  # no curvature between the active pair
    assert inf.refine(flat, [[1, 0], [0, 1]], [0, 0]) is flat  # already stationary


# Degenerate assumptions found by fuzzing the solver (1500 random cases): perfectly correlated assets, riskless
# non-cash assets, equal CAGRs. Each one takes a path the worker cases never do; the properties must still hold.
DEGENERATE = {
    "perfect_correlation_riskless_asset": _params(["T0", "T1", "T2", "CASHX"], [5, 12.7, 14.8, 5], [10, 0, 11.34, 21.94], 1.0,
                                                  cash_mode="include", n_points=10, target_volatility=5),
    "riskless_assets_uncorrelated": _params(["T0", "T1", "T2", "T3", "T4", "T5"], [3, 3, 5, 5, 3, 7.37],
                                            [10, 0, 27.39, 0, 3.47, 10], 0.0, cash_mode="include", n_points=21,
                                            target_volatility=26),
    "borrow_spread_perfect_correlation": _params(["T0", "T1", "CASHX"], [4.33, 3, -1.01], [28.15, 9.4, 10], 1.0,
                                                 cash_mode="include", n_points=10, max_cash_short=50,
                                                 borrowing_spread=20, target_volatility=15),
    "all_equal_cagr": _params(["T0", "T1", "T2", "T3", "T4", "T5"], [3] * 6, [10, 0, 10, 10, 10, 0], 1.0,
                              cash_mode="include", n_points=21, borrowing_spread=1, target_volatility=0),
    "near_perfect_correlation": _params(["T0", "T1", "T2", "T3", "T4", "T5"], [-1.97, 5, 3, -3.42, 2.83, -0.05],
                                        [10, 10, 10, 26.62, 8.68, 10], 0.99, cash_mode="exclude", n_points=10,
                                        target_volatility=15),
    "riskless_asset_with_cash": _params(["T0", "T1", "T2", "T3", "CASHX"], [-2.77, 5, 3, 2.03, 5], [10, 10, 26.58, 0, 23.97],
                                        0.0, cash_mode="include", n_points=21, max_cash_short=0, target_volatility=1),
}


@pytest.mark.parametrize("name", DEGENERATE)
def test_frontier_degenerate_assumptions(name):
    got = inf.frontier(DEGENERATE[name])
    pts = got["points"]
    assert pts and all(b["volatility"] >= a["volatility"] and b["cagr"] > a["cagr"] for a, b in zip(pts, pts[1:]))
    assert all(abs(sum(p["weights"]) - 100) < 1e-7 and min(p["weights"]) >= -1e-9 for p in pts)
    if got["target_point"]:
        assert got["target_point"]["volatility"] <= DEGENERATE[name]["target_volatility"] + 1e-6 or \
            got["target_point"] == pts[0]


def test_borrowing_spread_tangency():
    """With a borrowing spread the tangency is found on the unlevered frontier; a target equal to its volatility
    returns that same point, and assets that all yield less than cash have no tangency."""
    p = {"tickers": ["A", "B", "CASHX"], "cagr": [8, 5, 3], "volatility": [18, 8, 0],
         "correlation_matrix": [[1, 0.2, 0], [0.2, 1, 0], [0, 0, 1]], "cash_mode": "borrow", "max_cash_short": 100,
         "borrowing_spread": 1, "n_points": 10}
    best = inf.frontier(p)["max_sharpe_point"]
    assert best["volatility"] > 0 and best["weights"][2] >= 0  # the tangency itself does not borrow
    same = inf.frontier({**p, "target_volatility": best["volatility"]})
    assert same["target_point"] == same["max_sharpe_point"] and same["target_feasible"]
    below_cash = inf.frontier({**p, "cagr": [1, 0.5, 3]})
    assert below_cash["max_sharpe_point"] is None and below_cash["max_sharpe_ratio"] is None
