"""Trend signals: every answer below is computed by hand from a short series, then the contract (0/1, aligned,
causal) is checked on random series for every signal."""

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from oq_tools.signals.trend import (alma, aroon, aroon_signal, ar1, ar1_signal, atr, band, band_grid, clenow, cross_signal, ema, ewmac, ma_signal,
                                    efficiency_ratio, momentum_13612, percentile_rank, realized_vol, roc, roc_signal, rsi, rsi_signal, sma, stoch_rsi, variable_sma,
                                    vidya, vol_rank_signal, vol_signal, williams_vix_fix)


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


def legacy_rsi(px: pd.Series, n: int) -> pd.Series:
    """The post panel's RSI, written out as the legacy code has it (quantlab letf/post_strategies/signals.py)."""
    delta = px.diff()
    gain = delta.clip(lower=0.0).rolling(n, min_periods=n).mean()
    loss = (-delta.clip(upper=0.0)).rolling(n, min_periods=n).mean()
    out = 100.0 - 100.0 / (1.0 + gain / loss.replace(0.0, np.nan))
    return out.fillna(50.0).where(gain.notna())


def test_rsi_simple_by_hand():
    # n=2: t=2 has changes (+1, -1): gain 0.5, loss 0.5, RSI 50; t=3 changes (-1, +2): gain 1, loss 0.5, RS 2
    out = rsi(series([10, 11, 10, 12]), 2, smoothing="simple")
    np.testing.assert_allclose(out.to_numpy(), [np.nan, np.nan, 50, 100 - 100 / 3])
    assert rsi(series([1, 2, 3, 4]), 2, smoothing="simple").iloc[2:].tolist() == [50, 50]  # no loss: 50, not 100
    assert rsi(series([4, 3, 2, 1]), 2, smoothing="simple").iloc[2:].tolist() == [0, 0]
    assert rsi(series([1, 2]), 2, smoothing="simple").isna().all()


def test_rsi_simple_matches_the_legacy_formula():
    px = random_prices(300, seed=3)
    for n in (2, 14, 30):
        np.testing.assert_allclose(rsi(px, n, smoothing="simple").to_numpy(), legacy_rsi(px, n).to_numpy(), atol=1e-12,
                                   equal_nan=True)
    assert not rsi(px, 14).equals(rsi(px, 14, smoothing="simple"))  # the default stays Wilder's


def test_stoch_rsi_matches_the_legacy_formula():
    px = random_prices(300, seed=4)
    r = legacy_rsi(px, 14)
    lo, hi = r.rolling(14, min_periods=14).min(), r.rolling(14, min_periods=14).max()
    expected = (r - lo) / (hi - lo).replace(0.0, np.nan) * 100.0
    out = stoch_rsi(px)
    np.testing.assert_allclose(out.to_numpy(), expected.to_numpy(), atol=1e-12, equal_nan=True)
    assert out.first_valid_index() == px.index[2 * 14 - 1]  # RSI from day 14, then 14 RSI values
    assert out.dropna().between(0, 100).all()
    wilder = stoch_rsi(px, 14, smoothing="wilder")
    assert not np.allclose(wilder.dropna().to_numpy(), out.dropna().to_numpy()[-len(wilder.dropna()):])


def test_stoch_rsi_is_nan_where_the_rsi_does_not_move():
    flat = series([1, 2, 3, 4, 5, 6, 7, 8])  # no loss: the simple RSI is 50 everywhere it exists
    assert stoch_rsi(flat, 3).isna().all()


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

