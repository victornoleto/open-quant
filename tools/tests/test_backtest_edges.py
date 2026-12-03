"""Backtester branches the stored cases do not reach: one-time percentage cashflows, a withdrawal order that runs out of
the listed tickers, glidepath validation and windows without rate history."""

import numpy as np
import pandas as pd
import pytest

import snapshot
from oq_data import store
from oq_tools.core import backtest as bt

needs_db = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (data/README.md)")


def _body(name: str) -> dict:
    return snapshot.request(f"backtest/{name}")


def _history(res: dict, j: int = 0) -> np.ndarray:
    return np.array(res["charts"]["history"][1 + j], dtype=float)


def test_one_time_percentage_cashflow_and_dates_outside_the_window():
    body = {**_body("cashflow_extras"), "cashflow": 0}
    none = bt.run({**body, "one_time_cashflows": []})
    outside = bt.run({**body, "one_time_cashflows": [{"date": "1990-01-01", "amount": 5000},
                                                     {"date": "2090-01-01", "amount": 5000}]})
    assert np.array_equal(_history(outside), _history(none))  # before the base day or after the end: ignored
    pct = bt.run({**body, "one_time_cashflows": [{"date": "2012-06-15", "amount": 10, "cashflow_type": "PERCENT"}]})
    dates = pd.to_datetime(pct["charts"]["history"][0], unit="s")
    i = int(dates.searchsorted(pd.Timestamp("2012-06-15")))
    # the same market return on that day, plus 10% of the balance
    assert _history(pct)[i] / _history(pct)[i - 1] == pytest.approx(1.1 * _history(none)[i] / _history(none)[i - 1], rel=1e-4)


def test_withdrawal_order_falls_back_to_current_weights_when_the_listed_tickers_run_out():
    alloc = {"withdrawals": "TICKER_ORDER", "ticker_order": ["GLD"]}
    hold = np.array([100.0, 300.0, 20.0])  # SPY, TLT, GLD
    out = bt.apply_cashflow(hold, -70.0, hold / hold.sum(), ["SPY", "TLT", "GLD"], alloc)
    assert np.allclose(out, [87.5, 262.5, 0.0])  # GLD covers 20; the other 50 come out of the rest pro rata
    enough = bt.apply_cashflow(hold, -15.0, hold / hold.sum(), ["SPY", "TLT", "GLD"], alloc)
    assert np.allclose(enough, [100.0, 300.0, 5.0])
    # end to end: once GLD (10% of 500k) is gone, the monthly withdrawal keeps being paid
    body = _body("withdrawal_order")
    res = bt.run({**body, "end_date": "2012-01-01", "cashflow": -5000,
                  "backtests": [{**body["backtests"][0], "cashflow_allocation": alloc}]})
    assert (_history(res) > 0).all()
    paid = [e for e in res["cashflow_events"][0] if e] if isinstance(res["cashflow_events"][0], list) else []
    assert len(paid) >= 40


def test_glidepath_validation():
    body = _body("glidepath")
    glide = body["backtests"][2]["glide"]
    with_glide = lambda g, ports=body["backtests"][:2]: {**body, "backtests": [*ports, {"glide": g}]}
    with pytest.raises(ValueError, match="2 anchors"):
        bt.run(with_glide({**glide, "anchors": glide["anchors"][:1]}))
    late_first = [glide["anchors"][0], {"date": "2010-01-04", "weights": [50, 50]},
                  {"date": "2005-01-03", "weights": [40, 60]}, glide["anchors"][-1]]
    with pytest.raises(ValueError, match="out of order"):
        bt.run(with_glide({**glide, "anchors": late_first}))
    dragged = [body["backtests"][0], {**body["backtests"][1], "drag": 1}]
    with pytest.raises(NotImplementedError, match="different returns"):
        bt.run(with_glide(glide, dragged))


def test_glidepath_ignores_zero_weight_tickers_of_a_source():
    body = _body("glidepath")
    extra = [body["backtests"][0], {**body["backtests"][1], "allocation": {"IEFSIM": 60, "CASHX": 40, "GLDSIM": 0}}]
    base = bt.run(body)
    res = bt.run({**body, "backtests": [*extra, body["backtests"][2]]})
    assert np.array_equal(_history(res, 2), _history(base, 2))
    assert "GLDSIM" not in bt.glide_port(extra, body["backtests"][2])["allocation"]


