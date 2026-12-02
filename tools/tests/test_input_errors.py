"""Invalid or unsupported inputs must fail with a clear error, and degenerate ones must return the documented empty
result, never a number computed from garbage. One section per tool; bodies start from a stored request."""

import math

import numpy as np
import pandas as pd
import pytest

import snapshot
from open_quant_tools.features import factor_regression, lumpsum_dca


def _body(name: str) -> dict:
    return snapshot.request(name)


def _raises(run, body: dict, cases: list[tuple[dict, type, str]]) -> None:
    for change, error, match in cases:
        with pytest.raises(error, match=match):
            run({**body, **change})


# --- Lump Sum vs DCA ---

def test_lumpsum_dca_inputs():
    body = _body("lumpsum_dca/spy_count10_12m")
    _raises(lumpsum_dca.run, body, [
        ({"dca_cadence": "Monthly"}, NotImplementedError, "Daily and Contribution Count"),
        ({"adj_inflation": True}, NotImplementedError, "adj_inflation"),
        ({"target_currency": "EUR"}, NotImplementedError, "USD"),
        ({"dca_num_contributions": None}, ValueError, "dca_num_contributions"),
        ({"money_on_side": "OTHER_ASSET", "money_on_side_ticker": ""}, ValueError, "money_on_side_ticker"),
    ])
    with pytest.raises(ValueError, match=">= 1"):
        lumpsum_dca.contribution_offsets(21, 0)
    assert lumpsum_dca.contribution_offsets(21, 1).tolist() == [0]


def test_lumpsum_dca_window_longer_than_the_history_has_no_scenarios():
    empty = lumpsum_dca.scenarios(np.array([1.0, 1.1, 1.2]), 10, 10000)
    assert set(empty) == set(lumpsum_dca.STAT_KEYS) and all(len(v) == 0 for v in empty.values())
    assert lumpsum_dca._summary(np.array([]), 0) == {}


# --- Factor Regression ---

def test_factor_regression_inputs():
    body = _body("factor_regression/custom_daily")
    custom = body["custom_factors"]
    _raises(factor_regression.run, body, [
        ({"frequency": "WEEKLY"}, ValueError, "frequency"),
        ({"rf_source": "X"}, NotImplementedError, "rf_source"),
        ({"preset_factors": ["X"]}, NotImplementedError, "factor"),
        ({"target_currency": "EUR"}, NotImplementedError, "USD"),
        ({"custom_factors": [{**custom[0], "mode": "X"}]}, ValueError, "mode"),
        ({"start_date": "2090-01-01", "end_date": "2090-12-31"}, ValueError, "no data in the window"),
    ])


def test_incomplete_beta_and_gamma_at_the_ends_of_the_domain():
    assert factor_regression.betainc(2, 3, 0) == 0.0 and factor_regression.betainc(2, 3, 1) == 1.0
    assert factor_regression.betainc(2, 3, 0.5) == pytest.approx(0.6875)  # I_0.5(2, 3) = 11/16
    assert factor_regression._gammaq(2, 0) == 1.0
    assert factor_regression._gammaq(1, 2.5) == pytest.approx(math.exp(-2.5))  # Q(1, x) = e^-x


def test_factor_regression_daily_sample_and_limiting_ticker():
    body = _body("factor_regression/ff3_monthly")
    monthly, daily = factor_regression.run(body), factor_regression.run({**body, "frequency": "DAILY"})
    assert daily["n_obs"] > 20 * monthly["n_obs"] and daily["effective_end_date"] == monthly["effective_end_date"]
    assert monthly["limiting_ticker"] == ""
    early = factor_regression.run({**body, "start_date": "1900-01-01"})
    assert early["limiting_ticker"] == "VBRSIM" and early["n_obs"] > monthly["n_obs"]


def test_last_period_is_complete_only_when_the_window_reaches_its_last_business_day():
    import pandas as pd

    full = pd.bdate_range("2024-01-01", "2024-03-29")
    assert factor_regression._end_complete(full, full, "MONTHLY")  # Mar 29 is the last business day of the month
    assert not factor_regression._end_complete(full[:-3], full[:-3], "MONTHLY")
    assert factor_regression._end_complete(full[:-3], full, "MONTHLY") is False  # later sessions in the same month
    assert factor_regression._end_complete(full[:20], full, "MONTHLY") is False
    assert factor_regression._end_complete(full[:23], full, "MONTHLY")  # January complete, February follows
    assert factor_regression._end_complete(full[:5], full, "DAILY")


