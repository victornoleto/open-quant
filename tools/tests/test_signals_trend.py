"""Trend signals: every answer below is computed by hand from a short series, then the contract (0/1, aligned,
causal) is checked on random series for every signal."""

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from oq_tools.signals.trend import (aroon, aroon_signal, ar1, ar1_signal, band, band_grid, cross_signal, ema, ma_signal,
                                    percentile_rank, realized_vol, roc, roc_signal, rsi, rsi_signal, sma, vol_rank_signal,
                                    vol_signal)


def series(values, start="2000-01-03") -> pd.Series:
    return pd.Series(np.asarray(values, float), pd.bdate_range(start, periods=len(values)))


def ints(values, index) -> pd.Series:
    return pd.Series(np.asarray(values, int), index)


# ---------- averages ----------

def test_sma_by_hand():
    out = sma(series([10, 10, 12, 11, 9]), 2)
    np.testing.assert_allclose(out.to_numpy(), [np.nan, 10, 11, 11.5, 10])


def test_ema_by_hand():
    # span 3 -> alpha 0.5, seeded on the first price: 1, 1.5, 2.25, 3.125; masked until n - 1 prices have passed
    out = ema(series([1, 2, 3, 4]), 3)
    np.testing.assert_allclose(out.to_numpy(), [np.nan, np.nan, 2.25, 3.125])


def test_ma_signal_by_hand():
    px = series([10, 10, 12, 11, 9])
    out = ma_signal(px, 2)
    assert out.tolist() == [0, 0, 1, 0, 0]  # 10 > 10 is false: the tie is off
    assert out.index.equals(px.index) and out.dtype == int


# ---------- hysteresis ----------

def test_band_crosses_the_band_several_times():
    value = series([100, 103, 105, 102, 98, 96.9, 99, 104.5, 97, 96, 104.1, 103])
    reference = series([100] * 12)
    # on above 104, off at 97 or below, the state held in between
    out = band(value, reference, enter=0.04, exit=0.03)
    assert out.tolist() == [0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 1, 1]


def test_band_edges_are_exact():
    value = series([104, 104.0001, 104, 97.0001, 97, 104])
    out = band(value, series([100] * 6), enter=0.04, exit=0.03)
    assert out.tolist() == [0, 1, 1, 1, 0, 0]  # 104 does not turn on, 97 turns off


def test_band_starts_off_inside_the_band():
    out = band(series([100, 100, 98, 105]), series([100] * 4), enter=0.04, exit=0.03)
    assert out.tolist() == [0, 0, 0, 1]


def test_band_warmup_in_the_middle_resets_to_off():
    value = series([105, 105, 105, 100, 100, 105])
    reference = series([100, 100, np.nan, 100, 100, 100])
    out = band(value, reference, enter=0.04, exit=0.03)
    assert out.tolist() == [1, 1, 0, 0, 0, 1]  # the gap switches off, and 100 is inside the band
    nan_value = band(series([105, np.nan, 100]), series([100] * 3), enter=0.04, exit=0.03)
    assert nan_value.tolist() == [1, 0, 0]


def test_band_without_tolerance_has_no_memory():
    out = band(series([1, 2, 2, 3, 1]), series([2] * 5))
    assert out.tolist() == [0, 0, 0, 1, 0]


def test_band_rejects_what_it_cannot_compare():
    ok = series([1, 2, 3])
    with pytest.raises(TypeError, match="value must be a pandas Series"):
        band(np.array([1, 2, 3]), ok)
    with pytest.raises(TypeError, match="reference must be a pandas Series"):
        band(ok, [1, 2, 3])
    with pytest.raises(ValueError, match="same index"):
        band(ok, series([1, 2, 3], start="2001-01-01"))
    with pytest.raises(ValueError, match="negative"):
        band(ok, series([1, -2, 3]))
    for bad in ({"enter": -0.01}, {"enter": np.inf}, {"exit": -0.01}, {"exit": 1.0}, {"exit": np.nan}):
        with pytest.raises(ValueError, match="band"):
            band(ok, ok, **bad)


# ---------- moving-average signals ----------

