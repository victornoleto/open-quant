"""Rules of portfolio/005 on synthetic data: the proxy pieces, the calibrations, the stack splice, the slice, the engine wrapper, the metrics and the verdicts."""

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402


def months(n: int, start: str = "2000-01-31") -> pd.DatetimeIndex:
    return pd.date_range(start, periods=n, freq="ME")


def days(start: str, n: int) -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


# ---- the replica -------------------------------------------------------------------------------------

def test_oriented_signal_needs_exactly_twelve_months_and_skips_as_asked():
    px = pd.DataFrame({"a": np.arange(1.0, 25.0)}, index=months(24))             # a rising price: always at or above its mean
    s0, s1 = C.oriented_signal(px, 0), C.oriented_signal(px, 1)
    assert s0["a"].iloc[:12].isna().all() and s0["a"].iloc[12] == 1.0            # the signal is read one month after the 12th close
    assert s1["a"].iloc[:13].isna().all() and s1["a"].iloc[13] == 1.0            # skip 1 reads the month before
    down = C.oriented_signal(pd.DataFrame({"a": np.arange(24.0, 0.0, -1.0)}, index=months(24)))
    assert down["a"].iloc[12] == -1.0


def test_oriented_signal_is_nan_without_a_price():
    px = pd.DataFrame({"a": np.arange(1.0, 25.0)}, index=months(24))
    px.iloc[15] = np.nan
    assert np.isnan(C.oriented_signal(px, 0)["a"].iloc[16])


def test_mlm_replica_is_the_mean_of_sign_times_return_over_the_markets_with_a_signal():
    idx = months(16)
    up = pd.DataFrame({"u": 100.0 * 1.01 ** np.arange(16)}, index=idx)           # always long, +1% a month
    dn = pd.DataFrame({"d": 100.0 * 0.99 ** np.arange(16)}, index=idx)           # always short, -1% a month: the short earns +1%
    ex = pd.DataFrame({"e": np.full(16, 0.02)}, index=idx)                       # a rate fund that earns 2% a month over cash: its index rises, long
    r = C.mlm_replica(up, dn, ex)
    assert r.iloc[:12].isna().all()                                              # no market has 12 months of history yet
    assert r.iloc[12] == pytest.approx((0.01 + 0.02) / 2)                        # the Pink Sheet market skips one month more: it enters a month later
    assert r.iloc[15] == pytest.approx((0.01 + 0.01 + 0.02) / 3)


def test_mlm_replica_with_only_one_group_still_works():
    idx = months(16)
    ex = pd.DataFrame({"e": np.full(16, 0.01)}, index=idx)
    empty = pd.DataFrame(index=idx)
    r = C.mlm_replica(empty, empty, ex)
    assert r.iloc[15] == pytest.approx(0.01)


def test_fx_panel_inverts_the_per_dollar_quotes_and_chains_dem_from_dkk_to_euro_without_a_jump():
    idx = pd.bdate_range("1998-10-01", "1999-04-30")
    base = {"DEXUSAL": 0.6, "DEXUSUK": 1.6, "DEXCAUS": 1.5, "DEXJPUS": 120.0, "DEXSZUS": 1.4, "DEXDNUS": 6.5}
    dex = {k: pd.Series(v, idx) for k, v in base.items()}
    dkk = pd.Series(1 / 6.5, idx)
    dkk.loc["1999-01-01":] = 1 / 6.5 * 1.02                                       # DKK rises 2% in Jan 1999
    dex["DEXDNUS"] = 1 / dkk
    eur = pd.Series(1.1, pd.bdate_range("1999-01-04", "1999-04-30"))
    eur.loc["1999-03-01":] = 1.1 * 1.05                                           # EUR rises 5% in Mar 1999
    dex["DEXUSEU"] = eur
    p = C.fx_panel(dex)
    assert p["CAD"].iloc[0] == pytest.approx(1 / 1.5) and p["JPY"].iloc[0] == pytest.approx(1 / 120.0) and p["AUD"].iloc[0] == pytest.approx(0.6)
    r = p["DEM"].pct_change()
    assert r.loc["1999-01-31"] == pytest.approx(0.02)                             # January 1999 is still DKK's return
    assert r.loc["1999-02-28"] == pytest.approx(0.0, abs=1e-12) and r.loc["1999-03-31"] == pytest.approx(0.05)
    assert list(p.columns) == ["AUD", "GBP", "CAD", "JPY", "CHF", "DEM"]