def test_interest_rates_before_the_treasury_series_start():
    old = bt.interest_rates(pd.bdate_range("1950-01-02", "1950-03-01"))
    assert old == {"interest_rate_series": [], "treasury_yield_start": None, "treasury_yield_end": None,
                   "treasury_yield_avg": None}


def test_withdrawal_surface_skips_horizons_longer_than_the_history():
    body = {**_body("withdrawal_order"), "cashflow": 0, "withdrawal_surface_include": True,
            "withdrawal_surface_start_years": 5, "withdrawal_surface_end_years": 40, "withdrawal_surface_step_years": 5}
    surface = bt.run({**body, "backtests": body["backtests"][:1]})["withdrawal_surface"][0]
    assert surface["horizons_years"] == [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0]
    worst = surface["representatives_swr"][0]["values"]
    assert np.isfinite(worst[:3]).all() and np.isnan(worst[3:]).all()  # 16 years of data: nothing from 20 on


# --- rules the stored cases do not pin down (each kills mutants that survived the stored cases) ---------------------

IDX = pd.bdate_range("2020-01-27", "2020-06-30")


def _px(cols: dict | None = None) -> pd.DataFrame:
    """Two assets on IDX: A grows 0.1% a day, B is flat; columns can be replaced."""
    t = np.arange(len(IDX))
    return pd.DataFrame(cols or {"A": 1.001 ** t, "B": np.ones(len(IDX))}, index=IDX)


def test_period_ends_offset_drops_events_before_the_base_day():
    first = int(np.nonzero(bt.period_ends(IDX, "Monthly"))[0][0])  # 2020-01-31, position 4
    assert first == 4 and bt.period_ends(IDX, None).dtype == bool
    assert not bt.period_ends(IDX, "Monthly", offset=4)[0]  # the January event would land on the base day
    assert bt.period_ends(IDX, "Monthly", offset=3)[1]


def test_cashflow_schedule_legs_defaults_and_one_offs():
    sched = lambda body, **kw: bt.cashflow_schedule(IDX, body, None, **kw)
    month_ends = np.nonzero(bt.period_ends(IDX, "Monthly"))[0]
    d, p = sched({"cashflow": 100, "cashflow_freq": "Monthly"})
    assert np.array_equal(np.nonzero(d)[0], month_ends) and (d[month_ends] == 100).all() and not p.any()
    d, p = sched({"cashflow": 2, "cashflow_freq": "Monthly", "cashflow_type": "PERCENT"})
    assert not d.any() and (p[month_ends] == 2).all()
    assert sched({"cashflow": 1, "cashflow_freq": "Daily"})[0][0] == 0  # default: never on the base day
    assert sched({"cashflow": 1, "cashflow_freq": "Daily"}, base_day=True)[0][0] == 1
    # the main cashflow comes first: a leg's `until` does not hold it back; overlapping legs add up
    until = IDX[30].strftime("%Y-%m-%d")
    d, _ = sched({"cashflow": 100, "cashflow_freq": "Daily",
                  "cashflow_legs": [{"amount": 50, "freq": "Daily", "until": until}, {"amount": 7, "freq": "Daily"}]})
    assert d[30] == 150 and d[31] == 107 and d[1] == 150  # the until day is inclusive; the next leg starts after it
    d, p = sched({"cashflow_legs": [{"amount": 1, "freq": "Monthly", "cashflow_type": "PERCENT"},
                                    {"amount": 2, "freq": "Monthly", "cashflow_type": "PERCENT"}]})
    assert (p[month_ends] == 3).all()
    # one-offs: the 2nd session counts, and they add to a regular flow on the same day
    day = IDX[month_ends[0]].strftime("%Y-%m-%d")
    d, p = sched({"cashflow": 100, "cashflow_freq": "Monthly",
                  "one_time_cashflows": [{"date": IDX[1].strftime("%Y-%m-%d"), "amount": 5}, {"date": day, "amount": 5},
                                         {"date": day, "amount": 1, "cashflow_type": "PERCENT"},
                                         {"date": day, "amount": 2, "cashflow_type": "PERCENT"}]})
    assert d[1] == 5 and d[month_ends[0]] == 105 and p[month_ends[0]] == 3


