"""Carver's forecast machinery: expanding forecast scalars, EWMAC and skew forecasts, forecast blends and position
buffering.

A forecast is a continuous number scaled so that its mean absolute value is about 10, capped at ±20 (Carver,
*Systematic Trading*, 2015; *Advanced Futures Trading Strategies*, 2023). Every function is causal: the value on day t
uses data up to t, and the scalar is an expanding mean of the past only. 0 while warming up.

This `ewmac_forecast` is not `signals.trend.ewmac`: there the caller picks a fixed scalar and σ is a rolling standard
deviation of price changes; here σ is an EWM standard deviation of returns times the price, the scalar is estimated
from the past of the series and several speeds are averaged.

Ported from the legacy `core/trend.py` and the Brazilian macro book (carry, skew, blend, buffering).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core.relative import TRADING_DAYS
from oq_tools.signals.trend import _check_prices, _check_series, _int

EWMAC_PAIRS = ((16, 64), (32, 128), (64, 256))


def _positive(name: str, value: float) -> float:
    if not (np.isfinite(value) and value > 0):
        raise ValueError(f"{name} must be positive and finite, got {value}")
    return float(value)


def scale_forecast(raw: pd.Series, *, min_periods: int = 252, smooth_span: int = 0, cap: float = 20.0) -> pd.Series:
    """`raw · 10 / (expanding mean of |raw|)`, clipped to ±`cap`, then optionally smoothed by an EWMA of span
    `smooth_span` (0 or 1 is none) and clipped again. NaN values of `raw` and the warm-up give 0."""
    _check_series(raw, "raw")
    min_periods = _int("min_periods", min_periods, 1)
    smooth_span = _int("smooth_span", smooth_span, 0)
    cap = _positive("cap", cap)
    values = raw.astype(float).replace([np.inf, -np.inf], np.nan)
    scalar = 10.0 / values.abs().expanding(min_periods=min_periods).mean().replace(0.0, np.nan)
    forecast = (values * scalar).clip(-cap, cap)
    if smooth_span > 1:
        forecast = forecast.ewm(span=smooth_span, adjust=False, min_periods=smooth_span).mean()
    return forecast.clip(-cap, cap).fillna(0.0)


def blended_vol(prices: pd.Series, *, span: int = 32, long_span: int = 256, blend: float = 0.7,
                ppy: int = TRADING_DAYS) -> pd.Series:
    """Annualised volatility: `blend` of the EWM std of daily returns of span `span` and `1 - blend` of the one of
    span `long_span`. NaN until `span` returns exist."""
    _check_prices(prices)
    span, long_span, ppy = _int("span", span, 2), _int("long_span", long_span, 2), _int("ppy", ppy, 1)
    if not 0.0 <= blend <= 1.0:
        raise ValueError(f"blend must be between 0 and 1, got {blend}")
    returns = prices.pct_change()
    short = returns.ewm(span=span, adjust=False, min_periods=span).std()
    long = returns.ewm(span=long_span, adjust=False, min_periods=span).std()
    return (blend * short + (1.0 - blend) * long) * np.sqrt(ppy)


def ewmac_forecast(prices: pd.Series, pairs: tuple = EWMAC_PAIRS, *, vol_span: int = 32, min_periods: int = 252,
                   fdm: float = 1.2, cap: float = 20.0) -> pd.Series:
    """The mean over `pairs` of the scaled `(EMA_fast − EMA_slow) / (σ · price)`, times the forecast diversification
    multiplier `fdm`, clipped to ±`cap`. σ is the EWM std of daily returns of span `vol_span`."""
    _check_prices(prices)
    vol_span = _int("vol_span", vol_span, 2)
    fdm, cap = _positive("fdm", fdm), _positive("cap", cap)
    if not pairs:
        raise ValueError("pairs is empty: give at least one (fast, slow) pair")
    sigma = prices.pct_change().ewm(span=vol_span, adjust=False, min_periods=vol_span).std() * prices
    sigma = sigma.replace(0.0, np.nan)
    forecasts = []
    for fast, slow in pairs:
        fast, slow = _int("fast", fast, 1), _int("slow", slow, 2)
        if fast >= slow:
            raise ValueError(f"fast ({fast}) must be below slow ({slow})")
        gap = prices.ewm(span=fast, adjust=False).mean() - prices.ewm(span=slow, adjust=False).mean()
        forecasts.append(scale_forecast(gap / sigma, min_periods=min_periods, cap=cap))
    return (sum(forecasts) / len(forecasts) * fdm).clip(-cap, cap)


def skew_forecast(prices: pd.Series, windows: tuple = (60, 120, 240), *, smooth_span: int = 20,
                  min_periods: int = 252, cap: float = 20.0) -> pd.Series:
    """Carver's skew rule: minus the rolling skewness of daily returns (at least half a window), scaled like any
    forecast, smoothed and capped; the windows are equal-weighted."""
    _check_prices(prices)
    if not windows:
        raise ValueError("windows is empty: give at least one window in days")
    returns = prices.pct_change()
    forecasts = []
    for window in windows:
        window = _int("window", window, 6)
        raw = -returns.rolling(window, min_periods=window // 2).skew()
        forecasts.append(scale_forecast(raw, min_periods=min_periods, smooth_span=smooth_span, cap=cap))
    return sum(forecasts) / len(forecasts)


def blend(base: pd.Series, overlay: pd.Series, w: float, *, rho: float = 0.5, cap: float = 20.0) -> pd.Series:
    """`FDM · ((1 − w) · base + w · overlay)`, clipped to ±`cap`, on the index of `base` (overlay days that are
    missing count as 0). FDM = 1 / sqrt(vᵀ C v) with v = (1 − w, w) and the forecasts' correlation `rho`."""
    _check_series(base, "base")
    _check_series(overlay, "overlay")
    if not 0.0 <= w <= 1.0:
        raise ValueError(f"w must be between 0 and 1, got {w}")
    if not -1.0 < rho <= 1.0:
        raise ValueError(f"rho must be above -1 and at most 1, got {rho}")
    cap = _positive("cap", cap)
    fdm = 1.0 / np.sqrt((1.0 - w) ** 2 + w ** 2 + 2.0 * rho * w * (1.0 - w))
    other = overlay.reindex(base.index).fillna(0.0)
    return (fdm * ((1.0 - w) * base + w * other)).clip(-cap, cap)


def buffer_positions(targets: pd.DataFrame, widths: pd.DataFrame) -> pd.DataFrame:
    """Carver's position buffering: hold the current position while it lies inside `target ± width` and, when it does
    not, trade only to the nearest edge. Starts flat; a missing width is 0."""
    if not targets.index.equals(widths.index) or not targets.columns.equals(widths.columns):
        raise ValueError("targets and widths must share the same index and columns: build widths from the targets")
    t = targets.to_numpy(float)
    w = widths.to_numpy(float)
    if not np.isfinite(t).all():
        raise ValueError("targets have missing or infinite values: fill the warm-up with 0 before buffering")
    w = np.where(np.isfinite(w), w, 0.0)
    if (w < 0).any():
        raise ValueError("widths must not be negative")
    held = np.empty_like(t)
    previous = np.zeros(t.shape[1])
    for i in range(len(t)):
        previous = np.clip(previous, t[i] - w[i], t[i] + w[i])
        held[i] = previous
    return pd.DataFrame(held, index=targets.index, columns=targets.columns)