def test_fx_panel_names_the_missing_series():
    with pytest.raises(ValueError, match="DEXUSEU"):
        C.fx_panel({k: pd.Series([1.0], pd.bdate_range("2000-01-03", periods=1)) for k in ("DEXUSAL", "DEXUSUK", "DEXCAUS", "DEXJPUS", "DEXSZUS", "DEXDNUS")})


def test_to_month_end_moves_the_first_of_the_month_to_its_end():
    assert list(C.to_month_end(pd.DatetimeIndex(["2000-01-01", "2000-02-01"]))) == [pd.Timestamp("2000-01-31"), pd.Timestamp("2000-02-29")]


def test_gfp_candidates_divide_the_percent_and_average_fi_com_fx_skipping_empty_cells():
    g = pd.DataFrame({"MA": [2.0, 4.0], "FI": [1.0, 1.0], "COM": [np.nan, 3.0], "FX": [3.0, 5.0], "EQ": [9.0, 9.0]}, index=months(2))
    c = C.gfp_candidates(g)
    assert c["GFP_MA"].tolist() == [0.02, 0.04]
    assert c["GFP_XEQ"].tolist() == pytest.approx([0.02, 0.03])                   # (1+3)/2 and (1+3+5)/3, in fractions
    assert C.gfp_candidates(g, percent=False)["GFP_MA"].tolist() == [2.0, 4.0]


def test_kmlm_excess_is_the_month_end_return_over_cash():
    idx = days("1987-12-30", 80)
    k = pd.Series(100.0, idx)
    k.loc["1988-01-04":] = 100.0 * 1.001 ** np.arange(1, len(k.loc["1988-01-04":]) + 1)
    cash = pd.Series(1.0, idx)
    e = C.kmlm_excess(k, cash)
    assert e.index[0] == pd.Timestamp("1988-01-31") and len(e) >= 2
    assert e.iloc[0] > 0 and e.iloc[0] == pytest.approx(k.loc["1988-01-29"] / k.loc["1987-12-31"] - 1)


# ---- validation and choice ---------------------------------------------------------------------------

def frames(rho: float = 0.8, n: int = 360, seed: int = 1):
    rng = np.random.default_rng(seed)
    idx = months(n, "1988-01-31")
    g = pd.Series(rng.normal(0.003, 0.02, n), idx)
    k = pd.Series(0.5 * g + np.sqrt(1 - rho**2) * rng.normal(0, 0.01, n) + 0.002, idx)
    spy = pd.Series(rng.normal(0.008, 0.04, n), idx)
    return g, k, spy


def test_validate_reports_the_correlation_beta_and_crisis_hit():
    g, k, spy = frames()
    v = C.validate({"x": g, "noise": pd.Series(np.random.default_rng(2).normal(0, 0.02, len(g)), g.index)}, k, spy)
    assert v["x"]["months_O"] == 348 and v["x"]["corr_O"] == pytest.approx(float(g.loc[:"2016-12-31"].corr(k.loc[:"2016-12-31"])))
    assert v["x"]["corr_O"] > 0.8 > abs(v["noise"]["corr_O"])
    assert v["x"]["beta"] == pytest.approx(0.5, abs=0.15) and 0 <= v["x"]["crisis_hit"] <= 1


def test_validate_raises_when_the_window_is_empty():
    g, k, spy = frames()
    with pytest.raises(ValueError, match="months"):
        C.validate({"x": g.loc["2020-01-31":]}, k, spy)


def test_select_takes_the_highest_correlation_and_marks_weak_below_half():
    assert C.select({"a": {"corr_O": 0.52}, "b": {"corr_O": 0.557}}) == ("b", False)
    assert C.select({"a": {"corr_O": 0.40}, "b": {"corr_O": 0.49}}) == ("b", True)
    assert C.select({"a": {"corr_O": 0.50}}) == ("a", False)                      # the bar is "below 0.50"


# ---- the calibrations --------------------------------------------------------------------------------

