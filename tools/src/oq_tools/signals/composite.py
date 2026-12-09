"""Composite signals: a k-of-n vote with hysteresis, the k-closes confirmation of a state, the recession alarm, dip+shield
and the rearm window.

Same contract as `oq_tools.signals.trend`: daily in, 0/1 `int` out on the same index, causal (truncating the inputs,
or rewriting their future, never changes an earlier value), 0 through the warm-up. They build on the trend signals,
which are already 0 while warming up, so a vote never sees a NaN. The portfolio each signal drives (weights, the
vehicle, the cash leg) belongs to the study that uses it; nothing here returns weights.

Ported from the legacy LETF voting indicator and the post strategies (macro, dipshield, rearm).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.signals.trend import _check_prices, _check_series, _hold, _hold_rows, _int, realized_vol, rsi
from oq_tools.signals.trend import sma as _sma


# ---------- validation ----------

def _binary(values: pd.Series | pd.DataFrame, name: str) -> np.ndarray:
    """The 0/1 values as an int array; refuses NaN and anything that is not 0 or 1."""
    if values.isna().to_numpy().any():
        raise ValueError(f"{name} has NaN: the signals of oq_tools.signals are already 0 while they warm up, so "
                         "pass them as they are, or fillna(0) a series of your own")
    out = values.to_numpy(float)
    if not np.isin(out, (0.0, 1.0)).all():
        raise ValueError(f"{name} must hold only 0 and 1 (or booleans)")
    return out.astype(int)


def _check_dated(series: pd.Series, name: str) -> None:
    _check_series(series, name, " with dates as its index")
    if not isinstance(series.index, pd.DatetimeIndex):
        raise ValueError(f"{name} must be indexed by dates (a DatetimeIndex), got {type(series.index).__name__}")


# ---------- k-of-n vote ----------

def vote(votes: pd.DataFrame, k: int, *, k_exit: int | None = None) -> pd.Series:
    """On when at least `k` of the votes (0/1 or boolean columns) are on, off when fewer than `k_exit` are, held
    in between, off at the start. `k_exit` defaults to `k`: no memory, exactly `votes.sum(axis=1) >= k`. The legacy
    `kofn_signal(h)` is `k_exit = k − h`. Needs `1 <= k_exit <= k <= len(votes.columns)`.

    A vote still warming up counts as off, as in the relative study 002; the legacy vote left the whole result
    undefined until every vote was ready, so to reproduce that, zero the votes before the longest warm-up ends."""
    if not isinstance(votes, pd.DataFrame) or votes.shape[1] == 0:
        raise TypeError("votes must be a pandas DataFrame with one 0/1 column per vote")
    counts = _binary(votes, "votes").sum(axis=1)
    k = _int("k", k, 1)
    k_exit = k if k_exit is None else _int("k_exit", k_exit, 1)
    if k > votes.shape[1]:
        raise ValueError(f"k ({k}) is more than the {votes.shape[1]} votes given: it could never turn on")
    if k_exit > k:
        raise ValueError(f"k_exit ({k_exit}) must not be above k ({k}): the state would turn on and off at once")
    return _hold(counts >= k, counts < k_exit, votes.index)


def confirm(state: pd.Series | pd.DataFrame, k: int) -> pd.Series | pd.DataFrame:
    """The 0/1 `state` (a series, or a frame with one state per column) that only switches after `k` closes in a row on
    the other side: on once the last `k` values are all 1, off once they are all 0, held in between, 0 at the start.
    The same as `vote` over the state and its `k − 1` lags with `k_exit = 1` (days before the start count as 0), but one
    rolling sum for every column at once. `k = 1` returns the state itself."""
    if not isinstance(state, (pd.Series, pd.DataFrame)):
        raise TypeError(f"state must be a pandas Series or DataFrame of 0/1, got {type(state).__name__}")
    k = _int("k", k, 1)
    flat = _binary(state, "state")
    total = np.cumsum(flat, axis=0)
    last_k = total.copy()
    last_k[k:] -= total[:-k]                         # the sum of the last k values (fewer at the start)
    out = _hold_rows(last_k >= k, last_k == 0)
    return pd.Series(out, state.index) if isinstance(state, pd.Series) else pd.DataFrame(out, state.index, state.columns)


# ---------- rearm window ----------

def rearm(state: pd.Series, t_crash: int, d_arm: int) -> pd.Series:
    """1 for `d_arm` sessions starting on a 0→1 turn of `state` that came after at least `t_crash` sessions in a row
    at 0; windows that overlap run together. The 0 warm-up of `state` counts as off: the legacy gate ignored its
    NaN days instead, so to reproduce it pass the state from the first day every vote is ready and reindex with 0."""
    _check_series(state, "state")
    flat = _binary(state, "state")
    t_crash, d_arm = _int("t_crash", t_crash, 1), _int("d_arm", d_arm, 1)
    out = np.zeros(len(flat), int)
    off_run = 0
    for i, on in enumerate(flat):
        if not on:
            off_run += 1
            continue
        if off_run >= t_crash:  # a turn: with t_crash >= 1, the run is only non-zero right after a 0
            out[i:i + d_arm] = 1
        off_run = 0
    return pd.Series(out, state.index)


# ---------- recession alarm ----------

def recession_alarm(long_rate: pd.Series, short_rate: pd.Series, unemployment: pd.Series, index: pd.DatetimeIndex,
                    *, curve_months: int = 12, lag: int = 45) -> pd.Series:
    """1 while the macro alarm of TAT-SMA200-MACRO is on, on the sessions of `index`.

    Curve: the monthly mean of `long_rate − short_rate` was below 0 in any of the `curve_months` closed months before
    the month of the session (a month with no data counts as not inverted; no alarm before the data starts).
    Unemployment: the monthly rate (stamped on the month) is above its value 12 months earlier, seen `lag` sessions of
    `index` after the stamp; the first 12 months count as no rise, and before the data and over the first `lag`
    sessions the alarm is ON. The alarm is the curve OR the unemployment.

    Differs from the legacy only on the first session of a month whose rates are not published yet: the curve here
    still sees the previous months, where the legacy fell back to no alarm. Inputs may be raw (monthly, or daily with
    holes) and may hold NaN; rates may be zero or negative. The function reads no database: the study passes the DGS10
    and DTB3 rates and UNRATE from `oq_data`. Usage: signal ON → the 3x leg; OFF with the alarm → IEF; OFF without →
    SPY."""
    for name, s in (("long_rate", long_rate), ("short_rate", short_rate), ("unemployment", unemployment)):
        _check_dated(s, name)
    if not isinstance(index, pd.DatetimeIndex):
        raise TypeError(f"index must be a DatetimeIndex of sessions, got {type(index).__name__}")
    if not (index.is_monotonic_increasing and index.is_unique):
        raise ValueError("index must be strictly increasing, with no repeated dates")
    curve_months, lag = _int("curve_months", curve_months, 1), _int("lag", lag, 0)
    if len(index) == 0:
        return pd.Series([], index, dtype=int)

    spread = (long_rate.astype(float) - short_rate.astype(float)).dropna()
    inverted = spread.resample("ME").mean() < 0
    inverted.index = inverted.index.to_period("M")
    covered = inverted.index.append(index.to_period("M"))  # the months with data, and the months asked for
    months = pd.period_range(covered.min(), covered.max(), freq="M")
    inverted = inverted.reindex(months, fill_value=False).astype(float)
    closed = inverted.rolling(curve_months, min_periods=1).max().shift(1).fillna(0.0) > 0
    curve = closed.reindex(index.to_period("M")).to_numpy()

    rate = unemployment.astype(float).dropna().resample("MS").last().ffill()
    rise = ((rate - rate.shift(12)) > 0).astype(float)  # like the legacy: the first 12 months count as no rise
    seen = rise.reindex(index.union(rise.index)).ffill().reindex(index).shift(lag)
    unemp = seen.fillna(1.0).to_numpy() > 0  # before the data and over the first `lag` sessions: alarm on
    return pd.Series((curve | unemp).astype(int), index)


# ---------- dip + shield ----------

_OFF, _ON, _DIP = 0, 1, 2


def _dip_params(sma, band, rsi_len, rsi_buy, rising, stop, vol, vol_len, panic_rsi, panic_days):
    """The checks `dip_shield` and `dip_shield_panel` share; returns the five integer parameters."""
    sma, rsi_len, rising = _int("sma", sma, 1), _int("rsi_len", rsi_len, 1), _int("rising", rising, 0)
    vol_len, panic_days = _int("vol_len", vol_len, 2), _int("panic_days", panic_days, 1)
    for name, value, ok in (("band", band, 0 <= band < 1), ("stop", stop, 0 < stop < 1),
                            ("vol", vol, 0 < vol < np.inf), ("rsi_buy", rsi_buy, 0 <= rsi_buy <= 100),
                            ("panic_rsi", panic_rsi, 0 <= panic_rsi <= 100)):
        if not ok:
            raise ValueError(f"{name} is out of range, got {value}: band in [0, 1), stop in (0, 1) (fractions), vol "
                             "positive and finite, rsi_buy and panic_rsi in [0, 100]")
    return sma, rsi_len, rising, vol_len, panic_days


def dip_shield(prices: pd.Series, *, sma: int = 200, band: float = 0.04, rsi_len: int = 10, rsi_buy: float = 30.0,
               rising: int = 50, stop: float = 0.02, vol: float = 0.40, vol_len: int = 10, panic_rsi: float = 35.0,
               panic_days: int = 2) -> pd.DataFrame:
    """The state machine of the dip+shield rule (TAT-NDXDIP-MACRO), as four 0/1 columns on the index of `prices`:

    - `trend`: ON, the close crossed above `sma · (1 + band)`; stays on until it falls strictly below
      `sma · (1 − band)` (the trend band of `ma_signal` turns off at or below: only an exact tie differs);
    - `dip`: DIP, bought while OFF on an RSI below `rsi_buy` and, if `rising > 0`, an average above itself `rising`
      sessions ago; sold when the close is `stop` or more under the entry; any cross above the upper band makes it
      `trend`. Never both `trend` and `dip`;
    - `shield`: crisis, the `vol_len`-day log-return volatility above `vol`;
    - `half`: panic, a crisis with the RSI below `panic_rsi` for `panic_days` sessions in a row.

    Tolerances are fractions (the legacy used percent). The volatility is `realized_vol(log=True)`; the legacy one
    masked one more session at the start. The alarm and the weights are the study's: the post-1 recipe is `half` → 50%
    TQQQ / 50% cash; `shield` → cash; `trend` or `dip` → TQQQ; otherwise cash while the recession alarm is on, QQQ
    when it is off."""
    _check_prices(prices)
    sma, rsi_len, rising, vol_len, panic_days = _dip_params(sma, band, rsi_len, rsi_buy, rising, stop, vol, vol_len, panic_rsi, panic_days)

    average = _sma(prices, sma)
    x, avg = prices.to_numpy(float), average.to_numpy()
    strength = rsi(prices, rsi_len)  # NaN compares false: no buy and no panic while warming up
    low_rsi, panic_rsi_low = (strength < rsi_buy).to_numpy(), (strength < panic_rsi).to_numpy()
    crisis = (realized_vol(prices, vol_len, log=True) > vol).to_numpy()
    avg_up = np.ones(len(x), bool) if rising == 0 else (average > average.shift(rising)).to_numpy()

    trend, dip, half = (np.zeros(len(x), int) for _ in range(3))
    state, entry, panic = _OFF, 0.0, 0
    for t, p in enumerate(x):
        if np.isnan(avg[t]):
            state = _OFF
        elif state == _ON:
            if p < avg[t] * (1 - band):
                state = _OFF
        elif p > avg[t] * (1 + band):
            state = _ON
        elif state == _DIP:
            if p / entry - 1 <= -stop:
                state = _OFF
        elif low_rsi[t] and avg_up[t]:
            state, entry = _DIP, p
        panic = panic + 1 if crisis[t] and panic_rsi_low[t] else 0
        trend[t], dip[t], half[t] = state == _ON, state == _DIP, panic >= panic_days
    return pd.DataFrame({"trend": trend, "dip": dip, "shield": crisis.astype(int), "half": half}, prices.index)


def dip_shield_panel(prices: pd.DataFrame, *, sma: int = 200, band: float = 0.04, rsi_len: int = 10, rsi_buy: float = 30.0,
                     rising: int = 50, stop: float = 0.02, vol: float = 0.40, vol_len: int = 10, panic_rsi: float = 35.0,
                     panic_days: int = 2) -> dict[str, pd.DataFrame]:
    """`dip_shield` over many independent paths at once: every column of `prices` is one path on the shared index (a
    Monte Carlo of simulated paths, say), and the result is `{"trend", "dip", "shield", "half"}`, four 0/1 `int8`
    frames shaped like `prices`, column for column the same as `dip_shield(prices[c])`. The averages, the RSI and the
    volatility are taken on the whole matrix and the state machine steps through time once for all the paths, so
    10,000 paths of 30 years cost a few seconds instead of 10,000 Python loops. Same parameters, same checks."""
    if not isinstance(prices, pd.DataFrame):
        raise TypeError(f"prices must be a pandas DataFrame with one column per path, got {type(prices).__name__}")
    if prices.shape[1] == 0:
        raise ValueError("prices needs at least one path (column)")
    if not (prices.index.is_monotonic_increasing and prices.index.is_unique):
        raise ValueError("prices index must be strictly increasing, with no repeated dates: sort it and drop duplicates")
    values = prices.to_numpy(float)
    if (~np.isfinite(values) | (values <= 0)).any():
        raise ValueError("prices have a missing or non-positive value: pass closing prices that are positive and finite")
    sma, rsi_len, rising, vol_len, panic_days = _dip_params(sma, band, rsi_len, rsi_buy, rising, stop, vol, vol_len, panic_rsi, panic_days)

    T, P = values.shape
    mean = prices.rolling(sma, min_periods=sma).mean()
    avg = mean.to_numpy()
    low_rsi, panic_low = np.zeros((T, P), bool), np.zeros((T, P), bool)
    if T > rsi_len:                                              # Wilder's RSI, seeded with the simple mean of the first changes
        change = np.diff(values, axis=0)
        gain, loss = np.maximum(change, 0.0), np.maximum(-change, 0.0)
        g = np.array([gain[:rsi_len, j].mean() for j in range(P)])    # column by column: the same summation order as `rsi`
        lo = np.array([loss[:rsi_len, j].mean() for j in range(P)])
        for t in range(rsi_len, T):
            if t > rsi_len:
                g = (g * (rsi_len - 1) + gain[t - 1]) / rsi_len
                lo = (lo * (rsi_len - 1) + loss[t - 1]) / rsi_len
            strength = np.where(lo == 0, 100.0, 100 - 100 / (1 + g / np.where(lo == 0, 1.0, lo)))
            low_rsi[t], panic_low[t] = strength < rsi_buy, strength < panic_rsi
    crisis = (np.log(prices).diff().rolling(vol_len).std() * np.sqrt(252) > vol).to_numpy()
    avg_up = np.ones((T, P), bool) if rising == 0 else (mean > mean.shift(rising)).to_numpy()

    trend, dip, half = (np.zeros((T, P), np.int8) for _ in range(3))
    state, entry, panic = np.zeros(P, np.int8), np.ones(P), np.zeros(P, int)
    for t in range(T):
        p, a = values[t], avg[t]
        on, in_dip = state == _ON, state == _DIP
        fall = on & (p < a * (1 - band))
        rise = ~on & (p > a * (1 + band))
        stopped = in_dip & ~rise & (p / entry - 1 <= -stop)
        buy = (state == _OFF) & ~rise & low_rsi[t] & avg_up[t]
        state = np.where(fall | stopped, _OFF, np.where(rise, _ON, np.where(buy, _DIP, state))).astype(np.int8)
        state[np.isnan(a)] = _OFF
        entry = np.where(buy, p, entry)
        panic = np.where(crisis[t] & panic_low[t], panic + 1, 0)
        trend[t], dip[t], half[t] = state == _ON, state == _DIP, panic >= panic_days
    frame = lambda a: pd.DataFrame(a, prices.index, prices.columns)  # noqa: E731
    return {"trend": frame(trend), "dip": frame(dip), "shield": frame(crisis.astype(np.int8)), "half": frame(half)}
