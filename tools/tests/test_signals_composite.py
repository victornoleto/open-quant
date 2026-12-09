"""Composite signals: every answer is computed by hand from a short series; the vote is checked against the relative
study 002; then the contract (0/1, aligned, causal) is checked on random series for every signal."""

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from oq_tools.signals.composite import confirm, dip_shield, dip_shield_panel, rearm, recession_alarm, vote
from oq_tools.signals.trend import ar1_signal, ma_signal, vol_signal


def series(values, start="2000-01-03") -> pd.Series:
    return pd.Series(np.asarray(values, float), pd.bdate_range(start, periods=len(values)))


def votes_of(counts, columns=3) -> pd.DataFrame:
    """Votes whose per-day count of ones is `counts` (the first `count` columns are on)."""
    on = np.arange(columns)[None, :] < np.asarray(counts)[:, None]
    return pd.DataFrame(on.astype(int), pd.bdate_range("2000-01-03", periods=len(counts)))


# ---------- k-of-n vote ----------

def test_vote_by_hand():
    counts = [0, 1, 2, 1, 0, 1, 3, 2, 1]
    v = votes_of(counts)
    assert vote(v, 2).tolist() == [0, 0, 1, 0, 0, 0, 1, 1, 0]  # no memory: count >= 2
    assert vote(v, 2, k_exit=1).tolist() == [0, 0, 1, 1, 0, 0, 1, 1, 1]  # on at 2, off only at 0
    assert vote(v, 3, k_exit=2).tolist() == [0, 0, 0, 0, 0, 0, 1, 1, 0]  # on at 3, off below 2
    assert vote(v, 3).tolist() == [0, 0, 0, 0, 0, 0, 1, 0, 0]
    assert vote(v.astype(bool), 2).tolist() == vote(v, 2).tolist()
    out = vote(v, 2)
    assert out.index.equals(v.index) and out.dtype == int


def test_vote_rejects_what_it_cannot_count():
    v = votes_of([1, 2, 3])
    with pytest.raises(TypeError, match="votes must be a pandas DataFrame"):
        vote(v[0], 1)
    with pytest.raises(TypeError, match="votes must be a pandas DataFrame"):
        vote(v.iloc[:, :0], 1)
    with pytest.raises(ValueError, match="NaN.*fillna"):
        vote(v.astype(float).where(v > 0), 1)
    with pytest.raises(ValueError, match="only 0 and 1"):
        vote(v * 2, 1)
    with pytest.raises(ValueError, match="k must be at least 1"):
        vote(v, 0)
    with pytest.raises(ValueError, match="k_exit must be at least 1"):
        vote(v, 2, k_exit=0)
    with pytest.raises(ValueError, match=r"k \(4\) is more than the 3 votes"):
        vote(v, 4)
    with pytest.raises(ValueError, match=r"k_exit \(3\) must not be above k \(2\)"):
        vote(v, 2, k_exit=3)


# ---------- the vote against the relative study 002 ----------

def test_vote_k2_is_the_vote2_of_the_relative_study_002():
    rng = np.random.default_rng(5)
    r = rng.normal(0.0003, 0.03, 600)
    r[200:260] = 0  # flat stretches
    r[400:430] = 0
    px = series(100 * np.exp(np.cumsum(r)))
    # the expressions of strategies.votes in studies/002 (sma200, sma50, vol21, ar1_30), copied
    ret = px.pct_change()
    ref = pd.DataFrame({"sma200": px > px.rolling(200).mean(), "sma50": px > px.rolling(50).mean(),
                        "vol21": ret.rolling(21).std() * np.sqrt(252) < 0.40,
                        "ar1_30": ret.rolling(30).corr(ret.shift(1)) > 0})
    ours = pd.DataFrame({"sma200": ma_signal(px, 200), "sma50": ma_signal(px, 50),
                         "vol21": vol_signal(px, 21, 0.40), "ar1_30": ar1_signal(px, 30)})
    for column in ref:
        pd.testing.assert_series_equal(ours[column], ref[column].astype(int), check_names=False)
        assert 0 < ours[column].sum() < len(ours)
    expected = (ref.sum(axis=1) >= 2).astype(int)
    assert 0 < expected.sum() < len(expected)
    pd.testing.assert_series_equal(vote(ours, 2), expected, check_names=False)