def test_calibrations_hit_their_targets_in_o_and_p():
    rng = np.random.default_rng(3)
    idx = months(96, "1984-01-31")                                                # P = 1984-01 to 1987-12 and O = 1988-01 to 1991-12 on small windows
    g = pd.Series(rng.normal(0.01, 0.03, 96), idx)
    k = pd.Series(0.4 * g + rng.normal(0.004, 0.02, 96), idx).loc["1988-01-31":]
    o, p = ("1988-01-31", "1991-12-31"), ("1984-01-31", "1987-12-31")
    c1, c2, c3 = (C.calibrate(g, k, m, o, p) for m in ("C1", "C2", "C3"))
    gO = g.loc[slice(*o)]
    b = k.loc[slice(*o)].std() / gO.std()
    assert c1.loc[slice(*o)].mean() == pytest.approx(k.loc[slice(*o)].mean()) and c1.loc[slice(*o)].std() == pytest.approx(k.loc[slice(*o)].std())
    assert c2.loc[slice(*p)].mean() == pytest.approx(k.loc[slice(*o)].mean())      # KMLM's mean in P
    assert c3.loc[slice(*p)].mean() == pytest.approx(0.0, abs=1e-12)              # zero excess in P
    assert c2.loc[slice(*p)].std() == pytest.approx(b * g.loc[slice(*p)].std())  # the volatility is the proxy's, scaled


def test_calibrate_names_what_is_missing_and_rejects_unknown_modes():
    g, k, _ = frames()
    o = ("1988-01-31", "2016-12-31")
    with pytest.raises(ValueError, match="proxy over 1950-01-31"):
        C.calibrate(g, k, "C2", o, ("1950-01-31", "1951-12-31"))
    with pytest.raises(ValueError, match="mode must be"):
        C.calibrate(g, k, "C9", o, ("1988-01-31", "1990-12-31"))
    with pytest.raises(ValueError, match="common months"):
        C.calibrate(g.loc[:"1988-03-31"], k, "C1", o, ("1988-01-31", "1988-03-31"))


def test_moments_in_a_window():
    x = pd.Series([0.01, 0.03] * 12, months(24))
    m = C.moments(x, ("2000-01-31", "2001-12-31"))
    assert m["mean_yr"] == pytest.approx(0.24) and m["months"] == 24 and m["vol_yr"] == pytest.approx(x.std() * np.sqrt(12))


def test_to_daily_compounds_back_to_the_monthly_return_and_is_empty_outside():
    idx = days("2000-01-03", 120)
    x = pd.Series([0.05, -0.02], pd.DatetimeIndex(["2000-01-31", "2000-02-29"]))
    d = C.to_daily(x, idx)
    assert (1 + d.loc["2000-01"]).prod() - 1 == pytest.approx(0.05) and (1 + d.loc["2000-02"]).prod() - 1 == pytest.approx(-0.02)
    assert d.loc["2000-03":].isna().all()


# ---- the stack ---------------------------------------------------------------------------------------

def stack_inputs():
    idx = days("1987-12-29", 12)                                                   # 1987-12-29 .. 1988-01-13 (business days)
    r = pd.DataFrame({"SPY": 0.01, "KMLM": 0.02, "DBMF": 0.04, "CASH": 0.001}, idx)
    x = pd.Series(0.005, idx)
    return r, x


def test_stack68_uses_the_proxy_until_the_split_and_kmlm_then_dbmf_after_the_splice_day():
    r, x = stack_inputs()
    lvl = C.stack68(r, x, base="1987-12-29", split="1987-12-31", mf_splice="1988-01-06")
    ret = lvl.pct_change()
    assert lvl.iloc[0] == 1.0
    assert ret.loc["1987-12-30"] == pytest.approx(0.01 + 0.005) and ret.loc["1987-12-31"] == pytest.approx(0.015)      # the split day is the proxy's
    assert ret.loc["1988-01-04"] == pytest.approx(0.01 + 0.02 - 0.001)
    assert ret.loc["1988-01-06"] == pytest.approx(0.029)                                                               # the splice day is KMLM's
    assert ret.loc["1988-01-07"] == pytest.approx(0.01 + 0.04 - 0.001)


def test_stack68_raises_where_the_proxy_does_not_cover_the_proxy_era():
    r, x = stack_inputs()
    x.loc["1987-12-31"] = np.nan
    with pytest.raises(ValueError, match="1987-12-31"):
        C.stack68(r, x, base="1987-12-29", split="1987-12-31", mf_splice="1988-01-06")