# --- Research Charts ---

def _measures(body: dict, index: int, **change) -> dict:
    ms = list(body["measures"])
    ms[index] = {**ms[index], **change}
    return {**body, "measures": ms}


def test_research_charts_inputs():
    from open_quant_tools.features import research_charts as rc

    rel = _body("research_charts/relationship")
    _raises(rc.run, rel, [({"observation": "x"}, ValueError, "observation"),
                          ({"summaries": {**rel["summaries"], "fit": "x"}}, ValueError, "fit")])
    for change, match in [({"source": "x"}, "source"), ({"window_unit": "weeks"}, "window_unit"),
                          ({"metric": "x"}, "metric")]:
        with pytest.raises(ValueError, match=match):
            rc.run(_measures(rel, 0, **change))
    derived = _body("research_charts/derived_spread")
    with pytest.raises(ValueError, match="derived"):
        rc.run(_measures(derived, 2, metric="x"))


def test_research_charts_missing_values_carry_a_reason():
    from open_quant_tools.features import research_charts as rc

    derived = _body("research_charts/derived_spread")
    # 30-year trailing window: no history, so the derived measure built on it has no input either
    out = rc.run(_measures(derived, 0, window=30, window_unit="years"))
    row = out["observations"][0]
    assert row["values"]["growth"] is None and row["values"]["spread"] is None and row["values"]["value"] is not None
    assert out["summaries"]["growth"] == {"count": 0, "mean": None}
    # session windows that run past either end of the series
    rel = _body("research_charts/relationship")
    far = rc.run(_measures(rel, 0, window=100000, window_unit="sessions"))
    assert all(r["values"]["equities"] is None for r in far["observations"])
    # a fit over a measure that never has a value is empty, not an error
    no_x = rc.run({**_measures(rel, 0, window=100000, window_unit="sessions"),
                   "summaries": {**rel["summaries"], "fit": "poly"}})
    assert no_x["fit"] == [] and no_x["coefficients"] == []


def test_research_charts_window_before_a_ticker_exists():
    from open_quant_tools.features import research_charts as rc

    rel = _body("research_charts/relationship")
    early = rc.run({**rel, "start_date": "1995-01-01", "end_date": "2003-12-31"})
    assert early["limiting_ticker"] == "TLT"
    first = early["observations"][0]
    assert first["values"]["equities"] is not None and first["values"]["bonds"] is None  # TLT starts in 2002
    assert early["observations"][-1]["values"]["bonds"] is not None


def test_research_charts_event_cooldown():
    from open_quant_tools.features import research_charts as rc

    crossing = _body("research_charts/vix_crossing")
    free = rc.run({**crossing, "event": {**crossing["event"], "cooldown": 0}})
    spaced = rc.run({**crossing, "event": {**crossing["event"], "cooldown": 60}})
    assert len(free["observations"]) > len(spaced["observations"]) > 1
    assert spaced["exclusions"]["cooldown crossings"] == len(free["observations"]) - len(spaced["observations"])


def test_research_charts_statistics_and_universe():
    from open_quant_tools.features import research_charts as rc

    assert rc._stat(np.array([]), "ARITH") is None and rc._stat(np.array([1.0, 3.0, 20.0]), "MEDIAN") == 3.0
    assert rc._stat(np.array([10.0, -10.0]), "GEOM") == pytest.approx((math.sqrt(1.1 * 0.9) - 1) * 100)
    assert rc._blank("x") == {"start_date": "", "end_date": "", "note": "x"}
    vix_only = {"universe": [], "measures": [{"id": "v", "source": "vix", "metric": "level"}]}
    assert len(rc._universe_index(vix_only)) > 1000  # no market ticker: the VIX calendar
    assert rc._period_ends(rc._universe_index(vix_only), "Daily", 0).equals(rc._universe_index(vix_only))


# --- Tactical ---

