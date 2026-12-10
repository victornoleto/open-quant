import numpy as np
import pytest

import snapshot
from oq_tools.tactical.tactical import run






def test_loop_extend_continues_returns_in_circular_order():
    """LOOP projection: after the last session the 1st, 2nd… returns of the series come again."""
    from oq_tools.core.backtest import loop_extend

    v = np.array([100.0, 110.0, 99.0, 108.9])  # returns +10%, −10%, +10%
    out = loop_extend(v, 4)
    assert np.allclose(out[4:] / out[3:-1], [1.10, 0.90, 1.10, 1.10])
    assert loop_extend(v, 0) is v


def test_cagr_extend_keeps_the_real_factor_constant():
    """CAGR projection: the tail grows by the daily real factor of the whole series, inflation frozen at the end."""
    from oq_tools.core.backtest import cagr_extend

    v, infl = np.array([100.0, 110.0, 99.0, 121.0]), np.array([1.0, 1.0, 1.1, 1.1])
    out_v, out_i = cagr_extend(v, infl, 3)
    real = out_v / out_i
    g = (real[3] / real[0]) ** (1 / 3)
    assert len(out_v) == len(out_i) == 7 and np.allclose(out_i[4:], 1.1)
    assert np.allclose(real[4:] / real[3:-1], g)
    same = cagr_extend(v, infl, 0)
    assert same[0] is v and same[1] is infl


def test_ranked_unsupported_cases_raise():
    """Rebalancing bands in ranked allocations and the efficient frontier of OPTIMIZE raise a clear error."""
    body = snapshot.request("tactical/ranked_basic")
    banded = {**body, "allocations": [{**body["allocations"][0], "absolute_dev": 5}, body["allocations"][1]]}
    with pytest.raises(NotImplementedError, match="bands"):
        run(banded)
    opt = snapshot.request("tactical/optimize_cagr")
    with pytest.raises(NotImplementedError, match="efficient frontier"):
        run({**opt, "include_efficient_frontier": True})




# --- rules the stored strategies do not pin down (each kills mutants that survived the stored cases) ---------------

import pandas as pd  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core import backtest as bt  # noqa: E402
from oq_tools.tactical import tactical  # noqa: E402

needs_db = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (data/README.md)")


def _alloc(name, tickers, signals=(), nots=None, ops=()):
    return {"name": name, "signals": list(signals), "nots": nots or [False] * len(signals), "ops": list(ops),
            "tickers": [{"ticker": t, "percent": p} for t, p in tickers.items()]}


def _path(monkeypatch, prices: dict, sig: dict, allocs: list, **body) -> dict:
    """`tactical.path` over hand-made prices (business days from 2020-01-01) and signal states."""
    df = pd.DataFrame(prices, index=pd.bdate_range("2020-01-01", periods=len(next(iter(prices.values())))))
    monkeypatch.setattr(bt, "load_prices", lambda tickers, window=None: df[list(tickers)])
    monkeypatch.setattr(tactical, "signals", lambda b, index, ext=None: {k: np.array(v, float) for k, v in sig.items()})
    return tactical.path({"allocations": allocs, "start_date": "2020-01-01", "end_date": "2030-01-01", **body})


SWITCH = [_alloc("on", {"X": 100}, ["s"]), _alloc("off", {"Y": 100})]


def test_last_session_keeps_the_previous_decision(monkeypatch):
    up = {"X": [1, 1.1, 1.2, 1.3, 1.4], "Y": [1, 1, 1, 1, 1]}
    assert _path(monkeypatch, up, {"s": [1, 1, 1, 0, 1]}, SWITCH)["pick"].tolist() == [0, 0, 0, 1, 1]
    two = {k: v[:2] for k, v in up.items()}
    assert _path(monkeypatch, two, {"s": [1, 0]}, SWITCH)["pick"].tolist() == [0, 0]


def test_no_trading_cost_unless_asked(monkeypatch):
    p = _path(monkeypatch, {"X": [1, 1.1, 1.2, 1.3, 1.4], "Y": [1, 1.05, 1, 1.05, 1]}, {"s": [1, 0, 1, 0, 1]}, SWITCH)
    np.testing.assert_array_equal(p["strat"], p["gross"])