def test_the_stack_equals_smfx_after_the_split():
    r, x = stack_inputs()
    lvl = C.stack68(r, x, base="1987-12-29", split="1987-12-31", mf_splice="1988-01-06")
    smfx = C.smfx_from(r, "1987-12-31", "1988-01-06")
    ratio = (lvl.loc["1987-12-31":] / smfx)
    assert ratio.max() == pytest.approx(ratio.min(), rel=1e-12)


# ---- the slice and the weights -----------------------------------------------------------------------

def test_slice_state_is_the_sma200_with_a_two_percent_band():
    idx = days("2000-01-03", 400)
    px = pd.Series(100.0, idx)
    px.iloc[250:] = 103.0                                                          # 3% above the average of a flat 100 history: on
    s = C.slice_state(px)
    assert s.iloc[:199].sum() == 0 and s.iloc[250] == 1 and s.dtype.kind == "i"


def test_slice_weights_sum_to_the_slice_and_switch_one_session_after_the_state():
    idx = days("2000-01-03", 6)
    state = pd.Series([0, 0, 1, 1, 0, 0], idx)
    w = C.slice_weights(state)
    assert np.allclose(w.sum(axis=1), 0.20)
    assert w["UPROSIM"].tolist() == pytest.approx([0, 0, 0, 0.2, 0.2, 0])           # the state of the close of t sets the target of t+1
    assert w["IEFSIM"].tolist() == pytest.approx([0.2, 0.2, 0.2, 0, 0, 0.2])
    assert C.slice_weights(state, lag=2)["UPROSIM"].tolist() == pytest.approx([0, 0, 0, 0, 0.2, 0.2])


def test_portfolio_weights_sum_to_one_with_the_stack_and_gde():
    idx = days("2000-01-03", 4)
    w = C.portfolio_weights("STACK", C.slice_weights(pd.Series([0, 1, 1, 0], idx)))
    assert np.allclose(w.sum(axis=1), 1.0) and (w["STACK"] == 0.45).all() and (w["GDESIM"] == 0.35).all()


def test_month_schedule_is_the_last_session_of_each_month_and_moves_with_the_delay():
    idx = days("2000-01-03", 70)
    s0 = C.month_schedule(idx)
    assert s0[0] == pd.Timestamp("2000-01-31") and s0[1] == pd.Timestamp("2000-02-29") and idx[-1] not in s0
    s1 = C.month_schedule(idx, delay=1)
    assert s1[0] == pd.Timestamp("2000-02-01")


# ---- the engine wrapper ------------------------------------------------------------------------------

def test_curves_follow_the_price_with_no_cost_and_no_tax_and_the_tax_costs_a_share_of_the_gain():
    idx = days("2000-01-03", 300)
    px = pd.DataFrame({"A": 100.0 * 1.001 ** np.arange(300)}, idx)
    w = pd.DataFrame({"A": 1.0}, idx)
    net, gross = C.curves(w, px, cost=0.0, tax=0.0)
    assert net.iloc[-1] == pytest.approx(10_000 * px["A"].iloc[-1] / px["A"].iloc[0]) and net.equals(gross)
    # sold at the end of the year: the tax is paid on the first session of the next year, on the gain realised by the month-end rebalances of a one-asset book (none: no sale)
    net2, gross2 = C.curves(w, px, cost=0.001, tax=0.15, schedule=C.month_schedule(idx))
    assert gross2.iloc[-1] < net.iloc[-1] and net2.iloc[-1] <= gross2.iloc[-1]


def test_curves_trade_a_switch_whole_and_charge_the_cost():
    idx = days("2000-01-03", 10)
    px = pd.DataFrame({"A": 100.0, "B": 100.0}, idx)
    w = pd.DataFrame({"A": [1.0] * 5 + [0.0] * 5, "B": [0.0] * 5 + [1.0] * 5}, idx)
    net, _ = C.curves(w, px, cost=0.01, tax=0.0)
    assert net.iloc[-1] < 10_000 * (1 - 0.015) and net.iloc[-1] > 10_000 * 0.95     # one buy and one switch (two legs) at 1%


# ---- the numbers -------------------------------------------------------------------------------------