# ---------- rearm ----------

def test_rearm_by_hand():
    state = series([0, 0, 0, 1, 1, 1, 1, 0, 1, 1])
    # the turn on day 3 follows 3 zeros: days 3 and 4 are armed; the turn on day 8 follows only 1 zero
    assert rearm(state, 3, 2).tolist() == [0, 0, 0, 1, 1, 0, 0, 0, 0, 0]
    assert rearm(state, 1, 2).tolist() == [0, 0, 0, 1, 1, 0, 0, 0, 1, 1]
    assert rearm(state, 4, 2).tolist() == [0] * 10  # no run of 4 zeros before a turn


def test_rearm_window_past_the_end_and_overlapping_windows():
    assert rearm(series([0, 0, 1]), 2, 5).tolist() == [0, 0, 1]
    # turns on days 2 and 4, windows of 3 days: days 2-4 and 4-6 run together
    assert rearm(series([0, 0, 1, 0, 1, 1, 1, 1]), 1, 3).tolist() == [0, 0, 1, 1, 1, 1, 1, 0]
    assert rearm(series([1, 1, 1]), 1, 2).tolist() == [0, 0, 0]  # on from the start: no turn
    out = rearm(series([0, 1]), 1, 1)
    assert out.dtype == int and out.index.equals(series([0, 1]).index)


def test_rearm_rejects_what_it_cannot_read():
    s = series([0, 1, 0, 1])
    with pytest.raises(TypeError, match="state must be a pandas Series"):
        rearm([0, 1], 1, 1)
    with pytest.raises(ValueError, match="strictly increasing"):
        rearm(s.iloc[::-1], 1, 1)
    with pytest.raises(ValueError, match="NaN"):
        rearm(s.where(s > 0), 1, 1)
    with pytest.raises(ValueError, match="only 0 and 1"):
        rearm(s + 1, 1, 1)
    with pytest.raises(ValueError, match="t_crash must be at least 1"):
        rearm(s, 0, 1)
    with pytest.raises(ValueError, match="d_arm must be at least 1"):
        rearm(s, 1, 0)


# ---------- recession alarm ----------

SESSIONS = pd.bdate_range("2001-01-01", "2002-06-28")  # 18 months


def monthly_levels(index: pd.DatetimeIndex, by_month: dict[str, float], default: float) -> pd.Series:
    return pd.Series([by_month.get(str(d.to_period("M")), default) for d in index], index)


def test_recession_alarm_curve_inverted_in_one_month():
    # the spread is -1 only in 2001-02: the alarm covers the 2 closed months after it, not the month itself
    long_rate = monthly_levels(SESSIONS, {"2001-02": 1.0}, 3.0)
    short_rate = pd.Series(2.0, SESSIONS)
    flat_jobs = pd.Series(5.0, pd.date_range("2001-01-01", "2002-06-01", freq="MS"))
    out = recession_alarm(long_rate, short_rate, flat_jobs, SESSIONS, curve_months=2, lag=3)
    months = SESSIONS.to_period("M").astype(str)
    expected = np.isin(months, ["2001-03", "2001-04"]).astype(int)
    expected[:3] = 1  # the first `lag` sessions have no unemployment reading yet: alarm on
    assert out.tolist() == expected.tolist()
    assert out.index.equals(SESSIONS) and out.dtype == int