def test_sessions_message_and_default_minimum():
    assert len(bt.sessions(_px().iloc[:2], {})) == 2
    with pytest.raises(ValueError, match=r"^no data in the window start to end: 1 session\(s\)"):
        bt.sessions(_px().iloc[:1], {})


def test_apply_cashflow_modes_and_thresholds():
    t = ["A", "B", "C"]
    hold, w = np.array([10.0, 20.0, 30.0]), np.array([0.2, 0.3, 0.5])
    small = bt.apply_cashflow(hold, 0.5, w, t, {"contributions": "SELECTED_ASSET", "contribution_asset": "b"})
    assert np.allclose(small, [10, 20.5, 30])  # a contribution below 1 is still a contribution
    pull = bt.apply_cashflow(np.array([10.0, 20.0, 40.0]), 0.5, w, t, {"contributions": "TARGET_WEIGHTS"})
    assert pull.sum() == pytest.approx(70.5) and pull[2] == 40  # only the assets below target receive it
    rev = bt.apply_cashflow(hold, -35.0, w, t, {"withdrawals": "REVERSE_ORDER"})
    assert np.allclose(rev, [10, 15, 0])  # C first, then B
    rev = bt.apply_cashflow(hold, -5.0, w, t, {"withdrawals": "REVERSE_ORDER", "ticker_order": ["A", "B"]})
    assert np.allclose(rev, [10, 15, 30])
    # a shortfall below 1, over holdings worth less than 1, is still spread
    out = bt.apply_cashflow(np.array([1.0, 0.8]), -1.2, np.array([0.5, 0.5]), ["A", "B"],
                            {"withdrawals": "TICKER_ORDER", "ticker_order": ["A"]})
    assert np.allclose(out, [0.0, 0.6])


def _sim(port: dict, body: dict | None = None, px: pd.DataFrame | None = None, inflation=None) -> dict:
    return bt.simulate(_px() if px is None else px, {"allocation": {"A": 50, "B": 50}, **port},
                       {"start_val": 100.0, **(body or {})}, inflation)


def test_simulate_keeps_the_dollar_path_and_its_inflation():
    infl = pd.Series(np.linspace(1, 2, len(IDX)), index=IDX)
    body = {"cashflow": 10, "cashflow_freq": "Monthly", "adjust_cashflows_for_inflation": True}
    sel = {"cashflow_allocation": {"contributions": "SELECTED_ASSET", "contribution_asset": "B"}}
    s = _sim(sel, body, inflation=infl)
    ends = bt.period_ends(IDX, "Monthly")
    assert s["contributions"] == pytest.approx(100 + (10 * infl[ends] / infl.iloc[0]).sum())
    assert np.array_equal(s["dollar_weights"], s["weights"]) and not np.array_equal(s["weights"], s["twr_weights"])
    assert s["asset_rets"][0].tolist() == [0, 0]  # the base day has no return


def test_simulate_price_only_message_rebalance_dates_and_base_day_flow():
    with pytest.raises(ValueError, match=r"which \['A', 'B'\] do not have"):
        _sim({"invest_dividends": False})
    s = _sim({"rebalance_freq": "Monthly"})
    ends = IDX[bt.period_ends(IDX, "Monthly")]
    assert [d for d, _ in s["events"]] == list(ends)  # the last session of each month, no offset
    assert _sim({})["events"] == []  # no rebalancing and no band
    assert _sim({}, {"cashflow": 5, "cashflow_freq": "Monthly", "base_day_cashflow": True})["cashflows"][0]["date"] == \
        IDX[0].strftime("%Y-%m-%d")


def test_simulate_upper_bands():
    # A gains on B every day: its weight drifts up, so only an upper limit fires
    s = _sim({"absolute_dev_above": 1})
    first = s["events"][0][1][0] - 0.5
    assert 0.01 < first < 0.0103  # rebalanced as soon as A is 1 point above target (not 100)
    s = _sim({"relative_dev_above": 2})
    assert s["events"] and 0.01 < s["events"][0][1][0] - 0.5 < 0.0103  # 2% of a 50% target