def test_metrics_of_a_constant_growth_curve():
    idx = pd.date_range("2000-01-03", "2009-12-31", freq="B")
    nav = pd.Series(100.0 * 1.0003 ** np.arange(len(idx)), idx)
    cash = pd.Series(1.0, idx)
    m = C.metrics(nav, cash)
    years = (idx[-1] - idx[0]).days / 365.25
    assert m["cagr"] == pytest.approx((nav.iloc[-1] / nav.iloc[0]) ** (1 / years) - 1) and m["mdd"] == 0.0
    assert m["cagr_x_cash"] == pytest.approx(m["cagr"]) and m["growth_10k"] == pytest.approx(10_000 * nav.iloc[-1] / 100.0)
    assert m["worst_year"][1] > 0 and m["years"] == pytest.approx(years)


def test_metrics_drawdown_sharpe_and_worst_year():
    idx = pd.date_range("2000-01-03", "2003-12-31", freq="B")
    rng = np.random.default_rng(5)
    nav = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.01, len(idx)))), idx)
    m = C.metrics(nav, pd.Series(1.0, idx))
    assert -1 < m["mdd"] < 0 and m["mdd"] == pytest.approx(float((nav / nav.cummax() - 1).min()))
    me = C.last_of_month(nav).pct_change().dropna()
    assert m["sharpe"] == pytest.approx(me.mean() / me.std() * np.sqrt(12))
    cal = C.calendar_returns(nav)
    assert m["worst_year"] == [int(min(cal, key=cal.get)), min(cal.values())]


def test_metrics_rejects_a_short_curve():
    with pytest.raises(ValueError, match="at least 30"):
        C.metrics(pd.Series([1.0] * 5, pd.bdate_range("2000-01-03", periods=5)), pd.Series(1.0, pd.bdate_range("2000-01-03", periods=5)))


def test_crash_and_window_return_by_hand():
    idx = pd.to_datetime(["1980-10-30", "1980-11-03", "1980-11-04", "1980-11-05", "1980-11-06"])
    nav = pd.Series([100.0, 120.0, 90.0, 99.0, 110.0], idx)
    assert C.crash(nav, "1980-11-01", "1980-11-06") == pytest.approx(90 / 120 - 1)
    assert C.crash(nav, "1980-11-04", "1980-11-06") == 0.0                         # the peak inside the window is the first value
    assert C.window_return(nav, "1980-11-01", "1980-11-05") == pytest.approx(99 / 100 - 1)    # from the last close before the window
    with pytest.raises(ValueError, match="no observation"):
        C.crash(nav, "1990-01-01", "1990-02-01")
    with pytest.raises(ValueError, match="no close before"):
        C.window_return(nav, "1970-01-01", "1980-11-05")


def test_rolling_cagr_calendar_returns_and_log_months():
    idx = pd.date_range("2000-01-03", "2011-12-31", freq="B")
    nav = pd.Series(1.1 ** ((idx - idx[0]).days / 365.25), idx)
    r = C.rolling_cagr(nav)
    assert r.iloc[0] == pytest.approx(0.10, abs=2e-3) and r.index[0] >= pd.Timestamp("2009-12-01")
    cal = C.calendar_returns(nav)
    assert cal["2005"] == pytest.approx(0.10, abs=2e-3) and set(cal) == {str(y) for y in range(2000, 2012)}
    ml = C.monthly_log(nav)
    assert ml.index[0] == C.last_of_month(nav).index[0] and ml.sum() == pytest.approx(np.log(nav.loc[ml.index[-1]] / nav.iloc[0]))


def test_leg_attribution_weights_the_window_returns():
    a = C.leg_attribution({"STACK": -0.10, "GDESIM": -0.40, "slice": 0.05}, {"STACK": 0.45, "GDESIM": 0.35, "slice": 0.20})
    assert a["GDESIM"]["contribution"] == pytest.approx(-0.14) and a["sum"] == pytest.approx(-0.045 - 0.14 + 0.01)


def test_bootstrap_p_better_is_one_for_a_positive_difference_and_half_for_a_symmetric_one():
    idx = C.resamples(60, 400, 12, 0)
    assert idx.shape == (400, 60) and idx.min() >= 0 and idx.max() < 60
    assert C.p_better(np.full(60, 0.01), idx) == 1.0
    d = np.r_[np.full(30, 0.01), np.full(30, -0.01)]
    assert 0.35 < C.p_better(d, idx) < 0.65
    out = C.bootstrap_diff(np.full(60, 0.01), idx)
    assert out["p_better"] == 1.0 and out["diff_pp_yr"] == pytest.approx(np.expm1(0.12) * 100)
    assert np.array_equal(idx, C.resamples(60, 400, 12, 0)) and not np.array_equal(idx, C.resamples(60, 400, 12, 1))