def test_percentile_rank_pandas_method():
    values = series([1, 3, 2, 5, 4, np.nan, 6, 7, 8, 9, 2, 2])
    for window, minimum in ((4, None), (5, 3), (3, 1)):
        expected = values.rolling(window, min_periods=window if minimum is None else minimum).rank(pct=True)
        out = percentile_rank(values, window, min_periods=minimum, method="pandas")
        np.testing.assert_allclose(out.to_numpy(), expected.to_numpy(), equal_nan=True)
    # by hand: [1, 3, 2] ranks the last value 2 second of three; a tie shares the mean rank: [3, 2, 2] ranks 1.5 of 3
    np.testing.assert_allclose(percentile_rank(series([1, 3, 2, 2]), 3, min_periods=3, method="pandas").to_numpy(),
                               [np.nan, np.nan, 2 / 3, 1.5 / 3])
    assert percentile_rank(series([1, 3, 2]), 3, min_periods=1, method="pandas").iloc[0] == 1.0  # a lone value ranks 1
    # the strict method ignores min_periods and keeps its 0-to-1 scale: the same window is 0.5 there, not 2/3
    assert percentile_rank(series([1, 3, 2]), 3).iloc[2] == 0.5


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
    with pytest.raises(ValueError, match="method must be 'strict' or 'pandas'"):
        percentile_rank(px, 2, method="loose")
    with pytest.raises(ValueError, match="min_periods must be at least 1"):
        percentile_rank(px, 2, min_periods=0, method="pandas")
    with pytest.raises(ValueError, match="smoothing must be 'wilder' or 'simple'"):
        rsi(px, 2, smoothing="ema")
    with pytest.raises(ValueError, match="smoothing must be 'wilder' or 'simple'"):
        stoch_rsi(px, 2, smoothing="ema")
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


# ---------- variable-length average and VIDYA ----------

def test_variable_sma_by_hand():
    px = series([10, 10, 12, 11, 9])
    n = pd.Series([1.0, 2, 3, 2, np.nan], px.index)
    out = variable_sma(px, n)
    np.testing.assert_allclose(out.to_numpy(), [10, 10, 32 / 3, 11.5, np.nan])


def test_variable_sma_is_nan_until_the_window_fills():
    px = series([1, 2, 3, 4, 5, 6])
    out = variable_sma(px, pd.Series(4.0, px.index))
    assert out.iloc[:3].isna().all() and out.iloc[3:].notna().all()


@given(st.lists(st.floats(min_value=1, max_value=500, allow_nan=False), min_size=30, max_size=80), st.integers(min_value=1, max_value=25))
def test_variable_sma_with_a_constant_length_is_the_rolling_mean(values, n):
    px = series(values)
    np.testing.assert_allclose(variable_sma(px, pd.Series(float(n), px.index)).to_numpy(), sma(px, n).to_numpy(), rtol=1e-9, equal_nan=True)


def test_variable_sma_does_not_look_ahead():
    px = walk(300)
    n = pd.Series(np.where(np.arange(300) % 7 < 3, 20.0, 50.0), px.index)
    full = variable_sma(px, n)
    for cut in (80, 150, 299):
        pd.testing.assert_series_equal(variable_sma(px.iloc[:cut], n.iloc[:cut]), full.iloc[:cut])


@pytest.mark.parametrize("n, error, needle", [
    (pd.Series([0.0, 1, 1]), ValueError, "whole"),
    (pd.Series([1.5, 1, 1]), ValueError, "whole"),
    (pd.Series([np.inf, 1, 1]), ValueError, "whole"),
    (np.array([1.0, 1, 1]), TypeError, "Series"),
])
def test_variable_sma_validates_the_lengths(n, error, needle):
    px = series([1, 2, 3])
    if isinstance(n, pd.Series):
        n.index = px.index
    with pytest.raises(error, match=needle):
        variable_sma(px, n)


def test_variable_sma_validates_the_index_and_the_prices():
    px = series([1, 2, 3])
    with pytest.raises(ValueError, match="same index"):
        variable_sma(px, pd.Series([1.0, 1, 1], px.index + pd.Timedelta(days=7)))
    with pytest.raises(ValueError, match="non-positive"):
        variable_sma(series([1, 0, 3]), pd.Series([1.0, 1, 1], px.index))


def test_vidya_with_equal_windows_is_an_exponential_average():
    # short == long makes k = 1 on every day, so V is an average with the constant s = 2 / (n_base + 1) seeded on day `long`
    px = walk(120)
    out = vidya(px, n_base=19, short=5, long=5 + 1)  # k stays near 1: checked against the loop below instead
    s = 2 / 20
    k = (px.rolling(5).std() / px.rolling(6).std()).to_numpy()
    ref = np.full(len(px), np.nan)
    ref[5] = px.iloc[5]
    for t in range(6, len(px)):
        ref[t] = np.clip(k[t] * s, 0, 1) * px.iloc[t] + (1 - np.clip(k[t] * s, 0, 1)) * ref[t - 1]
    np.testing.assert_allclose(out.to_numpy(), ref, equal_nan=True)


def test_vidya_is_nan_before_the_first_deviation_and_starts_on_the_close():
    px = walk(60)
    out = vidya(px, short=4, long=10)
    assert out.iloc[:9].isna().all() and out.iloc[9] == px.iloc[9]