def test_recession_alarm_unemployment_rise_is_seen_lag_sessions_late():
    long_rate, short_rate = pd.Series(3.0, SESSIONS), pd.Series(2.0, SESSIONS)
    jobs = pd.Series(5.0, pd.date_range("2001-01-01", "2002-06-01", freq="MS"))
    jobs["2002-01-01"] = 5.5  # above 2001-01 (5.0): a rise stamped on 2002-01 only; 2002-02 is back to 5.0
    out = recession_alarm(long_rate, short_rate, jobs, SESSIONS, curve_months=2, lag=3)
    on, off = SESSIONS.get_loc(pd.Timestamp("2002-01-01")), SESSIONS.get_loc(pd.Timestamp("2002-02-01"))
    expected = np.zeros(len(SESSIONS), int)
    expected[:3] = 1
    expected[on + 3:off + 3] = 1  # from 3 sessions after the stamp until 3 sessions after the next one
    assert out.tolist() == expected.tolist()


def test_recession_alarm_first_session_of_a_month_without_rates_still_sees_the_inversion():
    sessions = pd.bdate_range("2001-01-01", "2001-03-05")
    long_rate = pd.Series(np.where(sessions.month == 2, 1.0, 3.0), sessions)
    long_rate, short_rate = long_rate[:"2001-02-28"], pd.Series(2.0, sessions)[:"2001-02-28"]  # March not published
    jobs = pd.Series(5.0, pd.date_range("2001-01-01", "2001-03-01", freq="MS"))
    out = recession_alarm(long_rate, short_rate, jobs, sessions, curve_months=2, lag=3)
    assert out["2001-02-28"] == 0
    assert out["2001-03-01":].tolist() == [1, 1, 1]  # the inversion of February, read from the 1st of March


def test_recession_alarm_edges():
    empty = pd.Series([], pd.DatetimeIndex([]), dtype=float)
    sessions = pd.bdate_range("2001-01-01", periods=5)
    # no data at all: no curve alarm, and unemployment unknown means alarm on
    assert recession_alarm(empty, empty, empty, sessions, lag=0).tolist() == [1] * 5
    assert recession_alarm(empty, empty, empty, sessions[:0]).empty
    # rates with NaN and a negative spread on the same days as NaN do not blow up
    long_rate = pd.Series([1.0, np.nan, -1.0, 3.0, 3.0], sessions)
    short_rate = pd.Series([2.0, 2.0, 2.0, np.nan, 2.0], sessions)
    jobs = pd.Series([5.0] * 14, pd.date_range("2000-01-01", "2001-02-01", freq="MS"))
    # January's mean spread: days 0 and 2 -> (-1 + -3)/2 < 0, days 1 and 3 dropped, day 4 is +1: mean -1 < 0
    # January is inverted but it is the same month as every session: no curve alarm, no rise, lag 0
    assert recession_alarm(long_rate, short_rate, jobs, sessions, lag=0).tolist() == [0] * 5


def test_recession_alarm_rejects_what_it_cannot_read():
    ok = pd.Series(1.0, SESSIONS)
    jobs = pd.Series(5.0, pd.date_range("2001-01-01", periods=3, freq="MS"))
    with pytest.raises(TypeError, match="long_rate must be a pandas Series"):
        recession_alarm([1.0], ok, jobs, SESSIONS)
    with pytest.raises(ValueError, match="strictly increasing"):
        recession_alarm(ok, ok.iloc[::-1], jobs, SESSIONS)
    with pytest.raises(ValueError, match="unemployment must be indexed by dates"):
        recession_alarm(ok, ok, pd.Series([5.0, 5.0]), SESSIONS)
    with pytest.raises(TypeError, match="index must be a DatetimeIndex"):
        recession_alarm(ok, ok, jobs, list(SESSIONS))
    with pytest.raises(ValueError, match="index must be strictly increasing"):
        recession_alarm(ok, ok, jobs, SESSIONS[::-1])
    with pytest.raises(ValueError, match="curve_months must be at least 1"):
        recession_alarm(ok, ok, jobs, SESSIONS, curve_months=0)
    with pytest.raises(ValueError, match="lag must be at least 0"):
        recession_alarm(ok, ok, jobs, SESSIONS, lag=-1)


# ---------- dip + shield ----------

