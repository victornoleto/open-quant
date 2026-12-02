"""Symphony: Composer strategy trees evaluated to daily target weights (hand-built prices, no market database), and
the tool that trades them over the market database."""

import copy

import numpy as np
import pandas as pd
import pytest

import snapshot
from oq_data import store
from oq_tools.core import market
from oq_tools.tactical import symphony
from oq_tools.tactical.symphony import Symphony, fn, norm_ticker

needs_db = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (data/README.md)")

S = pd.Series([1.0, 2.0, 4.0, 3.0, 6.0])
NAN = np.nan


def px(start="2024-01-01", **cols):
    n = len(next(iter(cols.values())))
    return pd.DataFrame(cols, index=pd.bdate_range(start, periods=n), dtype=float)


def asset(t):
    return {"step": "asset", "ticker": t}


def root(*kids, rebalance="daily", **kw):
    return {"step": "root", "rebalance": rebalance, **kw, "children": list(kids)}


def if_(*branches):
    return {"step": "if", "children": list(branches)}


def when(lhs_fn, lhs, comparator, rhs, kid, lhs_window=None, rhs_fn=None, rhs_window=None):
    """An if-child: `rhs` is a fixed value unless `rhs_fn` is given."""
    c = {"step": "if-child", "lhs-fn": lhs_fn, "lhs-val": lhs, "comparator": comparator, "children": [kid]}
    if lhs_window is not None:
        c["lhs-window-days"] = lhs_window
    if rhs_fn is None:
        c.update({"rhs-fixed-value?": True, "rhs-val": rhs})
    else:
        c.update({"rhs-fn": rhs_fn, "rhs-val": rhs, "rhs-window-days": rhs_window})
    return c


def other(kid):
    return {"step": "if-child", "is-else-condition?": True, "children": [kid]}


def weights(tree, prices, ticker):
    return Symphony(tree).weights(prices)[ticker].tolist()


# ---------------------------------------------------------------- functions

@pytest.mark.parametrize("name,n,want", [
    ("current-price", None, [1, 2, 4, 3, 6]),
    ("moving-average-price", 2, [NAN, 1.5, 3, 3.5, 4.5]),
    ("exponential-moving-average-price", 3, [NAN, NAN, 2.75, 2.875, 4.4375]),
    ("relative-strength-index", 2, [NAN, NAN, 100, 60, 100 - 100 / 8.5]),  # Wilder: up/down averages 0.75/0.5, 1.875/0.25
    ("cumulative-return", 2, [NAN, NAN, 300, 50, 50]),
    ("moving-average-return", 2, [NAN, NAN, 100, 37.5, 37.5]),
    ("standard-deviation-return", 2, [NAN, NAN, 0, 125 / 2 ** 0.5, 125 / 2 ** 0.5]),
    ("standard-deviation-price", 2, [NAN, 0.5 ** 0.5, 2 ** 0.5, 0.5 ** 0.5, 4.5 ** 0.5]),
    ("max-drawdown", 3, [NAN, NAN, 0, 25, 25]),
])
def test_functions_match_hand_computed_values(name, n, want):
    np.testing.assert_allclose(fn(name, S, n).to_numpy(), want, rtol=0, atol=1e-12)


def test_function_edge_cases():
    np.testing.assert_allclose(fn("relative-strength-index", pd.Series([5.0] * 3), 2), [NAN, NAN, 100])  # flat: 100
    assert fn("max-drawdown", S, 10).isna().all()  # the window is longer than the series
    assert fn("moving-average-price", S, "2").iloc[-1] == 4.5  # the catalog writes windows as text


@pytest.mark.parametrize("window", [None, "", 0, "abc"])
def test_a_function_needs_a_window(window):
    with pytest.raises(ValueError, match="window"):
        fn("moving-average-price", S, window)