def test_simulate_depletion_boundary():
    flat = _px({"A": np.ones(len(IDX)), "B": np.ones(len(IDX))})
    day = IDX[5].strftime("%Y-%m-%d")
    gone = _sim({}, {"one_time_cashflows": [{"date": day, "amount": -100}]}, flat)
    assert gone["depleted_at"] == 5
    left = _sim({}, {"one_time_cashflows": [{"date": day, "amount": -99.5}]}, flat)
    assert left["depleted_at"] is None and left["values"].iloc[-1] == pytest.approx(0.5)


def test_glide_weights_allow_two_anchors_on_the_same_session():
    g = {"anchors": [{"date": "", "weights": [100, 0]}, {"date": "1990-01-01", "weights": [0, 100]},
                     {"date": "", "weights": [0, 100]}]}
    assert bt.glide_weights(IDX, g)[0].tolist() == [0, 1]
    with pytest.raises(ValueError, match="^glidepath: at least 2 anchors$"):
        bt.glide_weights(IDX, {"anchors": g["anchors"][:1]})
    with pytest.raises(ValueError, match="^glidepath: anchors out of order$"):
        bt.glide_weights(IDX, {"anchors": [g["anchors"][0], {"date": "2020-05-01", "weights": [1, 1]},
                                           {"date": "2020-02-03", "weights": [1, 1]}, g["anchors"][2]]})


def _glide(body: dict | None = None, rets_b=None, a_in_b: float = 0):
    """A glide from portfolio 0 (A) to portfolio 1 (zero-weight A, then B) on IDX, with hand-made sources."""
    n = len(IDX)
    ports = [{"allocation": {"A": 100}, "name": "Stocks"}, {"allocation": {"A": a_in_b, "B": 100 - a_in_b}}]
    ra = np.r_[0, np.full(n - 1, 0.001)]
    sims = [{"twr": pd.Series(np.cumprod(1 + ra), index=IDX), "tickers": ["A"], "weights": np.full((n, 1), 0.3),
             "twr_weights": np.ones((n, 1)), "asset_rets": ra[:, None]},
            {"twr": pd.Series(np.ones(n), index=IDX), "tickers": ["A", "B"], "weights": np.tile([0.0, 1.0], (n, 1)),
             "asset_rets": np.c_[ra if rets_b is None else rets_b, np.zeros(n)]}]
    p = {"glide": {"columns": [0, 1], "anchors": [{"date": "", "weights": [100, 0]}, {"date": "", "weights": [0, 100]}]}}
    return bt.simulate_glide(_px(), p, ports, sims, {"start_val": 100.0, **(body or {})}, None), sims


def test_simulate_glide_weights_names_and_cashflows():
    s, sims = _glide()
    w = bt.glide_weights(IDX, {"anchors": [{"date": "", "weights": [100, 0]}, {"date": "", "weights": [0, 100]}]})
    assert s["holdings"] == ["A", "B"] and s["tickers"] == ["Stocks", "Portfolio 2"]
    assert np.allclose(s["ticker_weights"][:, 0], w[:, 0])  # the source's TWR weights (1), not its dollar weights (0.3)
    assert np.allclose(s["ticker_weights"][:, 1], w[:, 1])  # B is read after the zero-weight A
    assert s["values"].index.equals(IDX) and s["twr"].index.equals(IDX)
    with pytest.raises(NotImplementedError, match=r"^glidepath: the same ticker with different returns in the source "
                                                  r"portfolios \(different drag or invest_dividends\)$"):
        _glide(rets_b=np.full(len(IDX), 0.002), a_in_b=50)
    pct, _ = _glide({"cashflow": 10, "cashflow_freq": "Monthly", "cashflow_type": "PERCENT", "base_day_cashflow": True})
    first = pct["cashflows"][0]
    assert first["date"] == IDX[0].strftime("%Y-%m-%d") and first["amount"] == pytest.approx(10)  # 10% of 100
    infl = pd.Series(np.linspace(1, 2, len(IDX)), index=IDX)
    real = bt.simulate_glide(_px(), {"glide": {"columns": [0, 1], "anchors": [{"date": "", "weights": [100, 0]},
                                                                              {"date": "", "weights": [0, 100]}]}},
                             [{"allocation": {"A": 100}}, {"allocation": {"A": 0, "B": 100}}], sims,
                             {"start_val": 100.0, "cashflow": 10, "cashflow_freq": "Monthly",
                              "adjust_cashflows_for_inflation": True}, infl)
    assert real["cashflows"][-1]["amount"] > 10


