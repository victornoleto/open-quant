"""Rules of study trend-sleeve/012 on synthetic data: offline, no store."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rules as R  # noqa: E402
import scripts as S  # noqa: E402


def walk(seed: int, drift=0.0004, vol=0.012, n=1500, start="2000-01-03") -> pd.Series:
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(drift, vol, n))), pd.bdate_range(start, periods=n))


def ohlcv(seed: int, n=500, start="2000-01-03") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=n)
    c = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, n)))
    o = c * np.exp(rng.normal(0, 0.003, n))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.004, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.004, n)))
    return pd.DataFrame({"open": o, "high": h, "low": lo, "close": c, "volume": rng.integers(1_000, 5_000, n).astype(float)}, index=idx)


def same_before(full: pd.DataFrame | pd.Series, cut: pd.DataFrame | pd.Series) -> None:
    """The rows of the cut run equal the same rows of the full run: nothing after t changes what was decided at t."""
    a = full.loc[cut.index]
    pd.testing.assert_frame_equal(a.to_frame() if isinstance(a, pd.Series) else a, cut.to_frame() if isinstance(cut, pd.Series) else cut, check_dtype=False, check_freq=False)


# ---------- the 65 configurations ----------

def test_cells_count_and_families():
    c = R.cells()
    assert len(c) == 65
    for fam, n in R.FAMILY_COUNTS.items():
        assert sum(1 for v in c.values() if v == fam) == n


def test_cells_match_the_preregistration():
    assert list(R.cells()) == list(R.meta()["rules"])
    assert R.meta()["n_trials"] == 65
    assert {k: v["family"] for k, v in R.meta()["rules"].items()} == R.cells()


def test_check_sums_rejects_a_book_that_does_not_add_up():
    idx = pd.bdate_range("2020-01-01", periods=3)
    R.check_sums(pd.DataFrame({"A": [1.0, 0.5, 0.0], "B": [0.0, 0.5, 1.0]}, index=idx))
    with pytest.raises(ValueError, match="do not sum to 1"):
        R.check_sums(pd.DataFrame({"A": [1.0, 0.5, 0.0], "B": [0.0, 0.4, 1.0]}, index=idx))


def test_helpers():
    idx = pd.bdate_range("2020-01-01", "2020-03-31")
    me = R.month_ends(idx)
    assert list(me) == [pd.Timestamp("2020-01-31"), pd.Timestamp("2020-02-28"), pd.Timestamp("2020-03-31")]
    s = pd.Series([1.0, 2.0], [pd.Timestamp("2020-01-02"), pd.Timestamp("2020-01-06")])
    x = R.on_calendar(s, idx[:6])
    assert x.iloc[0] != x.iloc[0] and x.loc["2020-01-03"] == 1.0 and x.loc["2020-01-07"] == 2.0   # NaN before the first observation, then repeated
    w = R.two(pd.Series([1, 0, 1], idx[:3]), "A", "B")
    assert list(w.A) == [1, 0, 1] and list(w.B) == [0, 1, 0]


# ---------- Carlson ----------

def test_carlson_momentum_and_the_strict_hurdle():
    idx = pd.bdate_range("2001-01-01", periods=900)
    up = pd.Series(100 * 1.0005 ** np.arange(900), idx)
    down = pd.Series(100 * 0.9995 ** np.arange(900), idx)
    w = R.carlson(up, None, idx)
    assert w.iloc[0].CASH == 1.0                       # no momentum yet
    last = w.iloc[-1]
    assert last.BTAL == 0.75 and last.QLD == 0.25 and last.CASH == 0.0
    assert R.carlson(down, None, idx).iloc[-1].BTAL == 0.25
    tie = R.carlson(up, up, idx).iloc[-1]              # momentum equal to the hurdle's is not above it
    assert tie.BTAL == 0.25 and tie.QLD == 0.75
    R.check_sums(w)


def test_carlson_decides_at_month_ends_only():
    idx = pd.bdate_range("2001-01-01", periods=900)
    px = walk(5, n=900, start="2001-01-01")
    w = R.carlson(px, None, idx)
    changed = w.ne(w.shift()).any(axis=1)
    assert set(w.index[changed][1:]) <= set(R.month_ends(idx)) | set(idx[1:][np.isin(idx[:-1], R.month_ends(idx))])


# ---------- four-signal ----------

def sig_frame(rows):
    return pd.DataFrame(rows, columns=list("TSVCD"), index=pd.bdate_range("2020-01-01", periods=len(rows))).astype(bool)


def test_four_signal_vote_mapping_and_defence():
    sig = sig_frame([(1, 1, 1, 1, 0), (1, 1, 1, 0, 0), (1, 1, 0, 0, 1), (1, 1, 0, 0, 0), (0, 0, 0, 0, 1)])
    w = R.fs4_daily(sig)
    assert list(w.LEV) == [1.0, 0.5, 0.0, 0.0, 0.0]     # 4 votes UPRO, 3 half, 2 or fewer defence
    assert list(w.UNL) == [0.0, 0.5, 0.0, 0.0, 0.0]
    assert list(w.TLT) == [0.0, 0.0, 1.0, 0.0, 1.0]     # the defence is TLT when the duration vote is on
    assert list(w.CASH) == [0.0, 0.0, 0.0, 1.0, 0.0]
    R.check_sums(w)
    assert R.fs4_daily(sig, defence="CASH").CASH.iloc[2] == 1.0 and R.fs4_daily(sig, defence="IEF").IEF.iloc[2] == 1.0
    t = R.fs4_daily(sig, "TREND")
    assert list(t.LEV) == [1.0, 1.0, 1.0, 1.0, 0.0]


def test_four_signal_review_phases():
    idx = pd.bdate_range("2009-06-01", periods=400)
    pos = np.flatnonzero(R.review_days(idx, 0))
    assert idx[pos[(pos - idx.searchsorted(R.FS4_ANCHOR)) == 0]][0] == R.FS4_ANCHOR
    assert set(np.diff(pos)) == {5}
    assert sum(R.review_days(idx, k).sum() for k in range(5)) == len(idx)
    rng = np.random.default_rng(1)
    sig = pd.DataFrame(rng.random((400, 5)) > 0.4, index=idx, columns=list("TSVCD"))
    tg = R.fs4_daily(sig)
    held = R.at_reviews(tg, 2)
    assert (held.loc[: idx[0 + int(np.flatnonzero(R.review_days(idx, 2))[0]) - 1]] == [0, 0, 0, 0, 1]).all(axis=None) if np.flatnonzero(R.review_days(idx, 2))[0] > 0 else True
    first = int(np.flatnonzero(R.review_days(idx, 2))[0])
    assert (held.iloc[first] == tg.iloc[first]).all() and (held.iloc[first + 4] == tg.iloc[first]).all()   # held for five sessions
    pd.testing.assert_frame_equal(R.staggered(tg), sum(R.at_reviews(tg, k) for k in range(5)) / 5)
    R.check_sums(R.staggered(tg))


def test_four_signal_variants_sum_and_columns():
    idx = pd.bdate_range("2009-06-01", periods=300)
    rng = np.random.default_rng(2)
    sig = pd.DataFrame(rng.random((300, 5)) > 0.4, index=idx, columns=list("TSVCD"))
    for name in R.FS4_VARIANTS:
        w = R.four_signal(sig, name)
        R.check_sums(w)
        assert set(w.columns) <= {"UPRO", "SPY", "TLT", "IEF", "CASH"}
    assert "IEF" in R.four_signal(sig, "DEF_IEF").columns and "TLT" not in R.four_signal(sig, "DEF_IEF").columns
    assert "TLT" not in R.four_signal(sig, "DEF_CASH").columns


def test_credit_bull_uses_the_current_observation_in_its_percentile():
    rising = pd.Series(np.arange(300.0), pd.bdate_range("2020-01-01", periods=300))
    c = R.credit_bull(rising)
    assert c.iloc[:251].isna().all()
    assert (c.iloc[251:] == 0).all()                      # a new high is never below the 90th percentile that includes it
    flat = pd.Series(1.0, rising.index)
    flat.iloc[-1] = 0.5
    assert R.credit_bull(flat).iloc[-1] == 1.0 and R.credit_bull(flat).iloc[-2] == 0.0


def test_duration_vote_reads_the_20_year_through_the_hole():
    idx = pd.bdate_range("2000-01-03", "2012-12-31")
    d30 = pd.Series(np.linspace(3, 6, len(idx)), idx)    # rising yield: never below its average
    d20 = pd.Series(np.linspace(6, 3, len(idx)), idx)    # falling yield: always below
    d30 = d30[(d30.index < R.FS4_GAP30[0]) | (d30.index > R.FS4_GAP30[1])]
    out = R.duration_ok(d30, d20)
    gap = out[(out.index >= R.FS4_GAP30[0]) & (out.index <= R.FS4_GAP30[1] - pd.Timedelta(days=60))]
    assert len(gap) > 0 and (gap == 1.0).all()
    assert (out[out.index > pd.Timestamp("2008-01-01")] == 0.0).all()


def test_fs4_signals_shapes_and_missing_vix3m():
    spy = walk(3, n=700, start="2008-01-02")
    flat = pd.Series(1.0, spy.index)
    sig = R.fs4_signals(spy, flat * 20, flat * 25, walk(4, n=700, start="2008-01-02"), flat * 3, flat * 3)
    assert list(sig.columns) == list("TSVCD") and sig.dtypes.eq(bool).all()
    assert sig.V.all()                                    # 20 / 25 = 0.8 is bullish
    empty = pd.Series(dtype=float)
    assert R.fs4_signals(spy, flat * 20, empty, flat, flat, flat).V.all()   # no VIX3M: counted bullish


# ---------- chimeric asset allocation ----------

def caa_prices(n=620, seed=0, drifts=None):
    idx = pd.bdate_range("2005-01-03", periods=n)
    u = R.CAA_UNIVERSES["LISTED"]
    cols = u["off"] + u["def"] + ["TIP"]
    out = {}
    for i, c in enumerate(cols):
        d = (drifts or {}).get(c, 0.0002 * (i + 1) if c in u["off"] else 0.0001)
        out[c] = pd.Series(100 * np.exp(d * np.arange(n)), idx)
    return pd.DataFrame(out)


def caa_mom(h, **over):
    m = pd.Series(0.05, h.columns)
    m["IEF"], m["SGOV"] = 0.02, 0.01
    for k, v in over.items():
        m[k] = v
    return m


def test_caa_picks_the_top_four_and_sends_empty_slots_to_the_stronger_defence():
    h = caa_prices().iloc[-253:]
    w = R.caa_decide(h, caa_mom(h), universe="LISTED", variant="NOCORR")
    assert w == {"ERX": 0.25, "UGL": 0.25, "EDV": 0.25, "TMF": 0.25}   # the drifts rank the last four assets highest
    w = R.caa_decide(h, caa_mom(h, TMF=-0.1), universe="LISTED", variant="NOCORR")
    assert w == {"ERX": 0.25, "UGL": 0.25, "EDV": 0.25, "IEF": 0.25}   # a negative 13612U empties the slot; IEF's is above SGOV's
    w = R.caa_decide(h, caa_mom(h, TMF=-0.1, IEF=0.0), universe="LISTED", variant="NOCORR")
    assert w["SGOV"] == 0.25
    assert R.caa_decide(h, caa_mom(h), universe="LISTED", variant="TOP3")["TMF"] == pytest.approx(1 / 3)
    assert len(R.caa_decide(h, caa_mom(h), universe="LISTED", variant="TOP5")) == 5


def test_caa_canary():
    h = caa_prices().iloc[-253:]
    bad = caa_mom(h, TIP=-0.05)
    std = R.caa_decide(h, bad, universe="LISTED", variant="NOCORR")
    assert std == {"UGL": 0.25, "EDV": 0.25, "TMF": 0.25, "IEF": 0.25}    # ERX is outside the top three: diversifiers only, the empty slot to the defence
    assert R.caa_decide(h, bad, universe="LISTED", variant="FULL") == {"IEF": 1.0}
    nocanary = R.caa_decide(h, bad, universe="LISTED", variant="NOCANARY")
    assert nocanary == R.caa_decide(h, caa_mom(h), universe="LISTED", variant="NOCANARY")   # the canary changes nothing for NOCANARY
    assert len(nocanary) == 4 and "IEF" not in nocanary


def test_caa_score_ranks_and_ties():
    h = caa_prices().iloc[-253:][R.CAA_UNIVERSES["LISTED"]["off"]]
    sc = R.caa_score(h, correlation=False)
    assert sc.idxmax() == "TMF" and sc.idxmin() == "UPRO"
    assert sc.between(0, 1).all()
    assert R.caa_score(h, correlation=True, returns_only=True).between(0, 1).all()


def test_caa_series_cash_before_first_decision_sums_and_no_look_ahead():
    px = caa_prices(n=620)
    idx = px.index
    w = R.caa(px, idx)
    R.check_sums(w)
    assert w.iloc[0].CASH == 1.0
    first = w.index[w.CASH < 1][0]
    assert first >= idx[252]                               # a decision needs 253 sessions
    cut = R.caa(px.iloc[:500], idx[:500])
    same_before(w, cut)
    for variant in R.CAA_VARIANTS:
        R.check_sums(R.caa(px, idx, variant="STD" if variant == "UNLEV" else variant))


def test_caa_skips_a_month_with_a_missing_price():
    px = caa_prices(n=620)
    px.iloc[300:303, 0] = np.nan
    w = R.caa(px, px.index)
    R.check_sums(w)


# ---------- GitHub repositories ----------

def test_persist_needs_two_sessions():
    c = pd.Series([1, 1, 0, 1, 1, 1, 0, 0.0])
    assert list(R.persist(c)) == [0, 1, 1, 1, 1, 1, 1, 0]


def test_hysteresis_band():
    dd = pd.Series([np.nan, -0.05, -0.25, -0.15, -0.09, -0.30, -0.12])
    out = R.hysteresis(dd)
    assert np.isnan(out.iloc[0]) and list(out.iloc[1:]) == [1, 0, 0, 1, 0, 0]


def test_gate_goes_flat_in_a_crash_and_needs_two_sessions():
    n = 700
    r = 0.0008 + 0.002 * np.where(np.arange(n) % 2 == 0, 1, -1)
    r[500:505] = -0.07
    px = pd.Series(100 * np.exp(np.cumsum(r)), pd.bdate_range("2000-01-03", periods=n))
    g = R.gate_signal(px)
    assert (g.iloc[:250] == 0).all()
    assert g.iloc[480] == 1.0
    assert g.iloc[506] == 0.0
    assert g.iloc[-1] == 0.0                               # the drawdown stays under -10%: the hysteresis keeps it out


def test_bot_machine_regimes():
    n = 4
    ones = np.ones(n, bool)
    out = R.bot_machine(ones, ones, np.array([0.01, 0.04, 0.032, 0.02]), np.full(n, 20.0), ones)
    assert list(out) == [1.0, 0.0, 0.0, 0.75]              # extreme ATR goes flat, stays flat until 3.0%, then multiplier 0.75
    assert R.bot_machine(ones[:1], ones[:1], np.array([0.01]), np.array([40.0]), ones[:1])[0] == 0.5   # VIX above 35 caps at 0.5
    assert R.bot_machine(np.array([False]), np.array([True]), np.array([0.01]), np.array([20.0]), np.array([True]))[0] == 0.0
    assert R.bot_machine(ones[:1], np.array([False]), np.array([0.01]), np.array([20.0]), ones[:1])[0] == 0.5   # SMA50 under SMA200: half
    mom = R.bot_machine(np.array([False, True]), np.ones(2, bool), np.array([0.01, 0.01]), np.full(2, 20.0), np.array([True, False]))
    assert list(mom) == [0.0, 0.0]                         # coming back from flat needs the 20-day momentum
    assert R.bot_machine(ones[:1], ones[:1], np.array([np.nan]), np.array([20.0]), ones[:1])[0] == 0.0


def test_circuit_breaker_states_and_the_weight_freeze():
    f = R.circuit_breaker_state
    assert f("OK", 0.95, 1) == "OK" and f("OK", 0.79, 1) == "WARNING" and f("OK", 0.69, 1) == "HALT" and f("OK", 0.59, 1) == "STOP"
    assert f("STOP", 0.65, 1) == "STOP" and f("STOP", 0.67, 1) == "OK"
    idx = pd.bdate_range("2020-01-01", periods=40)
    target = pd.Series(1.0, idx)
    ro = pd.Series(0.0, idx)
    ro.iloc[5] = -0.5                                      # a 50% loss in one day trips STOP
    w = R.circuit_breaker(target, ro, pd.Series(0.0, idx))
    assert w.iloc[2] == 1.0
    assert (w.iloc[8:] == w.iloc[8]).all()                 # frozen from the stop on


def test_med41_machine_states():
    med = np.full(6, 100.0)
    slope = np.full(6, 0.0)
    below = np.array([0, 0, 10, 10, 0, 0])
    p = np.array([100.0, 160.0, 70.0, 70.0, 80.0, 100.0])
    out = R.med41_machine(p, med, slope, below)
    assert list(out) == ["normal", "over", "crash", "crash", "normal", "normal"]
    out = R.med41_machine(p, med, np.full(6, 0.5), below)  # a rising median blocks the crash
    assert out[2] == "normal"
    assert R.med41_machine(np.array([1.0]), np.array([0.0]), np.array([0.0]), np.array([0]))[0] is None


def test_med41_state_and_consecutive_below():
    px = walk(7, n=600)
    st = R.med41_state(px)
    assert st.iloc[:249].isna().all() and st.dropna().isin(["normal", "over", "crash"]).all()
    cb = R.consecutive_below(pd.Series([1, 0, 0, 1, 0.0]), pd.Series(0.5, range(5)))
    assert list(cb) == [0, 1, 2, 0, 1]


def test_nfci_is_usable_a_week_late_and_the_veto_cycle():
    idx = pd.bdate_range("2020-01-01", periods=20)
    nf = pd.Series([0.1, 0.5], [pd.Timestamp("2020-01-03"), pd.Timestamp("2020-01-10")])
    d = R.nfci_daily(nf, idx)
    assert np.isnan(d.loc["2020-01-09"]) and d.loc["2020-01-10"] == 0.1 and d.loc["2020-01-16"] == 0.1 and d.loc["2020-01-17"] == 0.5
    x = pd.Series([0.1, 0.5, 0.5, 0.5, 0.3, 0.5])
    crash = pd.Series([False, False, True, False, False, False])
    assert list(R.nfci_veto(x, crash)) == [False, True, True, False, False, True]   # armed, a crash cycle ends it, back at 0.3 it lapses, re-armed by the next cross


def test_dip_lots_and_sale():
    ratio = np.array([1.05, 1.05, 1.05, 0.96, 1.05])
    r = np.array([-0.02, -0.02, 0.0, 0.0, -0.02])
    assert list(R.dip_machine(ratio, r)) == [1, 2, 2, 0, 1]
    assert R.dip_machine(np.full(8, 1.05), np.full(8, -0.02)).max() == 5


def test_boll_switch():
    below = np.array([False, True, False, False, False])
    spy2 = np.array([0.0, 0.0, 0.0, -0.04, 0.0])
    assert list(R.boll_machine(below, spy2)) == [False, True, True, False, False]


def github_inputs():
    qqq, tqqq, spy, tlt = walk(11, n=1700), walk(12, 0.0008, 0.03, n=1700), walk(13, n=1700), walk(14, 0.0002, 0.008, n=1700)
    wk = pd.date_range(qqq.index[0], qqq.index[-1], freq="W-FRI")
    nfci = pd.Series(np.sin(np.arange(len(wk)) / 15), wk)
    vix = pd.Series(20 + 10 * np.sin(np.arange(1700) / 40), qqq.index)
    return dict(qqq=qqq, tqqq=tqqq, spy=spy, tlt=tlt, nfci=nfci, vix=vix)


@pytest.mark.parametrize("rule", R.GITHUB_RULES)
def test_github_rules_sum_to_one_and_do_not_look_ahead(rule):
    kw = github_inputs()
    w = R.github(rule, **kw)
    assert w.index.equals(kw["qqq"].index)
    R.check_sums(w)
    assert (w >= -1e-12).all(axis=None) and (w <= 1 + 1e-12).all(axis=None)
    cut = 1450
    kc = {k: (v.iloc[:cut] if k != "nfci" else v[v.index <= kw["qqq"].index[cut - 1]]) for k, v in kw.items()}
    same_before(w, R.github(rule, **kc))


def test_github_unknown_rule_names_the_choices():
    with pytest.raises(KeyError, match="GATE"):
        R.github("NOPE", **github_inputs())


# ---------- TAA ----------

def test_gem_branches():
    idx = pd.bdate_range("2000-01-03", periods=700)
    up = pd.Series(100 * 1.0006 ** np.arange(700), idx)
    faster = pd.Series(100 * 1.0009 ** np.arange(700), idx)
    down = pd.Series(100 * 0.9995 ** np.arange(700), idx)
    flat = pd.Series(100.0, idx)
    assert R.gem(up, down, flat, flat, idx).iloc[-1].UPRO == 1.0
    assert R.gem(up, faster, flat, flat, idx).iloc[-1].EFOX == 1.0
    assert R.gem(down, down, flat, flat, idx).iloc[-1].IEF == 1.0
    first = R.gem(up, down, flat, flat, idx)
    assert first.iloc[0].IEF == 1.0                         # no signal yet: IEF
    R.check_sums(first)


def test_daa_canary_counts():
    idx = pd.bdate_range("2000-01-03", periods=700)
    up = pd.Series(100 * 1.0006 ** np.arange(700), idx)
    down = pd.Series(100 * 0.9995 ** np.arange(700), idx)
    assert R.daa(up, up, idx).iloc[-1].UPRO == 1.0
    assert R.daa(down, up, idx).iloc[-1].UPRO == 0.5
    assert R.daa(down, down, idx).iloc[-1].IEF == 1.0
    R.check_sums(R.daa(down, up, idx))
    assert R.daa(up, up, idx).iloc[0].IEF == 1.0


def test_buffer_moves_only_to_the_edge():
    opt = pd.Series([0.5, 0.5, 0.9, 0.2, np.nan])
    out = R.buffered(opt, pd.Series(1.0, opt.index))
    assert list(out.iloc[:4]) == pytest.approx([0.5, 0.5, 0.8, 0.3]) and not np.isnan(out.iloc[0])
    assert R.buffered(pd.Series([2.0, 2.0]), pd.Series(1.0, range(2))).max() <= 1.0


@pytest.mark.parametrize("rule", ["EWMAC3", "CARVER_VT", "CARVER_VA"])
def test_carver_rules(rule):
    spy = walk(21, 0.0005, 0.011, n=3000, start="1990-01-02")
    w = R.carver(spy, rule)
    R.check_sums(w)
    assert (w.UPRO.between(0, 1)).all()
    assert (w.UPRO.iloc[:2560] == 0).all()                 # the blended volatility needs 2,560 sessions
    cut = R.carver(spy.iloc[:2900], rule)
    same_before(w, cut)


def test_carver_forecast_is_capped_and_zero_without_a_trend():
    idx = pd.bdate_range("2000-01-03", periods=600)
    flat = pd.Series(100.0, idx)
    sd = pd.Series(0.01, idx)
    assert (R.carver_forecast(flat, sd).abs() < 1e-12).all()
    up = pd.Series(100 * 1.01 ** np.arange(600), idx)
    f = R.carver_forecast(up, sd)
    assert f.max() <= R.CARVER_CAP and f.iloc[-1] == R.CARVER_CAP


def test_taa_dispatch_and_unknown():
    spy = walk(31, n=900)
    idx = spy.index
    for rule in ("EWMAC3",):
        R.check_sums(R.taa(rule, spy=spy, index=idx))
    with pytest.raises(KeyError, match="GEM_LETF"):
        R.taa("NOPE", spy=spy, index=idx)


def test_base_weights():
    idx = pd.bdate_range("2000-01-03", periods=400)
    up = pd.Series(100 * 1.001 ** np.arange(400), idx)
    w = R.base_weights(up)
    R.check_sums(w)
    assert w.iloc[-1].UPRO == 1.0 and w.iloc[0].IEF == 1.0


# ---------- TradingView scripts ----------

def test_latch_semantics():
    base = pd.Series([True, True, True, False, False, False, True])
    top = pd.Series([False, True, False, False, False, False, False])
    bottom = pd.Series([False, False, False, False, True, False, False])
    assert list(S.latch(base, top, bottom)) == [True, False, False, False, True, True, True]
    assert list(S.latch(base, top, None)) == [True, False, False, False, False, False, True]
    assert list(S.latch(base, None, bottom)) == [True, True, True, False, True, True, True]
    assert list(S.latch(base, None, None)) == list(base)


def test_events_land_once_on_the_first_session_on_or_after():
    idx = pd.bdate_range("2020-01-06", periods=6)
    ev = pd.Series([True, False], [pd.Timestamp("2020-01-11"), pd.Timestamp("2020-01-12")])   # a Saturday
    out = S.events_to_sessions(ev, idx)
    assert out.sum() == 1 and out.loc["2020-01-13"]
    st = S.to_sessions(pd.Series([True, False], [pd.Timestamp("2020-01-07"), pd.Timestamp("2020-01-10")]), idx)
    assert list(st) == [False, True, True, True, False, False]


def test_distribution_day_counter_by_hand():
    idx = pd.bdate_range("2020-01-01", periods=5)
    df = pd.DataFrame({"close": [100, 99.5, 99.0, 98.5, 104.5], "volume": [1, 2, 3, 4, 1.0]}, index=idx)
    assert list(S.ddc(df)) == [0, 1, 2, 3, 0]               # three distribution days, then a 5% rally clears them all
    idx = pd.bdate_range("2020-01-01", periods=32)
    df = pd.DataFrame({"close": [100, 99.5] + [99.5] * 30, "volume": [1, 2] + [1.0] * 30}, index=idx)
    out = S.ddc(df)
    assert out.iloc[1] == 1 and out.iloc[25] == 1 and out.iloc[26] == 0   # dropped after 25 bars


def test_pine_helpers_against_pandas():
    x = np.random.default_rng(0).normal(size=60).cumsum()
    s = pd.Series(x)
    np.testing.assert_allclose(S.sma(x, 10)[9:], s.rolling(10).mean().to_numpy()[9:])
    np.testing.assert_allclose(S.highest(x, 7)[6:], s.rolling(7).max().to_numpy()[6:])
    np.testing.assert_allclose(S.lowest(x, 7)[6:], s.rolling(7).min().to_numpy()[6:])
    np.testing.assert_allclose(S.rsum(x, 5)[4:], s.rolling(5).sum().to_numpy()[4:])
    np.testing.assert_allclose(S.stdev(x, 10)[9:], s.rolling(10).std(ddof=0).to_numpy()[9:])
    sh = S.shift(x, 3)
    assert np.isnan(sh[:3]).all() and sh[3] == x[0]
    e = S.ema(x, 10)
    np.testing.assert_allclose(e, s.ewm(span=10, adjust=False).mean().to_numpy(), rtol=1e-9)   # Pine's ta.ema starts on the first value
    r = S.rma(x, 10)                                         # ta.rma starts on the SMA of the first n values
    assert np.isnan(r[:9]).all() and r[9] == pytest.approx(x[:10].mean()) and r[10] == pytest.approx((x[10] + 9 * r[9]) / 10)


@pytest.fixture(scope="module")
def bars() -> pd.DataFrame:
    return ohlcv(1, n=700)


def test_indicators_do_not_look_ahead(bars):
    cut = bars.iloc[:550]
    for name, fn in {"ttr": S.ttr, "fdct": S.fdct, "so": S.synthetic_oscillator, "ddc": S.ddc,
                     "wvf_top": lambda d: S.wvf_events(d, True), "wvf_bottom": lambda d: S.wvf_events(d, False),
                     "topg": S.topg_events, "mlnn": S.mlnn}.items():
        a, b = fn(bars), fn(cut)
        same_before(a.loc[cut.index] if isinstance(a, pd.DataFrame) else a.loc[cut.index], b if isinstance(b, pd.DataFrame) else b)


def test_vcp_percentile_does_not_look_ahead(bars):
    bond = pd.Series(100 * 1.0001 ** np.arange(len(bars)), bars.index)
    full = S.vcp_pctl(bars, bond, lookback=60)
    cut = S.vcp_pctl(bars.iloc[:500], bond.iloc[:500], lookback=60)
    same_before(full, cut)
    assert full.dropna().between(0, 100).all() and full.notna().any()


def test_tv_states_and_weights(bars):
    bond = pd.Series(100 * 1.0001 ** np.arange(len(bars)), bars.index)
    out = S.indicator_outputs(bars, bond)
    base = S.tv_base(bars.close)
    st = S.tv_states("SPX", out, base, bars.index)
    assert list(st) == [f"SPX_{r}" for r in S.TV_RULES] and all(v.dtype == bool and v.index.equals(bars.index) for v in st.values())
    assert st["SPX_VCP"].equals(base)                        # no percentile yet (it needs 1,260 values): the overlay is the base
    for u, (on, off) in S.TV_LEGS.items():
        w = S.tv_weights(u, st["SPX_TTR"])
        assert list(w.columns) == [on, off]
        R.check_sums(w)
