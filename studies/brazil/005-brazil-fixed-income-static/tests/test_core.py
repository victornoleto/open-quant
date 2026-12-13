"""Rules of study brazil/005, offline: synthetic series, hand-computed splices and accounts, the verdicts at the edges of
their bars."""

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402


def months(first, last):
    """Month-end dates from `first` to `last`."""
    return pd.period_range(first, last, freq="M").to_timestamp(how="end").normalize()


def growing(first, last, monthly, base=100.0):
    idx = months(first, last)
    return pd.Series(base * (1 + monthly) ** np.arange(len(idx)), idx)


def raw(last="2012-12"):
    """A synthetic raw bundle: every series a constant monthly growth, each source with its own rate so that the source
    of a month can be read off its return."""
    ima = {"IMA-S": growing("2001-12", last, 0.011), "IMA-C": growing("2001-12", last, 0.021),
           "IMA-C 5": growing("2001-12", last, 0.022), "IMA-C 5+": growing("2001-12", last, 0.023),
           "IMA-B": growing("2003-09", last, 0.012), "IMA-B 5": growing("2003-09", last, 0.013),
           "IMA-B 5+": growing("2003-09", last, 0.014)}
    bars = {}
    for t, first, p, tr in (("^GSPC", "1995-01", 0.010, 0.010), ("^SP500TR", "1995-01", 0.012, 0.012),
                            ("QQQ", "1999-03", 0.020, 0.021), ("^NDX", "1995-01", 0.030, 0.030),
                            ("VT", "2008-06", 0.005, 0.006), ("VTSMX", "1995-01", 0.008, 0.009),
                            ("VGTSX", "1996-04", 0.002, 0.004)):
        bars[t] = pd.DataFrame({"c": growing(first, last, p), "adj_c": growing(first, last, tr)})
    daily = pd.bdate_range("1995-01-02", "2012-12-31")
    ipca = pd.Series(0.5, pd.date_range("1994-01-01", "2012-12-01", freq="MS"))
    return {"ima": ima, "bars": bars, "ptax": growing("1995-01", last, 0.0, base=2.0),
            "selic": pd.Series(0.05, daily), "cdi": pd.Series(0.04, daily), "ipca": ipca,
            "uscpi": growing("1995-01", last, 0.002), "brreal10": growing("2005-07", last, 0.0, base=6.0)}


@pytest.fixture(scope="module")
def mkt():
    return C.build(raw())


def p(m):
    return pd.Period(m, "M")


# ---- series -----------------------------------------------------------------------------------------------

def test_month_level_takes_the_last_value_and_leaves_holes():
    s = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2000-01-03", "2000-01-28", "2000-03-31"]))
    lv = C.month_level(s)
    assert lv.tolist()[0] == 2.0 and np.isnan(lv.iloc[1]) and lv.index.tolist() == [p("2000-01"), p("2000-02"), p("2000-03")]
    assert C.month_returns(s).empty                        # no two consecutive month ends


def test_daily_rates_compound_inside_the_month():
    s = pd.Series([1.0, 1.0, 2.0], index=pd.to_datetime(["2000-01-03", "2000-01-04", "2000-02-01"]))
    assert C.month_compound(s).tolist() == pytest.approx([1.01 ** 2 - 1, 0.02])


def test_the_central_bank_span_fills_what_anbima_leaves_out():
    anbima = pd.Series([1.0, 9.0], index=pd.to_datetime(["2003-12-31", "2023-05-19"]))
    bcb = pd.Series([1.0, 5.0, 100.0], index=pd.to_datetime(["2003-12-31", "2023-05-18", "2023-05-22"]))
    got = C.concat_ima(anbima, bcb)
    assert got.tolist() == [1.0, 5.0, 9.0] and got.index.is_monotonic_increasing


def test_the_splice_takes_the_first_source_of_each_month_and_flags_the_others(mkt):
    fee = lambda r, a: (1 + r) * (1 - a) ** (1 / 12) - 1  # noqa: E731
    cdi = C.month_compound(raw()["cdi"])
    r, px = mkt.returns["IMAB5"], mkt.proxy["IMAB5"]
    assert r[p("2001-12")] == pytest.approx(fee(cdi[p("2001-12")], 0.002)) and px[p("2001-12")]
    assert r[p("2002-01")] == pytest.approx(fee(0.022, 0.002)) and px[p("2002-01")]
    assert r[p("2003-09")] == pytest.approx(fee(0.022, 0.002)) and px[p("2003-09")]
    assert r[p("2003-10")] == pytest.approx(fee(0.013, 0.002)) and not px[p("2003-10")]
    selic = C.month_compound(raw()["selic"])
    assert mkt.returns["SELIC"][p("2001-12")] == pytest.approx(fee(selic[p("2001-12")], 0.0015)) and mkt.proxy["SELIC"][p("2001-12")]
    assert mkt.returns["SELIC"][p("2002-01")] == pytest.approx(fee(0.011, 0.0015)) and not mkt.proxy["SELIC"][p("2002-01")]
    assert mkt.returns["IMAB"][p("2002-05")] == pytest.approx(fee(0.021, 0.0025))
    assert mkt.returns["IMAB5P"][p("2002-05")] == pytest.approx(fee(0.023, 0.0025))