def _series(values, start: str = "2020-01-01") -> pd.Series:
    return pd.Series(np.asarray(values, dtype=float), index=pd.bdate_range(start, periods=len(values)))


def test_m2_keeps_the_days_the_portfolio_matches_the_risk_free_rate():
    p = _series([1, 1, 1.01, 1.0, 1.02, 1.03])  # flat on day 1: zero excess that day
    q = _series([1, 1.01, 1.0, 1.02, 1.01, 1.04])
    rf, rf_index = np.zeros(5), _series(np.ones(6))
    ex = p.to_numpy()[1:] / p.to_numpy()[:-1] - 1
    rb = q.to_numpy()[1:] / q.to_numpy()[:-1] - 1
    m2 = ex.mean() / ex.std() * np.sqrt(252) * rb.std() * np.sqrt(252) * 100
    assert bt.relative_stats(p, q, rf, rf_index)["m2"] == pytest.approx(m2)


def test_drawdown_dates_peaks_recoveries_and_the_longest_episode():
    s = _series([1, 2, 1, 3])
    assert bt.drawdown_dates(s)["max_drawdown_peak_date"] == s.index[1].strftime("%Y-%m-%d")  # not the later high
    s = _series([1, 2, 1, 2, 3])
    dd = bt.drawdown_dates(s)
    assert dd["max_drawdown_recovery_date"] == s.index[3].strftime("%Y-%m-%d")  # back at the peak is a recovery
    assert dd["longest_drawdown_bottom_date"] == s.index[2].strftime("%Y-%m-%d")
    rising = _series([1, 2, 3])
    assert bt.drawdown_dates(rising)["longest_drawdown_peak_date"] == rising.index[0].strftime("%Y-%m-%d")
    # two episodes of the same length: the first one is the longest
    s = _series([2, 1, 2, 1, 2], "2020-01-06")  # Monday to Friday: both episodes span 2 days
    assert bt.drawdown_dates(s)["longest_drawdown_peak_date"] == s.index[0].strftime("%Y-%m-%d")
    # an unrecovered episode bottoms on its last day
    s = _series([1, 2, 1.5, 1])
    assert bt.drawdown_dates(s)["longest_drawdown_bottom_date"] == s.index[3].strftime("%Y-%m-%d")
    # the bottom of a recovered episode does not look past its recovery
    s = _series([1, 2, 1.5, 2, 1])
    assert bt.drawdown_dates(s)["longest_drawdown_bottom_date"] == s.index[2].strftime("%Y-%m-%d")


def test_mwrr_deflates_the_cashflows():
    idx = pd.bdate_range("2020-01-01", periods=300)
    defl = pd.Series(np.linspace(1, 1.5, 300), index=idx)
    sim = {"cashflows": [{"date": idx[100].strftime("%Y-%m-%d"), "amount": 50.0}],
           "values": pd.Series(np.full(300, 200.0), index=idx)}
    want = bt.xirr([idx[0], idx[100], idx[-1]], [-100, -50 / defl.iloc[100], 200 / defl.iloc[-1]])
    assert bt.mwrr(sim, {"start_val": 100}, defl, idx) == pytest.approx(want)


def test_drops_first_period_with_two_sessions(monkeypatch):
    monkeypatch.setattr(bt, "_CALENDAR", pd.bdate_range("2020-01-01", "2020-03-31"))
    assert bt.drops_first_period(pd.bdate_range("2020-02-10", periods=2), "Monthly")


def test_lump_sum_statistics_one_window_and_flat_prices():
    one = bt.ls_stats(_series(1.001 ** np.arange(64)))  # 63 sessions = 3 months: a single window
    assert one["lswr_3"] == 100 and one["lswr_12"] == "NaN"  # rising prices: the one window is a win
    flat = bt.ls_stats(_series(np.ones(100)))  # zero edge is neither a win nor a loss
    assert flat["lswr_3"] == 0 and flat["mlsa_3"] == "NaN" and flat["mlsd_3"] == "NaN"


