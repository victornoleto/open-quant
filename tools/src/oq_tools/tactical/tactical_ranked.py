"""Ranked allocations of the tactical tool (`kind: RANKED`). Response fields: `ranked_holdings`,
`ranked_score_charts`.

- each ranking ticker (`rank_pairs[].rank_ticker`) gets a daily score; `invest_ticker` is what is bought;
- the score is the mean (EQUAL) or weighted mean (WEIGHTED_MEAN) of the metric over each lookback: total return (%),
  annualized volatility (population deviation × √252, %), RSI or price/SMA;
- re-evaluation (`evaluation`) on the last session of the `rank_freq` period (moved back `rank_offset`; without
  `rank_freq`, `rebalance_freq` holds), on the base day and on the first day the allocation earns (entry); it happens
  even while the allocation is inactive; weights stay until the next re-evaluation;
- picks the `rank_top_n` best (TOP) or worst (BOTTOM) valid scores, weighs and scales to `100 − sleeve`; the sleeve
  (`tickers`) keeps its fixed weight;
- the allocation earns on day d with the weights of row d−1 (trade at the close);
- threshold: the score must be above/below a value or the score of the reference ticker. ALL_OR_NOTHING invests only
  in those that pass (none passes → `rank_fallback_ticker`); FILL_EMPTY_SLOTS weighs the `top_n` picks and hands the
  share of those that failed to the fallback;
- weights: EQUAL, LINEAR_RANK, INVERSE_RANK, SCORE_TILT, INVERSE_VOL, INVERSE_VAR and RISK_PARITY (see `_weights`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.optimization.optimizer import erc
from oq_tools.tactical.signal import rsi
from oq_tools.core.tickers import series as ticker_series

METRICS = ("TOTAL_RETURN", "RSI", "PRICE_OVER_SMA", "VOLATILITY")


def is_ranked(a: dict) -> bool:
    return a.get("kind", "FIXED") == "RANKED"


def pairs(a: dict) -> list[tuple[str, str]]:
    """(ranking ticker, investment ticker) in allocation order."""
    ps = [(p["rank_ticker"], p["invest_ticker"] or p["rank_ticker"]) for p in a.get("rank_pairs") or []]
    return ps or [(t, t) for t in a.get("rank_universe_tickers") or []]


def holding_tickers(a: dict) -> list[str]:
    """Tickers of the allocation in order of appearance: sleeve, investments and fallback."""
    out = [t["ticker"] for t in a["tickers"]] + [i for _, i in pairs(a)]
    if a.get("rank_fallback_ticker"):
        out.append(a["rank_fallback_ticker"])
    return list(dict.fromkeys(out))


def _lookbacks(a: dict) -> tuple[list[int], np.ndarray]:
    lb = [int(x) for x in a["rank_lookbacks"]]
    w = a.get("rank_lookback_weights") or []
    if a.get("rank_lookback_aggregation") == "WEIGHTED_MEAN" and len(w) == len(lb):
        return lb, np.asarray(w, float)
    return lb, np.ones(len(lb))


def score_series(a: dict, ticker: str) -> pd.Series:
    """Daily score of a ticker (whole history; NaN without enough lookback)."""
    v = ticker_series(ticker)
    lbs, w = _lookbacks(a)
    metric = a["rank_metric"]
    cols = []
    for n in lbs:
        if metric == "TOTAL_RETURN":
            cols.append((v / v.shift(n) - 1) * 100)
        elif metric == "VOLATILITY":
            cols.append(v.pct_change().rolling(n).std(ddof=0) * np.sqrt(bt.TRADING_DAYS) * 100)
        elif metric == "RSI":
            cols.append(rsi(v, n))
        elif metric == "PRICE_OVER_SMA":
            cols.append(v / v.rolling(n).mean())  # ratio (1.02 = 2% above the average)
        else:
            raise NotImplementedError(f"ranked tactical: metric {metric}")
    return (pd.concat(cols, axis=1) * w).sum(axis=1, skipna=False) / w.sum()


def metric_label(a: dict) -> tuple[str, str]:
    lbs = [int(x) for x in a["rank_lookbacks"]]
    one = len(lbs) == 1
    name = {"TOTAL_RETURN": ("Last {n}-Day Return", "Average Return ({n} Day)"),
            "VOLATILITY": ("{n}-Day Volatility", "Average Volatility ({n} Day)"),
            "RSI": ("{n}-Day RSI", "Average RSI ({n} Day)"),
            "PRICE_OVER_SMA": ("Price / {n}-Day SMA", "Average Price / SMA ({n} Day)")}[a["rank_metric"]][0 if one else 1]
    return name.format(n=lbs[0] if one else ", ".join(map(str, lbs))), {"RSI": "number", "PRICE_OVER_SMA": "ratio"}.get(a["rank_metric"], "percent")


def _rank_weights(kind: str, scores: np.ndarray, a: dict) -> np.ndarray:
    n = len(scores)
    if kind == "LINEAR_RANK":  # n, n−1, …, 1 from best to worst
        w = np.arange(n, 0, -1, dtype=float)
    elif kind == "INVERSE_RANK":  # 1, 1/2, 1/3, …
        w = 1 / np.arange(1, n + 1)
    elif kind == "SCORE_TILT":  # linear score in [1, tilt]; TOP gives the largest to the highest score, BOTTOM to the lowest
        tilt = float(a.get("rank_score_tilt") or 1)
        lo, hi = scores.min(), scores.max()
        if hi == lo:
            return np.full(n, 1 / n)
        x = (scores - lo) / (hi - lo)
        w = 1 + (tilt - 1) * (x if a.get("rank_selection", "TOP") == "TOP" else 1 - x)
    else:
        w = np.ones(n)
    return w / w.sum()


def _weights(a: dict, day: pd.Timestamp, chosen: list[int], scores: np.ndarray, rets: dict[str, pd.Series]) -> np.ndarray:
    """Weights (sum 1) of the picks, in ranking order. `rets`: daily returns of the investment tickers."""
    kind = a.get("rank_weighting") or "EQUAL"
    ps = pairs(a)
    inv = [ps[j][1] for j in chosen]
    if kind in ("INVERSE_VOL", "INVERSE_VAR"):
        n = int(a["rank_vol_lookback"])
        vol = np.array([rets[t].loc[:day].iloc[-n:].std() for t in inv])
        w = 1 / vol if kind == "INVERSE_VOL" else 1 / vol ** 2
        return w / w.sum()
    if kind == "RISK_PARITY":
        nv, nc = int(a["rank_rp_vol_lookback"]), int(a["rank_rp_corr_lookback"])
        frame = pd.concat([rets[t].loc[:day] for t in inv], axis=1, sort=True)
        vol = frame.iloc[-nv:].std().to_numpy()
        corr = frame.iloc[-nc:].corr().to_numpy()
        if len(inv) == 1:
            return np.ones(1)
        return erc(vol[:, None] * corr * vol[None, :])
    return _rank_weights(kind, scores, a)


def evaluate(a: dict, day: pd.Timestamp, scores: dict[str, float], ref: float | None, rets: dict[str, pd.Series]) -> dict[str, float]:
    """Weights (as fractions of 1) per investment ticker on the re-evaluation of `day`."""
    ps = pairs(a)
    sign = 1 if a.get("rank_selection", "TOP") == "TOP" else -1
    valid = [j for j, (r, _) in enumerate(ps) if not np.isnan(scores[r])]
    order = sorted(valid, key=lambda j: (-sign * scores[ps[j][0]], j))  # stable: a tie stays in allocation order
    n = int(a.get("rank_top_n") or len(ps))
    chosen = order[:n]
    fallback = a.get("rank_fallback_ticker")
    out: dict[str, float] = {}
    if not chosen:
        return {fallback: 1.0} if fallback else out
    cmp = a.get("rank_threshold_comparison")
    ok = [True] * len(chosen)
    if cmp:
        thr = ref if a.get("rank_threshold_reference_ticker") else float(a["rank_threshold_value"])
        ok = [(scores[ps[j][0]] > thr) if cmp == ">" else (scores[ps[j][0]] < thr) for j in chosen]
    if a.get("rank_threshold_fallback_mode") == "FILL_EMPTY_SLOTS":
        w = _weights(a, day, chosen, np.array([scores[ps[j][0]] for j in chosen]), rets)
        for j, x, passed in zip(chosen, w, ok):
            tgt = ps[j][1] if passed else fallback
            if tgt:
                out[tgt] = out.get(tgt, 0.0) + float(x)
        return out
    chosen = [j for j, passed in zip(chosen, ok) if passed]
    if not chosen:
        return {fallback: 1.0} if fallback else out
    w = _weights(a, day, chosen, np.array([scores[ps[j][0]] for j in chosen]), rets)
    return {ps[j][1]: float(x) for j, x in zip(chosen, w)}


def _schedule(calendar: pd.DatetimeIndex, index: pd.DatetimeIndex, freq: str, offset: int) -> np.ndarray:
    """Last session of each `freq` period (moved back `offset`) on the whole-history calendar, on the days of `index`."""
    if freq in ("Daily", None):
        return np.ones(len(index), bool)
    return pd.Series(bt.period_ends(calendar, freq, offset or 0), index=calendar).reindex(index).fillna(False).to_numpy(bool)


def run_allocation(a: dict, index: pd.DatetimeIndex, calendar: pd.DatetimeIndex, active: np.ndarray,
                   tickers: list[str], rets: np.ndarray) -> dict:
    """Path of a ranked allocation over the sessions of `index` (the 1st is the base day). `calendar` = sessions of
    the whole history (for the `rank_freq` and `rebalance_freq` calendars); `active[d]` = the allocation earns on d;
    `rets` = daily returns of `tickers` (n × M).
    Returns `W` (n × M, actual weights at each day's close, with the sleeve), `R` (ranked only, target), `T` (target with the sleeve),
    `evaluation`, `rebalance` and `scores`. The allocation's portfolio runs on its own, with or without a signal: it
    drifts with the returns and returns to the target on re-evaluation and on `rebalance_freq`."""
    ps, n = pairs(a), len(index)
    if a.get("absolute_dev") or a.get("relative_dev"):
        raise NotImplementedError("ranked tactical: rebalancing bands are not supported")
    rebal_freq = a.get("rebalance_freq", "Daily") or "Daily"
    if rebal_freq != "Daily" and a["tickers"]:
        raise NotImplementedError("ranked tactical: a sleeve with rebalance_freq other than Daily is not supported")
    rank_tickers = list(dict.fromkeys(r for r, _ in ps))
    ref = a.get("rank_threshold_reference_ticker")
    score_df = pd.DataFrame({t: score_series(a, t) for t in dict.fromkeys(rank_tickers + ([ref] if ref else []))})
    S = score_df.reindex(index)
    inv = list(dict.fromkeys([i for _, i in ps]))
    daily = {t: ticker_series(t).pct_change() for t in inv}
    sched = _schedule(calendar, index, a.get("rank_freq") or rebal_freq, a.get("rank_offset"))
    entry = np.r_[True, active[1:] & ~active[:-1]] & active
    evaluation = sched | entry
    evaluation[0] = True
    rebalance = evaluation | _schedule(calendar, index, rebal_freq, a.get("rebalance_offset"))
    sleeve = np.zeros(len(tickers))
    for t in a["tickers"]:
        sleeve[tickers.index(t["ticker"])] += t["percent"] / 100
    scale = 1 - sleeve.sum()
    R = np.zeros((n, len(tickers)))
    W = np.zeros((n, len(tickers)))
    target = np.zeros(len(tickers))
    cur = np.zeros(len(tickers))
    for d in range(n):
        if d:  # drifts with the day's return
            r = np.nan_to_num(rets[d])
            cur = cur * (1 + r) / (1 + float(cur @ r))
        if evaluation[d]:
            sc = {t: float(S[t].iloc[d]) for t in S.columns}
            target = np.zeros(len(tickers))
            for t, x in evaluate(a, index[d], sc, sc[ref] if ref else None, daily).items():
                target[tickers.index(t)] += x * scale
        if rebalance[d]:
            cur = target + sleeve
        R[d], W[d] = target, cur
    return {"W": W, "R": R, "T": R + sleeve, "evaluation": evaluation, "rebalance": rebalance, "scores": S, "rank_tickers": rank_tickers}


def holdings_rows(a: dict, index: pd.DatetimeIndex, tickers: list[str], r: dict, active: np.ndarray) -> list[dict]:
    """`ranked_holdings`: one row per session with the ranked weight (without the sleeve) of each investment ticker
    and the score of the ranking ticker; the fallback comes last, with a NaN score."""
    cols = [(i, rk) for rk, i in pairs(a)]
    fb = a.get("rank_fallback_ticker")
    if fb:
        cols.append((fb, fb))
    out = []
    for d, day in enumerate(index):
        hold = []
        for k, (i, rk) in enumerate(cols):
            sc = float(r["scores"][rk].iloc[d]) if not (fb and k == len(cols) - 1) else float("nan")
            w = float(r["R"][d, tickers.index(i)] * 100)
            hold.append({"ticker": i, "rank_ticker": rk, "weight": w, "actual_weight": float(r["W"][d, tickers.index(i)] * 100) if active[d] else 0.0,
                         "score": "NaN" if sc != sc else sc})
        out.append({"date": day.strftime("%Y-%m-%d"), "allocation_name": a["name"],
                    "evaluation": bool(r["evaluation"][d]), "rebalance": bool(r["rebalance"][d]), "allocation_active": bool(active[d]),
                    "holdings": hold})
    return out


def score_chart(a: dict, index: pd.DatetimeIndex, r: dict) -> dict:
    label, fmt = metric_label(a)
    S = r["scores"]
    return {"allocation_name": a["name"], "metric_label": label, "chart_format": fmt,
            "series_labels": r["rank_tickers"],
            "chart": [bt._ts(index)] + [[None if v != v else float(v) for v in S[t].to_numpy()]
                                        for t in r["rank_tickers"]]}
