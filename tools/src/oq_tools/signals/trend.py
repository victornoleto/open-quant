"""Trend signals: a moving average with an asymmetric tolerance band, an average crossover, ROC, a realized-volatility
cap, Aroon, Wilder's RSI, the AR(1) of returns, the percentile of the volatility, an average whose length changes day by
day (`variable_sma`), Chande's VIDYA (`vidya`), Clenow's momentum score (`clenow`) and Carver's EWMAC forecast (`ewmac`).

Two layers. The indicators (`sma`, `ema`, `variable_sma`, `vidya`, `roc`, `realized_vol`, `aroon`, `rsi`, `ar1`, `percentile_rank`, `clenow`, `ewmac`) are floats
that are NaN while the window fills. The signals (`band`, `ma_signal`, `cross_signal`, `roc_signal`, `vol_signal`,
`aroon_signal`, `rsi_signal`, `ar1_signal`, `vol_rank_signal`) are 0/1 ints on the input index, 0 through the warm-up,
and causal: truncating the series, or rewriting its future, never changes an earlier value. `band_grid` is `ma_signal`
for a whole grid of entry and exit bands at once (a 0/1 `int8` frame, one column per pair).

Hysteresis (`band`): the state turns on when the value is strictly above `reference · (1 + enter)`, turns off when
it is at or below `reference · (1 − exit)`, and holds in between; it starts off. With `enter = exit = 0` that is the
plain `value > reference`, with no memory. Two edge cases against the legacy code: with a band, a first valid day
inside the band stays off until the upper edge is crossed (`oq_tools.tactical` compares plainly on that day), and
turning off at the exact lower edge (`<=`) differs from the legacy `<` only when the two floats tie exactly.

Ported from the legacy LETF indicator registry and the Aroon and band-rotation studies.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from oq_tools.core.relative import TRADING_DAYS


# ---------- validation (the trust boundary: callers pass market series) ----------

def _check_series(series: pd.Series, name: str, what: str = "") -> None:
    if not isinstance(series, pd.Series):
        raise TypeError(f"{name} must be a pandas Series{what}, got {type(series).__name__}")
    if not (series.index.is_monotonic_increasing and series.index.is_unique):
        raise ValueError(f"{name} index must be strictly increasing, with no repeated dates: sort it and drop "
                         "duplicates before calling")


def _check_prices(prices: pd.Series, name: str = "prices") -> None:
    _check_series(prices, name, " of daily prices")
    values = prices.to_numpy(float)
    bad = ~np.isfinite(values) | (values <= 0)
    if bad.any():
        i = int(bad.argmax())
        raise ValueError(f"{name} have a missing or non-positive value ({values[i]}) on {prices.index[i]}: pass "
                         "closing prices that are positive and finite, and drop dates before the series starts")


def _int(name: str, value: int, low: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise TypeError(f"{name} must be an integer number of days, got {value!r}")
    if value < low:
        raise ValueError(f"{name} must be at least {low}, got {value}")
    return int(value)


def _bands(enter: float, exit: float) -> None:
    if not (np.isfinite(enter) and enter >= 0):
        raise ValueError(f"enter band must be finite and >= 0 (a fraction: 0.04 is 4%), got {enter}")
    if not (np.isfinite(exit) and 0 <= exit < 1):
        raise ValueError(f"exit band must be finite and in [0, 1) (a fraction: 0.03 is 3%), got {exit}")


def _kind(kind: str) -> None:
    if kind not in ("sma", "ema"):
        raise ValueError(f"kind must be 'sma' or 'ema', got {kind!r}")


# ---------- the hysteresis state machine ----------

def _hold(on: np.ndarray, off: np.ndarray, index: pd.Index) -> pd.Series:
    """The state after each day: 1 where `on`, 0 where `off`, the previous state elsewhere, 0 before the first. `on`
    and `off` must never both be true."""
    return pd.Series(_hold_rows(on, off), index)


def _hold_rows(on: np.ndarray, off: np.ndarray) -> np.ndarray:
    """`_hold` on the rows of an array: `on` and `off` are T or T × N booleans, the state is the same shape, int."""
    row = np.arange(len(on)).reshape((-1,) + (1,) * (on.ndim - 1))
    last = np.maximum.accumulate(np.where(on | off, row, -1), axis=0)  # the last row that decided, -1 before the first
    state = np.take_along_axis(on.astype(np.int8), np.maximum(last, 0), axis=0)
    return np.where(last >= 0, state, 0).astype(int)


def band(value: pd.Series, reference: pd.Series, enter: float = 0.0, exit: float = 0.0) -> pd.Series:
    """On above `reference · (1 + enter)`, off at or below `reference · (1 − exit)`, held in between, off at the start.

    NaN in either series (the warm-up of an average) switches the state off, so it restarts from off afterwards.
    `reference` must not be negative (the edges would cross)."""
    for name, s in (("value", value), ("reference", reference)):
        if not isinstance(s, pd.Series):
            raise TypeError(f"{name} must be a pandas Series, got {type(s).__name__}")
    if not value.index.equals(reference.index):
        raise ValueError("value and reference must share the same index: align them before calling")
    _bands(enter, exit)
    if (reference < 0).any():
        raise ValueError("reference is negative somewhere: the band edges are only ordered for a positive reference")
    on = value > reference * (1 + enter)
    off = ~(value > reference * (1 - exit))  # not "<=": a NaN must turn the state off
    return _hold(on.to_numpy(), off.to_numpy(), value.index)


# ---------- moving averages ----------

def _average(prices: pd.Series, n: int, kind: str) -> pd.Series:
    if kind == "sma":
        return prices.rolling(n, min_periods=n).mean()
    return prices.ewm(span=n, adjust=False, min_periods=n).mean()  # seeded on the first price, masked until n prices


def sma(prices: pd.Series, n: int) -> pd.Series:
    """Simple average of the last `n` closes; NaN until `n` closes exist."""
    _check_prices(prices)
    return _average(prices, _int("n", n, 1), "sma")


def ema(prices: pd.Series, n: int) -> pd.Series:
    """Exponential average with span `n` (alpha 2 / (n + 1)), seeded on the first close; NaN until `n` closes exist."""
    _check_prices(prices)
    return _average(prices, _int("n", n, 1), "ema")


def ma_signal(prices: pd.Series, n: int, *, kind: str = "sma", enter: float = 0.0, exit: float = 0.0) -> pd.Series:
    """1 while the close is above its `n`-day average by the `enter` / `exit` band (see `band`). `kind` is "sma" or
    "ema". `ma_signal(px, 200)` is `px > px.rolling(200).mean()`; `enter=0.04, exit=0.03` is a +4% / −3% band."""
    _check_prices(prices)
    _int("n", n, 1)
    _kind(kind)
    return band(prices, _average(prices, n, kind), enter, exit)


def _levels(values, name: str) -> np.ndarray:
    levels = np.asarray(values, float)
    if levels.ndim != 1 or levels.size == 0:
        raise ValueError(f"{name} must be a non-empty list of fractions (0.04 is 4%), got {values!r}")
    return levels


def band_grid(prices: pd.Series, n: int, *, kind: str = "sma", enters, exits) -> pd.DataFrame:
    """`ma_signal(prices, n, kind=kind, enter=e, exit=x)` for every pair of `enters` × `exits` at once: the average is
    computed once and the hysteresis runs on the whole T × (len(enters) · len(exits)) matrix, without a loop over the
    pairs. The columns are a MultiIndex `(enter, exit)`, enter-major, and each one is identical to the single-pair
    signal (0/1 `int8`; the same float edges, so an exact tie falls on the same side)."""
    _check_prices(prices)
    _int("n", n, 1)
    _kind(kind)
    enters, exits = _levels(enters, "enters"), _levels(exits, "exits")
    for e in enters:
        _bands(e, 0.0)
    for x in exits:
        _bands(0.0, x)
    close, ref = prices.to_numpy(float)[:, None], _average(prices, n, kind).to_numpy(float)[:, None]
    on = close > ref * (1 + enters)                 # T × len(enters)
    off = ~(close > ref * (1 - exits))              # T × len(exits); not "<=": a NaN average turns the state off
    shape = (len(prices), len(enters), len(exits))
    state = _hold_rows(np.broadcast_to(on[:, :, None], shape), np.broadcast_to(off[:, None, :], shape))
    columns = pd.MultiIndex.from_product([enters, exits], names=["enter", "exit"])
    return pd.DataFrame(state.reshape(len(prices), -1).astype(np.int8), prices.index, columns)


def cross_signal(prices: pd.Series, fast: int, slow: int, *, kind: str = "sma", enter: float = 0.0,
                 exit: float = 0.0) -> pd.Series:
    """1 while the `fast` average is above the `slow` one by the `enter` / `exit` band: the golden-cross rule."""
    _check_prices(prices)
    _int("fast", fast, 1)
    _int("slow", slow, 1)
    if fast >= slow:
        raise ValueError(f"fast ({fast}) must be shorter than slow ({slow})")
    _kind(kind)
    return band(_average(prices, fast, kind), _average(prices, slow, kind), enter, exit)


# ---------- rate of change ----------

def roc(prices: pd.Series, n: int) -> pd.Series:
    """Change over `n` days, `price / price[n days ago] − 1`; NaN for the first `n` days."""
    _check_prices(prices)
    return prices / prices.shift(_int("n", n, 1)) - 1


def roc_signal(prices: pd.Series, n: int, *, threshold: float = 0.0) -> pd.Series:
    """1 while the `n`-day change is strictly above `threshold` (a fraction); 0 during the warm-up."""
    if not np.isfinite(threshold):
        raise ValueError(f"threshold must be finite, got {threshold}")
    return (roc(prices, n) > threshold).astype(int)


# ---------- realized volatility ----------

def realized_vol(prices: pd.Series, n: int, *, log: bool = False) -> pd.Series:
    """Sample standard deviation (ddof 1) of the last `n` daily returns × √252, as a fraction (0.40 is 40%).

    Simple returns by default; `log=True` uses log returns. The first value is on day `n`."""
    _check_prices(prices)
    _int("n", n, 2)
    returns = np.log(prices).diff() if log else prices.pct_change()
    return returns.rolling(n).std() * np.sqrt(TRADING_DAYS)


def vol_signal(prices: pd.Series, n: int, cap: float, *, log: bool = False) -> pd.Series:
    """1 while the `n`-day realized volatility is strictly below `cap` (a fraction); 0 during the warm-up."""
    if not (np.isfinite(cap) and cap > 0):
        raise ValueError(f"cap must be positive and finite (a fraction: 0.40 is 40%), got {cap}")
    return (realized_vol(prices, n, log=log) < cap).astype(int)


# ---------- Aroon ----------

def aroon(prices: pd.Series, n: int) -> pd.DataFrame:
    """Aroon up and down, 0 to 100, over the last `n + 1` closes: `(n − days since the high) / n · 100`, and the same
    for the low. A tie goes to the most recent extreme. NaN until day `n`."""
    _check_prices(prices)
    _int("n", n, 1)
    x = prices.to_numpy(float)
    up, down = np.full(len(x), np.nan), np.full(len(x), np.nan)
    if len(x) > n:
        recent_first = sliding_window_view(x, n + 1)[:, ::-1]  # argmax picks the first hit: the most recent
        up[n:] = (n - recent_first.argmax(axis=1)) / n * 100
        down[n:] = (n - recent_first.argmin(axis=1)) / n * 100
    return pd.DataFrame({"up": up, "down": down}, prices.index)


def aroon_signal(prices: pd.Series, n: int, threshold: float) -> pd.Series:
    """1 once the oscillator `up − down` is strictly above `threshold`, 0 once it is strictly below `−threshold`
    (the legacy rule), held in between, edges included; 0 through the warm-up. `0 <= threshold < 100`. The oscillator
    moves in steps of 100 / n, so it often sits exactly on an edge, and there the state holds. With `threshold = 0`
    that means an oscillator of exactly 0 keeps the previous state."""
    if not (np.isfinite(threshold) and 0 <= threshold < 100):
        raise ValueError(f"threshold must be in [0, 100), got {threshold}")
    out = aroon(prices, n)
    osc = out["up"] - out["down"]
    # NaN (the warm-up) is neither on nor off: the state is still the initial 0
    return _hold((osc > threshold).to_numpy(), (osc < -threshold).to_numpy(), prices.index)


# ---------- RSI ----------

def _rsi_of(gain: float, loss: float) -> float:
    return 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)


def rsi(prices: pd.Series, n: int, *, smoothing: str = "wilder") -> pd.Series:
    """Wilder's RSI, 0 to 100, as a float: the average gain and loss are seeded with the simple mean of the first `n`
    changes, then updated as `(average · (n − 1) + change) / n`. NaN until day `n`. A zero average loss gives 100
    (the legacy code gave 99.01 there; no threshold under 99 is affected). The legacy Octa rule seeds an
    `ewm(alpha=1/n)` on the first change instead: it differs only near the start and the gap decays as `(1 − 1/n)^t`.

    `smoothing="simple"` is the RSI the post's panel computes (the Octa and Quint votes): the plain mean of the last `n`
    gains and losses, NaN until day `n`; a zero average loss gives 50, not 100 (`fillna(50)` in that code)."""
    _check_prices(prices)
    _int("n", n, 1)
    if smoothing not in ("wilder", "simple"):
        raise ValueError(f"smoothing must be 'wilder' or 'simple', got {smoothing!r}")
    if smoothing == "simple":
        delta = prices.diff()
        gain = delta.clip(lower=0.0).rolling(n, min_periods=n).mean()
        loss = (-delta.clip(upper=0.0)).rolling(n, min_periods=n).mean()
        out = 100.0 - 100.0 / (1.0 + gain / loss.replace(0.0, np.nan))
        return out.fillna(50.0).where(gain.notna())
    x = prices.to_numpy(float)
    out = np.full(len(x), np.nan)
    if len(x) > n:
        change = np.diff(x)
        gain, loss = np.maximum(change, 0.0), np.maximum(-change, 0.0)
        g, lo = gain[:n].mean(), loss[:n].mean()
        out[n] = _rsi_of(g, lo)
        for t in range(n + 1, len(x)):
            g = (g * (n - 1) + gain[t - 1]) / n
            lo = (lo * (n - 1) + loss[t - 1]) / n
            out[t] = _rsi_of(g, lo)
    return pd.Series(out, prices.index)


def stoch_rsi(prices: pd.Series, n: int = 14, *, smoothing: str = "simple") -> pd.Series:
    """Stochastic RSI, 0 to 100: `(rsi − min) / (max − min) · 100` over the last `n` values of the `n`-day RSI (with the
    `smoothing` of `rsi`; the post's panel uses the simple one). NaN until day `2n − 1`, and NaN where the RSI did not
    move over the window (max = min)."""
    r = rsi(prices, n, smoothing=smoothing)
    low, high = r.rolling(n, min_periods=n).min(), r.rolling(n, min_periods=n).max()
    return (r - low) / (high - low).replace(0.0, np.nan) * 100.0


def rsi_signal(prices: pd.Series, n: int, *, threshold: float = 50.0) -> pd.Series:
    """1 while the `n`-day RSI is strictly above `threshold` (0 to 100); 0 during the warm-up."""
    if not (np.isfinite(threshold) and 0 <= threshold <= 100):
        raise ValueError(f"threshold must be in [0, 100], got {threshold}")
    return (rsi(prices, n) > threshold).astype(int)


# ---------- AR(1) of returns ----------

def ar1(prices: pd.Series, n: int) -> pd.Series:
    """First-order autocorrelation of the daily returns over the last `n` pairs `(r[t], r[t − 1])`, as the relative
    study 002 computes it: `r.rolling(n).corr(r.shift(1))`. NaN until day `n + 1`, and where the window has no
    variation. The legacy AR(1) of study 034 uses `n − 1` pairs in a window of `n` returns: pass `n + 1` to match."""
    _check_prices(prices)
    _int("n", n, 2)
    r = prices.pct_change()
    return r.rolling(n).corr(r.shift(1))


def ar1_signal(prices: pd.Series, n: int) -> pd.Series:
    """1 while the `n`-pair AR(1) of the returns is strictly positive; 0 during the warm-up."""
    return (ar1(prices, n) > 0).astype(int)


# ---------- percentile of the volatility ----------

def percentile_rank(values: pd.Series, window: int, *, min_periods: int | None = None,
                    method: str = "strict") -> pd.Series:
    """In each window of `window` values, the fraction strictly below the last one, over `window − 1` (0 to 1). NaN
    where the window holds a NaN, so a volatility still warming up passes straight through.

    `method="pandas"` is the percentile the post's panel uses: `values.rolling(window, min_periods).rank(pct=True)`,
    the average rank of the last value (ties share the mean rank) over the non-NaN count of the window, so it lies in
    (0, 1] and a short window (`min_periods` below `window`) already ranks. `min_periods` (default `window`) only
    applies to that method; `strict` always needs the full window."""
    _check_series(values, "values")
    _int("window", window, 2)
    if method not in ("strict", "pandas"):
        raise ValueError(f"method must be 'strict' or 'pandas', got {method!r}")
    if method == "pandas":
        minimum = window if min_periods is None else _int("min_periods", min_periods, 1)
        return values.rolling(window, min_periods=minimum).rank(pct=True)

    def rank_of_last(a: np.ndarray) -> float:
        return float((a < a[-1]).sum()) / (len(a) - 1)

    return values.rolling(window, min_periods=window).apply(rank_of_last, raw=True)


def vol_rank_signal(prices: pd.Series, n: int = 60, window: int = 1260, *, threshold: float = 0.70) -> pd.Series:
    """1 while the `n`-day realized volatility sits above the `threshold` percentile of its last `window` values: 1
    means HIGH volatility (the "hot" gate of the rearm rule), the opposite of `vol_signal`. 0 during the warm-up."""
    if not (np.isfinite(threshold) and 0 <= threshold < 1):
        raise ValueError(f"threshold must be in [0, 1), got {threshold}")
    return (percentile_rank(realized_vol(prices, n), window) > threshold).astype(int)


# ---------- variable-length average and VIDYA ----------

def variable_sma(prices: pd.Series, n: pd.Series) -> pd.Series:
    """Simple average of the last `n[t]` closes on each day t, the length changing day by day: `(S_t − S_{t−n_t}) / n_t`
    with `S` the cumulative sum of the closes, so it reads only closes up to t. NaN while fewer than `n[t]` closes exist
    and where `n[t]` is NaN. With a constant `n` it is `sma(prices, n)` up to the rounding of the cumulative sum.

    `n` is a Series on the index of `prices` with whole numbers of at least 1 (as floats, NaN allowed)."""
    _check_prices(prices)
    _check_series(n, "n", " of window lengths")
    if not n.index.equals(prices.index):
        raise ValueError("n and prices must share the same index: align them before calling")
    length = n.to_numpy(float)
    known = ~np.isnan(length)
    if not (np.isfinite(length[known]).all() and (length[known] >= 1).all() and (length[known] == np.round(length[known])).all()):
        raise ValueError("n must hold whole, finite window lengths of at least 1 (NaN where there is no length)")
    total = np.r_[0.0, np.cumsum(prices.to_numpy(float))]  # total[t + 1] is the sum of the closes up to t
    t = np.arange(len(prices))
    start = t + 1 - np.where(known, length, 0).astype(int)  # position in `total` where the window opens
    ok = known & (start >= 0)
    out = np.full(len(prices), np.nan)
    out[ok] = (total[t[ok] + 1] - total[start[ok]]) / length[ok]
    return pd.Series(out, prices.index)


def vidya(prices: pd.Series, n_base: int = 200, short: int = 9, long: int = 30) -> pd.Series:
    """Chande's variable index dynamic average: `V_t = a_t · C_t + (1 − a_t) · V_{t−1}` with `a_t = k_t · s`,
    `s = 2 / (n_base + 1)` the constant of an `n_base`-day exponential average and `k_t = std(C, short) / std(C, long)`
    the ratio of the deviations of the close (sample, ddof 1). A calm stretch (k < 1) slows the average and a volatile one
    (k > 1) speeds it up. `a_t` is held in [0, 1]; where `k_t` is not defined after the start (a flat window) the average
    carries on unchanged. It starts at `V = C` on the first day `k` exists (day `long`), NaN before."""
    _check_prices(prices)
    n_base, short, long = _int("n_base", n_base, 1), _int("short", short, 2), _int("long", long, 3)
    if long <= short:
        raise ValueError(f"long must be above short, got short {short} and long {long}")
    close = prices.to_numpy(float)
    k = (prices.rolling(short).std() / prices.rolling(long).std()).to_numpy()
    alpha = np.where(np.isfinite(k), np.clip(k * 2.0 / (n_base + 1), 0.0, 1.0), 0.0)
    out = np.full(len(close), np.nan)
    first = long - 1  # the first close with a long-window deviation
    if len(close) > first:
        out[first] = close[first]
        for t in range(first + 1, len(close)):
            out[t] = alpha[t] * close[t] + (1.0 - alpha[t]) * out[t - 1]
    return pd.Series(out, prices.index)


# ---------- Clenow momentum and the EWMAC forecast (cross-sectional and vol-targeted scores) ----------

def clenow(prices: pd.Series, n: int = 90, *, days: int = 250) -> pd.Series:
    """Clenow's momentum score: the least-squares slope of ln(price) over the last `n` closes, annualised as
    `(e^slope)^days − 1`, times the R² of the fit (a smooth trend scores higher than a jumpy one). Negative on a
    decline. NaN until `n` closes exist; 0 where the window is flat (nothing to fit). Computed for every window at
    once, no loops. Clenow, *Stocks on the Move*: 90 days and 250 trading days per year."""
    _check_prices(prices)
    _int("n", n, 2)
    if not (np.isfinite(days) and days > 0):
        raise ValueError(f"days must be positive and finite (trading days per year), got {days}")
    out = np.full(len(prices), np.nan)
    if len(prices) >= n:
        window = sliding_window_view(np.log(prices.to_numpy(float)), n)
        t = np.arange(n) - (n - 1) / 2
        centred = window - window.mean(axis=1, keepdims=True)
        slope = centred @ t / (t @ t)
        ss_tot = (centred ** 2).sum(axis=1)
        flat = ss_tot < 1e-20  # a constant price: the fit has no variance to explain; legacy scores it 0
        r2 = np.where(flat, 0.0, slope ** 2 * (t @ t) / np.where(flat, 1.0, ss_tot))
        out[n - 1:] = np.expm1(slope * days) * r2
    return pd.Series(out, prices.index)


def ewmac(prices: pd.Series, fast: int, slow: int, *, scalar: float, cap: float = 20.0) -> pd.Series:
    """EWMAC forecast: `scalar · (EMA_fast − EMA_slow) / σ`, clipped to ±`cap` (Carver's 20), where σ is the sample
    standard deviation of the last `slow` daily **price changes** (points, not percent). NaN until `slow` changes
    exist and where σ is 0. The EMAs use span `fast` / `slow` (alpha 2 / (span + 1)), seeded on the first close.
    Carver's own forecast uses an EWMA of the changes over 36 days for σ; this is the legacy variant, which keeps
    the rolling window. `scalar` is the forecast scalar the caller picks (Carver: 3.75 for 16/64, 1.91 for 64/256)."""
    _check_prices(prices)
    fast, slow = _int("fast", fast, 1), _int("slow", slow, 2)
    if fast >= slow:
        raise ValueError(f"fast ({fast}) must be below slow ({slow})")
    if not (np.isfinite(scalar) and scalar > 0):
        raise ValueError(f"scalar must be positive and finite, got {scalar}")
    if not (np.isfinite(cap) and cap > 0):
        raise ValueError(f"cap must be positive and finite, got {cap}")
    gap = _average(prices, fast, "ema") - _average(prices, slow, "ema")
    sigma = prices.diff().rolling(slow, min_periods=slow).std()
    return (scalar * gap / sigma.replace(0, np.nan)).clip(-cap, cap)


# ---------- ALMA, ATR, the 13612 momentum, the efficiency ratio and the Williams VIX Fix ----------

def alma(prices: pd.Series, n: int, offset: float = 0.85, sigma: float = 6.0) -> pd.Series:
    """Arnaud Legoux moving average: a Gaussian-weighted average of the last `n` closes, the weight of the close `i` places from the oldest being
    `exp(-(i - offset · (n - 1))² / (2 (n / sigma)²))`, normalised to sum to 1. `offset` near 1 puts the peak on the latest close (less lag), `sigma` sets
    the width. NaN until `n` closes exist."""
    _check_prices(prices)
    n = _int("n", n, 1)
    if not (np.isfinite(offset) and 0 <= offset <= 1):
        raise ValueError(f"offset must be in [0, 1], got {offset}")
    if not (np.isfinite(sigma) and sigma > 0):
        raise ValueError(f"sigma must be positive and finite, got {sigma}")
    weights = np.exp(-((np.arange(n) - offset * (n - 1)) ** 2) / (2.0 * (n / sigma) ** 2))
    weights /= weights.sum()
    out = np.full(len(prices), np.nan)
    if len(prices) >= n:
        out[n - 1:] = sliding_window_view(prices.to_numpy(float), n) @ weights
    return pd.Series(out, prices.index)


def atr(high: pd.Series, low: pd.Series, close: pd.Series, n: int = 14) -> pd.Series:
    """Wilder's average true range, in price points: the true range is `max(high − low, |high − previous close|, |low − previous close|)` (just
    `high − low` on the first bar); the average is seeded with the simple mean of the first `n` true ranges, then updated as `(average · (n − 1) + tr) / n`
    (Wilder's RMA, Pine's `ta.atr`). NaN until bar `n`."""
    for name, s in (("high", high), ("low", low), ("close", close)):
        _check_prices(s, name)
    if not (high.index.equals(low.index) and high.index.equals(close.index)):
        raise ValueError("high, low and close must share the same index: align them before calling")
    n = _int("n", n, 1)
    if (high < low).any():
        raise ValueError("high is below low on some date: check the columns are not swapped")
    h, lo, c = high.to_numpy(float), low.to_numpy(float), close.to_numpy(float)
    prev = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - lo, np.maximum(np.abs(h - prev), np.abs(lo - prev)))
    out = np.full(len(tr), np.nan)
    if len(tr) >= n:
        out[n - 1] = tr[:n].mean()
        for t in range(n, len(tr)):
            out[t] = (out[t - 1] * (n - 1) + tr[t]) / n
    return pd.Series(out, close.index)


def momentum_13612(prices: pd.Series, *, weighted: bool) -> pd.Series:
    """Keller's 13612 momentum on the month-end closes (the last close of each calendar month in `prices`): the returns over 1, 3, 6 and 12 months, `r1 … r12`.
    `weighted` is 13612W, `(12 r1 + 4 r3 + 2 r6 + r12) / 4` (Keller and Keuning's DAA); otherwise 13612U, the plain mean of the four (HAA, Carlson's blend).
    Returned on the month-end dates (the last session of each month), NaN until 12 earlier month-ends exist; the caller reindexes it to days
    and holds it forward."""
    _check_prices(prices)
    month = prices.groupby([prices.index.year, prices.index.month]).tail(1)
    r = {k: month / month.shift(k) - 1 for k in (1, 3, 6, 12)}
    if weighted:
        return (12 * r[1] + 4 * r[3] + 2 * r[6] + r[12]) / 4
    return (r[1] + r[3] + r[6] + r[12]) / 4


def efficiency_ratio(prices: pd.Series, n: int) -> pd.Series:
    """The efficiency ratio of the last `n` daily changes: `ln(P_t / P_{t−n}) / Σ |ln(P_k / P_{k−1})|` over `k = t−n+1 … t`. +1 for a straight climb,
    −1 for a straight fall, near 0 when the path wanders (Kaufman's ratio; the 'path efficiency' of the multi-signal ranking and the risk-adjusted momentum).
    NaN until `n + 1` closes exist and where the price did not move."""
    _check_prices(prices)
    n = _int("n", n, 1)
    lp = np.log(prices)
    path = lp.diff().abs().rolling(n, min_periods=n).sum()
    return (lp - lp.shift(n)) / path.replace(0.0, np.nan)


def williams_vix_fix(close: pd.Series, low: pd.Series, n: int = 22) -> pd.Series:
    """Larry Williams' VIX Fix, in percent: `(highest close of the last n days − today's low) / highest close · 100`, a synthetic fear gauge that spikes
    when the price falls far below its recent high (a market bottom). The window includes today. NaN until `n` closes exist."""
    _check_prices(close, "close")
    _check_prices(low, "low")
    if not close.index.equals(low.index):
        raise ValueError("close and low must share the same index: align them before calling")
    n = _int("n", n, 1)
    top = close.rolling(n, min_periods=n).max()
    return (top - low) / top * 100.0