def flat_runs(seed: int, n: int = 600) -> pd.Series:
    """Integer random walk with flat stretches, so a price meets its average exactly."""
    rng = np.random.default_rng(seed)
    steps = rng.integers(-1, 2, n) * (rng.random(n) < 0.6)
    return series(50 + np.cumsum(steps) + 100)


@pytest.mark.parametrize("n", [2, 3, 50, 200])
def test_ma_signal_without_band_is_the_plain_comparison(n):
    px = flat_runs(n)
    expected = (px > px.rolling(n).mean()).astype(int)
    assert (px == px.rolling(n).mean()).any()  # the series does reach exact ties
    pd.testing.assert_series_equal(ma_signal(px, n), expected, check_names=False)


@pytest.mark.parametrize("kind", ["sma", "ema"])
def test_ma_signal_is_the_band_around_the_average(kind):
    px = series(100 + 10 * np.sin(np.arange(300) / 7) + np.random.default_rng(1).normal(0, 1, 300))
    average = sma(px, 20) if kind == "sma" else ema(px, 20)
    out = ma_signal(px, 20, kind=kind, enter=0.04, exit=0.03)
    pd.testing.assert_series_equal(out, band(px, average, 0.04, 0.03))
    assert 0 < out.sum() < len(out)


def test_cross_signal_by_hand():
    px = series([1, 2, 3, 2, 1, 2, 4])
    # sma2: nan 1.5 2.5 2.5 1.5 1.5 3   sma3: nan nan 2 2.33 2 1.67 2.33
    assert cross_signal(px, 2, 3).tolist() == [0, 0, 1, 1, 0, 0, 1]


def test_cross_signal_with_ema_and_tolerance():
    px = series([1, 2, 3, 2, 1, 2, 4])
    out = cross_signal(px, 2, 3, kind="ema", enter=0.05, exit=0.05)
    pd.testing.assert_series_equal(out, band(ema(px, 2), ema(px, 3), 0.05, 0.05))


@pytest.mark.parametrize("n", [3, 20])
def test_cross_with_one_day_average_is_the_price_signal(n):
    px = flat_runs(n)
    pd.testing.assert_series_equal(cross_signal(px, 1, n, enter=0.02, exit=0.01),
                                   ma_signal(px, n, enter=0.02, exit=0.01))


# ---------- ROC ----------

def test_roc_by_hand():
    px = series([10, 11, 12, 11, 13])
    np.testing.assert_allclose(roc(px, 2).to_numpy(), [np.nan, np.nan, 0.2, 0.0, 13 / 12 - 1])
    assert roc_signal(px, 2).tolist() == [0, 0, 1, 0, 1]  # a 0 change does not turn on
    assert roc_signal(px, 2, threshold=0.1).tolist() == [0, 0, 1, 0, 0]


# ---------- realized volatility ----------

def test_realized_vol_by_hand():
    px = series([100, 110, 99])
    out = realized_vol(px, 2)
    assert out.iloc[:2].isna().all()
    assert out.iloc[2] == pytest.approx(0.1 * np.sqrt(2) * np.sqrt(252))
    logged = realized_vol(px, 2, log=True)
    assert logged.iloc[:2].isna().all()
    assert logged.iloc[2] == pytest.approx(abs(np.log(1.1) - np.log(0.9)) / np.sqrt(2) * np.sqrt(252))
    level = out.iloc[2]
    assert vol_signal(px, 2, level * 1.01).tolist() == [0, 0, 1]
    assert vol_signal(px, 2, level * 0.99).tolist() == [0, 0, 0]
    assert vol_signal(px, 2, logged.iloc[2] * 1.01, log=True).tolist() == [0, 0, 1]


def test_vol_signal_is_the_vol21_vote_of_the_relative_study():
    px = flat_runs(7)
    expected = (px.pct_change().rolling(21).std() * np.sqrt(252) < 0.40).astype(int)
    pd.testing.assert_series_equal(vol_signal(px, 21, 0.40), expected, check_names=False)
    assert 0 < expected.sum() < len(expected)


# ---------- Aroon ----------