def test_the_equity_pays_the_withholding_and_the_fee_of_index_sources_only(mkt):
    fee = lambda r, a: (1 + r) * (1 - a) ** (1 / 12) - 1  # noqa: E731
    assert mkt.returns["SP500"][p("2000-01")] == pytest.approx(fee(0.010 + 0.7 * 0.002, 0.0003))
    assert mkt.gross["SP500"][p("2000-01")] == pytest.approx(0.012)
    assert mkt.returns["NDX"][p("1999-03")] == pytest.approx(fee(0.030 + 0.7 * 0.003 / 12, 0.002)) and mkt.proxy["NDX"][p("1999-03")]
    assert mkt.returns["NDX"][p("1999-04")] == pytest.approx(0.020 + 0.7 * 0.001) and not mkt.proxy["NDX"][p("1999-04")]
    blend = 0.5 * (0.008 + 0.7 * 0.001) + 0.5 * (0.002 + 0.7 * 0.002)
    assert mkt.returns["VT"][p("2008-06")] == pytest.approx(blend) and mkt.proxy["VT"][p("2008-06")]
    assert mkt.returns["VT"][p("2008-07")] == pytest.approx(0.005 + 0.7 * 0.001) and not mkt.proxy["VT"][p("2008-07")]
    assert np.isnan(mkt.returns["VT"].get(p("1996-04"), np.nan))      # VGTSX has no first return before May 1996


def test_the_proxy_share_counts_months_with_any_held_proxy(mkt):
    assert C.proxy_share(mkt, {"IMAB5": 0.5, "SP500": 0.5}, "2003-07", "2003-12") == pytest.approx(0.5)
    assert C.proxy_share(mkt, {"SP500": 1.0}, "2003-07", "2003-12") == 0.0
    assert C.proxy_share(mkt, {"IMAB5": 0.0, "VT": 1.0}, "2003-07", "2003-12") == 1.0


def test_levels_start_at_one_and_convert_only_the_equity(mkt):
    ptax = mkt.ptax * pd.Series(1.01 ** np.arange(len(mkt.ptax)), mkt.ptax.index)
    lv = C.levels(mkt, ["IMAB5", "SP500"], "2005-01", "2005-03", fx=ptax)
    assert list(lv.index) == list(months("2004-12", "2005-03")) and lv.iloc[0].tolist() == [1.0, 1.0]
    assert lv["SP500"].iloc[1] == pytest.approx((1 + mkt.returns["SP500"][p("2005-01")]) * 1.01)
    assert lv["IMAB5"].iloc[1] == pytest.approx(1 + mkt.returns["IMAB5"][p("2005-01")])
    with pytest.raises(ValueError, match="returns: no value for 1996-04"):
        C.levels(mkt, ["VT"], "1996-04", "1996-06")


# ---- the grid ---------------------------------------------------------------------------------------------

def test_the_grid_has_the_115_registered_configurations():
    g = C.grid()
    assert len(g) == 115 == C.META["n_trials"] and all(abs(sum(w.values()) - 1) < 1e-12 for w in g.values())
    assert g["IMAB5|-|0"] == {"IMAB5": 1.0} and g["-|SP500|100"] == {"SP500": 1.0}
    assert g[C.HEAD] == {"IMAB5": 0.5, "SP500": 0.5} and (C.HEAD, C.SP_ONLY, C.RF_ONLY) == ("IMAB5|SP500|50", "-|SP500|100", "IMAB5|-|0")
    assert C.benchmark_of("SELIC|VT|30") == "-|VT|100" and C.benchmark_of("SELIC|-|0") is None


# ---- accounts ---------------------------------------------------------------------------------------------

def test_a_one_asset_account_with_no_cost_and_no_tax_equals_its_index(mkt):
    acc = C.account(mkt, {"SP500": 1.0}, "2005-01", "2010-12", cost=0.0, tax=0.0)
    lv = C.levels(mkt, ["SP500"], "2005-01", "2010-12")["SP500"]
    assert (acc["equity"] / C.INITIAL / lv - 1).abs().max() < 1e-12
    real = (lv.iloc[-1] / 1.005 ** 72) ** (12 / 72) - 1
    assert acc["real_cagr"] == pytest.approx(real) and acc["max_dd"] == 0.0 and len(acc["returns"]) == 72