def test_fixed_weights_are_checked_without_kind_and_may_hold_zero(monkeypatch):
    prices, sig = {"X": [1, 1.1, 1.2], "Y": [1, 1, 1]}, {"s": [1, 1, 1]}
    for weights, ok in (({"X": 99.5, "Y": 0.5}, True), ({"X": 100, "Y": 0}, True), ({"X": 100.5}, False),
                        ({"X": 90}, False)):
        allocs = [_alloc("a", weights, ["s"]), _alloc("b", {"Y": 100})]
        if ok:
            _path(monkeypatch, prices, sig, allocs)
        else:
            with pytest.raises(ValueError, match=r"^allocation 'a': weights must be positive and add up to 100%"):
                _path(monkeypatch, prices, sig, allocs)


def test_only_backtest_mode_runs_here():
    with pytest.raises(NotImplementedError, match="^tactical: OPTIMIZE mode goes through tactical_optimize.resolve$"):
        tactical.path({"mode": "OPTIMIZE", "allocations": []})


def test_choose_needs_every_signal_and_reads_or_and_left_to_right():
    nan = np.nan
    sig = {"a": np.array([nan, 1, 1, 0, 0]), "b": np.array([1, nan, 0, 1, 0]), "c": np.array([1, 1, 1, 1, 1])}
    first = _alloc("x", {}, ["a", "b", "c"], ops=["OR", "AND"])  # (a OR b) AND c
    body = {"allocations": [first, _alloc("fallback", {})]}
    assert tactical.choose(body, sig, 5).tolist() == [-1, -1, 0, 0, 1]
    with pytest.raises(ValueError, match="allocation 'x' uses the signal 'a'"):
        tactical.choose(body, {"b": sig["b"], "c": sig["c"]}, 5)


def test_states_with_a_constant_left_side_and_hysteresis_both_ways():
    idx = pd.bdate_range("2020-01-01", periods=6)
    assert tactical._states(2.0, pd.Series([1.0, 3.0], index=idx[:2]), ">", None, idx[:2]).tolist() == [1, 0]
    up = pd.Series([100, 105, 109.95, 110.5, 95, 89], index=idx, dtype=float)
    assert tactical._states(up, 100.0, ">", 10, idx).tolist() == [0, 0, 0, 1, 1, 0]
    down = pd.Series([100, 95, 89, 105, 111, 100], index=idx, dtype=float)
    assert tactical._states(down, 100.0, "<", 10, idx).tolist() == [0, 0, 1, 1, 0, 0]


def test_signals_without_one_of_the_two_lists():
    idx = pd.bdate_range("2020-01-01", periods=3)
    plain = {"name": "p", "indicator_1": {"type": "Value", "value": 2}, "indicator_2": {"type": "Threshold", "value": 1},
             "comparison": ">"}
    derived = {"name": "d", "expr": {"left": {"type": "Value", "value": 2}, "op": "SUB",
                                     "right": {"type": "Value", "value": 1}}, "threshold": 0.5, "comparison": ">",
               "tolerance": 50}  # 1 against 0.5 ± 50%: inside the band, so the first day's plain state holds
    assert tactical.signals({"signals": [plain]}, idx)["p"].tolist() == [1, 1, 1]
    assert tactical.signals({"derived_signals": [derived]}, idx)["d"].tolist() == [1, 1, 1]
    with pytest.raises(NotImplementedError, match="^tactical: option trading_freq"):
        tactical.signals({"trading_freq": "Weekly"}, idx)
    for key, s in (("signals", plain), ("derived_signals", derived)):
        with pytest.raises(NotImplementedError, match=f"^tactical signal '{s['name']}': option tolerance_basis"):
            tactical.signals({key: [{**s, "tolerance_basis": "ABSOLUTE"}]}, idx)


def test_derived_signal_tolerance(monkeypatch):
    idx = pd.bdate_range("2020-01-01", periods=6)
    up = pd.Series([100, 105, 109.95, 110.5, 95, 89], index=idx, dtype=float)
    monkeypatch.setattr(tactical, "indicator", lambda c, ext=None: up)
    derived = {"name": "d", "expr": {"left": {"type": "Price"}}, "threshold": 100, "comparison": ">"}
    assert tactical.signals({"derived_signals": [{**derived, "tolerance": 10}]}, idx)["d"].tolist() == [0, 0, 0, 1, 1, 0]
    assert tactical.signals({"derived_signals": [derived]}, idx)["d"].tolist() == [0, 1, 1, 1, 0, 0]