def test_unknown_functions_nodes_comparators_and_rebalances_are_not_supported():
    p = px(A=[1, 2, 3])
    with pytest.raises(NotImplementedError, match="relative-volume"):
        fn("relative-volume", S, 2)
    with pytest.raises(NotImplementedError, match="wt-market-cap"):
        Symphony(root({"step": "wt-market-cap", "children": [asset("A")]})).weights(p)
    with pytest.raises(NotImplementedError, match="comparator"):
        Symphony(root(if_(when("current-price", "A", "ne", 2, asset("A"))))).weights(p)
    with pytest.raises(NotImplementedError, match="biweekly"):
        Symphony(root(asset("A"), rebalance="biweekly"))
    with pytest.raises(NotImplementedError, match="select-fn"):
        Symphony(root({"step": "filter", "sort-by-fn": "current-price", "select-fn": "middle", "select-n": 1,
                       "children": [asset("A")]})).weights(p)


@pytest.mark.parametrize("tree", [
    root("<R1>"),                                                                  # a node that is not an object
    root(asset(None)),                                                             # an asset without a ticker
    root(if_({"step": "if-child", "lhs-fn": "current-price", "comparator": "gt",   # a condition without lhs-val
              "rhs-fixed-value?": True, "rhs-val": 1, "children": [asset("A")]})),
])
def test_malformed_trees_raise_a_clear_error(tree):
    with pytest.raises(ValueError, match="node|ticker"):
        Symphony(tree)


def test_a_fixed_right_side_must_be_a_number():
    with pytest.raises(ValueError, match="rhs-val"):
        Symphony(root(if_(when("current-price", "A", "gt", "abc", asset("A"))))).weights(px(A=A))


# ---------------------------------------------------------------- nodes

A = [10, 11, 12, 11, 13, 14]
B = [20, 19, 18, 19, 21, 22]


def test_weighting_nodes():
    p = px(A=A, B=B)
    w = Symphony(root({"step": "wt-cash-equal", "children": [asset("A"), {"step": "group", "children": [asset("B")]}]})).weights(p)
    assert (w["A"] == 0.5).all() and (w["B"] == 0.5).all()
    spec = {"step": "wt-cash-specified", "children": [{**asset("A"), "weight": {"num": 60, "den": 100}},
                                                      {**asset("B"), "weight": {"num": "40", "den": "100"}}]}
    w = Symphony(root(spec)).weights(p)
    assert w["A"].tolist() == pytest.approx([0.6] * 6) and w["B"].tolist() == pytest.approx([0.4] * 6)


@pytest.mark.parametrize("weight", [None, {"num": 1}, {"num": 1, "den": 0}, {"num": "x", "den": 2}])
def test_a_specified_weight_needs_num_and_den(weight):
    kid = asset("A") if weight is None else {**asset("A"), "weight": weight}
    with pytest.raises(ValueError, match="weight"):
        Symphony(root({"step": "wt-cash-specified", "children": [kid]})).weights(px(A=A))


def test_if_takes_the_first_true_branch_and_else_takes_the_rest():
    p = px(A=A, B=B, C=[1] * 6)
    tree = root(if_(when("current-price", "A", "gt", 12.5, asset("A")),   # days 4, 5
                    when("current-price", "A", "gt", 10.5, asset("B")),   # days 1-5, but 4 and 5 are taken
                    other(asset("C"))))                                   # day 0
    w = Symphony(tree).weights(p)
    assert w["A"].tolist() == [0, 0, 0, 0, 1, 1]
    assert w["B"].tolist() == [0, 1, 1, 1, 0, 0]
    assert w["C"].tolist() == [1, 0, 0, 0, 0, 0]


@pytest.mark.parametrize("comparator,value,want", [
    ("gt", 11, [0, 0, 1, 0, 1, 1]), ("gte", 12, [0, 0, 1, 0, 1, 1]), ("lt", 11, [1, 0, 0, 0, 0, 0]),
    ("lte", 11, [1, 1, 0, 1, 0, 0]), ("eq", "11", [0, 1, 0, 1, 0, 0])])
def test_comparators_against_a_fixed_value(comparator, value, want):
    tree = root(if_(when("current-price", "A", comparator, value, asset("A")), other(asset("B"))))
    assert weights(tree, px(A=A, B=B), "A") == want