CALM = {"vol": 1e9}  # a volatility cap nothing reaches: the shield stays off
SMA2 = {"sma": 2, "band": 0.5, "rsi_len": 2, "rsi_buy": 0.0, "rising": 0, "stop": 0.5, **CALM}


def columns(out: pd.DataFrame) -> dict[str, list[int]]:
    return {c: out[c].tolist() for c in out}


def test_dip_shield_trend_crosses_the_band_on_exact_edges():
    # sma 2, band 0.5 (exact in binary). The average and the edges, day by day, from day 1:
    # d1 avg 1 (edge 1.5) 1 -> off; d2 avg 6.5 (edge 9.75) 12 -> ON; d3 avg 12 (lower edge 6) 12 stays;
    # d4 avg 8, lower edge 4: the close 4 is exactly on it, and the exit is strict -> still ON;
    # d5 avg 2.5, lower edge 1.25: 1 is below -> OFF; d6 avg 1 (edge 1.5) off;
    # d7 avg 2 (upper edge 3): 3 is exactly on it, the entry is strict -> off; d8 avg 6.5 (edge 9.75): 10 -> ON
    px = series([1, 1, 12, 12, 4, 1, 1, 3, 10])
    out = dip_shield(px, **SMA2)
    assert out["trend"].tolist() == [0, 0, 1, 1, 1, 0, 0, 0, 1]
    assert out["dip"].tolist() == [0] * 9 and out["shield"].tolist() == [0] * 9 and out["half"].tolist() == [0] * 9
    assert list(out.columns) == ["trend", "dip", "shield", "half"] and (out.dtypes == int).all()
    assert out.index.equals(px.index)


def test_dip_shield_dip_ends_on_the_exact_stop_and_buys_again():
    # sma 3, band 0.25, rsi_len 2, stop 0.25. Falling closes: RSI 0 from day 2.
    # d2 avg 9, close 8, RSI 0 < 30 -> DIP, entry 8. d3 close 7: 7/8 - 1 = -0.125, holds.
    # d4 close 6: 6/8 - 1 = -0.25, exactly the stop -> OFF. d5 OFF again, RSI 0 -> DIP at 6.
    # d6 close 20 > 10.67 * 1.25: ON (the dip hands over to the trend)
    px = series([10, 9, 8, 7, 6, 6, 20])
    out = dip_shield(px, sma=3, band=0.25, rsi_len=2, rsi_buy=30, rising=0, stop=0.25, **CALM)
    assert out["dip"].tolist() == [0, 0, 1, 1, 0, 1, 0]
    assert out["trend"].tolist() == [0, 0, 0, 0, 0, 0, 1]


def test_dip_shield_needs_a_rising_average_to_buy():
    # rsi_len 1: the RSI is 0 on any down day. [20, 10, 9]: the 2-day average is 15 then 9.5, falling
    falling = series([20, 10, 9])
    base = {"sma": 2, "band": 0.5, "rsi_len": 1, "rsi_buy": 30, "stop": 0.5, **CALM}
    assert dip_shield(falling, rising=0, **base)["dip"].tolist() == [0, 1, 1]
    assert dip_shield(falling, rising=1, **base)["dip"].tolist() == [0, 0, 0]
    # [10, 20, 19]: the average goes 15, 19.5 (up) while the close falls: bought on day 2 only
    assert dip_shield(series([10, 20, 19]), rising=1, **base)["dip"].tolist() == [0, 0, 1]
    # compared with the average 3 sessions ago, which does not exist yet: no buy
    assert dip_shield(series([10, 20, 19]), rising=3, **base)["dip"].tolist() == [0, 0, 0]