def test_clean_and_real_names():
    assert tactical._clean(np.array([1.0, np.nan])) == [1.0, None]
    assert [tactical._real(t) for t in ("SPY", "SPYSIM", "SPYSIM?L=2")] == ["SPY", "SPY", "SPY"]


def test_nyse_holidays_as_observed():
    got = tactical._nyse_holidays(pd.Timestamp("2021-06-08"), pd.Timestamp("2023-12-31")).strftime("%Y-%m-%d").tolist()
    assert got == ["2021-07-05", "2021-09-06", "2021-11-25", "2021-12-24",  # no Juneteenth before 2022
                   "2022-01-01",  # New Year on a Saturday stays on the Saturday: not moved to Friday 2021-12-31
                   "2022-01-17", "2022-02-21", "2022-04-15", "2022-05-30", "2022-06-20", "2022-07-04", "2022-09-05",
                   "2022-11-24", "2022-12-26",
                   "2023-01-02", "2023-01-16", "2023-02-20", "2023-04-07", "2023-05-29", "2023-06-19", "2023-07-04",
                   "2023-09-04", "2023-11-23", "2023-12-25"]


def test_labels_of_every_indicator_kind():
    assert [tactical._label({"type": k, "ticker": "SPY"}) for k in ("Drawdown", "VIX", "VIX3M", "Threshold", "Value")] \
        == ["SPY Drawdown", "VIX", "VIX 3M", "Threshold", "Value"]


def test_extend_appends_the_future_returns_to_the_last_value():
    idx = pd.bdate_range("2020-01-01", periods=4)
    ext = {"base": idx[1], "returns": {"SPY": pd.Series([10.0, -10.0], index=idx[2:])}}
    out = tactical._extend(pd.Series([1.0, 2.0, 9.0, 9.0], index=idx), ext, "SPYSIM", False)
    np.testing.assert_allclose(out.to_numpy(), [1, 2, 2.2, 1.98])


def test_backtest_body_passes_the_request_settings():
    px = pd.DataFrame({"X": [1.0, 2.0]}, index=pd.bdate_range("2020-01-01", periods=2))
    ranked = {"name": "r", "kind": "RANKED", "tickers": []}
    p = {"px": px, "allocs": [_alloc("a", {"X": 100}), ranked], "window": ("2020-01-01", "2021-01-01")}
    got = tactical.backtest_body({"start_val": 5000, "adj_inflation": True, "rolling_window": 12,
                                  "benchmark_ticker": "QQQSIM"}, p)
    assert {k: got[k] for k in ("start_date", "start_val", "adj_inflation", "rolling_window", "target_currency",
                                "cashflow", "benchmark_ticker")} == {
        "start_date": "2020-01-01", "start_val": 5000, "adj_inflation": True, "rolling_window": 12,
        "target_currency": "USD", "cashflow": 0, "benchmark_ticker": "QQQSIM"}
    assert [b["rebalance_freq"] for b in got["backtests"]] == ["Daily", "None", "None"]
    defaults = tactical.backtest_body({}, p)
    assert (defaults["start_val"], defaults["adj_inflation"], defaults["rolling_window"],
            defaults["benchmark_ticker"]) == (10_000, False, 60, "SPYSIM")


@pytest.mark.parametrize("key", ["cashflow_legs", "one_time_cashflows", "cashflow"])
def test_any_cashflow_key_counts(key):
    assert tactical.has_cashflows({key: [1] if key != "cashflow" else 100})
    assert not tactical.has_cashflows({key: [] if key != "cashflow" else 0})


def test_signal_charts_default_lists_and_partial_display_order():
    idx = pd.bdate_range("2020-01-01", periods=2)
    v = lambda x: {"type": "Value", "value": x}  # noqa: E731
    body = {"signals": [{"name": n, "indicator_1": v(1), "indicator_2": v(2)} for n in ("a", "b", "c")],
            "signal_display_order": ["c"]}
    assert [c["name"] for c in tactical.signal_charts(body, idx)] == ["c", "a", "b"]
    derived = {"name": "d", "expr": {"name": "e", "left": v(1)}, "threshold": 0}
    assert [c["name"] for c in tactical.signal_charts({"derived_signals": [derived]}, idx)] == ["d"]