def test_aroon_by_hand():
    out = aroon(series([1, 5, 3, 2, 6, 4]), 4)
    assert list(out.columns) == ["up", "down"]
    np.testing.assert_allclose(out["up"].to_numpy(), [np.nan, np.nan, np.nan, np.nan, 100, 75])
    np.testing.assert_allclose(out["down"].to_numpy(), [np.nan, np.nan, np.nan, np.nan, 0, 50])


def test_aroon_ties_go_to_the_latest_extreme():
    out = aroon(series([3, 1, 3, 1, 2]), 4)
    assert out["up"].iloc[4] == 50 and out["down"].iloc[4] == 75


def test_aroon_on_a_series_shorter_than_the_window():
    out = aroon(series([1, 2, 3]), 3)
    assert out.shape == (3, 2) and out.isna().all().all()


def osc_of(px, n):
    out = aroon(px, n)
    return (out["up"] - out["down"]).tolist()[n:]


def test_aroon_signal_holds_the_state_between_the_thresholds():
    # n=2, windows of 3 closes. Oscillator from t=2: 100, -50, -50, 100
    px = series([1, 2, 3, 1.5, 2, 2.5])
    assert osc_of(px, 2) == [100, -50, -50, 100]
    assert aroon_signal(px, 2, 60).tolist() == [0, 0, 1, 1, 1, 1]  # -50 is inside (-60, 60): the "on" state holds
    assert aroon_signal(px, 2, 50).tolist() == [0, 0, 1, 1, 1, 1]  # -50 is the lower edge: off only strictly below
    assert aroon_signal(px, 2, 49).tolist() == [0, 0, 1, 0, 0, 1]
    assert aroon_signal(px, 2, 0).tolist() == [0, 0, 1, 0, 0, 1]
    # oscillator from t=2: -100, 50, 50: positive but inside the band, so the "off" state holds
    down = series([3, 2, 1, 2.5, 2.2])
    assert osc_of(down, 2) == [-100, 50, 50]
    assert aroon_signal(down, 2, 60).tolist() == [0, 0, 0, 0, 0]
    assert aroon_signal(down, 2, 50).tolist() == [0, 0, 0, 0, 0]  # 50 is the upper edge: on only strictly above
    assert aroon_signal(down, 2, 0).tolist() == [0, 0, 0, 1, 1]


def test_aroon_signal_on_the_lower_edge_keeps_the_state():
    # n=4: the oscillator moves in steps of 25. From t=4: 100, 75, -50, -75, -100, -75
    px = series([1, 2, 3, 4, 5, 4, 3, 2, 1, 2])
    assert osc_of(px, 4) == [100, 75, -50, -75, -100, -75]
    assert aroon_signal(px, 4, 50).tolist() == [0, 0, 0, 0, 1, 1, 1, 0, 0, 0]  # -50 holds, -75 turns off
    assert aroon_signal(px, 4, 49).tolist() == [0, 0, 0, 0, 1, 1, 0, 0, 0, 0]  # -50 is now below the edge


def test_aroon_signal_with_a_flat_window_sits_at_zero():
    px = series([1, 2, 2, 2, 2])  # a flat window: both extremes are today, up = down = 100
    assert osc_of(px, 2) == [100, 0, 0]
    assert aroon_signal(px, 2, 0).tolist() == [0, 0, 1, 1, 1]  # 0 is neither above 0 nor below -0: the state holds
    assert aroon_signal(px, 2, 50).tolist() == [0, 0, 1, 1, 1]
    assert aroon_signal(series([2, 2, 2, 2, 2]), 2, 0).tolist() == [0] * 5  # and with nothing to hold, it stays off


# ---------- RSI ----------