def test_dip_shield_shield_and_half():
    # log returns 0, -.2, -.2, -.2, -.5, -.9, -.9, +.5 from day 1; the 2-day volatility is proportional to the gap
    # between two consecutive returns, so a crisis (cap 40%) is any gap above .036, and an equal pair is calm.
    # The RSI (n=1) is 0 on every down day. Crisis days: 2, 5, 6, 8 (gaps .2, .3, .4, 1.4); days 3, 4, 7 are calm.
    # Panic counter: d2 1, d3 0, d4 0, d5 1, d6 2 -> half, d7 0, d8 up day (RSI 100) 0.
    logs = np.array([0, 0, -0.2, -0.2, -0.2, -0.5, -0.9, -0.9, 0.5])
    px = series(100 * np.exp(np.cumsum(logs)))
    out = dip_shield(px, sma=3, rsi_len=1, vol=0.40, vol_len=2, panic_days=2)
    assert out["shield"].tolist() == [0, 0, 1, 0, 0, 1, 1, 0, 1]
    assert out["half"].tolist() == [0, 0, 0, 0, 0, 0, 1, 0, 0]
    # panic_days=1: every crisis day with a low RSI is half; day 8 has an RSI of 100
    assert dip_shield(px, sma=3, rsi_len=1, vol=0.40, vol_len=2, panic_days=1)["half"].tolist() == \
        [0, 0, 1, 0, 0, 1, 1, 0, 0]
    # a higher panic RSI line never changes the RSI-100 day; a line of 0 turns the panic off
    assert dip_shield(px, sma=3, rsi_len=1, vol=0.40, vol_len=2, panic_days=1, panic_rsi=0)["half"].sum() == 0


def test_dip_shield_rejects_what_it_cannot_run():
    px = series([1, 2, 3, 4])
    with pytest.raises(TypeError, match="prices must be a pandas Series"):
        dip_shield([1, 2, 3])
    with pytest.raises(ValueError, match="positive and finite"):
        dip_shield(series([1, -2, 3]))
    for bad in ({"sma": 0}, {"rsi_len": 0}, {"vol_len": 1}, {"panic_days": 0}):
        with pytest.raises(ValueError, match="must be at least"):
            dip_shield(px, **bad)
    with pytest.raises(ValueError, match="rising must be at least 0"):
        dip_shield(px, rising=-1)
    for bad in ({"band": -0.1}, {"band": 1}, {"stop": 0}, {"stop": 1}, {"vol": 0}, {"vol": np.inf},
                {"rsi_buy": 101}, {"panic_rsi": -1}, {"band": np.nan}):
        with pytest.raises(ValueError, match="out of range"):
            dip_shield(px, **bad)
    assert dip_shield(series([1, 2]), sma=5).shape == (2, 4)  # shorter than every window: all zeros
    assert dip_shield(series([1, 2]), sma=5).to_numpy().sum() == 0


# ---------- dip_shield_panel: the same machine over many paths at once ----------

PANEL_CASES = (
    {},
    {"sma": 20, "band": 0.02, "rsi_len": 5, "rsi_buy": 35, "rising": 10, "stop": 0.01, "vol": 0.30, "vol_len": 5},
    {"sma": 30, "band": 0.0, "rsi_len": 3, "rsi_buy": 45, "rising": 0, "stop": 0.03, "vol": 0.15, "vol_len": 10, "panic_rsi": 50, "panic_days": 3},
    {"sma": 2, "band": 0.5, "rsi_len": 1, "rsi_buy": 50, "rising": 1, "stop": 0.25, "vol": 0.40, "vol_len": 2, "panic_days": 1},
)


def walks(paths: int = 6, n: int = 450, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    vol = rng.uniform(0.006, 0.05, paths)           # calm and violent paths: the shield, the panic and the stop all fire somewhere
    steps = rng.normal(0.0002, 1.0, (n, paths)) * vol
    return pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), pd.bdate_range("2000-01-03", periods=n))


@pytest.mark.parametrize("kw", PANEL_CASES)
def test_dip_shield_panel_is_dip_shield_column_by_column(kw):
    px = walks()
    out = dip_shield_panel(px, **kw)
    assert list(out) == ["trend", "dip", "shield", "half"]
    for name, frame in out.items():
        assert frame.shape == px.shape and frame.index.equals(px.index) and frame.columns.equals(px.columns)
        assert (frame.dtypes == np.int8).all()
    for c in px:
        one = dip_shield(px[c], **kw)
        for name in one:
            assert out[name][c].tolist() == one[name].tolist(), (c, name, kw)
    assert sum(int(out[k].to_numpy().sum()) for k in ("dip", "shield", "half")) > 0       # the cases do reach the dip, shield and panic states