def test_attribution_skips_what_never_earned_without_dropping_the_rest(monkeypatch):
    allocs = [_alloc("never", {"X": 100}, ["s"]), _alloc("held", {"X": 0, "Y": 100})]
    p = _path(monkeypatch, {"X": [1, 1.1, 1.2, 1.3], "Y": [1, 1.01, 1.02, 1.03]}, {"s": [0, 0, 0, 0]}, allocs)
    a = tactical.attribution(p, 1.0, 0)
    assert [r["holding"] for r in a["symbol_rows"]] == ["Y"]
    twice = [{**allocs[1], "tickers": [{"ticker": "Y", "percent": 50}, {"ticker": "Y", "percent": 50}]}]
    p = _path(monkeypatch, {"Y": [1, 1.01, 1.02, 1.03]}, {}, twice)
    assert len(tactical.attribution(p, 1.0, 0)["allocation_rows"][0]["symbols"]) == 1  # a ticker listed twice: one row
    assert [r["allocation_name"] for r in a["allocation_rows"]] == ["held"]
    assert [s["holding"] for s in a["allocation_rows"][0]["symbols"]] == ["Y"]


@needs_db
def test_ranked_drift_charges_the_turnover_against_the_drifted_weights():
    body = {**snapshot.request("tactical/ranked_drift"), "trading_cost": 1.0, "include_turnover_taxes": True}
    p = tactical.path(body)
    r, g, d = np.nan_to_num(p["rets"]), p["gross"], 1
    drift = p["Wd"][d - 1, p["held"][d]] * (1 + r[d]) / (1 + g[d])
    turnover = np.abs(p["Wd"][d, p["pick"][d]] - drift).sum() / 2
    assert p["strat"][d] == pytest.approx((1 + g[d]) * (1 - 0.01 * turnover) - 1, rel=1e-12)


@needs_db
def test_price_scale_anchors_spy():
    day, close = tactical.PRICE_ANCHORS["SPY"]
    spy = tactical.ticker_series("SPY")
    assert tactical.price_scale("SPY", pd.Timestamp("2020-01-02")) == pytest.approx(close / spy.asof(pd.Timestamp(day)))


def _future(n_past: int = 3, n_future: int = 2):
    """The last sessions of SPYSIM in the database and the business days after them, with a what-if extension."""
    past = tactical.ticker_series("SPYSIM").index[-n_past:]
    future = pd.bdate_range(past[-1] + pd.Timedelta(days=1), periods=n_future)
    levels = pd.Series(2.0, index=future)
    return past.append(future), {"base": past[-1], "returns": {"SPY": pd.Series(1.0, index=future)},
                                 "levels": {"T10Y": levels, "VIX": levels, "VIX3M": levels}}


SPY, ZERO, VIX = {"type": "Price", "ticker": "SPYSIM"}, {"type": "Value", "value": 0}, {"type": "VIX"}


@needs_db
def test_what_if_extends_every_indicator_side():
    idx, ext = _future()
    body = {"signals": [{"name": "s", "indicator_1": ZERO, "indicator_2": SPY, "comparison": "<"},
                        {"name": "t", "indicator_1": ZERO, "indicator_2": {"type": "T10Y"}, "comparison": "<"}],
            "derived_signals": [{"name": "d", "expr": {"left": ZERO, "op": "SUB", "right": SPY}, "threshold": 0,
                                 "comparison": ">"}]}
    sig = tactical.signals(body, idx, ext)
    assert {k: v[-2:].tolist() for k, v in sig.items()} == {"s": [1, 1], "t": [1, 1], "d": [0, 0]}