def test_tactical_inputs():
    from open_quant_tools.features import tactical, tactical_ranked

    body = _body("tactical/sma_tolerance")
    macd = {**body, "signals": [{**body["signals"][0], "indicator_1": {**body["signals"][0]["indicator_1"], "type": "MACD"}}]
            + body["signals"][1:]}
    with pytest.raises(NotImplementedError, match="MACD"):
        tactical.run(macd)
    with pytest.raises(NotImplementedError, match="OPTIMIZE"):
        tactical.path({**body, "mode": "OPTIMIZE"})
    ranked = _body("tactical/ranked_threshold")
    with_ranked = lambda **change: {**ranked, "allocations": [{**ranked["allocations"][0], **change}] + ranked["allocations"][1:]}
    with pytest.raises(NotImplementedError, match="metric"):
        tactical.run(with_ranked(rank_metric="X"))
    with pytest.raises(NotImplementedError, match="rebalance_freq"):
        tactical.run(with_ranked(rebalance_freq="Monthly", tickers=[{"ticker": "SHYSIM", "percent": 10}]))
    assert tactical.price_scale("SPYSIM?L=2", pd.Timestamp("2020-01-02")) == 1.0  # modified tickers have no price anchor
    assert tactical.price_scale("NOANCHORSIM", pd.Timestamp("2020-01-02")) == 1.0
    assert tactical_ranked._rank_weights("SCORE_TILT", np.array([2.0, 2.0, 2.0]), {"rank_score_tilt": 3}).tolist() == [1 / 3] * 3


def test_tactical_tolerance_state_skips_days_without_a_signal():
    from open_quant_tools.features import tactical

    index = pd.bdate_range("2024-01-01", periods=6)
    left = pd.Series([np.nan, 100.0, 104.0, 106.0, 97.0, 94.0], index=index)
    states = tactical._states(left, 100.0, ">", 5.0, index)
    # hysteresis of 5%: on only above 105, off only below 95
    assert np.isnan(states[0]) and states[1:].tolist() == [0.0, 0.0, 1.0, 1.0, 0.0]


def test_tactical_signal_charts_follow_the_display_order():
    from open_quant_tools.features import tactical

    body = _body("tactical/window_1990")
    names = [c["name"] for c in tactical.run(body)["signal_charts"]]
    assert len(names) >= 2
    reordered = tactical.run({**body, "signal_display_order": names[::-1]})["signal_charts"]
    assert [c["name"] for c in reordered] == names[::-1]


def test_ranked_selection_edges():
    from open_quant_tools.features import tactical_ranked as rk

    a = {**_body("tactical/ranked_threshold")["allocations"][0], "rank_threshold_comparison": None}
    pairs = [r for r, _ in rk.pairs(a)]
    day = pd.Timestamp("2020-01-02")
    nothing = {t: np.nan for t in pairs}
    assert rk.evaluate(a, day, nothing, None, {}) == {a["rank_fallback_ticker"]: 1.0}  # nothing ranked: all in the fallback
    assert rk.evaluate({**a, "rank_fallback_ticker": None}, day, nothing, None, {}) == {}
    # FILL_EMPTY_SLOTS without a fallback: the slot of a ticker below the threshold stays empty
    scores = dict(zip(pairs, [5.0, 4.0, -1.0, -2.0]))
    fill = {**a, "rank_threshold_comparison": ">", "rank_threshold_value": 0, "rank_threshold_reference_ticker": None,
            "rank_threshold_fallback_mode": "FILL_EMPTY_SLOTS", "rank_fallback_ticker": None, "rank_weighting": "EQUAL"}
    out = rk.evaluate(fill, day, scores, None, {})
    assert set(out) == set(pairs[:2]) and sum(out.values()) == pytest.approx(2 / 3)
    single = _body("tactical/ranked_risk_parity")
    one = {**single, "allocations": [{**single["allocations"][0], "rank_top_n": 1}] + single["allocations"][1:]}
    from open_quant_tools.features import tactical

    assert tactical.run(one)["stats"][0]["cagr"] is not None  # one asset under risk parity is simply 100%


# --- Signals ---