def test_a_condition_between_two_indicators_and_both_window_spellings():
    # A > SMA2(A): SMA2 = [-, 10.5, 11.5, 11.5, 12, 13.5]; an undefined indicator is false
    p = px(A=A, B=B)
    days = when("current-price", "A", "gt", "A", asset("A"), rhs_fn="moving-average-price", rhs_window=2)
    params = {k: v for k, v in days.items() if k != "rhs-window-days"} | {"rhs-fn-params": {"window": 2}}
    for c in (days, params):
        assert weights(root(if_(c, other(asset("B")))), p, "A") == [0, 1, 1, 0, 1, 1]


def test_filter_over_assets_ranks_their_scores():
    # 1-day returns: A [-, +10%, +9.1%, -8.3%, +18.2%, +7.7%], B [-, -5%, -5.3%, +5.6%, +10.5%, +4.8%]
    p = px(A=A, B=B)
    flt = {"step": "filter", "sort-by-fn": "cumulative-return", "sort-by-fn-params": {"window": 1}, "select-fn": "top",
           "select-n": "1", "children": [asset("A"), asset("B")]}
    assert weights(root(flt), p, "A") == [0, 1, 1, 0, 1, 1]  # day 0: no score, cash
    bottom = {**flt, "select-fn": "bottom", "sort-by-fn-params": None, "sort-by-window-days": "1"}
    assert weights(root(bottom), p, "A") == [0, 0, 0, 1, 0, 0]
    both = Symphony(root({**flt, "select-n": 2})).weights(p)
    assert both["A"].tolist() == [0, 0.5, 0.5, 0.5, 0.5, 0.5]


@pytest.mark.parametrize("n", [0, "0", None])
def test_a_filter_selects_at_least_one(n):
    flt = {"step": "filter", "sort-by-fn": "current-price", "select-fn": "top", "select-n": n, "children": [asset("A")]}
    with pytest.raises(ValueError, match="select-n"):
        Symphony(root(flt)).weights(px(A=A))


def test_filter_over_groups_ranks_their_synthetic_curves():
    # the 50/50 group earns the mean of A and B: it wins only on day 3, when B beats A
    p = px(A=A, B=B)
    flt = {"step": "filter", "sort-by-fn": "cumulative-return", "sort-by-window-days": 1, "select-fn": "top",
           "select-n": 1, "children": [{"step": "group", "children": [asset("A")]},
                                       {"step": "group", "children": [{"step": "wt-cash-equal",
                                                                       "children": [asset("A"), asset("B")]}]}]}
    w = Symphony(root(flt)).weights(p)
    assert w["A"].tolist() == [0, 1, 1, 0.5, 1, 1]
    assert w["B"].tolist() == [0, 0, 0, 0.5, 0, 0]


def test_inverse_vol_over_assets_and_groups():
    # returns alternate +-1% (A) and +-2% (B): over 2 days A has half the volatility, so twice the weight
    a = 100 * np.cumprod([1, 1.01, 0.99, 1.01, 0.99])
    b = 100 * np.cumprod([1, 1.02, 0.98, 1.02, 0.98])
    p = px(A=a, B=b)
    w = Symphony(root({"step": "wt-inverse-vol", "window-days": 2, "children": [asset("A"), asset("B")]})).weights(p)
    np.testing.assert_allclose(w["A"], [0, 0, 2 / 3, 2 / 3, 2 / 3], atol=1e-12)
    # A against a 50/50 group (+-1.5%): 0.6 / 0.4 of the volatility budget, so A ends with 0.6 + 0.4 x 0.5
    grp = {"step": "group", "children": [{"step": "wt-cash-equal", "children": [asset("A"), asset("B")]}]}
    w = Symphony(root({"step": "wt-inverse-vol", "window-days": "2", "children": [asset("A"), grp]})).weights(p)
    np.testing.assert_allclose(w["A"].iloc[2:], 0.8, atol=1e-12)
    np.testing.assert_allclose(w["B"].iloc[2:], 0.2, atol=1e-12)