@needs_db
def test_signal_charts_extend_scale_and_format():
    idx, ext = _future()
    body = {"signals": [{"name": "spy", "indicator_1": SPY, "indicator_2": SPY},
                        {"name": "vix", "indicator_1": VIX, "indicator_2": {"type": "Threshold", "value": 20}},
                        {"name": "val", "indicator_1": VIX, "indicator_2": {"type": "Value", "value": 20}},
                        {"name": "mix", "indicator_1": SPY, "indicator_2": VIX}],
            "derived_signals": [{"name": "r", "expr": {"name": "e", "left": VIX, "op": "DIV", "right": SPY},
                                 "threshold": 0},
                                {"name": "l", "expr": {"name": "e", "left": SPY, "op": "DIV", "right": VIX},
                                 "threshold": 0},
                                {"name": "p", "expr": {"name": "e", "left": SPY}, "threshold": 0}]}
    charts = {c["name"]: c for c in tactical.signal_charts(body, idx, ext)}
    assert [(charts[n]["left_format"], charts[n]["right_format"]) for n in charts] == [
        ("number", "number"), ("percent", "percent"), ("percent", "percent"), ("number", "percent"),
        ("percent", "percent"), ("percent", "percent"), ("number", "number")]
    left, right = charts["spy"]["chart"][1], charts["r"]["chart"][1]
    both = charts["spy"]["chart"][2]
    assert None not in left[-2:] + right[-2:] + both[-2:]  # the future sessions come from the extension
    scale = tactical.price_scale("SPYSIM", ext["base"])
    assert left[0] == pytest.approx(tactical.ticker_series("SPYSIM").asof(idx[0]) * scale)
    past = idx[:3]
    plain = tactical.signal_charts({"signals": body["signals"][:1]}, past)[0]["chart"][1]
    assert plain[0] == pytest.approx(tactical.ticker_series("SPYSIM").asof(past[0]) * tactical.price_scale("SPYSIM", past[-1]))


@needs_db
def test_what_if_seed_reads_any_list_and_modified_tickers():
    idx = tactical.ticker_series("SPYSIM").index[-5:]
    lev = {"type": "Price", "ticker": "SPYSIM?L=2"}
    only_derived = {"allocations": [], "derived_signals": [{"expr": {"left": lev}}]}
    seed = tactical.what_if_seed(only_derived, idx)
    sim = tactical.ticker_series("SPYSIM").pct_change().asof(idx[-1]) * 100
    assert seed["tickers"] == ["SPY"] and seed["baseline_ticker_returns"]["SPY"] == pytest.approx(sim)
    assert tactical.what_if_seed({"allocations": [], "signals": [{"indicator_1": lev, "indicator_2": ZERO}]},
                                 idx)["tickers"] == ["SPY"]


@needs_db
def test_what_if_seed_with_a_ranked_allocation_without_fallback():
    body = snapshot.request("tactical/ranked_basic")
    body["allocations"] = [{k: v for k, v in a.items() if k != "rank_fallback_ticker"} for a in body["allocations"]]
    idx = tactical.path(body)["px"].index
    assert tactical.what_if_seed(body, idx)["tickers"]


# --- realistic execution: `execution`, `min_change`, `tax_rate` through core.sim ---------------------------------------

import json  # noqa: E402

from oq_tools.core import market  # noqa: E402


def _mock(monkeypatch, prices: dict, sig: dict, opens: dict | None = None, start: str = "2020-01-01"):
    """Hand-made closes (business days from `start`), signal states and opens (`None`: the previous close)."""
    df = pd.DataFrame(prices, index=pd.bdate_range(start, periods=len(next(iter(prices.values())))))
    monkeypatch.setattr(bt, "load_prices", lambda tickers, window=None: df[list(tickers)])
    monkeypatch.setattr(tactical, "signals", lambda b, index, ext=None: {k: np.array(v, float) for k, v in sig.items()})
    monkeypatch.setattr(market, "open_ratio", lambda t: pd.Series(np.array(opens[t]) / np.array(prices[t]), df.index)
                        if opens else None)


def _sim(monkeypatch, prices, sig, allocs, opens=None, start="2020-01-01", **body):
    _mock(monkeypatch, prices, sig, opens, start)
    return tactical.simulate({"allocations": allocs, "start_date": start, "end_date": "2030-01-01", **body})


MIX = [_alloc("mix", {"X": 60, "Y": 40}, ["s"]), _alloc("y", {"Y": 100})]
FLAT = {"Y": [1.0] * 12}


def test_close_without_options_matches_the_vectorized_path(monkeypatch):
    prices = {"X": [100, 102, 99, 105, 110, 108], "Y": [50, 50.5, 51, 50.2, 50.8, 51.5]}
    sig = {"s": [1, 1, 0, 0, 1, 1]}
    body = {"execution": "close"}
    res = _sim(monkeypatch, prices, sig, MIX, **body)
    classic = _path(monkeypatch, prices, sig, MIX, **body)  # `close` stays on the vectorized path
    assert res.net.equity.to_numpy() == pytest.approx(classic["value"].to_numpy(), rel=1e-9)


