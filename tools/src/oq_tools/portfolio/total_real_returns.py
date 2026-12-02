"""Total Real Returns.

Each ticker is a total-return history (distributions reinvested) normalized to `start_val`, over the common interval
(`history_mode` is always `common`). No portfolio, no cashflow, no benchmark. `nominal` and `inflation_adjusted`
repeat the same block on both bases; the real one divides the value by INFLATION/INFLATION[window start].

Rules:
- the window is `start_date`..`end_date` inclusive, **without** a previous base day (unlike the backtester);
- `trend` = least-squares exponential fit of ln(value) against days/365.25; `trend_cagr = e^b − 1`;
- `rolling_*[y]` looks back y calendar years (last session ≤ date); without a full window, `null`;
- `trailing_returns` = the same window, from the last session, for y in 1, 2, 3, 5, 10;
- `annual_returns`: calendar year over the last value of the previous year (the 1st year starts at the window start).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.tickers import native_start
from oq_tools.core.validate import checked

ROLLING_YEARS = (1, 2, 3, 5, 10)
# Display names of some real tickers; simulated ones and the rest use the ticker itself.
NAMES = {"SPY": "State Street SPDR S&P 500 ETF", "TLT": "iShares 20+ Year Treasury Bond ETF", "GLD": "SPDR Gold Shares"}


def _none(x: float) -> float | None:
    return None if x is None or not np.isfinite(x) else float(x)


def _lookback(idx: pd.DatetimeIndex, years: int) -> np.ndarray:
    """Index of the last session ≤ (date − years years), −1 when the window is not full."""
    start = idx - pd.DateOffset(years=years)
    j = idx.searchsorted(start, side="right") - 1
    return np.where(start >= idx[0], j, -1)


def _window_return(v: np.ndarray, j: np.ndarray) -> np.ndarray:
    out = np.full(len(v), np.nan)
    ok = j >= 0
    out[ok] = (v[ok] / v[j[ok]] - 1) * 100
    return out


def _trend(v: np.ndarray, idx: pd.DatetimeIndex) -> tuple[np.ndarray, float, float]:
    x, y = (idx - idx[0]).days.to_numpy() / bt.DAYS_PER_YEAR, np.log(v)
    b, a = np.polyfit(x, y, 1)
    return np.exp(a + b * x), (np.exp(b) - 1) * 100, float(np.corrcoef(x, y)[0, 1] ** 2)


def _annual(vals: np.ndarray, idx: pd.DatetimeIndex, partial_first: bool, partial_last: bool) -> list[dict]:
    """Return per calendar year (columns = assets). `vals`: n × k."""
    years = idx.year.to_numpy()
    out = []
    prev = vals[0]
    for y in np.unique(years):
        last = np.nonzero(years == y)[0][-1]
        out.append({"year": int(y), "returns": ((vals[last] / prev - 1) * 100).tolist()})
        prev = vals[last]
    for k, row in enumerate(out):
        part = (k == 0 and partial_first) or (k == len(out) - 1 and partial_last)
        row["partial"] = [part] * vals.shape[1]
    return out


def _base(w: pd.DataFrame, tickers: list[str], deflator, start_val: float, inception: dict, partial: tuple) -> dict:
    idx = w.index
    vals = (w[tickers] / w[tickers].iloc[0] * start_val).div(deflator, axis=0) if deflator is not None else \
        w[tickers] / w[tickers].iloc[0] * start_val
    v = vals.to_numpy()
    ts = bt._ts(idx)
    n = len(idx)
    cols = lambda a: [ts] + [a[:, k].tolist() for k in range(a.shape[1])]
    trends = [_trend(v[:, k], idx) for k in range(len(tickers))]
    dd = np.column_stack([bt.drawdown(v[:, k]) * 100 for k in range(len(tickers))])
    look = {y: _lookback(idx, y) for y in ROLLING_YEARS}
    cum = {y: np.column_stack([_window_return(v[:, k], look[y]) for k in range(len(tickers))])
           for y in ROLLING_YEARS}
    nan_list = lambda a: [None if not np.isfinite(x) else float(x) for x in a]
    series = lambda a: [ts] + [nan_list(a[:, k]) for k in range(a.shape[1])]
    years_total = (idx[-1] - idx[0]).days / bt.DAYS_PER_YEAR
    annual = _annual(v, idx, *partial)
    stats = []
    for k, t in enumerate(tickers):
        s = pd.Series(v[:, k], index=idx)
        d = bt.drawdown_dates(s)
        ddk = dd[:, k]
        peak = int(np.argmax(v[: n, k]))
        trail = []
        for y in ROLLING_YEARS:
            c = cum[y][-1, k]
            trail.append({"years": y, "cumulative": _none(c), "annualized": _none(((1 + c / 100) ** (1 / y) - 1) * 100)})
        stats.append({
            "ticker": t, "start_date": idx[0].strftime("%Y-%m-%d"), "end_date": idx[-1].strftime("%Y-%m-%d"),
            "start_value": float(v[0, k]), "end_value": float(v[-1, k]), "inception_start_value": inception[t],
            "total_return": float((v[-1, k] / v[0, k] - 1) * 100),
            "cagr": float(((v[-1, k] / v[0, k]) ** (1 / years_total) - 1) * 100),
            "ytd_return": annual[-1]["returns"][k], "year_return": trail[0]["cumulative"],
            "current_drawdown": float(ddk[-1]),
            "current_drawdown_peak_date": idx[peak].strftime("%Y-%m-%d") if ddk[-1] < 0 else None,
            "max_drawdown": float(ddk.min()), "max_drawdown_peak_date": d["max_drawdown_peak_date"],
            "max_drawdown_bottom_date": d["max_drawdown_bottom_date"],
            "max_drawdown_recovery_date": d["max_drawdown_recovery_date"],
            "trend_cagr": float(trends[k][1]), "trend_r_squared": trends[k][2], "trailing_returns": trail,
        })
    return {
        "history": cols(v), "trend": cols(np.column_stack([t[0] for t in trends])), "drawdown": cols(dd),
        "rolling_cumulative": {str(y): series(cum[y]) for y in ROLLING_YEARS},
        "rolling_annualized": {str(y): series(((1 + cum[y] / 100) ** (1 / y) - 1) * 100) for y in ROLLING_YEARS},
        "stats": stats, "annual_returns": annual,
    }


@checked
def run(body: dict) -> dict:
    tickers = body["tickers"].upper().split()
    cur = body.get("target_currency", "USD")
    start, end = body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01"
    bb = {"start_date": start, "end_date": end, "target_currency": cur, "benchmark_ticker": tickers[0],
          "backtests": [{"allocation": {t: 100}} for t in tickers]}
    prices, _ = bt.market(bb)
    common = prices[tickers + ["INFLATION"]].dropna()
    w = common.loc[start:end]
    if len(w) < 2:
        raise ValueError("no common history in the requested period")
    start_val = float(body.get("start_val", 10_000))
    # Partial first/last year: there is a common observation in the same year before the start / after the end.
    before = common.index[common.index < w.index[0]]
    after = common.index[common.index > w.index[-1]]
    partial = (w.index[0].year == (before[-1].year if len(before) else w.index[0].year - 1) or
               (w.index[0] - pd.Timestamp(year=w.index[0].year, month=1, day=1)).days > 7,
               w.index[-1].year == (after[0].year if len(after) else None) or
               (pd.Timestamp(year=w.index[-1].year, month=12, day=31) - w.index[-1]).days > 7)
    infl = w["INFLATION"] / w["INFLATION"].iloc[0]
    full_infl = prices["INFLATION"]
    # Value of the ticker (base 10000 at the start of its own series) at the window start; real: ÷ inflation since then.
    nom_inc = {t: float(prices[t].dropna().loc[w.index[0]]) for t in tickers}
    first = {t: prices[t].first_valid_index() for t in tickers}
    real_inc = {t: nom_inc[t] / float(full_infl.loc[w.index[0]] / full_infl.loc[first[t]]) for t in tickers}
    meta = bt.metadata(bb, prices, w, tickers)
    return {
        "params": {k: v for k, v in body.items()},
        "start_date": w.index[0].strftime("%Y-%m-%d"), "end_date": w.index[-1].strftime("%Y-%m-%d"),
        "limiting_ticker": meta["limiting_ticker"], "target_currency": cur,
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": cur != "USD"}
                           for t in tickers],
        "inflation_last_observation_date": None, "warnings": [], "errors": [],
        "assets": [{"ticker": t, "name": NAMES.get(t, t),
                    "available_start_date": native_start(t).strftime("%Y-%m-%d"),
                    "available_end_date": prices[t].dropna().index[-1].strftime("%Y-%m-%d")} for t in tickers],
        "nominal": _base(w, tickers, None, start_val, nom_inc, partial),
        "inflation_adjusted": _base(w, tickers, infl, start_val, real_inc, partial),
    }
