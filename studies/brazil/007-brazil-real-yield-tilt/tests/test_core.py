"""Rules of study brazil/007, on synthetic data."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import core as C  # noqa: E402
from oq_tools.retirement import brl_lifecycle  # noqa: E402


def months(n, start="2005-08"):
    return pd.period_range(start, periods=n, freq="M")


def sig_frame(values, start="2005-07", **extra):
    index = pd.period_range(start, periods=len(values), freq="M")
    return pd.DataFrame({"rate10": values, **extra}, index=index, dtype=float)


def frame(n=60, seed=0):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({c: rng.normal(0.008, 0.03, n) for c in ("RSST", "GDE", "IMAB5", "IMAB5P")}, index=months(n))
    d["cdi"], d["ipca"] = 0.008, 0.004
    return d


def noisy_sig(n=60, seed=1):
    rng = np.random.default_rng(seed)
    x = np.empty(n + 1)
    x[0] = 6.0
    for t in range(1, n + 1):
        x[t] = 5.5 + 0.9 * (x[t - 1] - 5.5) + rng.normal(0, 0.2)
    return sig_frame(x)


def test_the_rule_at_its_limits_and_between():
    assert C.rf_share([1, 3, 4, 5, 7, 12]) == pytest.approx([0.2, 0.2, 0.3, 0.4, 0.6, 0.6])
    assert C.rf_share(4, lo=2, hi=6) == pytest.approx(0.4)
    assert C.rf_share(6, lo=4, hi=8) == pytest.approx(0.4)


def test_the_steps_cut_at_whole_points():
    assert C.rf_steps([2, 3.99, 4, 4.99, 5, 6, 6.99, 7, 9]) == pytest.approx([0.2, 0.2, 0.3, 0.3, 0.4, 0.5, 0.5, 0.6, 0.6])
    assert C.shares({"rule": "steps"}, 5) == pytest.approx(0.4)
    assert C.shares(C.MAIN, 5) == pytest.approx(0.4)


def test_a_month_acts_on_the_value_of_the_month_before():
    sig = sig_frame([4.0, 5.0, 6.0, 7.0])
    m = months(3)
    assert C.signal(sig, "rate10", m).tolist() == [4.0, 5.0, 6.0]
    # two months back: the first month has nothing that old and keeps the value of the month before
    assert C.signal(sig, "rate10", m, lag=2).tolist() == [4.0, 4.0, 5.0]
    assert C.equity_targets(sig, C.MAIN, m) == pytest.approx([1 - 0.3, 0.6, 0.5])


def test_a_missing_or_stale_yield_raises():
    with pytest.raises(ValueError, match="stale"):
        C.signal(sig_frame([4.0, np.nan, 6.0]), "rate10", months(3))
    daily = pd.Series([5.0, 6.0, 7.0], pd.DatetimeIndex(["2020-01-31", "2020-02-14", "2020-03-30"]))
    out = C.month_end_yield(daily)
    assert out.iloc[0] == 5.0 and np.isnan(out.iloc[1]) and out.iloc[2] == 7.0


def raw_series():
    days = pd.bdate_range("2003-01-01", "2006-12-29")
    level = pd.Series(100 * 1.0004 ** np.arange(len(days)), days)
    ipca = pd.Series(0.5, pd.date_range("2003-01-01", "2006-12-01", freq="MS"))
    flat = pd.Series(0.04, days)
    return {"ima": {n: level for n in ("IMA-B 5", "IMA-B 5+", "IMA-C 5", "IMA-C 5+")},
            "sim": {t: level for t in ("RSSTSIM", "GDESIM", "SPYSIM", "KMLMSIM", "DBMFSIM", "CASHX")},
            "yield": {"rate10": pd.Series(8.0, days[days >= "2005-07-18"]),
                      "rate5": pd.Series(9.0, days[days >= "2006-05-17"])},
            "ptax": pd.Series(2.0, days), "selic": flat, "cdi": flat, "ipca": ipca}


def test_the_signals_switch_to_the_market_yield_when_it_starts():
    sig = C.signals(raw_series())
    june, july = sig.loc[pd.Period("2005-06", "M")], sig.loc[pd.Period("2005-07", "M")]
    assert june.rate10_proxy == june.selic_real12 and np.isnan(june.rate10)
    assert july.rate10_proxy == july.rate10 == 8.0
    selic = (1 + 0.0004) ** np.sum((pd.bdate_range("2003-01-01", "2006-12-29").to_period("M") >= pd.Period("2004-07", "M"))
                                   & (pd.bdate_range("2003-01-01", "2006-12-29").to_period("M") <= june.name))
    assert june.selic_real12 == pytest.approx(100 * (selic / 1.005 ** 12 - 1))


def test_the_gap_of_the_5_year_yield_is_carried_and_flagged_but_never_the_10_year_one():
    raw = raw_series()
    gap = lambda s: s[(s.index < "2006-06-10") | (s.index >= "2006-09-01")]  # noqa: E731
    raw["yield"] = {k: gap(v) for k, v in raw["yield"].items()}
    sig = C.signals(raw)
    june, july = pd.Period("2006-06", "M"), pd.Period("2006-07", "M")
    assert sig.rate5.loc[[june, july]].tolist() == [9.0, 9.0] and sig.rate5_carried.loc[[june, july]].all()
    assert np.isnan(sig.rate10.loc[june]) and not sig.rate5_carried.loc[pd.Period("2006-05", "M")]


def test_build_is_in_reais_net_of_fees_and_flags_the_proxies():
    raw = raw_series()
    d = C.build(raw, "2005-08", "2006-06")
    usd = C.brl_series.month_returns(raw["sim"]["GDESIM"]).loc[d.index]
    assert d.GDE.to_numpy() == pytest.approx(usd - 0.005 * 0.3 / 12)
    assert not d.filter(like="_proxy").any().any()
    short = dict(raw, sim=dict(raw["sim"], RSSTSIM=raw["sim"]["RSSTSIM"].loc["2006-01-01":]))
    assert C.build(short, "2005-08", "2006-06").RSST_proxy.tolist() == [True] * 6 + [False] * 5
    with pytest.raises(ValueError, match="no value for 2007-01"):
        C.build(raw, "2006-12", "2007-01")


def test_windows_and_their_targets_start_on_the_same_month():
    idx = C.windows(14, 12)
    assert idx.shape == (12, 3) and idx[0].tolist() == [0, 1, 2] and idx[-1].tolist() == [11, 12, 13]
    sig = sig_frame(np.linspace(3, 7, 15))
    target = C.equity_targets(sig, C.MAIN, months(14))[idx]
    assert target[0, 2] == pytest.approx(C.equity_targets(sig, C.MAIN, months(14))[2])
    with pytest.raises(ValueError, match="does not fit"):
        C.windows(5, 6)


def test_plans_are_the_rule_and_the_two_mixes():
    d = frame(12)
    R, cdi, ipca = C.paths_of(d, C.windows(12, 12))
    built = C.plans(np.full((12, 1), 0.4), 1)
    out = brl_lifecycle.simulate(R, cdi, ipca, C.NAMES, list(built.values()), C.params())
    assert list(built) == ["rule", "40/60", "60/40"]
    wealth = out["wealth_at_retirement_real"]
    assert wealth[0] == pytest.approx(wealth[1], rel=1e-6) and wealth[2] != pytest.approx(wealth[0], rel=1e-6)


def test_the_cost_multiplier_touches_both_tolls_only():
    p = C.params(3, initial=100.0)
    assert p["fx_cost_out"] == pytest.approx(0.033) and p["fx_cost_in"] == pytest.approx(0.015)
    assert p["initial"] == 100.0 and p["tax_rate"] == 0.15


def test_time_weighted_returns_of_an_account_with_contributions():
    gross = np.array([110.0, 231.0, 300.0])
    assert C.twr(gross, np.array([100.0, 100.0, 100.0])) == pytest.approx([0.10, 0.10, 300 / 331 - 1])


def test_real_irr_of_a_level_contribution():
    r = 0.005
    final = 1000 * sum((1 + r) ** k for k in range(1, 25))
    assert C.irr_real(final, 24, 1000) == pytest.approx((1 + r) ** 12 - 1)


def test_regimes_absorb_short_runs_and_count_every_crossing():
    side = np.array([True] * 3 + [False] * 15 + [True] * 2 + [False] * 4 + [True] * 12)
    segments, crossings = C.regimes(side)
    assert segments == [(0, 24, False), (24, 36, True)] and crossings == 4
    one, n = C.regimes(np.array([True, False] * 4))
    assert one == [(0, 8, False)] and n == 7


def test_segment_contributions_add_up():
    log_ratio = np.array([0.1, 0.2, 0.3, 0.1, 0.0, 0.25])
    parts = C.segment_contributions(log_ratio, [(0, 3, True), (3, 5, False), (5, 6, True)])
    assert parts == pytest.approx([0.3, -0.3, 0.25]) and sum(parts) == pytest.approx(log_ratio[-1])
    assert C.largest_share(parts) == pytest.approx(0.3 / 0.85) and C.largest_share([0.0]) == 0.0


def test_forward_returns_start_at_the_month_and_use_the_yield_before_it():
    d = frame(84)
    sig = noisy_sig(84)
    f = C.forward(d, sig, 3)
    assert len(f) == 49 and f.index[0] == d.index[0]
    r = C.real_returns(d)
    assert f.rf.iloc[1] == pytest.approx(np.prod(1 + r.rf.iloc[1:37]) ** (1 / 3) - 1)
    assert f.x.iloc[1] == pytest.approx(sig.rate10.iloc[1] / 100)
    assert f["diff"].iloc[0] == pytest.approx(f.rf.iloc[0] - f.rv.iloc[0])
    out = C.predictive(d, sig, 3)
    assert set(out) == {"rf", "rv", "diff", "rf_long"} and out["rf"]["n"] == 49
    assert out["rf"]["windows_without_overlap"] == 2


def test_the_link_keeps_the_means_and_the_placebo_drops_the_yield():
    d, sig = frame(60), noisy_sig(60)
    fit = C.fit_link(d, sig)
    assert np.mean(fit["eps"]) == pytest.approx(0, abs=1e-12) and np.mean(fit["eta"]) == pytest.approx(0, abs=1e-12)
    linked = C.model_paths(d, fit, 120, 4000, 1, linked=True)
    placebo = C.model_paths(d, fit, 120, 4000, 1, linked=False)
    col = C.NAMES.index("IMAB5")
    real = [(1 + p[0][:, :, col]) / (1 + p[2]) - 1 for p in (linked, placebo)]
    assert real[0].mean() == pytest.approx(real[1].mean(), abs=2e-4)
    assert (linked[3] == placebo[3]).all() and (linked[1] == placebo[1]).all()
    assert np.corrcoef(linked[3].ravel(), (real[0] - real[1]).ravel())[0, 1] < -0.99  # high yield, low equity target
    others = [C.NAMES.index(n) for n in ("RSST", "GDE")]
    assert (linked[0][:, :, others] == placebo[0][:, :, others]).all()
    bad = sig.copy()
    bad.iloc[-1] = np.nan
    with pytest.raises(ValueError, match="rate10"):
        C.fit_link(d, bad)


def test_metrics_of_the_incomes():
    income = np.arange(20.0).reshape(2, 10)
    assert C.metrics(income) == (pytest.approx(np.percentile(income.mean(0), 10)),
                                 pytest.approx(np.percentile(income.min(0), 10)))


def passing_parts():
    fit = lambda t: {"slope": 1.0, "t_slope": t}  # noqa: E731
    return {"h1": {"40/60": 1.01, "60/40": 1.2}, "h2": {"40/60": 0.5, "60/40": 0.9},
            "h3": {k: {"m1": 1.0, "m2": 1.0} for k in ("rule", "40/60", "60/40")},
            "h4": {"40/60": 0.6, "60/40": 0.7},
            "h5": {"rf": {3: fit(2.0), 5: fit(2.5), 10: fit(0.1)}, "rv": {3: fit(1.0), 5: fit(-1.9), 10: fit(5.0)}},
            "h6": {"linked": {"mean": 1.10, "sd": 0.003}, "placebo": {"mean": 1.08, "sd": 0.004}},
            "h7": {"40/60": 4, "60/40": 0}}


def test_verdicts_pass_at_the_bars():
    assert all(v["pass"] for v in C.verdicts(passing_parts()).values())


@pytest.mark.parametrize("h, change", [
    ("H1", {"h1": {"40/60": 1.0, "60/40": 1.2}}),
    ("H2", {"h2": {"40/60": 0.49, "60/40": 0.9}}),
    ("H3", {"h3": {"rule": {"m1": 1.0, "m2": 0.9}, "40/60": {"m1": 1.0, "m2": 1.0}, "60/40": {"m1": 1.0, "m2": 0.5}}}),
    ("H4", {"h4": {"40/60": 0.5, "60/40": 0.7}}),
    ("H6", {"h6": {"linked": {"mean": 1.09, "sd": 0.003}, "placebo": {"mean": 1.08, "sd": 0.004}}}),
    ("H7", {"h7": {"40/60": 5, "60/40": 0}}),
])
def test_each_verdict_fails_on_its_own(h, change):
    out = C.verdicts(passing_parts() | change)
    assert [k for k, v in out.items() if not v["pass"]] == [h]


def test_h5_needs_the_bond_and_not_the_equity():
    parts = passing_parts()
    parts["h5"]["rv"][3] = {"slope": 1.0, "t_slope": -2.0}
    assert not C.verdicts(parts)["H5"]["pass"]
    parts = passing_parts()
    parts["h5"]["rf"][5] = {"slope": -1.0, "t_slope": 3.0}
    assert not C.verdicts(parts)["H5"]["pass"]


def test_the_matched_target_is_the_mean_of_each_path_held_constant():
    target = np.array([[0.4, 0.2], [0.6, 0.2], [0.8, 0.5]])
    got = C.matched_target(target)
    assert got.shape == target.shape
    assert got[:, 0] == pytest.approx([0.6, 0.6, 0.6]) and got[:, 1] == pytest.approx([0.3, 0.3, 0.3])
    got[0, 0] = 0.0                                   # a copy: the rule's own target is untouched
    assert target[0, 0] == 0.4
