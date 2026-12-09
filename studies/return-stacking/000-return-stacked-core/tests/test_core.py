"""The rules of study return-stacking/000 (RSSTSIM-based funds, the GDE/RSST dial, the 5% simplex, account margin with calls, the post's
own proxies and the parity requests) on synthetic prices: offline, no market store."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
DAYS = pd.bdate_range("2000-01-03", periods=900)


def walk(seed: int, n: int = 900, drift: float = 0.0004, scale: float = 0.008, start: int = 0) -> pd.Series:
    r = np.random.default_rng(seed).normal(drift, scale, n)
    return pd.Series(100 * np.cumprod(1 + r), DAYS[start:start + n])


def frame() -> pd.DataFrame:
    """A market-store-like frame: every simulated series from day 0, each fund from its own launch day."""
    cols = {c: walk(i) for i, c in enumerate(["SPYSIM", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "KMLMSIM", "RSSTSIM"])}
    cols["DBMFSIM"] = walk(10, 800, start=100)
    cols["CASHX"] = pd.Series(np.cumprod(np.full(900, 1.0001)), DAYS)
    for i, (fund, launch) in enumerate({"NTSX": 300, "GDE": 400, "RSST": 500, "ZROZ": 200}.items()):
        cols[fund] = walk(50 + i, 900 - launch, start=launch)
    return pd.DataFrame(cols)


# ---- weights, gross, simplex -----------------------------------------------------------------------

def test_weights_sum_to_one_and_use_known_funds():
    assert C.NAMES == ("GH", "BAL", "MF", "CORE", "ARGMAX", "NTSX4", "NO_ZROZ", "EW", "SPY")
    for name, w in C.WEIGHTS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
        assert set(w) <= set(C.FUNDS), name
    assert C.DIAL == ("GH", "BAL", "MF")


def test_the_named_portfolios_are_the_registered_ones():
    for name, text in META["strategies"].items():
        if name in ("SPY", "SIMPLEX"):
            continue
        parsed = {fund: float(pct.strip(" %")) / 100 for part in text.split("/") for fund, pct in [part.split()]}
        assert parsed == pytest.approx(C.WEIGHTS[name], abs=1e-4), name


def test_er_and_gross_tables_are_the_registered_ones():
    assert C.ER == META["costs"]["er"]
    assert C.GROSS == META["gross"]
    assert C.START_DATES == [str(d) for d in META["bars"]["h4"]["start_dates"]] and len(C.START_DATES) == 8


def test_gross_of_the_dial_and_of_the_fourth_fund():
    assert C.gross(C.WEIGHTS["GH"]) == pytest.approx(1.65)
    assert C.gross(C.WEIGHTS["BAL"]) == pytest.approx(1.675)
    assert C.gross(C.WEIGHTS["MF"]) == pytest.approx(1.70)
    assert C.gross(C.WEIGHTS["NTSX4"]) == pytest.approx(1.575)
    assert C.gross({"SPY": 1.0}) == pytest.approx(1.0)


def test_simplex_has_231_nodes_that_sum_to_one_and_hold_the_named_ones():
    nodes = C.simplex()
    assert len(nodes) == 231 == len({tuple(sorted(n.items())) for n in nodes})
    assert all(sum(n.values()) == pytest.approx(1.0) and min(n.values()) >= 0 for n in nodes)
    for name in ("GH", "MF", "CORE", "ARGMAX"):
        assert any(n == pytest.approx(C.WEIGHTS[name]) for n in nodes), name
    assert not any(n == pytest.approx(C.WEIGHTS["BAL"]) for n in nodes)        # 37.5% is off the 5% grid
    assert len(C.simplex(0.5)) == 6


def test_n_trials_counts_what_the_registration_says():
    assert len(C.simplex()) + 1 + 1 + 1 + 1 + 1 + 12 == META["n_trials"] == 248      # nodes, BAL, NTSX4, NO_ZROZ, EW, SPY, margin
    assert META["n_trials_family"] == META["n_trials"] + sum(META["legacy_trials"].values())


# ---- plateau, call drop ----------------------------------------------------------------------------

def test_plateau_marks_the_nodes_within_the_fraction_of_the_maximum():
    s = pd.Series([0.50, 0.80, 0.76, 0.75, 0.40], ["a", "b", "c", "d", "e"])
    p = C.plateau(s, 0.95)
    assert p.to_dict() == {"a": False, "b": True, "c": True, "d": False, "e": False}      # 0.95 * 0.80 = 0.76 is in, 0.75 is out
    with pytest.raises(ValueError, match="positive"):
        C.plateau(pd.Series([-0.1, -0.2]), 0.95)


def test_call_drop_is_the_post_formula():
    assert C.call_drop(1.5, 0.5) == pytest.approx(1 / 3)
    assert C.call_drop(1.25, 0.25) == pytest.approx((1 - 0.3125) / (1.25 * 0.75))
    assert C.call_drop(2.0, 0.5) == 0.0                         # already at the requirement the day it opens
    assert np.isnan(C.call_drop(1.0, 0.25))                     # no loan, no call


# ---- account margin --------------------------------------------------------------------------------

def path(returns, start=100.0) -> pd.Series:
    r = np.array(returns, float)
    return pd.Series(start * np.cumprod(np.r_[1.0, 1 + r]), pd.bdate_range("2021-01-27", periods=len(r) + 1))


def test_margin_at_one_times_is_the_mix():
    mix = walk(1, 300)
    got = C.margin_book(mix, pd.Series(0.0002, mix.index), 1.0, reset="M", maintenance=0.25, cost=0.0005)
    assert np.allclose(got["equity"], mix) and got["call_date"] is None


def test_margin_debt_grows_at_the_financing_and_equity_is_assets_less_debt_without_reset():
    mix = path([0.01, 0.0, -0.02])
    fin = pd.Series(0.001, mix.index)
    got = C.margin_book(mix, fin, 2.0, reset=None)["equity"]
    a, d = 200.0, 100.0                                     # assets 2x equity, debt 1x
    want = [100.0]
    for r in (0.01, 0.0, -0.02):
        a, d = a * (1 + r), d * 1.001
        want.append(a - d)
    assert np.allclose(got, want)


def test_margin_reset_brings_the_leverage_back_on_the_last_session_of_the_month():
    days = pd.bdate_range("2021-01-27", periods=6)          # Jan 27, 28, 29 | Feb 1, 2, 3
    mix = pd.Series([100.0, 110.0, 110.0, 110.0, 110.0, 121.0], days)
    fin = pd.Series(0.0, days)
    got = C.margin_book(mix, fin, 2.0, reset="M")["equity"]
    assert got.iloc[1] == pytest.approx(120.0)              # 200 of assets +10%, 100 of debt
    assert got.iloc[2] == pytest.approx(120.0)              # Jan 29 is the last session of January: reset to 240 of assets
    assert got.iloc[5] == pytest.approx(120.0 * 1.0 + 240 * 0.10)      # Feb 3: +10% on the reset assets, debt 120
    held = C.margin_book(mix, fin, 2.0, reset=None)["equity"]
    assert held.iloc[5] == pytest.approx(200 * 1.21 - 100)  # no reset: 142


def test_margin_reset_charges_the_cost_on_the_traded_value():
    days = pd.bdate_range("2021-01-27", periods=3)
    mix = pd.Series([100.0, 110.0, 110.0], days)
    got = C.margin_book(mix, pd.Series(0.0, days), 2.0, reset="M", cost=0.01)["equity"]
    traded = abs(2 * 120.0 - 220.0)                         # assets 220 back to 2 x 120 = 240
    assert got.iloc[2] == pytest.approx(120.0 - 0.01 * traded)


def test_margin_call_on_the_first_close_under_the_maintenance_and_liquidation_leaves_the_account_at_one_times():
    mix = path([0.0, -0.20, -0.20, 0.10, 0.10])             # L=1.5, m=0.5: a call at a 1/3 drop since the reset
    fin = pd.Series(0.0, mix.index)
    got = C.margin_book(mix, fin, 1.5, reset=None, maintenance=0.5, liquidate=True)
    assert got["call_date"] == mix.index[3]                 # day 2: assets 150*0.8 = 120, equity 70, 58% > 50%; day 3: 96 / 46 -> 47.9%
    assert got["equity"].iloc[3] == pytest.approx(150 * 0.64 - 50)
    assert got["equity"].iloc[4] == pytest.approx(got["equity"].iloc[3] * 1.10)          # at 1x afterwards
    assert got["equity"].iloc[5] == pytest.approx(got["equity"].iloc[3] * 1.10 * 1.10)
    assert got["min_ratio"] == pytest.approx((96 - 50) / 96)
    kept = C.margin_book(mix, fin, 1.5, reset=None, maintenance=0.5, liquidate=False)
    assert kept["call_date"] == mix.index[3] and kept["equity"].iloc[5] == pytest.approx(150 * 0.64 * 1.21 - 50)


def test_no_call_when_the_ratio_stays_above_the_maintenance():
    mix = path([-0.05, -0.05, 0.02])
    got = C.margin_book(mix, pd.Series(0.0, mix.index), 1.25, reset=None, maintenance=0.5)
    assert got["call_date"] is None and got["min_ratio"] > 0.5


def test_margin_equity_wiped_out_stays_at_zero():
    mix = path([-0.60, 0.50, 0.50])
    got = C.margin_book(mix, pd.Series(0.0, mix.index), 2.0, reset=None)["equity"]
    assert (got.iloc[1:] == 0.0).all()                      # 80 of assets against 100 of debt: nothing is left, nothing comes back


def test_margin_rejects_less_than_one_times():
    mix = path([0.01])
    with pytest.raises(ValueError, match="at least 1"):
        C.margin_book(mix, pd.Series(0.0, mix.index), 0.9)


def test_worst_month_drop_is_measured_from_the_last_session_of_the_previous_month():
    days = pd.bdate_range("2021-01-27", periods=6)
    mix = pd.Series([100.0, 90.0, 95.0, 95.0, 76.0, 80.0], days)     # Jan: -10% from the base; Feb: 76 / 95 -> -20%
    assert C.worst_month_drop(mix) == pytest.approx(-0.20)


# ---- the funds -------------------------------------------------------------------------------------

def test_funds_are_the_five_columns_with_the_real_fund_after_launch():
    px = frame()
    funds = C.build_funds(px, {"GDE": 0.0, "ZROZ": 0.0})
    assert list(funds.columns) == list(C.FUNDS)
    launch = px["GDE"].dropna().index[0]
    after = funds["GDE"].pct_change().loc[launch:].iloc[1:]
    assert np.allclose(after, px["GDE"].pct_change().loc[after.index])
    before = funds["GDE"].pct_change().loc[:launch].iloc[1:]
    assert np.allclose(before, px["GDESIM"].pct_change().loc[before.index])          # no ER before launch when the rule says 0


def test_er_before_launch_is_charged_when_the_rule_says_so():
    px = frame()
    funds = C.build_funds(px, {"ZROZ": 0.15})
    launch = px["ZROZ"].dropna().index[0]
    before = funds["ZROZ"].pct_change().loc[:launch].iloc[1:]
    assert np.allclose(before, px["ZROZSIM"].pct_change().loc[before.index] - 0.15 / 100 / 252)


def test_rsst_is_rsstsim_until_launch_with_no_extra_cost_and_the_fund_after():
    px = frame()
    funds = C.build_funds(px, {})
    launch = px["RSST"].dropna().index[0]
    got = funds["RSST"].pct_change().loc[:launch].iloc[1:]
    assert np.allclose(got, px["RSSTSIM"].pct_change().loc[got.index])
    after = funds["RSST"].pct_change().loc[launch:].iloc[1:]
    assert np.allclose(after, px["RSST"].pct_change().loc[after.index])


def test_rsst_variants_by_hand():
    px = frame()
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "DBMFSIM", "KMLMSIM", "CASHX", "RSSTSIM")}
    day = DAYS[300]
    post = C.rsst_before(px, "post_formula")
    assert post.loc[day] == pytest.approx(r["SPYSIM"][day] + 0.7 * r["DBMFSIM"][day] + 0.3 * r["KMLMSIM"][day] - r["CASHX"][day] - 0.02 / 252)
    assert post.index[0] == DAYS[100] and np.isnan(post.iloc[0])         # DBMFSIM's first day is the base day, as in study static-leverage/002
    assert C.rsst_before(px, "rsstsim_er").loc[day] == pytest.approx(r["RSSTSIM"][day] - 0.0099 / 252)
    assert C.rsst_before(px, "kmlm").loc[day] == pytest.approx(r["SPYSIM"][day] + r["KMLMSIM"][day] - r["CASHX"][day] - 0.0099 / 252)
    with pytest.raises(ValueError, match="unknown RSST"):
        C.rsst_before(px, "nope")


def test_long_window_rsst_is_the_005_proxy_before_rsstsim_and_rsstsim_after():
    px = frame()
    px["RSSTSIM"] = px["RSSTSIM"].iloc[200:]               # RSSTSIM starts on day 200
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "KMLMSIM", "CASHX", "RSSTSIM")}
    got = C.rsst_before(px, "long")
    first = r["RSSTSIM"].index[0]
    early, late = DAYS[50], DAYS[400]
    assert got.loc[early] == pytest.approx(r["SPYSIM"][early] + r["KMLMSIM"][early] - r["CASHX"][early] - 0.0099 / 252)
    assert got.loc[late] == pytest.approx(r["RSSTSIM"][late]) and got.index[0] == DAYS[0] and first in got.index


def test_post43_funds_by_hand():
    px = frame()
    f = C.post43_funds(px)
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "GLDSIM", "IEFSIM", "CASHX", "DBMFSIM", "KMLMSIM", "ZROZSIM")}
    d, e = DAYS[300], DAYS[301]
    lv = f.pct_change()
    assert lv["GDE"][d] == pytest.approx(0.9 * r["SPYSIM"][d] + 0.9 * r["GLDSIM"][d] - 0.8 * r["CASHX"][d] - 0.0045 / 252)
    assert lv["RSST"][e] == pytest.approx(r["SPYSIM"][e] + 0.7 * r["DBMFSIM"][e] + 0.3 * r["KMLMSIM"][e] - r["CASHX"][e] - 0.02 / 252)
    assert lv["NTSX"][d] == pytest.approx(0.9 * r["SPYSIM"][d] + 0.6 * r["IEFSIM"][d] - 0.5 * r["CASHX"][d] - 0.0020 / 252)
    assert lv["ZROZ"][d] == pytest.approx(r["ZROZSIM"][d]) and lv["SPY"][d] == pytest.approx(r["SPYSIM"][d])
    assert f.index[0] == DAYS[100] and (f.iloc[0] == 1.0).all()                # the day DBMFSIM starts is the base


# ---- parity requests ------------------------------------------------------------------------------

def test_parity_request_aggregates_components_and_keeps_the_two_cash_legs_apart():
    req = C.parity_request_44("RSST25/NTSX25/GDE25/ZROZ25")
    alloc = req["backtests"][0]["allocation"]
    assert alloc["SPYSIM"] == pytest.approx(25 + 22.5)                         # the RSST leg and the NTSX leg
    assert alloc["CASHX?E=-2"] == pytest.approx(-25) and alloc["CASHX"] == pytest.approx(-12.5)
    assert alloc["DBMFSIM?FB=KMLMSIM"] == pytest.approx(17.5) and alloc["KMLMSIM"] == pytest.approx(7.5)
    assert alloc["IEFSIM"] == pytest.approx(15) and alloc["GDESIM"] == pytest.approx(25) and alloc["ZROZSIM"] == pytest.approx(25)
    assert req["backtests"][0]["rebalance_freq"] == "Monthly" and req["backtests"][0]["drag"] == 0
    assert (req["start_date"], req["end_date"]) == ("1987-12-31", "2026-06-10")


def test_parity_request_of_the_mix_and_of_hfea():
    mix = C.parity_request_44("50/25/25")["backtests"][0]
    assert mix["allocation"] == {"SSOSIM": 50, "GLDSIM": 25, "ZROZSIM": 25} and mix["rebalance_freq"] == "Monthly"
    hfea = C.parity_request_44("HFEA")["backtests"][0]
    assert hfea["allocation"] == {"UPROSIM": 55, "TMFSIM": 45} and hfea["rebalance_freq"] == "Quarterly"
    with pytest.raises(KeyError):
        C.parity_request_44("nope")


def test_the_005_rules_are_loaded_from_their_file():
    assert C.load_005().NAMES == ("SPY", "B2", "T1", "B4", "L1", "50/25/25")


def test_er_rules_measure_gde_and_zroz_on_their_overlap():
    px = frame()
    rules = C.er_rules(px)
    assert set(rules) == {"GDE", "ZROZ"} and rules["GDE"]["er"] == 0.20 and rules["ZROZ"]["er"] == 0.15
    assert rules["GDE"]["overlap_from"] == DAYS[401].strftime("%Y-%m-%d")
