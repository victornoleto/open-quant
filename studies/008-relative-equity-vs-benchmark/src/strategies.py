"""The three strategies of the original post as daily target weights (dates × tickers, rows adding up to 1).

Signals use closes up to and including day t; a vote that cannot be computed yet (warmup) counts as off.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

VOL_CAP = 0.40  # annualised 21-day volatility above which daily re-leveraging decay dominates (Gayed)


def _switch(on_signal: pd.Series, on: str, off: str) -> pd.DataFrame:
    x = on_signal.astype(float)
    return pd.DataFrame({on: x, off: 1.0 - x})


def sma200(signal: pd.Series, on: str, off: str) -> pd.DataFrame:
    """100% `on` while the signal closes above its 200-day average, else 100% `off`."""
    return _switch(signal > signal.rolling(200).mean(), on, off)


def votes(signal: pd.Series) -> pd.DataFrame:
    """The four votes: above SMA200, above SMA50, 21-day volatility below 40%, positive 30-day AR(1)."""
    r = signal.pct_change()
    return pd.DataFrame({"sma200": signal > signal.rolling(200).mean(),
                         "sma50": signal > signal.rolling(50).mean(),
                         "vol21": r.rolling(21).std() * np.sqrt(252) < VOL_CAP,
                         "ar1_30": r.rolling(30).corr(r.shift(1)) > 0})


def vote2(signal: pd.Series, on: str, off: str) -> pd.DataFrame:
    """100% `on` when at least 2 of the 4 votes are on, else 100% `off`."""
    return _switch(votes(signal).sum(axis=1) >= 2, on, off)


def hfea(index: pd.DatetimeIndex) -> pd.DataFrame:
    """UPRO 55% / TMF 45% (rebalanced on `quarter_ends`)."""
    return pd.DataFrame({"UPRO": 0.55, "TMF": 0.45}, index)


def quarter_ends(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Last session of each calendar quarter in `index`."""
    return pd.DatetimeIndex(index.to_series().groupby(index.to_period("Q")).max().to_numpy())


def d_plus_1(weights: pd.DataFrame, off: str) -> pd.DataFrame:
    """The same targets one session later; the first session holds `off`."""
    out = weights.shift(1)
    out.iloc[0] = 0.0
    out.iloc[0, out.columns.get_loc(off)] = 1.0
    return out