@pytest.mark.parametrize("rebalance,want", [("monthly", [1, 1, 1, 0, 0, 0, 0]), ("weekly", [1, 1, 1, 1, 1, 1, 1])])
def test_periodic_rebalance_recomputes_on_the_first_session_of_the_period(rebalance, want):
    # 2024-01-29 (Mon) to 2024-02-06; the daily choice of A is [1, 0, 0, 0, 1, 1, 0]
    p = px("2024-01-29", A=[11, 9, 9, 9, 11, 11, 9], B=[1] * 7)
    tree = root(if_(when("current-price", "A", "gt", 10, asset("A")), other(asset("B"))), rebalance=rebalance)
    assert weights(tree, p, "A") == want


def test_catalog_spellings_are_normalized_without_changing_the_callers_tree():
    assert [norm_ticker(t) for t in ("EQUITIES::BIL//USD", "BRK/B", "SPY")] == ["BIL", "BRK-B", "SPY"]
    tree = root(if_(when("current-price", "EQUITIES::SPY//USD", "gt", 0, asset("EQUITIES::BIL//USD")),
                    other(asset("BRK/B"))))
    before = copy.deepcopy(tree)
    sym = Symphony(tree)
    assert sym.tickers() == {"SPY", "BIL", "BRK-B"}
    assert tree == before


def test_missing_prices_raise():
    with pytest.raises(KeyError, match="B"):
        Symphony(root(asset("A"), asset("B"))).weights(px(A=A))


def test_sessions_are_those_where_every_ticker_has_a_price_and_indicators_use_each_full_history():
    # B starts on day 3; the SMA3 of A is already defined there because it uses A's own history
    p = px(A=A, B=[NAN, NAN, NAN, 19, 21, 22])
    tree = root(if_(when("current-price", "A", "gt", "A", asset("A"), rhs_fn="moving-average-price", rhs_window=3),
                    other(asset("B"))))
    sym = Symphony(tree)
    w = sym.weights(p)
    assert list(w.index) == list(p.index[3:])
    assert w["A"].tolist() == [0, 1, 1]  # SMA3 = 11.33, 12, 12.67
    assert sym.ready.all()


def test_ready_waits_for_every_condition_and_score():
    p = px(A=A, B=B)
    flt = {"step": "filter", "sort-by-fn": "cumulative-return", "sort-by-window-days": 4, "select-fn": "top",
           "select-n": 1, "children": [asset("A"), asset("B")]}
    tree = root(if_(when("current-price", "A", "gt", "A", flt, rhs_fn="moving-average-price", rhs_window=3),
                    other(asset("B"))))
    sym = Symphony(tree)
    sym.weights(p)
    assert sym.ready.tolist() == [False, False, False, False, True, True]  # SMA3 from day 2, 4-day return from day 4
    only_assets = Symphony(root(asset("A")))
    only_assets.weights(p)
    assert only_assets.ready.all()


def test_no_lookahead():
    rng = np.random.default_rng(7)
    p = px(**{t: 100 * np.cumprod(1 + rng.normal(0, 0.02, 120)) for t in "ABC"})
    flt = {"step": "filter", "sort-by-fn": "relative-strength-index", "sort-by-window-days": 5, "select-fn": "top",
           "select-n": 1, "children": [asset("A"), {"step": "group", "children": [asset("B"), asset("C")]}]}
    tree = root(if_(when("current-price", "A", "gt", "A", flt, rhs_fn="exponential-moving-average-price",
                         rhs_window=10),
                    other({"step": "wt-inverse-vol", "window-days": 5, "children": [asset("B"), asset("C")]})))
    full = Symphony(tree).weights(p)
    for cut in (20, 50, 90, 119):
        w = Symphony(tree).weights(p.iloc[:cut]).iloc[-1]
        np.testing.assert_allclose(w.reindex(full.columns, fill_value=0), full.iloc[cut - 1], atol=1e-12)