def test_the_real_drawdown_is_the_drawdown_after_inflation(mkt):
    hot = copy.copy(mkt)
    hot.ipca = mkt.ipca * 0 + 0.05                                   # inflation above any fall of the nominal curve
    acc = C.account(hot, {"SP500": 1.0}, "2005-01", "2010-12", cost=0.0, tax=0.0)
    real = acc["equity"] / acc["defl"]
    assert acc["real_max_dd"] == pytest.approx(float((real / real.cummax() - 1).min()))
    assert acc["real_max_dd"] < acc["max_dd"] == 0.0


def test_the_tax_is_charged_at_liquidation_and_in_reais(mkt):
    ptax = mkt.ptax.copy()
    mkt2 = copy.copy(mkt)
    mkt2.ptax = ptax * pd.Series(1.01 ** np.arange(len(ptax)), ptax.index)
    acc = C.account(mkt2, {"SP500": 1.0}, "2005-01", "2005-12", cost=0.0)
    gross = acc["equity"].iloc[-1]
    assert acc["liq"] == pytest.approx(gross - 0.15 * (gross - C.INITIAL))


def test_the_contribution_account_invests_1000_of_the_first_month_a_month(mkt):
    acc = C.account(mkt, {"SP500": 1.0}, "2005-01", "2005-12", cost=0.0, tax=0.0, contributions=True)
    lv = C.levels(mkt, ["SP500"], "2005-01", "2005-12")["SP500"]
    want = sum(1000 * 1.005 ** t / lv.iloc[t] for t in range(12)) * lv.iloc[-1]
    assert acc["liq"] == pytest.approx(want) and acc["invested_real"] == 12_000
    assert acc["final_real"] == pytest.approx(want / 1.005 ** 12) and acc["irr_real"] > 0


def test_the_band_holds_the_weights_and_the_lag_delays_the_trade_one_month(mkt):
    w = {"IMAB5": 0.5, "SP500": 0.5}
    shock = copy.copy(mkt)
    shock.returns = mkt.returns.copy()
    shock.returns.loc[p("2005-03"), "SP500"] = 0.6                 # one jump: the weight leaves the band
    base = C.account(shock, w, "2005-01", "2005-12", cost=0.0, tax=0.0)
    late = C.account(shock, w, "2005-01", "2005-12", cost=0.0, tax=0.0, lag=1)
    assert base["trade_days"] == 2 and late["trade_days"] == 2
    r = base["returns"]
    after = 0.5 * (shock.returns.loc[p("2005-04"), "SP500"] + shock.returns.loc[p("2005-04"), "IMAB5"])
    assert r.iloc[3] == pytest.approx(after) and late["returns"].iloc[3] != pytest.approx(after, abs=1e-6)   # still overweight equity in April
    assert late["returns"].iloc[4] == pytest.approx(0.5 * (shock.returns.loc[p("2005-05"), ["SP500", "IMAB5"]].sum()))


def test_with_no_lag_the_iteration_is_the_engines_band(mkt):
    w = {"IMAB5": 0.5, "SP500": 0.5}
    px = C.levels(mkt, list(w), "2004-01", "2012-12")
    px["SP500"] *= 1 + 0.3 * np.sin(np.arange(len(px)) / 4)          # enough swings for several band trades
    target = pd.DataFrame(w, index=px.index)
    kw = dict(exec="close", cost=0.001, min_change=0.05, tax_rate=0.15, carry_loss=True, initial=10_000.0)
    engine, iterated, late = (C._trade(target, px, lag, **kw) for lag in (None, 0, 1))
    assert engine.trade_days > 4 and late.trade_days > 4
    assert (iterated.equity / engine.equity - 1).abs().max() < 1e-12
    assert (late.equity / engine.equity - 1).abs().max() > 1e-4


# ---- lenses -----------------------------------------------------------------------------------------------

def test_the_locked_rate_keeps_the_real_exchange_rate_of_the_anchor(mkt):
    fx = C.locked_fx(mkt, p("2004-12"))
    assert fx[p("2004-12")] == pytest.approx(2.0)
    assert fx[p("2005-12")] == pytest.approx(2.0 * (1.005 / 1.002) ** 12)
    real = copy.copy(mkt)
    real.ptax = fx                                                   # an actual rate that already keeps it
    again = C.locked_fx(real, p("2004-12"))
    assert (again / fx - 1).abs().max() < 1e-12


