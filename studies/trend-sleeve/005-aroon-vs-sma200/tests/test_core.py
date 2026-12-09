"""The rules of study trend-sleeve/005 on synthetic data: offline, no market store. The loaders, the index price on a calendar, the Aroon and SMA200 states (a case by hand, the warm-up, no look-ahead), the page's
regime machine (the bounce enters, is armed again, stops out and leaves on the oscillator), the weekly volatility trim, the page's synthetic fund (no look-ahead, the delay, the funding), the legs and
their expense-ratio rule, the weights of the fifteen rules (they sum to one, the short only while off), the held weights and the era statistics."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.signals.trend import aroon, aroon_signal, ma_signal  # noqa: E402


def days(n: int, start: str = "2000-01-03") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def walk(n: int = 1200, seed: int = 0, vol: float = 0.01, drift: float = 0.0004, start: str = "2000-01-03") -> pd.Series:
    r = np.random.default_rng(seed).normal(drift, vol, n)
    return pd.Series(100 * np.cumprod(1 + r), days(n, start))


def path(*legs, start: str = "2000-01-03") -> pd.Series:
    """A price path of straight legs: (sessions, daily return) each."""
    r = np.concatenate([np.full(n, g) for n, g in legs])
    return pd.Series(100 * np.cumprod(1 + r), days(len(r), start))


# ---- the loaders -----------------------------------------------------------------------------------------

def test_the_loaders_bring_the_earlier_studies():
    assert C.load_020().decide is not None and C.load_019().curve is not None and C.load_018().p_beats is not None and C.load_017().diff_equity is not None
    assert C.load_015().cited is not None and C.load_013().position is not None and C.load_run_013().Setup is not None and C.load_run_015().BASE_F is not None


def test_the_registered_rules_and_grids():
    assert len(C.RULES) == 15 and len(C.NDX_RULES) == 10 and len(C.SPX_RULES) == 5
    assert C.GRID_N == (90, 120, 150, 180, 210, 250) and C.GRID_BAND == (0, 20, 40, 60, 80)
    assert C.META["n_trials"] == 79 == 15 + 6 + 2 * len(C.GRID_N) * len(C.GRID_BAND) - 2
    assert C.META["family"] == "leveraged-sleeve-signal" and C.META["n_trials_family"] == 1068682 + 79
    assert set(C.ER_PRE) == {"UPRO", "TQQQ", "QLD", "SSO", "IEF"} and C.ER_PRE["TQQQ"] == 0.0084
    for rule, fund in C.SAME_AS_HEAD_TO_HEAD.items():
        assert C.RULES[rule]["on"] == fund and C.RULES[rule]["off"] == "CASH"
    assert C.REPLICATION["R_POST"] == (C.POST, 0) and C.POST["rsi_buy"] == 30 and C.SITE["stop"] == 0.02


# ---- the index price and the states ------------------------------------------------------------------------

def test_index_price_carries_the_last_close_and_starts_with_the_index():
    close = pd.Series([10.0, 11.0, np.nan, 13.0], pd.to_datetime(["2000-01-05", "2000-01-06", "2000-01-07", "2000-01-10"]))
    cal = pd.to_datetime(["2000-01-03", "2000-01-05", "2000-01-06", "2000-01-07", "2000-01-08", "2000-01-10", "2000-01-11"])
    s = C.index_price(close, cal)
    assert list(s.index) == list(cal[1:]) and list(s) == [10.0, 11.0, 11.0, 11.0, 13.0, 13.0]
    with pytest.raises(ValueError, match="oq-data sync"):
        C.index_price(pd.Series([0.0, np.nan], cal[:2]), cal)


def test_aroon_state_on_a_rise_off_on_a_fall_and_off_through_the_warm_up():
    up = path((300, 0.01))
    s = C.aroon_state(up, 50, 60)
    assert (s.iloc[:50] == 0).all() and (s.iloc[50:] == 1).all()
    down = path((100, 0.01), (300, -0.01))
    d = C.aroon_state(down, 50, 60)
    assert d.iloc[99] == 1 and d.iloc[-1] == 0
    assert d.equals(aroon_signal(down, 50, 60))


def test_aroon_state_turns_off_only_strictly_below_the_band_and_holds_on_the_edge():
    # n = 4 over [1, 2, 3, 4, 5, 4, 1, 2, 3]: the oscillator is 100, 75, then -50 three sessions running. At band 50 the state holds; at band 40 it turns off.
    x = pd.Series([1.0, 2, 3, 4, 5, 4, 1, 2, 3], days(9))
    ar = aroon(x, 4)
    osc = (ar["up"] - ar["down"]).to_numpy()
    assert list(osc[4:]) == [100, 75, -50, -50, -50]
    assert C.aroon_state(x, 4, 50).tolist() == [0, 0, 0, 0, 1, 1, 1, 1, 1]
    assert C.aroon_state(x, 4, 40).tolist() == [0, 0, 0, 0, 1, 1, 0, 0, 0]


def test_sma_state_is_the_band_on_the_average():
    px = walk(600, seed=3)
    assert C.sma_state(px).equals(ma_signal(px, 200, enter=0.02, exit=0.02))
    assert (C.sma_state(px).iloc[:199] == 0).all()


def test_on_calendar_fills_zero_where_the_state_does_not_exist():
    s = pd.Series([1, 0, 1], days(3, "2000-01-05"))
    out = C.on_calendar(s, days(5))
    assert list(out) == [0, 0, 1, 0, 1] and out.dtype == int


def test_a_state_does_not_change_at_t_when_the_series_is_cut_at_t():
    px = walk(900, seed=5, vol=0.015)
    full_a, full_s = C.aroon_state(px), C.sma_state(px)
    for cut in np.random.default_rng(0).integers(300, 900, 20):
        assert C.aroon_state(px.iloc[:cut]).iloc[-1] == full_a.iloc[cut - 1]
        assert C.sma_state(px.iloc[:cut]).iloc[-1] == full_s.iloc[cut - 1]


# ---- the regime machine ----------------------------------------------------------------------------------

def test_regimes_without_the_bounce_is_the_aroon_state():
    px = walk(1500, seed=7, vol=0.015)
    reg = C.regimes(px, 180, 60, None, 10, 0.0, pre="OFF")
    assert set(reg) <= {"ON", "OFF"}
    assert ((reg == "ON").astype(int)).equals(C.aroon_state(px, 180, 60))


def test_regimes_hold_the_pre_regime_until_the_oscillator_exists():
    px = walk(400, seed=1)
    assert (C.regimes(px, 180, 60, None, 10, 0.0, pre="ON").iloc[:180] == "ON").all()
    assert (C.regimes(px, 180, 60, None, 10, 0.0, pre="OFF").iloc[:180] == "OFF").all()
    with pytest.raises(ValueError, match="pre must be"):
        C.regimes(px, 180, 60, None, 10, 0.0, pre="x")


def test_the_bounce_enters_on_a_low_rsi_while_off_and_stops_out():
    px = path((120, 0.01), (150, -0.01), start="2000-01-03")
    reg = C.regimes(px, 50, 60, 30, 10, 0.05, pre="OFF")
    assert "BOUNCE" in set(reg)
    first = reg[reg == "BOUNCE"].index[0]
    i = px.index.get_loc(first)
    assert reg.iloc[i - 1] != "BOUNCE"
    # the stop: the index 5% under its close at entry ends it in OFF, and a bounce is bought once per arming
    after = reg.iloc[i:]
    stop_day = after[after == "OFF"].index[0]
    assert px[stop_day] / px[first] - 1 <= -0.05
    assert (after[:stop_day].iloc[:-1] == "BOUNCE").all()
    assert (reg[stop_day:] == "OFF").all()


def test_the_bounce_is_armed_again_when_the_rsi_recovers_and_leaves_on_the_oscillator():
    px = path((120, 0.01), (60, -0.01), (12, 0.02), (60, -0.012), (10, 0.002), start="2000-01-03")
    reg = C.regimes(px, 50, 60, 30, 10, 0.05, pre="OFF")
    entries = int(((reg == "BOUNCE") & (reg.shift(1) != "BOUNCE")).sum())
    assert entries >= 2
    rise = path((100, -0.01), (400, 0.01))
    r2 = C.regimes(rise, 50, 60, 30, 10, 0.05, pre="OFF")
    assert r2.iloc[-1] == "ON" and (r2 == "BOUNCE").any()


def test_week_end_marks_the_last_session_of_each_week():
    d = pd.to_datetime(["2000-01-03", "2000-01-04", "2000-01-05", "2000-01-06", "2000-01-07", "2000-01-10", "2000-01-12"])
    assert list(C.week_end(d)) == [False, False, False, False, True, False, True]


def test_the_vol_weight_is_clipped_reviewed_on_fridays_and_on_a_change_of_regime():
    px = walk(300, seed=2, vol=0.02)
    reg = pd.Series("ON", px.index)
    w = C.vol_weights(px, reg, 0.25, 20)
    assert (w >= 0.15).all() and (w <= 1.0).all() and w[:20].tolist() == [1.0] * 20
    wd = px.index.day_of_week.to_numpy()
    changed = np.flatnonzero(np.diff(w) != 0) + 1
    assert len(changed) > 5 and all(wd[i] == 4 for i in changed)       # the weight moves only on the last session of a week
    assert (C.vol_weights(px, reg, None, 20) == 1.0).all() and (C.vol_weights(px, reg, 0, 20) == 1.0).all()
    flip = pd.Series(np.where(np.arange(len(px)) % 37 < 20, "ON", "OFF"), px.index)
    wf = C.vol_weights(px, flip, 0.25, 20)
    raw = np.clip(0.25 / C.realized_vol(px, 20, log=True).to_numpy(), 0.15, 1.0)
    i = int(np.flatnonzero(flip.to_numpy()[1:] != flip.to_numpy()[:-1])[3]) + 1
    assert wf[i] == pytest.approx(raw[i])
    daily = C.vol_weights(px, reg, 0.25, 20, freq="DAILY")
    assert np.allclose(daily[20:], np.clip(0.25 / C.realized_vol(px, 20, log=True).to_numpy()[20:], 0.15, 1.0))


# ---- the page's fund -------------------------------------------------------------------------------------

def page(n: int = 600, seed: int = 4) -> pd.DataFrame:
    ndx = walk(n, seed=seed, vol=0.012)
    tyx = pd.Series(5.0 + np.cumsum(np.random.default_rng(seed).normal(0, 0.02, n)), ndx.index)
    irx = pd.Series(3.0 + np.cumsum(np.random.default_rng(seed + 1).normal(0, 0.01, n)).clip(-2, 2), ndx.index)
    return C.page_frame(ndx, tyx, irx)


def test_page_frame_fills_the_yield_and_the_rate_as_the_page_does():
    ndx = pd.Series([100.0, 101.0, 102.0, 103.0], days(4))
    tyx = pd.Series([np.nan, 0.0, 6.0, np.nan], days(4))
    irx = pd.Series([np.nan, 4.0, np.nan, -1.0], days(4))
    f = C.page_frame(ndx, tyx, irx)
    assert list(f["tyx"]) == [7.5, 7.5, 6.0, 6.0] and list(f["irx"]) == [7.0, 4.0, 4.0, 4.0]


def test_the_page_fund_has_no_look_ahead_and_the_delay_shifts_the_regime():
    df = page()
    out = C.letftest(df, C.SITE, 0)
    for cut in (250, 400, 555):
        cutd = C.letftest(df.iloc[:cut], C.SITE, 0)
        assert np.allclose(cutd["strat"].to_numpy(), out["strat"].to_numpy()[:cut]) and (cutd["regime"].to_numpy() == out["regime"].to_numpy()[:cut]).all()
    late = C.letftest(df, C.SITE, 1)
    assert (late["regime"].to_numpy()[1:] == out["regime"].to_numpy()[:-1]).all()
    with pytest.raises(ValueError, match="delay"):
        C.letftest(df, C.SITE, -1)


def test_the_funding_off_is_the_fee_alone_and_on_it_charges_the_rate():
    df = page()
    cfg = {**C.POST, "vol": None, "rsi_buy": None, "bear": "CASH", "n": 50}
    off = C.letftest(df, {**cfg, "dyn": False}, 0)
    on = C.letftest(df, {**cfg, "dyn": True}, 0)
    r = df["ndx"].pct_change().to_numpy()
    assert off["bh"].iloc[5] == pytest.approx(max(-0.95, 3 * r[5] - 0.0095 / 252))
    assert (on["bh"].iloc[2:] < off["bh"].iloc[2:]).all()
    assert off["bh"].iloc[0] == 0.0 and off["strat"].iloc[0] == 0.0


def test_the_bear_assets_of_the_page_are_the_inverse_3x_tmf_or_cash():
    df = page(700, seed=9)
    base = {**C.POST, "vol": None, "rsi_buy": None, "n": 50, "dyn": False}
    cash, short, tmf = (C.letftest(df, {**base, "bear": b}, 0) for b in ("CASH", "SHORT_3X", "TMF_3X"))
    off = (cash["regime"] == "OFF").to_numpy()
    assert off.any() and (cash["strat"].to_numpy()[off] == 0).all()
    r = df["ndx"].pct_change().to_numpy()
    k = np.flatnonzero(off)[3]
    assert short["strat"].iloc[k] == pytest.approx(max(-0.95, -3 * r[k] - 0.0095 / 252))
    assert tmf["strat"].iloc[k] != short["strat"].iloc[k]
    on = ~off
    assert np.allclose(cash["strat"].to_numpy()[on][1:], short["strat"].to_numpy()[on][1:])
    assert (C.letftest(df, {**C.POST, "vol": 0.25, "trim": "TMF"}, 0)["weight"] <= 1.0).all()


def test_nav_stats():
    r = pd.Series([0.0, 0.1, -0.5, 0.1], pd.to_datetime(["2000-01-03", "2001-01-03", "2002-01-03", "2003-01-03"]))
    s = C.nav_stats(r)
    assert s["max_drawdown"] == pytest.approx(-0.5) and s["end_10k"] == pytest.approx(10_000 * 1.1 * 0.5 * 1.1)
    assert s["cagr"] == pytest.approx((1.1 * 0.5 * 1.1) ** (1 / s["years"]) - 1)


# ---- the legs --------------------------------------------------------------------------------------------

def prices(n: int = 800) -> pd.DataFrame:
    idx = days(n)
    base = walk(n, seed=11, vol=0.01).pct_change().fillna(0.0)
    cols = {"SPYSIM": base, "QQQSIM": base * 1.2, "CASHX": base * 0 + 0.0001, "UPROSIM": base * 3, "TQQQSIM": base * 3.6, "QLDSIM": base * 2.4, "SSOSIM": base * 2, "IEFSIM": base * 0.1}
    px = pd.DataFrame({c: 100 * (1 + r).cumprod() for c, r in cols.items()}, idx)
    for fund in ("UPRO", "TQQQ", "QLD", "SSO", "IEF"):
        sim = px[C.SIM_OF[fund]]
        px[fund] = sim.loc[idx[400]:] / sim.loc[idx[400]]
    px["QQQSIM?L=-3&E=0.95"] = 100 * (1 - 3 * base.clip(-0.3, 0.3)).cumprod()
    px["SPYSIM?L=-3&E=0.91"] = 100 * (1 - 3 * base).cumprod()
    px["TLTSIM?L=3&E=0.91"] = 100 * (1 + 0.3 * base).cumprod()
    return px


def test_the_legs_take_the_expense_ratio_off_before_the_launch_and_keep_the_real_fund_after():
    px = prices()
    lv = C.leg_levels(px)
    raw = C.leg_levels(px, raw=True)
    assert list(lv.columns) == list(C.LEGS)
    t0 = px["TQQQ"].dropna().index[0]
    before = lv["TQQQ"].pct_change().loc[:t0].iloc[1:]
    sim = px["TQQQSIM"].pct_change().loc[:t0].iloc[1:]
    assert np.allclose(before.to_numpy(), (sim - 0.0084 / 252).to_numpy())
    after = lv["TQQQ"].pct_change().loc[t0:].iloc[1:]
    assert np.allclose(after.to_numpy(), px["TQQQ"].pct_change().loc[t0:].iloc[1:].to_numpy())
    assert np.allclose(raw["TQQQ"].pct_change().loc[:t0].iloc[1:].to_numpy(), sim.to_numpy())
    assert np.allclose(lv["SPY"].pct_change().dropna().to_numpy(), px["SPYSIM"].pct_change().dropna().to_numpy())


def test_frame_cuts_to_the_sessions_all_the_columns_share_and_rebases():
    px = prices()
    lv = C.leg_levels(px)
    f = C.frame(lv, ["SPY", "TQQQ", "CASH"], "2001-01-01", "2002-06-30")
    assert (f.iloc[0] == 1.0).all() and f.index[0] >= pd.Timestamp("2001-01-01") and f.index[-1] <= pd.Timestamp("2002-06-30")
    with pytest.raises(ValueError, match="no session"):
        C.frame(lv, ["SPY"], "2090-01-01")


# ---- the weights -----------------------------------------------------------------------------------------

def test_every_rule_sums_to_one_and_holds_the_short_only_while_off():
    ndx = walk(1500, seed=21, vol=0.015)
    cal = days(1600)
    px = C.index_price(ndx.reindex(cal[100:1600]), cal)
    for name, rule in C.RULES.items():
        w = C.rule_weights(px, cal, rule)
        assert np.allclose(w.sum(axis=1), 1.0), name
        assert (w >= -1e-12).all().all(), name
        assert (w.loc[cal < px.index[0], rule["off"]] == 1.0).all(), name
        if rule["off"] in C.SHORTS:
            reg = C.regimes(px, 180, 60, (rule.get("bounce") or {}).get("rsi_buy"), 10, (rule.get("bounce") or {}).get("stop", 0.0), pre="OFF")
            assert (w.loc[reg.index[reg != "OFF"], rule["off"]] == 0.0).all(), name


def test_a_rule_without_trim_or_bounce_is_the_aroon_state_on_the_two_assets():
    ndx = walk(1500, seed=22, vol=0.015)
    cal = ndx.index
    w = C.rule_weights(ndx, cal, C.RULES["A_CASH"])
    st = C.aroon_state(ndx)
    assert np.allclose(w["TQQQ"], st) and np.allclose(w["CASH"], 1 - st)


def test_the_trim_sends_the_rest_to_its_asset_and_the_core_is_whole_when_the_off_asset_is_not_a_short():
    ndx = walk(1500, seed=23, vol=0.02)
    cal = ndx.index
    w = C.rule_weights(ndx, cal, C.RULES["A_FULL_SITE"])
    assert {"TQQQ", "SQQQ", "TMF"} <= set(w.columns) and (w["TMF"] > 0).any()
    cash_trim = C.rule_weights(ndx, cal, {"sig": "NDX", "on": "TQQQ", "off": "CASH", "vol": C.SITE_VOL})
    reg = C.regimes(ndx, 180, 60, None, 10, 0.0, pre="OFF")
    assert np.allclose(cash_trim.loc[reg == "OFF", "CASH"] + cash_trim.loc[reg == "OFF", "TMF"], 1.0)
    assert (cash_trim.loc[reg == "OFF", "TMF"] == 0).all()


def test_held_weights_shift_and_start_in_the_off_asset():
    dec = pd.DataFrame({"A": [1.0, 0.0, 1.0, 1.0], "B": [0.0, 1.0, 0.0, 0.0]}, days(4))
    h = C.held_weights(dec, days(4), "B", 1)
    assert h["A"].tolist() == [0.0, 1.0, 0.0, 1.0] and h["B"].tolist() == [1.0, 0.0, 1.0, 0.0]
    assert C.held_weights(dec, days(4), "B", 0).equals(dec)
    h2 = C.held_weights(dec, days(4), "B", 2)
    assert h2["A"].tolist() == [0.0, 0.0, 1.0, 0.0] and h2["B"].tolist() == [1.0, 1.0, 0.0, 1.0] and np.allclose(h2.sum(axis=1), 1.0)
    with pytest.raises(ValueError, match="lag"):
        C.held_weights(dec, days(4), "B", -1)


def test_two_asset_weights():
    s = pd.Series([1, 0, 1], days(3))
    w = C.two_asset(s, "UPRO", "CASH")
    assert w["UPRO"].tolist() == [1.0, 0.0, 1.0] and w["CASH"].tolist() == [0.0, 1.0, 0.0]
    assert list(C.two_asset(s, "SPY", "SPY").columns) == ["SPY"]


# ---- the statistics --------------------------------------------------------------------------------------

def test_era_cagr_counts_the_return_of_the_first_session_of_the_era():
    idx = days(100)
    eq = pd.Series(np.r_[np.ones(50), 2.0 * np.ones(50)], idx)           # one jump, on the 51st session
    assert C.era_cagr(eq, idx[50], idx[99]) == pytest.approx(2.0 ** (252 / 50) - 1)       # the jump is the first session's return: it belongs to the era
    assert C.era_cagr(eq, idx[51], idx[99]) == pytest.approx(0.0)


def test_era_log_gap_is_the_monthly_statistic_inside_the_era():
    idx = pd.bdate_range("2000-01-03", periods=900)
    a = pd.Series(1.001 ** np.arange(900), idx)
    b = pd.Series(1.0005 ** np.arange(900), idx)
    got = C.era_log_gap(a, b, "2000-06-01", "2002-06-01")
    assert got == pytest.approx(np.expm1(12 * (np.log(1.001) - np.log(1.0005)) * 21), rel=0.05)   # about 21 sessions a month
    assert C.era_log_gap(a, b, "1990-01-01", "1991-01-01") is None and C.era_log_gap(a, b, None, None) is not None


def test_era_cagr_and_gap():
    idx = days(600)
    a = pd.Series(1.001 ** np.arange(600), idx)
    b = pd.Series(1.0005 ** np.arange(600), idx)
    assert C.era_cagr(a, idx[10], idx[500]) == pytest.approx(1.001 ** 252 - 1, rel=1e-6)
    assert C.era_gap(a, b, idx[10], idx[500]) == pytest.approx(1.001 ** 252 - 1.0005 ** 252)
    assert C.era_cagr(a, "1990-01-01", "1991-01-01") is None and C.era_cagr(a, "2090-01-01", None) is None and C.era_gap(a, b, "1990-01-01", "1991-01-01") is None
    assert C.era_cagr(a, None, None) == pytest.approx(1.001 ** 252 - 1, rel=1e-6)


def test_monthly_gap_grid_share_rank_and_the_frozen_rule():
    idx = days(400)
    a = pd.Series(1.001 ** np.arange(400), idx)
    b = pd.Series(1.0005 ** np.arange(400), idx)
    d = C.monthly_gap(a, b)
    assert (d > 0).all()
    cells = {"x": 0.3, "y": 0.1, "z": 0.2}
    assert C.share_beating(cells, 0.15) == pytest.approx(2 / 3) and C.rank_of(cells, "x") == 1 and C.rank_of(cells, "y") == 3
    rule = C.META["decision_rule"]["thresholds"]
    ok = C.decide({"p_cagr": 0.97, "gates": dict.fromkeys(rule["gates"], True), "mdd_gap": -0.01}, rule)
    bad = C.decide({"p_cagr": 0.9, "gates": {**dict.fromkeys(rule["gates"], True), "pbo": False}, "mdd_gap": -0.05}, rule)
    assert ok["swap"] is True and bad["swap"] is False and bad["failed"] == ["p_cagr", "gates", "drawdown"]