def test_rebalancing_rule_as_simulator_arguments():
    band = Symphony(root(rebalance="none", **{"rebalance-corridor-width": 0.05}))
    assert band.sim_kwargs("close") == {"rebalance": "threshold", "threshold": 0.05, "min_change": 10.0}
    idx = pd.bdate_range("2024-01-01", "2024-03-31")
    kw = Symphony(root(rebalance="monthly")).sim_kwargs("next_open", idx)
    assert list(kw["schedule"]) == [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01"), pd.Timestamp("2024-03-01")]
    daily = Symphony(root())
    assert daily.sim_kwargs("next_open", idx) == {"rebalance": "on_change"}
    assert daily.sim_kwargs("close", idx) == {"rebalance": "threshold", "threshold": 0.01, "min_change": 1e-9}
    assert Symphony(root(rebalance="none")).sim_kwargs("next_open") == {"rebalance": "on_change"}  # no band given


# ---------------------------------------------------------------- net-exposure (an open-quant node)

M4 = {"QQQ": 2, "SPY": 2, "QLD": 3, "PSQ": -1}


def net(source, rest, exposure=M4, long=("TQQQ", 3), short=("PSQ", -1)):
    return {"step": "net-exposure", "exposure": exposure, "long": {"ticker": long[0], "exposure": long[1]},
            "short": {"ticker": short[0], "exposure": short[1]}, "children": [source, rest]}


def spec(**w):
    return {"step": "wt-cash-specified", "children": [{**asset(t), "weight": {"num": x, "den": 100}} for t, x in w.items()]}


FLAT = px(**{t: [1] * 6 for t in ("QQQ", "SPY", "QLD", "PSQ", "TQQQ", "BIL", "Z")}, A=A)


def test_net_exposure_builds_the_long_side_and_sends_the_rest_to_the_second_child():
    # B = 2 x 0.5 + 3 x 0.25 = 1.75 -> TQQQ 1.75 / 3; BIL is outside the map, so it becomes part of the rest
    w = Symphony(root(net(spec(QQQ=50, QLD=25, BIL=25), asset("Z")))).weights(FLAT)
    np.testing.assert_allclose(w["TQQQ"], 1.75 / 3, atol=1e-12)
    np.testing.assert_allclose(w["Z"], 1 - 1.75 / 3, atol=1e-12)
    assert set(w.columns) == {"TQQQ", "PSQ", "Z"} and (w["PSQ"] == 0).all()


def test_net_exposure_turns_a_negative_balance_into_the_short_side():
    # B = -0.75 + 2 x 0.25 = -0.25 -> PSQ 0.25, rest 0.75
    w = Symphony(root(net(spec(PSQ=75, QQQ=25), asset("Z")))).weights(FLAT)
    np.testing.assert_allclose(w["PSQ"], 0.25, atol=1e-12)
    np.testing.assert_allclose(w["Z"], 0.75, atol=1e-12)
    assert (w["TQQQ"] == 0).all()


def test_net_exposure_follows_the_source_day_by_day():
    source = if_(when("current-price", "A", "gt", 11.5, asset("QQQ")), other(asset("PSQ")))  # QQQ on days 2, 4, 5
    sym = Symphony(root(net(source, asset("Z"))))
    assert sym.tickers() == {"A", "QQQ", "PSQ", "TQQQ", "Z"}
    w = sym.weights(FLAT)
    np.testing.assert_allclose(w["TQQQ"], [0, 0, 2 / 3, 0, 2 / 3, 2 / 3], atol=1e-12)
    np.testing.assert_allclose(w["PSQ"], [1, 1, 0, 1, 0, 0], atol=1e-12)
    np.testing.assert_allclose(w["Z"], [0, 0, 1 / 3, 0, 1 / 3, 1 / 3], atol=1e-12)


def test_net_exposure_beyond_the_whole_portfolio_is_margin():
    with pytest.raises(ValueError, match="margin"):
        Symphony(root(net(asset("QLD"), asset("Z"), long=("QQQ", 2)))).weights(FLAT)  # 3 / 2 = 150% of QQQ


@pytest.mark.parametrize("node", [
    net(asset("QQQ"), asset("Z"), long=("TQQQ", 0)),
    net(asset("QQQ"), asset("Z"), short=("PSQ", 1)),
    net(asset("QQQ"), asset("Z"), exposure={}),
    net(asset("QQQ"), asset("Z"), exposure={"QQQ": "two"}),
    {**net(asset("QQQ"), asset("Z")), "children": [asset("QQQ")]},
    {**net(asset("QQQ"), asset("Z")), "short": None},
])
def test_net_exposure_needs_a_map_both_sides_and_two_children(node):
    with pytest.raises(ValueError, match="net-exposure"):
        Symphony(root(node))


# ---------------------------------------------------------------- the tool

DAYS = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])