# ---- the verdicts ------------------------------------------------------------------------------------

def summary() -> dict:
    a = {"PORT_C1": {"cagr": 0.23, "sharpe": 0.7, "mdd": -0.40}, "PORT_C2": {"cagr": 0.15, "sharpe": 0.4, "mdd": -0.40}, "PORT_C3": {"cagr": 0.11, "sharpe": 0.25, "mdd": -0.41},
         "NO_MF": {"cagr": 0.12, "sharpe": 0.3, "mdd": -0.44}, "SPY": {"cagr": 0.095, "sharpe": 0.17, "mdd": -0.45}}
    t = {"PORT_C2": {"cagr": 0.16, "mdd": -0.42}, "SPY": {"cagr": 0.108, "mdd": -0.55}}
    crises = {k: {"1973-74": {"fall": f, "window": 0.1}, "1980-82": {"fall": g, "window": w}, "1987": {"fall": h, "window": -0.3}}
              for k, f, g, w, h in (("PORT_C1", -0.27, -0.32, 0.03, -0.40), ("PORT_C2", -0.31, -0.385, -0.088, -0.404), ("PORT_C3", -0.34, -0.41, -0.136, -0.407), ("SPY", -0.449, -0.197, 0.037, -0.329))}
    return {"proxy": {"selected": "GFP_XEQ", "weak": False, "validation": {"GFP_XEQ": {"corr_O": 0.557}}},
            "rebuilt": {"stats": {"A": a, "T": t}, "crises": crises, "bootstrap_A": {"C2": {"SPY": {"p_better": 0.89}}}, "slice_on_share": {"1980-82": 0.48, "1987": 0.50}},
            "gates": {"PORT_C2": {"required_passed": 2}}}


def test_verdicts_all_pass_on_the_legacy_like_numbers():
    v = C.verdicts(summary())
    assert {h: x["status"] for h, x in v.items()} == {f"H{i}": "pass" for i in range(10)} | {"H7": "pass"}
    assert v["H5"]["value"]["gap_pp"] == pytest.approx(18.8) and v["H2"]["bar"] == C.BARS["h2"]


@pytest.mark.parametrize("path, value, hyp", [
    (("proxy", "validation", "GFP_XEQ", "corr_O"), 0.49, "H0"),
    (("rebuilt", "stats", "A", "PORT_C3", "sharpe"), 0.15, "H1"),
    (("rebuilt", "stats", "A", "PORT_C3", "mdd"), -0.46, "H1"),
    (("rebuilt", "bootstrap_A", "C2", "SPY", "p_better"), 0.79, "H2"),
    (("rebuilt", "crises", "PORT_C3", "1973-74", "fall"), -0.46, "H3"),
    (("rebuilt", "stats", "A", "PORT_C2", "cagr"), 0.11, "H4"),
    (("rebuilt", "crises", "PORT_C2", "1980-82", "fall"), -0.25, "H5"),
    (("rebuilt", "crises", "PORT_C2", "1980-82", "window"), 0.05, "H5"),
    (("rebuilt", "crises", "PORT_C2", "1987", "fall"), -0.30, "H6"),
    (("rebuilt", "slice_on_share", "1987"), 0.39, "H6"),
    (("rebuilt", "stats", "A", "PORT_C3", "cagr"), 0.13, "H7"),
    (("rebuilt", "stats", "T", "PORT_C2", "mdd"), -0.56, "H8"),
    (("rebuilt", "stats", "T", "PORT_C2", "cagr"), 0.10, "H8"),
    (("gates", "PORT_C2", "required_passed"), 5, "H9"),
])
def test_each_bar_fails_when_its_number_crosses_it(path, value, hyp):
    s = summary()
    node = s
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value
    assert C.verdicts(s)[hyp]["status"] == "fail"


def test_a_weak_proxy_makes_h1_to_h4_descriptive_and_leaves_the_rest():
    s = copy.deepcopy(summary())
    s["proxy"]["weak"] = True
    s["proxy"]["validation"]["GFP_XEQ"]["corr_O"] = 0.45
    v = C.verdicts(s)
    assert [v[f"H{i}"]["status"] for i in range(5)] == ["fail", "descriptive", "descriptive", "descriptive", "descriptive"]
    assert v["H5"]["status"] == "pass" and v["H8"]["status"] == "pass"