def test_projection_extensions_and_short_histories():
    a = np.array([1.0, 2.0, 3.0])
    assert len(bt.loop_extend(a, 1)) == 4 and len(bt.cagr_extend(a, np.ones(3), 1)[0]) == 4
    short = bt.Windows(np.ones(100), np.ones(100), 300, ("LOOP", 1.0))  # less than a year of history
    assert len(short.starts) == 0
    assert bt.projection({"withdrawal_surface_projection": "LOOP", "withdrawal_surface_include": True}) == ("LOOP", 10.0)
    assert bt.projection({"withdrawal_surface_projection": "LOOP"}) is None
    assert bt.projection({"withdrawal_surface_projection": "CAGR", "withdrawal_surface_projection_min_years": 4},
                         include=True) == ("CAGR", 4.0)


def test_surface_defaults_and_projection_switch():
    s = _series(1.0002 ** np.arange(3000))
    infl = _series(np.ones(3000))
    horizons, ws = bt.surface_windows(s, infl, {})
    assert horizons == [float(h) for h in range(5, 51)]
    assert bt.surface_windows(s, infl, {"withdrawal_surface_start_years": 40})[0][0] == 40
    body = {"withdrawal_surface_projection": "LOOP", "withdrawal_surface_projection_min_years": 5}
    _, plain = bt.surface_windows(s, infl, body)
    _, proj = bt.surface_windows(s, infl, body, include=True)
    assert len(proj[-1].starts) > 0 == len(plain[-1].starts)
    assert bt.withdrawal_surface(s, infl, body, include=True)["swr_curves"]["100"][-1] is not np.nan


def test_contributions_on_days_the_portfolio_is_flat():
    c = np.array([[0.01, -0.01], [0.02, 0.0]])
    rp = c.sum(1)
    _, carino, _ = bt.contributions(c, rp, np.ones(2))
    k = np.log1p(0.02) / 0.02
    assert np.allclose(carino, [0.01 + 0.02 * k, -0.01])  # a flat day weighs 1


def test_income_is_rounded_to_cents():
    idx = pd.bdate_range("2020-01-01", periods=3)
    out = bt.income_block([{"income": np.array([0.0, 0.123456, 0.2])}], [{"allocation": {"X": 100}}], idx, 100.0)
    assert out["daily_income"][1] == [0.0, 0.12, 0.2] and out["cumulative_income"][1] == [0.0, 0.12, 0.32]


def test_seasonality_edges():
    days = pd.bdate_range("2023-05-01", "2024-02-29")
    leap = pd.Series(1.0005 ** np.arange(len(days)), index=days)
    assert bt.seasonality(leap)[1] == [2023, 2024]  # ends on Feb 29: no day of the template to cut at
    days = pd.bdate_range("2022-05-02", "2023-03-31")
    chart, _ = bt.seasonality(pd.Series(1.0005 ** np.arange(len(days)), index=days))
    assert chart[3][0] == 0 and chart[3][1] == 0  # 2023: Dec 31 and Jan 1 (a Sunday) start at 0
    assert any(x is not None and x != round(x) for x in chart[1])  # two decimals, not whole numbers
    assert all(x is None or round(x, 2) == x for x in chart[1] + chart[2] + chart[3])
    single, _ = bt.seasonality(_series(1.001 ** np.arange(60), "2021-03-01"))
    assert single[1][0] == 0 and single[1][1] is None  # one year: the mean starts at 0 on Dec 31


@needs_db
def test_rates_metadata_and_currency_default():
    idx = pd.bdate_range("1970-01-02", "1980-12-31")
    assert all(round(x, 2) == x for x in bt.tbill_yields(idx) if not np.isnan(x))
    ir = bt.interest_rates(idx)
    assert all(round(x, 2) == x for x in ir["interest_rate_series"][2])
    body = {"start_date": "2010-01-04", "backtests": [{"allocation": {"SPY": 100}}], "benchmark_ticker": "SPY"}
    meta = bt.metadata(body, pd.DataFrame(), pd.DataFrame(), ["SPY"])
    assert meta["target_currency"] == "USD" and meta["currency_usage"][0]["converted"] is False
    start = bt.native_start("SPY").strftime("%Y-%m-%d")
    assert bt.metadata({**body, "start_date": start}, pd.DataFrame(), pd.DataFrame(), ["SPY"])["limiting_ticker"] == ""