@pytest.fixture
def bars_db(tmp_path, monkeypatch):
    """A temporary market database where only BBB has daily bars."""
    monkeypatch.setattr(store, "DB", tmp_path / "market.duckdb")
    with store.writer() as con:
        store.put_bars(con, "yfinance", "BBB", "us-etf", "1d", pd.DataFrame(
            {"d": DAYS, "o": [19.0, 20.0, 21.0], "h": [21.0] * 3, "l": [18.0] * 3, "c": [20.0, 21.0, 22.0],
             "v": [1.0] * 3, "adj_c": [20.0, 21.0, 22.0]}))
    store.reset()
    yield
    store.reset()


def test_opens_come_from_the_daily_bars_or_else_from_the_previous_close(bars_db):
    closes = pd.DataFrame({"AAA": [100.0, 102.0, 101.0, 103.0], "BBB": [20.0, 21.0, 22.0, 23.0]},
                          index=DAYS.append(pd.DatetimeIndex(["2024-01-05"])))
    o = symphony.opens(closes)
    assert o["BBB"].tolist()[:3] == pytest.approx([19, 20, 21])  # the close x open/close of the bar
    assert o["BBB"].iloc[3] == 22  # no bar on that day: the previous close
    assert np.isnan(o["AAA"].iloc[0]) and o["AAA"].iloc[1:].tolist() == [100, 102, 101]  # no bars at all


def m4ux(**patch):
    return {**snapshot.request("symphony/m4ux"), "start_date": "2019-01-02", "end_date": "2020-12-31", **patch}


@needs_db
def test_m4ux_reports_both_curves_the_taxes_and_the_liquidated_value():
    out = symphony.run(m4ux())
    assert out["strategy_start_date"] == "2019-01-02"
    assert [s["name"] for s in out["stats"]] == ["M4UX", "M4UX after tax"]
    taxes = {t["year"]: t for t in out["taxes"]}
    assert set(taxes) == {2019, 2020} and not taxes[2019]["pending"] and taxes[2020]["pending"]
    assert taxes[2019]["tax"] == pytest.approx(0.15 * max(0.0, taxes[2019]["realized"]))
    years = (pd.Timestamp("2020-12-31") - pd.Timestamp("2019-01-02")).days / 365.25
    assert out["cagr_liquidated"] == pytest.approx(((out["liquidation_value"] / 10_000) ** (1 / years) - 1) * 100)
    assert out["trade_days_per_year"] > 0
    rows = np.array(out["ticker_allocations"][1:])
    assert "TQQQ" in out["ticker_allocation_labels"] and (rows.sum(axis=0) <= 100 + 1e-9).all()


@needs_db
@pytest.mark.parametrize("ticker,window,offset", [("SPY", 200, 0), ("BIL", 50, 49)])
def test_the_strategy_starts_when_every_ticker_has_a_price_and_every_indicator_is_ready(ticker, window, offset):
    # SPY's SMA200 uses SPY's own history (from 1993): only BIL's first session holds the start back.
    # BIL's SMA50 needs 50 of BIL's sessions.
    tree = root(if_(when("current-price", ticker, "gt", ticker, asset("QQQ"), rhs_fn="moving-average-price",
                         rhs_window=window), other(asset("BIL"))))
    out = symphony.run({"name": "start", "start_date": "1990-01-01", "end_date": "2012-12-31", "tree": tree})
    assert out["strategy_start_date"] == f"{market.load('BIL').date.iloc[offset]:%Y-%m-%d}"