def test_dip_shield_panel_on_the_exact_edges_and_with_one_column():
    px = pd.DataFrame({"a": series([1, 1, 12, 12, 4, 1, 1, 3, 10]), "b": series([10, 20, 19, 19, 25, 30, 20, 9, 8])})
    out = dip_shield_panel(px, sma=2, band=0.5, rsi_len=1, rising=0, stop=0.25, vol=0.40, vol_len=2)
    for c in px:
        assert out["trend"][c].tolist() == dip_shield(px[c], sma=2, band=0.5, rsi_len=1, rising=0, stop=0.25, vol=0.40, vol_len=2)["trend"].tolist()
    assert out["trend"]["a"].tolist() == [0, 0, 1, 1, 1, 0, 0, 0, 1]                      # the strict exit and the strict entry, as in dip_shield
    solo = dip_shield_panel(px[["a"]], **PANEL_CASES[1])
    assert solo["trend"].shape == (9, 1) and solo["trend"]["a"].tolist() == dip_shield(px["a"], **PANEL_CASES[1])["trend"].tolist()
    short = dip_shield_panel(px, sma=50)                                                  # shorter than every window: all zeros
    assert all(int(f.to_numpy().sum()) == 0 for f in short.values())


def test_dip_shield_panel_is_causal():
    px = walks(paths=3, n=300, seed=5)
    full = dip_shield_panel(px, **PANEL_CASES[1])
    cut = dip_shield_panel(px.iloc[:200], **PANEL_CASES[1])
    for k in full:
        assert (full[k].iloc[:200].to_numpy() == cut[k].to_numpy()).all()


def test_dip_shield_panel_rejects_what_it_cannot_run():
    px = walks(paths=2, n=30)
    with pytest.raises(TypeError, match="prices must be a pandas DataFrame"):
        dip_shield_panel(px["a" if "a" in px else 0])
    with pytest.raises(ValueError, match="positive and finite"):
        dip_shield_panel(px.assign(**{"bad": -1.0}))
    gap = px.copy()
    gap.iloc[3, 0] = np.nan
    with pytest.raises(ValueError, match="positive and finite"):
        dip_shield_panel(gap)
    with pytest.raises(ValueError, match="strictly increasing"):
        dip_shield_panel(px.iloc[::-1])
    with pytest.raises(ValueError, match="at least one path"):
        dip_shield_panel(px.iloc[:, :0])
    for bad in ({"sma": 0}, {"rsi_len": 0}, {"vol_len": 1}, {"panic_days": 0}):
        with pytest.raises(ValueError, match="must be at least"):
            dip_shield_panel(px, **bad)
    with pytest.raises(ValueError, match="rising must be at least 0"):
        dip_shield_panel(px, rising=-1)
    for bad in ({"band": -0.1}, {"band": 1}, {"stop": 0}, {"stop": 1}, {"vol": 0}, {"vol": np.inf}, {"rsi_buy": 101}, {"panic_rsi": -1}, {"band": np.nan}):
        with pytest.raises(ValueError, match="out of range"):
            dip_shield_panel(px, **bad)


# ---------- the contract on every signal: 0/1, aligned, causal ----------

def random_prices(n: int = 400, seed: int = 0) -> pd.Series:
    return series(100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0.0003, 0.012, n))))


