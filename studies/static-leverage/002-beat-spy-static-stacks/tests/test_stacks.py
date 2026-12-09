"""The stack rules of study static-leverage/002 (fund splices with explicit expense ratios, the RSST proxy, the dual criterion by entry
date, the walk-forward check and the parity requests), on synthetic prices: offline, no market store."""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import stacks as S  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
DAYS = pd.bdate_range("2000-01-03", periods=900)


def walk(seed: int, n: int = 900, drift: float = 0.0004, scale: float = 0.008, start: int = 0) -> pd.Series:
    """Level series on DAYS[start:start + n] (a random walk)."""
    r = np.random.default_rng(seed).normal(drift, scale, n)
    return pd.Series(100 * np.cumprod(1 + r), DAYS[start:start + n])


# ---- weights ---------------------------------------------------------------------------------------

def test_weights_sum_to_one_and_use_known_funds():
    assert S.NAMES == ("SPY", "B2", "T1", "B4", "L1", "50/25/25")
    for name, w in S.WEIGHTS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
        assert set(w) <= set(S.FUNDS), name


def test_weights_are_the_registered_ones():
    for name, text in META["strategies"].items():
        parsed = {fund: float(pct) / 100 for fund, pct in re.findall(r"([A-Z]+) ([\d.]+)%", text)}
        if name != "SPY":
            assert parsed == pytest.approx(S.WEIGHTS[name]), name


def test_universes_match_the_registered_ones_and_hold_the_weights():
    assert {k: list(v) for k, v in S.UNIVERSES.items()} == META["universes"]
    for name, funds in S.UNIVERSES.items():
        assert set(S.WEIGHTS[name]) == set(funds)


def test_er_table_is_the_registered_one():
    assert S.ER == META["costs"]["er"]


# ---- the RSST proxy --------------------------------------------------------------------------------

def test_rsst_proxy_by_hand():
    spy, kmlm, cash = (pd.Series([0.010], DAYS[:1]), pd.Series([0.004], DAYS[:1]), pd.Series([0.0002], DAYS[:1]))
    assert S.rsst_proxy(spy, kmlm, cash).iloc[0] == pytest.approx(0.010 + 0.004 - 0.0002 - 0.0099 / 252)


def test_rsst_proxy_dbmf_version_by_hand():
    spy, kmlm, cash, dbmf = (pd.Series([x], DAYS[:1]) for x in (0.010, 0.004, 0.0002, 0.006))
    got = S.rsst_proxy(spy, kmlm, cash, dbmf=dbmf).iloc[0]
    assert got == pytest.approx(0.010 + 0.7 * 0.006 + 0.3 * 0.004 - 0.0002 - 0.0099 / 252)


# ---- the expense-ratio rule ------------------------------------------------------------------------

def test_er_rule_identical_series_is_an_index_and_pays():
    real = walk(1)
    out = S.er_rule(real, real.copy(), 0.15)
    assert out["identical"] and out["deducted"] == 0.15


def test_er_rule_pays_when_the_simulation_leads_by_half_the_er():
    sim = walk(2)
    real = sim * (1 - 0.0060 / 252) ** np.arange(len(sim))     # the fund trails by 0.60% a year: above ER 0.40 / 2
    out = S.er_rule(real, sim, 0.40)
    assert not out["identical"] and out["cagr_gap"] > 0.002 and out["deducted"] == 0.40


def test_er_rule_leaves_a_simulation_that_already_carries_the_cost():
    sim = walk(3)
    real = sim * (1 - 0.0010 / 252) ** np.arange(len(sim))     # a gap of 0.10% a year: below ER 0.92 / 2
    real = real * np.exp(np.random.default_rng(9).normal(0, 0.002, len(sim)))     # not identical
    out = S.er_rule(real, sim, 0.92)
    assert not out["identical"] and out["deducted"] == 0.0


# ---- the funds -------------------------------------------------------------------------------------

def frame() -> pd.DataFrame:
    """A market-store-like frame: every simulated series from day 0, each fund from its own launch day."""
    cols = {c: walk(i) for i, c in enumerate(["SPYSIM", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "TLTSIM", "TMFSIM", "SSOSIM",
                                              "KMLMSIM"])}
    cols["DBMFSIM"], cols["RSSTSIM"] = walk(10, 700, start=200), walk(11, 750, start=150)
    cols["CASHX"] = pd.Series(np.cumprod(np.full(900, 1.0001)), DAYS)
    for i, (fund, launch) in enumerate({"NTSX": 300, "GDE": 400, "RSST": 500, "KMLM": 350, "ZROZ": 200, "TLT": 100, "TMF": 250,
                                        "SSO": 150, "GLD": 120}.items()):
        cols[fund] = walk(50 + i, 900 - launch, start=launch)
    return pd.DataFrame(cols)