@needs_db
def test_close_execution_without_tax_reports_one_curve_and_holds_the_monthly_target():
    body = snapshot.request("symphony/composer_close")
    before = copy.deepcopy(body)
    out = symphony.run(body)
    assert body == before  # the catalog spelling of BIL was normalized on a copy
    assert [s["name"] for s in out["stats"]] == [body["name"]]
    assert all(t["tax"] == 0 for t in out["taxes"])
    days = pd.to_datetime(out["ticker_allocations"][0], unit="s")
    held = pd.DataFrame(np.array(out["ticker_allocations"][1:]).T, index=days)
    assert (held.groupby(days.to_period("M")).nunique() == 1).all().all()


@pytest.mark.parametrize("patch,message", [
    ({"execution": "moc"}, "execution"), ({"min_change": -1}, "min_change"), ({"trading_cost": "5"}, "trading_cost"),
    ({"tax_rate": 100}, "tax_rate"), ({"tree": root()}, "asset"), ({"cashflow": 100}, "cashflow"),
    ({"target_currency": "BRL"}, "target_currency")])
def test_invalid_options_raise(patch, message):
    with pytest.raises((ValueError, NotImplementedError), match=message):
        symphony.run(m4ux(**patch))


@needs_db
def test_a_tree_whose_indicators_are_never_defined_raises():
    tree = root(if_(when("current-price", "SPY", "gt", "SPY", asset("QQQ"), rhs_fn="moving-average-price",
                         rhs_window=100_000), other(asset("BIL"))))
    with pytest.raises(ValueError, match="defined"):
        symphony.run({"name": "never", "start_date": "2010-01-04", "end_date": "2012-12-31", "tree": tree})


@pytest.fixture
def levels_db(tmp_path, monkeypatch):
    """LVA: a total-return index (base 10,000) whose bars end at a raw close of 50; LVB: bars only; LVC: neither."""
    from oq_tools.core import tickers
    monkeypatch.setattr(store, "DB", tmp_path / "market.duckdb")
    bars = lambda c: pd.DataFrame({"d": DAYS, "o": c, "h": c, "l": c, "c": c, "v": [1.0] * 3})  # noqa: E731
    with store.writer() as con:
        store.put_series(con, "fred", "total", "LVA", pd.Series([10_000.0, 10_200.0, 10_400.0], index=DAYS))
        store.put_bars(con, "yfinance", "LVA", "us-etf", "1d", bars([48.0, 49.0, 50.0]))
        store.put_bars(con, "yfinance", "LVB", "us-etf", "1d", bars([45.0, 49.5, 49.0]))
        store.put_series(con, "fred", "total", "LVC", pd.Series([100.0, 101.0, 102.0], index=DAYS))
    store.reset()
    tickers.series.cache_clear()
    yield
    store.reset()
    tickers.series.cache_clear()


def test_prices_sit_at_the_level_of_the_latest_raw_close_so_tickers_compare(levels_db):
    a = symphony.prices(["LVA", "LVB", "LVC"])
    np.testing.assert_allclose(a["LVA"], [10_000 * 50 / 10_400, 10_200 * 50 / 10_400, 50], rtol=1e-15)
    assert a["LVB"].tolist() == [45, 49.5, 49] and a["LVC"].tolist() == [100, 101, 102]  # already there; no bars
    tree = root(if_(when("current-price", "LVA", "gt", "LVB", asset("LVA"), rhs_fn="current-price"), other(asset("LVB"))))
    assert Symphony(tree).weights(a)["LVA"].tolist() == [1, 0, 1]  # 48.1 > 45, 49.0 < 49.5, 50 > 49