def trend_votes(p: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({"a": ma_signal(p, 10), "b": ma_signal(p, 40), "c": ar1_signal(p, 20),
                         "d": vol_signal(p, 20, 0.2)})


def shield(p: pd.Series, column: str) -> pd.Series:
    return dip_shield(p, sma=30, band=0.01, rsi_len=5, rsi_buy=40, rising=0, stop=0.03, vol=0.15, vol_len=10,
                      panic_rsi=45, panic_days=2)[column]


def macro(p: pd.Series) -> pd.Series:
    """The alarm on inputs that are causal functions of `p`: a rate spread, and a monthly rate stamped on the month
    but holding the previous month's close."""
    spread = (p.rolling(5).mean() / p.rolling(30).mean() - 1) * 100
    jobs = -np.log(p.resample("MS").last()).shift(1)
    return recession_alarm(2 + spread, pd.Series(2.0, p.index), jobs, p.index, curve_months=3, lag=20)


SIGNALS = {
    "vote": lambda p: vote(trend_votes(p), 2),
    "vote_hysteresis": lambda p: vote(trend_votes(p), 3, k_exit=1),
    "rearm": lambda p: rearm(ma_signal(p, 40), 5, 10),
    "dip_shield_trend": lambda p: shield(p, "trend"),
    "dip_shield_dip": lambda p: shield(p, "dip"),
    "dip_shield_shield": lambda p: shield(p, "shield"),
    "dip_shield_half": lambda p: shield(p, "half"),
    "recession_alarm": macro,
}


@pytest.mark.parametrize("name", SIGNALS)
def test_signals_do_not_look_ahead(name):
    signal, px = SIGNALS[name], random_prices(600)
    full = signal(px)
    assert 0 < full.sum() < len(full)
    for k in (1, 5, 20, 41, 100, 250, 399, 599):
        pd.testing.assert_series_equal(signal(px.iloc[:k]), full.iloc[:k])  # truncating the future changes nothing
        shocked = px.copy()
        shocked.iloc[k:] *= 3  # nor does rewriting it
        pd.testing.assert_series_equal(signal(shocked).iloc[:k], full.iloc[:k])


@pytest.mark.parametrize("name", SIGNALS)
@given(st.lists(st.floats(0.01, 1e6), min_size=1, max_size=120))
def test_signals_are_zero_one_aligned_ints(name, values):
    px = series(values)
    out = SIGNALS[name](px)
    assert out.index.equals(px.index)
    assert out.dtype == int
    assert set(out.unique()) <= {0, 1}


# ---------- confirm: k closes in a row ----------

def test_confirm_by_hand():
    s = series([0, 1, 1, 0, 1, 1, 1, 0, 0, 0, 1], "2001-01-01").astype(int)
    assert confirm(s, 1).tolist() == s.tolist()
    # k = 2: on after two 1s in a row, off after two 0s in a row
    assert confirm(s, 2).tolist() == [0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0]
    assert confirm(s, 3).tolist() == [0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0]


@pytest.mark.parametrize("k", [1, 2, 3, 5])
def test_confirm_is_the_vote_over_the_state_and_its_lags(k):
    rng = np.random.default_rng(k)
    state = pd.DataFrame(rng.integers(0, 2, (300, 4)), pd.bdate_range("2000-01-03", periods=300), columns=list("abcd"))
    got = confirm(state, k)
    assert got.shape == state.shape and list(got.columns) == list("abcd")
    for c in state:
        votes = pd.concat([state[c].shift(i) for i in range(k)], axis=1).fillna(0).astype(int)
        pd.testing.assert_series_equal(got[c], vote(votes, k, k_exit=1), check_names=False)
        pd.testing.assert_series_equal(confirm(state[c], k), got[c], check_names=False)


def test_confirm_longer_than_the_series_never_turns_on():
    assert confirm(series([1, 1, 1], "2001-01-01").astype(int), 5).tolist() == [0, 0, 0]


def test_confirm_rejects_what_it_cannot_read():
    with pytest.raises(TypeError, match="Series or DataFrame"):
        confirm([0, 1, 1], 2)
    with pytest.raises(ValueError, match="NaN"):
        confirm(series([0, np.nan, 1]), 2)
    with pytest.raises(ValueError, match="0 and 1"):
        confirm(series([0, 2, 1]), 2)
    with pytest.raises(ValueError, match="at least 1"):
        confirm(series([0, 1]).astype(int), 0)