def test_vidya_speeds_up_after_a_volatility_shock():
    calm = np.full(60, 100.0) + np.tile([0.0, 0.1], 30)
    px = series(np.r_[calm, np.full(6, 100.0) + np.array([0, 6, -6, 6, -6, 6]), np.full(20, 110.0)])
    fast, slow = vidya(px, n_base=10, short=3, long=20), vidya(px, n_base=10, short=3, long=20).shift(1)
    # on the shock the constant k s jumps: the average moves further in one day than on the calm day before it
    assert abs(fast.iloc[61] - fast.iloc[60]) > 10 * abs(slow.iloc[60] - slow.iloc[59])


def test_vidya_holds_its_constant_in_zero_and_one():
    px = walk(80)
    one = vidya(px, n_base=1, short=3, long=9)  # s = 1: k s >= 1 whenever k >= 1, so V = C on those days
    assert (one.dropna() >= 0).all()
    wide = vidya(px, n_base=10_000, short=3, long=9)
    assert wide.dropna().between(px.min(), px.max()).all()


def test_vidya_carries_on_where_the_deviation_is_not_defined():
    px = series(np.r_[np.linspace(100, 110, 20), np.full(30, 110.0)])
    out = vidya(px, n_base=5, short=3, long=10)
    assert out.notna().iloc[9:].all() and out.iloc[-1] == pytest.approx(110.0, rel=0.02)


def test_vidya_does_not_look_ahead():
    px = walk(200)
    full = vidya(px, 50, 5, 20)
    for cut in (60, 120):
        pd.testing.assert_series_equal(vidya(px.iloc[:cut], 50, 5, 20), full.iloc[:cut])


def test_vidya_validates():
    with pytest.raises(ValueError, match="long must be above short"):
        vidya(walk(60), short=10, long=10)
    with pytest.raises(TypeError, match="integer"):
        vidya(walk(60), n_base=2.5)
    with pytest.raises(ValueError, match="at least 2"):
        vidya(walk(60), short=1)


def test_vidya_is_all_nan_when_the_series_is_shorter_than_the_long_window():
    assert vidya(walk(8), short=3, long=10).isna().all()


# ---------- Clenow momentum ----------

def test_clenow_of_a_pure_exponential_is_the_annualised_rate():
    t = np.arange(120)
    px = series(100 * np.exp(0.001 * t))
    out = clenow(px, 90)
    assert out.iloc[:89].isna().all() and out.iloc[89:].notna().all()
    np.testing.assert_allclose(out.iloc[89:].to_numpy(), np.expm1(0.001 * 250))  # R² is 1
    np.testing.assert_allclose(clenow(px, 90, days=252).iloc[-1], np.expm1(0.001 * 252))


def test_clenow_matches_a_polyfit_on_noisy_prices():
    px = walk(200)
    out = clenow(px, 40)
    for end in (39, 100, 199):
        window = np.log(px.to_numpy()[end - 39:end + 1])
        t = np.arange(40.0)
        slope, intercept = np.polyfit(t, window, 1)
        resid = window - (slope * t + intercept)
        r2 = 1 - (resid @ resid) / ((window - window.mean()) @ (window - window.mean()))
        assert out.iloc[end] == pytest.approx(np.expm1(slope * 250) * r2, rel=1e-9)


def test_clenow_is_zero_on_a_flat_window_and_negative_on_a_decline():
    flat = series(np.full(30, 50.0))
    assert clenow(flat, 10).iloc[9:].eq(0.0).all()
    down = series(100 * np.exp(-0.002 * np.arange(30)))
    assert (clenow(down, 10).iloc[9:] < 0).all()


def test_clenow_does_not_look_ahead():
    px = walk(150)
    full = clenow(px, 30)
    for cut in (40, 90):
        pd.testing.assert_series_equal(clenow(px.iloc[:cut], 30), full.iloc[:cut])


def test_clenow_validates():
    with pytest.raises(TypeError, match="integer"):
        clenow(walk(60), 2.5)
    with pytest.raises(ValueError, match="at least 2"):
        clenow(walk(60), 1)
    with pytest.raises(ValueError, match="days must be positive"):
        clenow(walk(60), 10, days=0)
    with pytest.raises(ValueError, match="positive"):
        clenow(series([1.0, 2.0, -1.0, 3.0]), 2)