def test_funds_pay_the_er_only_before_launch():
    px = frame()
    funds = S.build_funds(px, {"TLT": 0.15, "GLD": 0.40})
    r = funds["TLT"].pct_change()
    launch = px["TLT"].dropna().index[0]
    before = r.loc[:launch].iloc[1:]
    want = px["TLTSIM"].pct_change().loc[before.index] - 0.15 / 100 / 252
    assert np.allclose(before, want)
    after = r.loc[launch:].iloc[1:]
    assert np.allclose(after, px["TLT"].pct_change().loc[after.index])       # the real fund already carries its ER


def test_a_fund_without_er_before_launch_is_the_simulation():
    px = frame()
    funds = S.build_funds(px, {})
    launch = px["GDE"].dropna().index[0]
    before = funds["GDE"].pct_change().loc[:launch].iloc[1:]
    assert np.allclose(before, px["GDESIM"].pct_change().loc[before.index])


def test_splice_lands_on_the_launch_day():
    px = frame()
    funds = S.build_funds(px, {})
    launch = px["KMLM"].dropna().index[0]
    nxt = px["KMLM"].dropna().index[1]
    assert funds["KMLM"].pct_change().loc[nxt] == pytest.approx(px["KMLM"].pct_change().loc[nxt])
    assert funds["KMLM"].index[0] == DAYS[0] and launch in funds.index


def test_rsst_is_the_proxy_until_launch_with_its_er_and_the_fund_after():
    px = frame()
    funds = S.build_funds(px, {})
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "KMLMSIM", "CASHX")}
    launch = px["RSST"].dropna().index[0]
    got = funds["RSST"].pct_change().loc[:launch].iloc[1:]
    want = (r["SPYSIM"] + r["KMLMSIM"] - r["CASHX"] - 0.99 / 100 / 252).loc[got.index]
    assert np.allclose(got, want)
    after = funds["RSST"].pct_change().loc[launch:].iloc[1:]
    assert np.allclose(after, px["RSST"].pct_change().loc[after.index])


def test_rsst_alternatives_start_where_their_inputs_do():
    px = frame()
    assert S.rsst_series(px, "dbmf70_kmlm30").index[0] == px["DBMFSIM"].dropna().index[0] == DAYS[200]
    alt = S.rsst_series(px, "rsstsim")
    launch = px["RSST"].dropna().index[0]
    got = alt.pct_change().loc[:launch].iloc[1:]
    assert np.allclose(got, px["RSSTSIM"].pct_change().loc[got.index])


def test_ntsx_is_the_003_proxy_before_launch():
    px = frame()
    funds = S.build_funds(px, {})
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "IEFSIM", "CASHX")}
    launch = px["NTSX"].dropna().index[0]
    got = funds["NTSX"].pct_change().loc[:launch].iloc[1:]
    want = (0.9 * r["SPYSIM"] + 0.6 * r["IEFSIM"] - 0.5 * r["CASHX"] - 0.0020 / 252).loc[got.index]
    assert np.allclose(got, want)


# ---- the dual criterion by entry date --------------------------------------------------------------

def test_rolling_dual_by_hand():
    # 2 years of sessions; windows of 1 year (252 sessions): entries 0..252 (253). b crashes by 20% at session 100:
    # entries 0..99 contain it, so a (steady, ahead on CAGR) also has the shallower drawdown there; later a ties b at 0
    n = 2 * 252
    a = pd.Series(100 * np.cumprod(np.full(n + 1, 1.0005)), pd.bdate_range("2000-01-03", periods=n + 1))
    rb = np.full(n + 1, 1.0004)
    rb[100] = 0.80
    b = pd.Series(100 * np.cumprod(rb), a.index)
    out = S.rolling_dual(a, b, 1)
    assert out["n"] == 253
    assert out["share"] == pytest.approx(100 / 253)
    assert out["share_cagr"] == 1.0 and out["share_drawdown"] == pytest.approx(100 / 253)
    assert out["cagr_only"] == pytest.approx(153 / 253) and out["drawdown_only"] == 0.0 and out["neither"] == 0.0


def test_rolling_dual_needs_a_full_window():
    s = pd.Series(np.arange(1.0, 101.0), pd.bdate_range("2000-01-03", periods=100))
    with pytest.raises(ValueError, match="do not cover one window"):
        S.rolling_dual(s, s, 1)


def test_dual_gaps_are_the_two_differences():
    n = 300
    idx = pd.bdate_range("2000-01-03", periods=n)
    a, b = pd.Series(np.cumprod(np.full(n, 1.001)), idx), pd.Series(np.cumprod(np.full(n, 1.0005)), idx)
    g = S.dual_gaps(a, b, 1)
    assert len(g) == n - 252
    assert (g["cagr_gap"] > 0).all() and (g["drawdown_gap"] == 0).all()
    assert g["cagr_gap"].iloc[0] == pytest.approx(1.001 ** 252 - 1.0005 ** 252, rel=1e-6)