def test_signal_inputs():
    from open_quant_tools.features import multi_tree, signal

    body = _body("signal/daily_1990")
    sig, fwd = body["signals"][0], body["forwards"][0]
    with pytest.raises(NotImplementedError, match="MACD"):
        signal.run({**body, "signals": [{**sig, "left": {**sig["left"], "type": "MACD"}}]})
    with pytest.raises(NotImplementedError, match="SHARPE"):
        signal.run({**body, "forwards": [{**fwd, "metric": "SHARPE"}]})
    with pytest.raises(NotImplementedError, match="X"):
        signal.edges(np.array([1.0, 2.0]), "X", 2)
    assert signal.component({"type": "Value", "value": 3}) is None
    lagged = signal.component({"type": "Price", "ticker": "SPYSIM", "delay": 2})
    plain = signal.component({"type": "Price", "ticker": "SPYSIM"})
    assert lagged.iloc[2] == plain.iloc[0] and np.isnan(lagged.iloc[1])
    tree = _body("multi_tree/mae_arith")
    _raises(multi_tree.run, tree, [({"criterion": "X"}, NotImplementedError, "criterion"),
                                   ({"averaging_mode": "X"}, NotImplementedError, "averaging_mode")])
    assert multi_tree._cost(np.array([]), "MSE") == 0.0


def test_tree_stops_growing_when_no_leaf_can_be_split():
    from open_quant_tools.features import multi_tree

    tree = _body("multi_tree/mae_arith")
    capped = multi_tree.run({**tree, "max_leaves": 4})
    greedy = multi_tree.run({**tree, "max_leaves": 10000, "min_leaf_pct": 40})  # 40% per leaf: at most 2 leaves
    count = lambda out: sum(1 for n in out["nodes"] if n.get("is_leaf", n.get("leaf")))
    assert count(greedy) <= 2 < count(capped) <= 4


# --- Tickers ---

def test_ticker_modifier_errors():
    from open_quant_tools.features import tickers

    with pytest.raises(NotImplementedError, match="bond"):
        tickers.series("B!Y=DGS10&M=10&ZZ=1")
    with pytest.raises(ValueError, match="SY/EY"):
        tickers.series("B!Y=DGS10&M=10&SY=3")
    with pytest.raises(NotImplementedError, match="ZZ"):
        tickers.series("SPYSIM?ZZ=1")
    with pytest.raises(NotImplementedError, match="random modifier"):
        tickers.series("SPYSIM?UC=1")
    assert tickers.parse("QQQ?FROM=2015-01-01&PRIOR=(SPY?L=2)") == ("QQQ", {"FROM": "2015-01-01", "PRIOR": "SPY?L=2"})
    assert tickers.parse("QQQ?L=2&junk") == ("QQQ", {"L": "2"})  # a fragment without '=' is dropped
    assert tickers.parse("QQQ?PRIOR=((SPY?L=2))") == ("QQQ", {"PRIOR": "(SPY?L=2)"})


# --- Chart ---

def test_chart_inputs():
    from open_quant_tools.features import chart

    body = {"symbol": "SCHD", "interval": "1d", "adjustment": "split"}
    bars = [{"time": "2024-01-02", "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10}]
    none = {"splits": [], "dividends": []}
    _raises(lambda b: chart.run(b, bars, none), body, [({"interval": "3h"}, ValueError, "interval"),
                                                    ({"adjustment": "x"}, ValueError, "adjustment"),
                                                    ({"interval": "1mo"}, NotImplementedError, "1d and 1w")])
    with pytest.raises(ValueError, match="adjustment"):
        chart.adjust(bars, none, "x")
    with pytest.raises(NotImplementedError, match="native"):
        chart.adjust(bars, none, "native")
    weekly = chart.run({**body, "interval": "1w"}, bars, none)
    assert weekly["bars"][0]["time"] == "2024-01-01" and "adjustment_anchor" not in weekly and "opens_at" not in weekly["bars"][0]
    assert chart.run(body, [], none)["next_end_date"] is None


def test_tactical_window_with_a_single_session_keeps_its_only_decision():
    from open_quant_tools.features import tactical

    body = {**_body("tactical/sma_no_tolerance"), "start_date": ""}
    first_day = tactical.path(body)["px"].index[0]  # first session with every signal available
    one = tactical.path({**body, "end_date": first_day.strftime("%Y-%m-%d")})
    assert len(one["px"]) == 1 and one["pick"][0] >= 0


def test_tree_reports_the_mean_of_metrics_that_are_not_returns():
    from open_quant_tools.features import multi_tree

    tree = _body("multi_tree/mae_arith")
    root = multi_tree.run({**tree, "forwards": [{**tree["forwards"][0], "metric": "WIN_RATE"}]})["nodes"][0]
    assert 0 < root["fwd_train_means"][0] < 100 and root["fwd_train_cagr"] == [None]