def test_clenow_is_all_nan_when_the_series_is_shorter_than_the_window():
    assert clenow(walk(20), 90).isna().all()


# ---------- EWMAC forecast ----------

def _ewmac_by_hand(px, fast, slow, scalar, cap):
    values = px.to_numpy()
    out = np.full(len(values), np.nan)
    ef, es = values[0], values[0]
    af, a_s = 2 / (fast + 1), 2 / (slow + 1)
    diff = np.r_[np.nan, np.diff(values)]
    for i in range(1, len(values)):
        ef, es = ef + af * (values[i] - ef), es + a_s * (values[i] - es)
        if i >= slow and i >= fast - 1:
            sigma = np.std(diff[i - slow + 1:i + 1], ddof=1)
            out[i] = np.clip(scalar * (ef - es) / sigma, -cap, cap)
    return out


def test_ewmac_by_hand():
    px = walk(120)
    out = ewmac(px, 4, 16, scalar=2.0)
    np.testing.assert_allclose(out.to_numpy(), _ewmac_by_hand(px, 4, 16, 2.0, 20.0), equal_nan=True)
    assert out.iloc[:16].isna().all() and out.iloc[16:].notna().all()


def test_ewmac_is_capped_and_signed():
    up = series(100 + np.arange(80) + np.tile([0.0, 0.01], 40))  # a steady climb with a tiny wobble
    assert ewmac(up, 4, 16, scalar=3.75).iloc[-1] == 20.0
    assert ewmac(up, 4, 16, scalar=3.75, cap=5.0).iloc[-1] == 5.0
    assert ewmac(series(300 - np.arange(80) + np.tile([0.0, 0.01], 40)), 4, 16, scalar=3.75).iloc[-1] == -20.0


def test_ewmac_is_nan_where_the_price_does_not_move():
    assert ewmac(series(np.full(60, 10.0)), 4, 16, scalar=1.0).isna().all()


def test_ewmac_does_not_look_ahead():
    px = walk(150)
    full = ewmac(px, 8, 32, scalar=1.9)
    for cut in (50, 100):
        pd.testing.assert_series_equal(ewmac(px.iloc[:cut], 8, 32, scalar=1.9), full.iloc[:cut])


def test_ewmac_validates():
    with pytest.raises(ValueError, match="fast .* below slow"):
        ewmac(walk(60), 16, 16, scalar=1.0)
    with pytest.raises(ValueError, match="scalar must be positive"):
        ewmac(walk(60), 4, 16, scalar=0.0)
    with pytest.raises(ValueError, match="cap must be positive"):
        ewmac(walk(60), 4, 16, scalar=1.0, cap=0.0)
    with pytest.raises(TypeError, match="integer"):
        ewmac(walk(60), 4.5, 16, scalar=1.0)


# ---------- ALMA, ATR, 13612, efficiency ratio, Williams VIX Fix ----------

def test_alma_by_hand():
    px = walk(60)
    n, offset, sigma = 9, 0.85, 6.0
    m, sd = offset * (n - 1), n / sigma
    w = np.array([np.exp(-((i - m) ** 2) / (2 * sd * sd)) for i in range(n)])
    w /= w.sum()
    out = alma(px, n, offset, sigma)
    assert out.iloc[:n - 1].isna().all()
    for t in (n - 1, 30, 59):
        assert out.iloc[t] == pytest.approx(float(np.dot(w, px.iloc[t - n + 1:t + 1])))


def test_alma_with_a_flat_offset_is_a_centred_average_and_a_short_series_is_nan():
    px = series([1.0, 2.0, 3.0, 4.0, 5.0])
    assert alma(px, 3, offset=0.5, sigma=1e6).iloc[-1] == pytest.approx(4.0)   # a very wide window is the plain mean
    assert alma(px, 6).isna().all()


def test_alma_validates():
    with pytest.raises(ValueError, match="offset"):
        alma(walk(30), 5, offset=1.5)
    with pytest.raises(ValueError, match="sigma"):
        alma(walk(30), 5, sigma=0.0)