# ---- the walk-forward check ------------------------------------------------------------------------

def test_walk_forward_g8_shapes_and_dates():
    days = pd.bdate_range("2000-01-03", periods=1400)
    px = pd.DataFrame({c: 100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0004, 0.008, 1400))
                       for i, c in enumerate(["A", "B", "C", "D"])}, days)
    px["CASHX"] = np.cumprod(np.full(1400, 1.0001))
    cfg = {"lookback_years": 1, "reopt_frequency": "quarterly", "objective": "Maximize Sharpe", "transaction_cost_bps": 5}
    out = S.walk_forward_g8(px, ["A", "B", "C", "D"], {"A": 0.25, "B": 0.25, "C": 0.25, "D": 0.25}, cfg, seed=0)
    assert out["strategy"].index.equals(out["static"].index)             # the same out-of-sample dates
    assert out["strategy"].index[0] > px.index[0] + pd.DateOffset(years=1)
    w = out["weights"]
    assert list(w.columns) == ["A", "B", "C", "D"] and len(w) == out["n_reoptimizations"] > 4
    assert np.allclose(w.sum(axis=1), 1.0) and (w >= -1e-12).all().all()
    assert out["max_drift"] == pytest.approx((w - 0.25).abs().to_numpy().max())
    assert out["strategy"].iloc[0] == out["static"].iloc[0] == 10_000.0
    again = S.walk_forward_g8(px, ["A", "B", "C", "D"], {"A": 0.40, "B": 0.30, "C": 0.20, "D": 0.10}, cfg, seed=0, decided=out["decided"])
    assert np.allclose(again["weights"], w) and not np.allclose(again["static"], out["static"])   # same weights, another static path


# ---- the parity requests ---------------------------------------------------------------------------

def test_parity_57_has_the_posts_components_and_drag():
    req = S.parity_request("B4", "post_57")
    bt = req["backtests"][0]
    assert bt["rebalance_freq"] == "Monthly" and bt["drag"] == 0.385
    assert bt["allocation"] == {"SPYSIM": 47.5, "GDESIM": 25, "KMLMSIM": 25, "ZROZSIM": 25, "IEFSIM": 15, "CASHX": -37.5}
    assert (req["start_date"], req["end_date"]) == ("1987-12-30", "2026-04-29")
    assert sum(bt["allocation"].values()) == pytest.approx(100)


def test_parity_57_allocations_add_to_100_with_the_cash_leg():
    for name in ("B2", "T1", "B4", "L1", "50/25/25", "SPY"):
        alloc = S.parity_request(name, "post_57")["backtests"][0]["allocation"]
        assert sum(alloc.values()) == pytest.approx(100), name


def test_parity_58_is_yearly_without_drag_and_the_mix_uses_sso():
    b2 = S.parity_request("B2", "post_58")["backtests"][0]
    assert b2["rebalance_freq"] == "Yearly" and b2["drag"] == 0
    assert b2["allocation"]["TLTSIM?L=3"] == 10 and "TLTSIM?L=3&E=1.05" not in b2["allocation"]
    mix = S.parity_request("50/25/25", "post_58")
    assert mix["backtests"][0]["allocation"] == {"SSOSIM": 50, "GLDSIM": 25, "ZROZSIM": 25}
    assert (mix["start_date"], mix["end_date"]) == ("1987-12-31", "2026-04-30")


def test_parity_rebalance_override_for_the_monthly_to_yearly_delta():
    assert S.parity_request("L1", "post_57", freq="Yearly")["backtests"][0]["rebalance_freq"] == "Yearly"


def test_unknown_rsst_version_is_refused():
    with pytest.raises(ValueError, match="unknown RSST version"):
        S.rsst_series(frame(), "nope")


def test_rsst_before_is_the_proxy_over_the_whole_history_without_the_fund():
    px = frame()
    got = S.rsst_before(px, "kmlm")
    assert got.index[-1] == DAYS[-1] and got.index[0] == DAYS[0]
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "KMLMSIM", "CASHX")}
    want = S.rsst_proxy(r["SPYSIM"], r["KMLMSIM"], r["CASHX"])
    assert np.allclose(got.dropna(), want.loc[got.dropna().index])


def test_the_rsst_stand_in_pays_the_cost_it_is_given():
    px = frame()
    base, cheap = S.build_funds(px, {}), S.build_funds(px, {}, rsst_er=0.07)
    launch = px["RSST"].dropna().index[0]
    d = cheap["RSST"].pct_change() - base["RSST"].pct_change()
    assert np.allclose(d.loc[:launch].iloc[1:], (0.99 - 0.07) / 100 / 252)
    assert np.allclose(d.loc[launch:].iloc[1:], 0.0)                     # the real fund is the same
