"""Principal Component Analysis.

Decomposes the correlation (or covariance) matrix of the per-period returns of 2+ tickers.


Rules:
- each ticker is simulated over the **common** history (as in the backtester); the base day is the last session up to `start_date`;
- per-period return as in Factor Regression (`_period_returns`): DAILY every session, MONTHLY/ANNUAL between period
  ends, without incomplete 1st and last periods;
- `eigh` of the matrix (`CORRELATION` = `corrcoef`, `COVARIANCE` = `cov`), components in decreasing eigenvalue order;
- 1st period: with `start_date` before the common history, the start of the data opens the window and the 1st period
  counts if no session precedes it; with `start_date` inside the history, the Factor Regression rule holds;
- `raw_component_weights[ticker][component]` = eigenvector × 100; `normalized_…` = column ÷ column sum × 100 (does
  not depend on the sign); variances in % (λᵢ/Σλ).
The eigenvector's sign is arbitrary: `_orient` makes the loading of largest |value| positive.

`target_currency` ≠ USD raises `NotImplementedError`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.factors.factor_regression import PERIODS, _end_complete, _period_returns
from oq_tools.core.tickers import native_start
from oq_tools.core.validate import checked

MATRICES = ("CORRELATION", "COVARIANCE")


def _check(body: dict) -> list[str]:
    if body.get("target_currency", "USD") != "USD":
        raise NotImplementedError("currency ≠ USD is not supported")
    raw = body["tickers"]
    tickers = [t.upper() for t in (raw.split() if isinstance(raw, str) else raw)]
    if len(tickers) < 2:
        raise ValueError("PCA needs at least 2 tickers")
    if len(set(tickers)) != len(tickers):
        raise ValueError("duplicate ticker")
    if body.get("frequency", "MONTHLY") not in ("DAILY", *PERIODS):
        raise ValueError(f"invalid frequency: {body.get('frequency')}")
    if body.get("return_matrix", "CORRELATION") not in MATRICES:
        raise ValueError(f"invalid return_matrix: {body.get('return_matrix')}")
    return tickers


def _orient(vec: np.ndarray) -> np.ndarray:
    """Sign: the loading of largest |value| is positive."""

    return vec * (1.0 if vec[np.argmax(np.abs(vec))] >= 0 else -1.0)


@checked
def run(body: dict) -> dict:
    tickers = _check(body)
    freq, matrix = body.get("frequency", "MONTHLY"), body.get("return_matrix", "CORRELATION")
    start, end = body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01"
    mbody = {"start_date": start, "end_date": end, "start_val": 10000, "target_currency": "USD",
             "backtests": [{"allocation": {t: 100}} for t in tickers], "benchmark_ticker": tickers[0]}
    prices, px = bt.market(mbody)
    idx = px.index[px.index <= pd.Timestamp(start)]
    px = px.loc[idx[-1]:] if len(idx) else px  # base day = last session up to start_date
    # start_date before the common history: the start of the data is the start of the window, and the 1st period
    # counts if no session (of any ticker) precedes it in the same period (yearly; monthly/daily start at start_date).
    if len(px) < 3:
        raise ValueError("no common history in the requested period")
    keyf = bt.PERIOD_KEYS[PERIODS.get(freq, "Monthly")]
    before = prices.index[prices.index < px.index[0]]
    first_complete = not len(idx) and (freq == "DAILY" or not len(before) or
                                       keyf(before[-1:])[0] != keyf(px.index[:1])[0])
    complete = _end_complete(px.index, prices.dropna(subset=tickers).index, freq)
    rets = pd.DataFrame({t: _period_returns(px[t], freq, complete, first_complete) for t in tickers}).dropna()
    n, k = rets.shape
    if n < 2:
        raise ValueError("not enough returns")
    x = rets.to_numpy()
    mat = np.corrcoef(x, rowvar=False) if matrix == "CORRELATION" else np.cov(x, rowvar=False)
    val, vec = np.linalg.eigh(mat)
    order = np.argsort(val)[::-1]
    val, vec = val[order], np.column_stack([_orient(vec[:, j]) for j in order])
    raw = vec * 100
    first, last = rets.index[0], rets.index[-1]
    fmt = {"DAILY": "%Y-%m-%d", "MONTHLY": "%Y-%m", "ANNUAL": "%Y"}[freq]
    firsts = {t: native_start(t) for t in tickers if t in prices.columns}
    limiting = ""
    if body.get("start_date") and firsts and pd.Timestamp(body["start_date"]) < max(firsts.values()):
        limiting = max(firsts, key=lambda t: firsts[t])
    share = val / val.sum() * 100
    return {
        "target_currency": "USD",
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": "USD", "converted": False}
                           for t in tickers],
        "effective_start_date": px.index[0].strftime("%Y-%m-%d"),
        "effective_end_date": px.index[-1].strftime("%Y-%m-%d"),
        "limiting_ticker": limiting, "tickers": tickers, "frequency": freq, "return_matrix": matrix, "n_obs": n,
        "first_period": first.strftime(fmt), "last_period": last.strftime(fmt),
        "component_names": [f"PC{j + 1}" for j in range(k)],
        "raw_component_weights": raw.tolist(),
        "normalized_component_weights": (raw / raw.sum(axis=0) * 100).tolist(),
        "explained_variance": share.tolist(), "cumulative_variance": np.cumsum(share).tolist(), "errors": [],
    }