def test_next_open_buys_at_the_open_of_the_next_session(monkeypatch):
    prices = {"X": [100, 110, 121, 121], "Y": [1, 1, 1, 1]}
    opens = {"X": [100, 105, 115, 121], "Y": [1, 1, 1, 1]}
    res = _sim(monkeypatch, prices, {"s": [0, 1, 1, 1]}, SWITCH, opens, execution="next_open")
    # day 1 decides X; the order fills at the open of day 2 (115) and earns 121/115 by that close
    assert res.net.equity.tolist() == pytest.approx([10_000, 10_000, 10_000 * 121 / 115, 10_000 * 121 / 115])
    buy = res.net.ledger.query("ticker == 'X' and side == 'BUY'").iloc[0]
    assert buy.price == 115 and buy.date == pd.bdate_range("2020-01-01", periods=4)[2]


def test_min_change_does_not_trade_below_the_limit(monkeypatch):
    prices = {"X": [100, 101, 102, 103, 104, 105], "Y": [1.0] * 6}
    allocs = [_alloc("a", {"X": 60, "Y": 40}, ["s"]), _alloc("b", {"X": 62, "Y": 38})]
    sig = {"s": [1, 0, 1, 0, 1, 0]}  # the target flips by 2 p.p. every session
    still = _sim(monkeypatch, prices, sig, allocs, min_change=5)
    assert still.net.trade_days == 1  # only the first entry
    assert still.net.weights["X"].iloc[-1] > 0.60  # no rebalance: X drifted up
    assert _sim(monkeypatch, prices, sig, allocs, min_change=1).net.trade_days == 5  # the last session keeps the decision of the one before


def test_tax_rate_charges_only_the_realized_gain(monkeypatch):
    start = "2020-12-28"  # 4 sessions in 2020, then 2021
    sold = _sim(monkeypatch, {"X": [100, 100, 120, 120, 120, 120], "Y": [1.0] * 6}, {"s": [1, 1, 0, 0, 0, 0]}, SWITCH,
                start=start, execution="close", tax_rate=15)
    y2020 = sold.net.taxes.set_index("year").loc[2020]
    assert (y2020.realized, y2020.tax, y2020.pending) == (pytest.approx(2000), pytest.approx(300), False)
    gap = (sold.gross.equity - sold.net.equity).to_numpy()  # 300 is paid on the first session of 2021
    assert gap[:4] == pytest.approx([0] * 4) and gap[4:] == pytest.approx([300] * 2)
    held = _sim(monkeypatch, {"X": [100, 110, 120, 120, 120, 120], "Y": [1.0] * 6}, {"s": [1] * 6}, SWITCH, start=start,
                tax_rate=15)
    assert held.net.taxes.tax.sum() == 0  # the gain is not realized
    assert held.net.liquidation_after_tax == pytest.approx(12_000 - 0.15 * 2000)


def test_tax_loss_carry_forward(monkeypatch):
    prices = {"X": [100, 100, 80, 80, 80, 80, 100, 100, 100], "Y": [1.0] * 9}
    sig = {"s": [1, 1, 0, 0, 1, 1, 1, 0, 0]}  # loses 2,000 in 2020, gains 2,000 in 2021
    def liq(**kw):
        return _sim(monkeypatch, prices, sig, SWITCH, start="2020-12-28", tax_rate=15, **kw).net.liquidation_after_tax
    assert liq() == pytest.approx(10_000 - 300)
    assert liq(tax_carry_loss=True) == pytest.approx(10_000)


@pytest.mark.parametrize("body, match", [({"execution": "open"}, "execution must be one of"),
                                         ({"min_change": 100}, "min_change"), ({"tax_rate": -1}, "tax_rate"),
                                         ({"tax_rate": 15, "include_turnover_taxes": True, "trading_cost": 1},
                                          "every order")])
def test_realistic_options_are_validated(monkeypatch, body, match):
    with pytest.raises(ValueError, match=match):
        _sim(monkeypatch, {"X": [1.0, 1.1], "Y": [1.0, 1.0]}, {"s": [1, 1]}, SWITCH, **body)


def test_other_consumers_of_the_path_reject_the_options(monkeypatch):
    up = {"X": [1, 1.1, 1.2], "Y": [1, 1, 1]}
    for body in ({"execution": "next_open"}, {"min_change": 0}, {"tax_rate": 15}, {"tax_carry_loss": True}):
        with pytest.raises(NotImplementedError, match="not supported"):
            _path(monkeypatch, up, {"s": [1, 1, 1]}, SWITCH, **body)
    assert _path(monkeypatch, up, {"s": [1, 1, 1]}, SWITCH, execution="close", tax_rate=0)["pick"].tolist() == [0, 0, 0]