def test_rsi_by_hand():
    # n=2: t=2 seeds on the mean of the first two changes (+1, -1): gain 0.5, loss 0.5, RS 1, RSI 50.
    # t=3 change +2: gain (0.5*1 + 2)/2 = 1.25, loss (0.5*1 + 0)/2 = 0.25, RS 5, RSI 100 - 100/6
    out = rsi(series([10, 11, 10, 12]), 2)
    np.testing.assert_allclose(out.to_numpy(), [np.nan, np.nan, 50, 100 - 100 / 6])
    assert rsi(series([1, 2, 3, 4]), 2).iloc[2:].tolist() == [100, 100]  # no loss at all: 100, not 99.01
    assert rsi(series([4, 3, 2, 1]), 2).iloc[2:].tolist() == [0, 0]
    assert rsi(series([1, 2]), 2).isna().all()  # shorter than the window
    one = rsi(series([5, 4, 6]), 1)  # n=1: only the last change counts
    np.testing.assert_allclose(one.to_numpy(), [np.nan, 0, 100])


def test_rsi_signal_by_hand():
    assert rsi_signal(series([10, 11, 10, 12]), 2).tolist() == [0, 0, 0, 1]  # RSI 50 exactly does not turn on
    assert rsi_signal(series([10, 11, 10, 12]), 2, threshold=90).tolist() == [0, 0, 0, 0]
    assert rsi_signal(series([10, 11, 10, 12]), 2, threshold=0).tolist() == [0, 0, 1, 1]


# ---------- AR(1) ----------

def test_ar1_by_hand():
    px = series([100, 102, 101, 104, 103, 106])
    r = px.pct_change().to_numpy()
    out = ar1(px, 3)
    assert out.iloc[:4].isna().all()  # r needs a day, then 3 pairs of returns: first value on day n + 1
    for t in (4, 5):
        assert out.iloc[t] == pytest.approx(np.corrcoef(r[t - 2:t + 1], r[t - 3:t])[0, 1])


def test_ar1_signal_by_hand():
    growing = series(100 * np.cumprod(1 + np.arange(1, 8) / 100))  # r[t] = r[t-1] + 1%: correlation exactly 1
    assert ar1_signal(growing, 3).tolist() == [0, 0, 0, 0, 1, 1, 1]
    zigzag = series(100 * np.cumprod([1, 1.05, 0.95] * 3))  # returns alternate: correlation -1
    assert ar1_signal(zigzag, 3).tolist() == [0] * 9
    assert ar1_signal(series([1, 1, 1, 1, 1]), 3).tolist() == [0] * 5  # no variation: NaN, off


# ---------- percentile of the volatility ----------

def test_percentile_rank_by_hand():
    out = percentile_rank(series([1, 3, 2, 5, 4, np.nan, 6, 7, 8, 9]), 4)
    # t=3 [1,3,2,5]: 3 below 5 -> 3/3; t=4 [3,2,5,4]: 2 below 4 -> 2/3; every window holding the NaN is NaN
    np.testing.assert_allclose(out.to_numpy(), [np.nan, np.nan, np.nan, 1, 2 / 3, np.nan, np.nan, np.nan, np.nan, 1])
    np.testing.assert_allclose(percentile_rank(series([1, 2, 2, 1]), 2).to_numpy(), [np.nan, 1, 0, 0])  # a tie is 0


def test_vol_rank_signal_by_hand():
    # the 2-day vol is proportional to |r[t] - r[t-1]|: 0, .1, .28, .24, .06, 0; with window 2 the rank is 1 when the
    # volatility rose from the day before and 0 otherwise
    px = series([100, 100, 100, 110, 90, 95, 95, 95])
    assert vol_rank_signal(px, 2, 2).tolist() == [0, 0, 0, 1, 1, 0, 0, 0]
    assert vol_rank_signal(px, 2, 2, threshold=0.99).tolist() == [0, 0, 0, 1, 1, 0, 0, 0]
    assert vol_rank_signal(px, 2, 2, threshold=0).tolist() == [0, 0, 0, 1, 1, 0, 0, 0]  # strictly above 0


def test_vol_rank_signal_is_the_percentile_of_the_volatility():
    px = random_prices(300, seed=3)
    expected = (percentile_rank(realized_vol(px, 10), 60) > 0.7).astype(int)
    pd.testing.assert_series_equal(vol_rank_signal(px, 10, 60), expected)
    assert 0 < expected.sum() < len(expected)


# ---------- input validation ----------

