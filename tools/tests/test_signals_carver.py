import numpy as np
import pandas as pd
import pytest

from oq_tools.signals import carver

DAYS = pd.bdate_range("2000-01-03", periods=1500)


def walk(seed=0, n=1500, drift=0.0003):
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.cumprod(1 + drift + 0.01 * rng.standard_normal(n)), index=DAYS[:n])


@pytest.mark.parametrize("fn", [carver.ewmac_forecast, carver.skew_forecast, carver.blended_vol,
                                lambda p: carver.scale_forecast(p.pct_change())])
def test_rewriting_the_future_never_changes_the_past(fn):
    prices = walk()
    other = prices.copy()
    other.iloc[1000:] *= np.linspace(0.5, 2.0, 500)
    pd.testing.assert_series_equal(fn(prices).iloc[:1000], fn(other).iloc[:1000])


def test_the_scaled_forecast_averages_about_ten_in_absolute_value():
    f = carver.scale_forecast(pd.Series(np.random.default_rng(1).standard_normal(1500), index=DAYS))
    assert 9.0 < f.iloc[500:].abs().mean() < 11.0
    assert f.abs().max() <= 20.0 and (f.iloc[:251] == 0).all()


def test_scale_forecast_smooths_and_ignores_infinities():
    raw = pd.Series(1.0, index=DAYS[:10])
    raw.iloc[5] = np.inf
    f = carver.scale_forecast(raw, min_periods=2, smooth_span=3)
    assert f.iloc[-1] == pytest.approx(10.0)


def test_a_steady_uptrend_gets_a_capped_positive_forecast():
    f = carver.ewmac_forecast(walk(drift=0.004))
    assert f.iloc[-1] > 5 and f.max() <= 20.0
    assert (f.iloc[:252] == 0).all()


def test_blended_vol_of_known_noise():
    assert carver.blended_vol(walk(drift=0.0)).iloc[-1] == pytest.approx(0.01 * np.sqrt(252), rel=0.25)


def test_skew_forecast_is_long_an_asset_with_crashes():
    rng = np.random.default_rng(2)
    returns = 0.002 + 0.005 * rng.standard_normal(1500)
    returns[::40] = -0.05
    prices = pd.Series(100 * np.cumprod(1 + returns), index=DAYS)
    assert carver.skew_forecast(prices).iloc[-1] > 0


def test_blend_applies_the_diversification_multiplier():
    base = pd.Series(4.0, index=DAYS[:3])
    out = carver.blend(base, base.iloc[:2], 0.25)
    fdm = 1 / np.sqrt(0.625 + 0.1875)
    assert out.iloc[0] == pytest.approx(fdm * 4.0)
    assert out.iloc[2] == pytest.approx(fdm * 3.0)


def test_buffer_trades_only_to_the_nearest_edge():
    targets = pd.DataFrame({"a": [1.0, 1.05, 0.0, 0.0]}, index=DAYS[:4])
    widths = pd.DataFrame({"a": [0.1, 0.1, 0.1, np.nan]}, index=DAYS[:4])
    assert carver.buffer_positions(targets, widths)["a"].tolist() == pytest.approx([0.9, 0.95, 0.1, 0.0])


@pytest.mark.parametrize("call, message", [
    (lambda p: carver.scale_forecast(p, cap=0), "cap"),
    (lambda p: carver.blended_vol(p, blend=2), "blend"),
    (lambda p: carver.ewmac_forecast(p, pairs=()), "pairs"),
    (lambda p: carver.ewmac_forecast(p, pairs=((64, 16),)), "below slow"),
    (lambda p: carver.skew_forecast(p, windows=()), "windows"),
    (lambda p: carver.blend(p, p, 1.5), "w must"),
    (lambda p: carver.blend(p, p, 0.5, rho=-1), "rho"),
    (lambda p: carver.buffer_positions(p.to_frame("a"), p.to_frame("b")), "share"),
    (lambda p: carver.buffer_positions((p * np.nan).to_frame("a"), p.to_frame("a")), "targets"),
    (lambda p: carver.buffer_positions(p.to_frame("a"), -p.to_frame("a")), "negative"),
])
def test_bad_inputs_are_refused(call, message):
    with pytest.raises(ValueError, match=message):
        call(walk(n=20))