def _body() -> dict:
    return snapshot.request("tactical/sma_no_tolerance")


REALISTIC = {"execution": "next_open", "min_change": 5, "tax_rate": 15, "tax_carry_loss": True, "trading_cost": 0.1}


@needs_db
def test_close_is_the_classic_response_and_the_options_add_the_simulator_blocks():
    body = _body()
    dump = lambda r: json.dumps(r, sort_keys=True, default=str)  # noqa: E731  (NaN-safe comparison)
    classic = run(body)
    assert dump(run({**body, "execution": "close"})) == dump(classic)
    assert "taxes" not in classic and classic["attribution"]["adjustment_rows"] == []
    out = run({**body, **REALISTIC})
    res = tactical.simulate({**body, **REALISTIC})
    for key in ("taxes", "liquidation_value", "cagr_liquidated", "trade_days_per_year"):
        assert key in out
    assert out["liquidation_value"] == pytest.approx(res.net.liquidation_after_tax)
    assert out["trade_days_per_year"] > 0 and [t["year"] for t in out["taxes"]] == res.net.taxes.year.tolist()
    strategy = out["charts"]["history"][-1]  # dates, then one series per backtest: the strategy comes last
    assert strategy[-1] == pytest.approx(body.get("start_val", 10_000) * res.net.equity.iloc[-1] / res.net.equity.iloc[0])
    assert [r["key"] for r in out["attribution"]["adjustment_rows"]] == ["adjustment:execution"]


@needs_db
def test_ranked_allocations_are_not_simulated():
    body = snapshot.request("tactical/ranked_basic")
    with pytest.raises(NotImplementedError, match="ranked"):
        run({**body, "execution": "next_open"})
    opt = snapshot.request("tactical/optimize_cagr")
    with pytest.raises(NotImplementedError, match="not supported"):
        run({**opt, "tax_rate": 15})


def test_simulate_forwards_the_simulator_options(monkeypatch):
    prices = {"X": [100.0, 100.0, 100.0, 100.0], "Y": [1.0] * 4}
    _mock(monkeypatch, prices, {"s": [1, 1, 1, 1]}, None, "2020-12-28")
    body = {"allocations": SWITCH, "start_date": "2020-12-28", "end_date": "2030-01-01", "execution": "close"}
    plain = tactical.simulate(body)
    opt = tactical.simulate(body, commission={"min": 1.0}, whole_shares=True)
    assert plain.net.commissions == 0 and opt.net.commissions == 1.0 and opt.net.ledger.qty.tolist() == [99]
    fx = pd.Series([5.0, 6.0, 6.0, 6.0], index=pd.bdate_range("2020-12-28", periods=4))
    assert tactical.simulate({**body, "tax_rate": 15}, fx=fx).net.liquidation_after_tax == pytest.approx(
        10_000 - 0.15 * 10_000 * (6.0 / 5.0 - 1) * 5.0 / 6.0)


# --- EMA indicator and end-of-window liquidation (study trend-sleeve/009) ---------------------------------------------

def test_ema_indicator_is_the_signals_ema_with_label_and_price_scale(monkeypatch):
    from oq_tools.signals import trend

    closes = pd.Series([100.0, 102.0, 101.0, 105.0, 107.0], index=pd.bdate_range("2020-01-01", periods=5))
    monkeypatch.setattr(tactical, "ticker_series", lambda t: closes)
    c = {"type": "EMA", "ticker": "X", "lookback": 3}
    out = tactical.indicator(c)
    assert out.equals(trend.ema(closes, 3)) and out.iloc[:2].isna().all() and out.iloc[2:].notna().all()
    assert tactical.indicator({**c, "delay": 1}).equals(trend.ema(closes, 3).shift(1))
    assert tactical._label(c) == "X 3D EMA" and tactical._label({**c, "delay": 1}) == "X 3D EMA (lag 1D)"
    monkeypatch.setattr(tactical, "price_scale", lambda t, end: 2.0)
    assert tactical._series(c, closes.index)[2:] == pytest.approx(2.0 * trend.ema(closes, 3).to_numpy()[2:])