def test_prices_must_be_a_clean_series():
    with pytest.raises(TypeError, match="prices must be a pandas Series"):
        sma([1, 2, 3], 2)
    with pytest.raises(ValueError, match="positive and finite"):
        sma(series([1, 0, 3]), 2)
    with pytest.raises(ValueError, match="positive and finite"):
        sma(series([1, 2, -3]), 2)
    with pytest.raises(ValueError, match=r"2000-01-04.*drop dates before"):
        sma(series([1, np.nan, 3]), 2)
    with pytest.raises(ValueError, match="positive and finite"):
        sma(series([1, np.inf, 3]), 2)
    px = series([1, 2, 3])
    with pytest.raises(ValueError, match="strictly increasing"):
        sma(px.iloc[::-1], 2)
    with pytest.raises(ValueError, match="strictly increasing"):
        sma(pd.concat([px, px.iloc[:1]]), 2)


def test_windows_and_options_are_checked():
    px = series([1, 2, 3, 4])
    assert sma(px, np.int64(2)).iloc[1] == 1.5
    with pytest.raises(TypeError, match="n must be an integer"):
        sma(px, 2.0)
    with pytest.raises(TypeError, match="n must be an integer"):
        sma(px, True)
    with pytest.raises(ValueError, match="n must be at least 1"):
        sma(px, 0)
    with pytest.raises(ValueError, match="n must be at least 1"):
        ema(px, 0)
    with pytest.raises(ValueError, match="n must be at least 1"):
        roc(px, 0)
    with pytest.raises(ValueError, match="n must be at least 2"):
        realized_vol(px, 1)
    with pytest.raises(ValueError, match="n must be at least 1"):
        aroon(px, 0)
    with pytest.raises(ValueError, match="kind must be"):
        ma_signal(px, 2, kind="wma")
    with pytest.raises(ValueError, match="kind must be"):
        cross_signal(px, 1, 2, kind="wma")
    with pytest.raises(ValueError, match="fast must be at least 1"):
        cross_signal(px, 0, 2)
    with pytest.raises(ValueError, match="fast .* shorter than slow"):
        cross_signal(px, 3, 3)
    with pytest.raises(ValueError, match="band"):
        ma_signal(px, 2, enter=-0.1)
    with pytest.raises(ValueError, match="threshold must be finite"):
        roc_signal(px, 2, threshold=np.nan)
    with pytest.raises(ValueError, match="cap must be positive"):
        vol_signal(px, 2, 0)
    with pytest.raises(ValueError, match="cap must be positive"):
        vol_signal(px, 2, np.inf)
    with pytest.raises(ValueError, match="threshold must be in"):
        aroon_signal(px, 2, 100)
    with pytest.raises(ValueError, match="threshold must be in"):
        aroon_signal(px, 2, -1)
    with pytest.raises(ValueError, match="n must be at least 1"):
        rsi(px, 0)
    for bad in (-1, 101, np.nan):
        with pytest.raises(ValueError, match=r"threshold must be in \[0, 100\]"):
            rsi_signal(px, 2, threshold=bad)
    with pytest.raises(ValueError, match="n must be at least 2"):
        ar1(px, 1)
    with pytest.raises(ValueError, match="window must be at least 2"):
        percentile_rank(px, 1)
    with pytest.raises(TypeError, match="values must be a pandas Series"):
        percentile_rank([1, 2, 3], 2)
    with pytest.raises(ValueError, match="strictly increasing"):
        percentile_rank(px.iloc[::-1], 2)
    for bad in (-0.1, 1.0, np.nan):
        with pytest.raises(ValueError, match=r"threshold must be in \[0, 1\)"):
            vol_rank_signal(px, 2, 2, threshold=bad)


# ---------- the contract on every signal: 0/1, aligned, causal ----------

SIGNALS = {
    "sma": lambda p: ma_signal(p, 20),
    "sma_band": lambda p: ma_signal(p, 20, enter=0.04, exit=0.03),
    "ema_band": lambda p: ma_signal(p, 20, kind="ema", enter=0.04, exit=0.03),
    "cross": lambda p: cross_signal(p, 10, 40),
    "cross_ema_band": lambda p: cross_signal(p, 10, 40, kind="ema", enter=0.01, exit=0.01),
    "roc": lambda p: roc_signal(p, 30),
    "vol": lambda p: vol_signal(p, 21, 0.20),
    "vol_log": lambda p: vol_signal(p, 21, 0.20, log=True),
    "aroon": lambda p: aroon_signal(p, 25, 50),
    "rsi": lambda p: rsi_signal(p, 14),
    "ar1": lambda p: ar1_signal(p, 30),
    "vol_rank": lambda p: vol_rank_signal(p, 10, 60),
}