def _atr_by_hand(h, lo, c, n):
    tr = [h[0] - lo[0]] + [max(h[i] - lo[i], abs(h[i] - c[i - 1]), abs(lo[i] - c[i - 1])) for i in range(1, len(h))]
    out = [np.nan] * len(h)
    out[n - 1] = float(np.mean(tr[:n]))
    for i in range(n, len(h)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def test_atr_by_hand():
    c = walk(40)
    rng = np.abs(np.sin(np.arange(40))) + 0.1
    h, lo = c + rng, c - rng
    out = atr(h, lo, c, 5)
    np.testing.assert_allclose(out.to_numpy(), _atr_by_hand(h.to_numpy(), lo.to_numpy(), c.to_numpy(), 5), equal_nan=True)
    assert out.iloc[:4].isna().all() and out.iloc[4:].notna().all()


def test_atr_short_series_is_nan_and_validates():
    c = series([10.0, 11.0, 12.0])
    assert atr(c + 1, c - 1, c, 5).isna().all()
    with pytest.raises(ValueError, match="same index"):
        atr(c + 1, (c - 1).iloc[1:], c)
    with pytest.raises(ValueError, match="high is below low"):
        atr(c - 1, c + 1, c)


def test_momentum_13612_by_hand():
    # 14 month-end closes, two sessions a month: the first is ignored, the last is the month-end
    months = pd.period_range("2020-01", periods=14, freq="M")
    idx = [d for m in months for d in (m.to_timestamp() + pd.Timedelta(days=1), m.to_timestamp(how="end").normalize())]
    month_end = 100 * 1.02 ** np.arange(14)
    px = pd.Series(np.repeat(month_end, 2) * np.tile([0.97, 1.0], 14), pd.DatetimeIndex(idx))
    me = px.iloc[1::2]
    r = {k: me / me.shift(k) - 1 for k in (1, 3, 6, 12)}
    u = momentum_13612(px, weighted=False)
    w = momentum_13612(px, weighted=True)
    assert u.index.equals(me.index) and u.iloc[:12].isna().all() and u.iloc[12:].notna().all()
    np.testing.assert_allclose(u.to_numpy(), ((r[1] + r[3] + r[6] + r[12]) / 4).to_numpy())
    np.testing.assert_allclose(w.to_numpy(), ((12 * r[1] + 4 * r[3] + 2 * r[6] + r[12]) / 4).to_numpy())
    assert w.iloc[-1] > u.iloc[-1]     # the weights lean on the recent months of a rising series


def test_efficiency_ratio_by_hand():
    px = series([100.0, 101.0, 102.0, 101.0, 103.0, 104.0])
    out = efficiency_ratio(px, 3)
    lp = np.log(px.to_numpy())
    steps = np.abs(np.diff(lp))
    for t in (3, 4, 5):
        assert out.iloc[t] == pytest.approx((lp[t] - lp[t - 3]) / steps[t - 3:t].sum())
    assert out.iloc[:3].isna().all()


def test_efficiency_ratio_extremes():
    up = series(100 * 1.01 ** np.arange(10))
    assert efficiency_ratio(up, 5).iloc[-1] == pytest.approx(1.0)
    assert efficiency_ratio(series(100 * 0.99 ** np.arange(10)), 5).iloc[-1] == pytest.approx(-1.0)
    assert efficiency_ratio(series(np.full(10, 50.0)), 5).isna().all()    # nothing moved: no path to divide by


def test_williams_vix_fix_by_hand():
    close = series([10.0, 12.0, 11.0, 9.0, 10.0])
    low = series([9.5, 11.0, 10.0, 8.0, 9.0])
    out = williams_vix_fix(close, low, 3)
    assert out.iloc[:2].isna().all()
    assert out.iloc[2] == pytest.approx((12 - 10) / 12 * 100)
    assert out.iloc[3] == pytest.approx((12 - 8) / 12 * 100)
    assert out.iloc[4] == pytest.approx((11 - 9) / 11 * 100)    # the 12 left the window
    with pytest.raises(ValueError, match="same index"):
        williams_vix_fix(close, low.iloc[1:])


def test_new_indicators_do_not_look_ahead():
    px = walk(150)
    hi, lo = px * 1.01, px * 0.99
    for f in (lambda p, h, l: alma(p, 10), lambda p, h, l: atr(h, l, p, 7), lambda p, h, l: efficiency_ratio(p, 20),
              lambda p, h, l: williams_vix_fix(p, l, 22)):
        full = f(px, hi, lo)
        for cut in (60, 110):
            pd.testing.assert_series_equal(f(px.iloc[:cut], hi.iloc[:cut], lo.iloc[:cut]), full.iloc[:cut])