def test_ema_band_signal_runs_through_the_simulator(monkeypatch):
    closes = pd.Series([100.0, 101, 102, 103, 90, 80, 85, 95, 110, 120], index=pd.bdate_range("2020-01-01", periods=10))
    monkeypatch.setattr(tactical, "ticker_series", lambda t: closes if t == "S" else pd.Series(1.0, closes.index))
    monkeypatch.setattr(bt, "load_prices", lambda tickers, window=None: pd.DataFrame(
        {t: closes if t == "S" else pd.Series(1.0, closes.index) for t in tickers}))
    body = {"allocations": [_alloc("on", {"S": 100}, ["s"]), _alloc("off", {"Y": 100})], "start_date": "2020-01-01",
            "end_date": "2030-01-01", "signals": [{"name": "s", "comparison": ">", "tolerance": None,
                                                   "indicator_1": {"type": "Price", "ticker": "S"},
                                                   "indicator_2": {"type": "EMA", "ticker": "S", "lookback": 3}}]}
    got = tactical.signals(body, closes.index)["s"]
    ema = closes.ewm(span=3, adjust=False).mean()
    expect = np.where(np.arange(10) < 2, np.nan, (closes > ema).astype(float))
    assert np.array_equal(got, expect, equal_nan=True)


def _liquidation_body(**kw):
    return {"allocations": SWITCH, "start_date": "2020-01-01", "end_date": "2030-01-01", "trading_cost": 0,
            "short_term_tax_rate": 24, "long_term_tax_rate": 15, "tax_lot_method": "FIFO", **kw}


def test_liquidate_at_end_sells_the_open_lots_on_the_last_session(monkeypatch):
    from oq_tools.tactical import turnover_tax

    _mock(monkeypatch, {"X": [100.0, 100, 120, 120], "Y": [1.0] * 4}, {"s": [1, 1, 1, 1]})
    plain = turnover_tax.tactical_report(_liquidation_body())
    assert plain["turnover_taxes"]["summary"]["estimated_tax"] == 0  # a held position realizes nothing
    out = turnover_tax.tactical_report(_liquidation_body(liquidate_at_end=True))["turnover_taxes"]
    sale = out["events"][0]
    assert (sale["event_type"], sale["date"], sale["term"]) == ("liquidation", "2020-01-06", "short_term")
    assert sale["realized_gain"] == pytest.approx(2000) and out["summary"]["estimated_tax"] == pytest.approx(480)
    assert out["unrealized_summary"]["lot_count"] == 0
    assert out["after_tax_overlay"]["after_tax_ending_value"] == pytest.approx(12_000 - 480)


def test_liquidation_uses_the_long_term_rate_and_offsets_a_loss(monkeypatch):
    from oq_tools.tactical import turnover_tax

    long_run = {"X": [100.0] + [100.0] * 400 + [150.0], "Y": [1.0] * 402}
    _mock(monkeypatch, long_run, {"s": [1] * 402})
    out = turnover_tax.tactical_report(_liquidation_body(liquidate_at_end=True))["turnover_taxes"]
    assert out["events"][0]["term"] == "long_term" and out["summary"]["estimated_tax"] == pytest.approx(0.15 * 5000)
    # a loss realized by the switch in the same year offsets the gain of the liquidation
    _mock(monkeypatch, {"X": [100.0, 80, 80, 120, 150], "Y": [1.0] * 5}, {"s": [1, 0, 0, 1, 1]})
    mixed = turnover_tax.tactical_report(_liquidation_body(liquidate_at_end=True))["turnover_taxes"]["summary"]
    assert mixed["short_term_loss"] == pytest.approx(-2000) and mixed["short_term_gain"] == pytest.approx(2000)
    assert mixed["estimated_tax"] == 0


@needs_db
@pytest.mark.parametrize("case", ["turnover_tax_tactical/taxes_fifo", "turnover_tax_tactical/multi_asset"])
def test_liquidate_at_end_off_leaves_the_report_unchanged(case):
    from oq_tools.tactical import turnover_tax

    body = snapshot.request(case)
    dump = lambda r: json.dumps(r, sort_keys=True, default=str)  # noqa: E731
    assert dump(turnover_tax.tactical_report({**body, "liquidate_at_end": False})) == dump(turnover_tax.tactical_report(body))
    assert dump(turnover_tax.tactical_report({**body, "liquidate_at_end": True})) != dump(turnover_tax.tactical_report(body))