def test_the_dollar_lens_does_not_change_who_wins(mkt):
    a = C.account(mkt, {"IMAB5": 0.5, "SP500": 0.5}, "2005-01", "2010-12")
    b = C.account(mkt, {"SP500": 1.0}, "2005-01", "2010-12")
    fx = mkt.ptax.reindex(C.months_of("2004-12", "2010-12")).to_numpy() * 1.02 ** np.arange(73)
    moved = copy.copy(mkt)
    moved.ptax = pd.Series(fx, C.months_of("2004-12", "2010-12"))
    da, db = C.dollar_lens(moved, a, "2005-01", "2010-12"), C.dollar_lens(moved, b, "2005-01", "2010-12")
    ratio = ((1 + da["real_cagr"]) / (1 + db["real_cagr"])) ** 6
    assert ratio == pytest.approx(a["liq"] / b["liq"], rel=1e-12)


def test_the_real_selic_is_the_twelve_months_before_or_after_the_start(mkt):
    s = C.month_compound(raw()["selic"])
    m = C.months_of("2004-01", "2004-12")
    want = (1 + s[m]).prod() / 1.005 ** 12 - 1
    assert C.real_selic(mkt, "2005-01") == pytest.approx(want)
    assert C.real_selic(mkt, "2004-01", forward=True) == pytest.approx(want)
    with pytest.raises(ValueError, match="Selic: no value"):
        C.real_selic(mkt, "1995-06")


def test_the_excess_curve_and_the_fit():
    a, b = pd.Series([1.0, 1.1, 1.21]), pd.Series([1.0, 1.05, 1.05])
    assert C.excess_curve(a, b).tolist() == pytest.approx([1.0, 1.05, 1.155])
    fit = C.ols(np.array([0.0, 1.0, 2.0]), np.array([1.0, 3.0, 5.0]))
    assert (fit["slope"], fit["intercept"], fit["r2"], fit["n"]) == (pytest.approx(2), pytest.approx(1), pytest.approx(1), 3)


def test_the_site_run_rebalances_as_its_mode_says(mkt):
    wobble = copy.copy(mkt)
    wobble.gross = mkt.gross.copy()
    wobble.gross["SP500"] = [0.08 if i % 2 else -0.05 for i in range(len(wobble.gross))]
    got = {m: C.site_run(wobble, 0.5, m, "2004-01", "2006-12")["acc"] for m in
           ("never", "monthly", "quarterly", "semiannual", "anniversary", "dec", "m6", "band")}
    assert len({round(v, 10) for v in got.values()}) > 4
    assert got["anniversary"] == pytest.approx(got["dec"])            # a window that starts in January
    lone = C.site_run(wobble, 1.0, "never", "2004-01", "2004-12")
    assert lone["acc"] == pytest.approx(np.prod(1 + wobble.gross["SP500"][C.months_of("2004-01", "2004-12")]) - 1)


# ---- verdicts ---------------------------------------------------------------------------------------------

def passing_parts():
    legacy = {k: {"cagr": v["cagr"], "max_dd": v["max_dd"]} for k, v in C.BARS["h1"]["legacy"].items()}
    return {"legacy": legacy, "main": {"mix": 0.083, "sp": 0.088},
            "risk": {s: {"mix_vol": 0.10, "sp_vol": 0.20, "mix_dd": -0.12, "sp_dd": -0.40} for s in ("1996-05", "2000-01")},
            "share10": 0.5, "early_share": 0.9, "late_share": 0.3, "since_gap": 0.02, "h6": {"slope": 0.5, "r2": 0.3},
            "h7": {"sp_actual": 0.08, "sp_locked": 0.069, "mix_locked": 0.07}, "passed_required": 4}


def test_every_bar_passes_at_its_edge():
    v = C.verdicts(passing_parts())
    assert [h for h in v if v[h]["pass"]] == [f"H{i}" for i in range(1, 9)]


def test_every_bar_fails_just_past_its_edge():
    def fail(h, change):
        parts = copy.deepcopy(passing_parts())
        change(parts)
        assert not C.verdicts(parts)[h]["pass"], h

    fail("H1", lambda x: x["legacy"]["MIX"].update(cagr=0.08615 + 0.0031))
    fail("H1", lambda x: x["legacy"]["SP500"].update(max_dd=-0.47387 - 0.021))
    fail("H2", lambda x: x["main"].update(mix=0.0829))
    fail("H3", lambda x: x["risk"]["2000-01"].update(mix_vol=0.121))
    fail("H3", lambda x: x["risk"]["1996-05"].update(mix_dd=-0.161))
    fail("H4", lambda x: x.update(share10=0.499))
    fail("H5", lambda x: x.update(early_share=0.899))
    fail("H5", lambda x: x.update(late_share=0.301))
    fail("H5", lambda x: x.update(since_gap=0.019))
    fail("H6", lambda x: x["h6"].update(slope=0.0))
    fail("H6", lambda x: x["h6"].update(r2=0.299))
    fail("H7", lambda x: x["h7"].update(sp_locked=0.0701))
    fail("H7", lambda x: x["h7"].update(mix_locked=0.069))
    fail("H8", lambda x: x.update(passed_required=5))