def random_prices(n: int = 400, seed: int = 0) -> pd.Series:
    return series(100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0.0003, 0.012, n))))


@pytest.mark.parametrize("name", SIGNALS)
def test_signals_do_not_look_ahead(name):
    signal, px = SIGNALS[name], random_prices()
    full = signal(px)
    assert 0 < full.sum() < len(full)
    for k in (1, 5, 20, 41, 100, 250, 399):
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


# ---------- band_grid: every column is the single-pair signal ----------

def walk(n=600, seed=0) -> pd.Series:
    r = np.random.default_rng(seed).normal(0.0003, 0.012, n)
    return series(100 * np.cumprod(1 + r))


@pytest.mark.parametrize("kind", ["sma", "ema"])
def test_band_grid_columns_equal_ma_signal(kind):
    px = walk()
    enters, exits = [0.0, 0.005, 0.02, 0.04], [0.0, 0.01, 0.03, 0.08]
    grid = band_grid(px, 50, kind=kind, enters=enters, exits=exits)
    assert grid.dtypes.eq(np.int8).all() and grid.index.equals(px.index)
    assert list(grid.columns) == [(e, x) for e in enters for x in exits] and grid.columns.names == ["enter", "exit"]
    for e in enters:
        for x in exits:
            want = ma_signal(px, 50, kind=kind, enter=e, exit=x)
            np.testing.assert_array_equal(grid[(e, x)].to_numpy(), want.to_numpy())


def test_band_grid_exact_edges_fall_where_ma_signal_puts_them():
    # the average of [100, 100] is exactly 100: a close of 104 is on the upper edge, 97 on the lower one
    px = series([100, 100, 104, 104.0001, 97.0001, 97, 100])
    grid = band_grid(px, 2, enters=[0.0, 0.04], exits=[0.0, 0.03])
    for (e, x), col in grid.items():
        np.testing.assert_array_equal(col.to_numpy(), ma_signal(px, 2, enter=e, exit=x).to_numpy())


def test_band_grid_is_off_through_the_warm_up():
    grid = band_grid(walk(120), 100, enters=[0.0], exits=[0.0])
    assert grid.iloc[:99].to_numpy().sum() == 0


def test_band_grid_does_not_look_ahead():
    px = walk(300)
    cut = band_grid(px.iloc[:200], 50, enters=[0.0, 0.03], exits=[0.0, 0.03])
    full = band_grid(px, 50, enters=[0.0, 0.03], exits=[0.0, 0.03]).iloc[:200]
    pd.testing.assert_frame_equal(cut, full)


@pytest.mark.parametrize("kwargs, error, needle", [
    ({"enters": [], "exits": [0.0]}, ValueError, "enters"),
    ({"enters": [[0.0]], "exits": [0.0]}, ValueError, "enters"),
    ({"enters": [0.0], "exits": []}, ValueError, "exits"),
    ({"enters": [-0.01], "exits": [0.0]}, ValueError, "enter band"),
    ({"enters": [0.0], "exits": [1.0]}, ValueError, "exit band"),
    ({"enters": [0.0], "exits": [0.0], "kind": "wma"}, ValueError, "kind"),
])
def test_band_grid_errors(kwargs, error, needle):
    with pytest.raises(error, match=needle):
        band_grid(walk(60), 10, **kwargs)


def test_band_grid_validates_the_series_and_the_window():
    with pytest.raises(ValueError, match="non-positive"):
        band_grid(series([1, 0, 2]), 2, enters=[0.0], exits=[0.0])
    with pytest.raises(TypeError, match="integer"):
        band_grid(walk(60), 2.5, enters=[0.0], exits=[0.0])
