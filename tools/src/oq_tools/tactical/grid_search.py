"""Tactical Grid Search: sweeps combinations of a tactical strategy's parameters.

Contract:
- request `{"base_params": <tactical request>, "variables": [{"name", "values"}], "variable_labels"?}`; a
  parameter becomes a variable when the field holds its name (`"lookback": "X"`, `"delay": "Y"`, `"ticker": "Z"`, in
  the indicator, the derived signal or the allocation). Weights are never substituted. Tickers come out uppercase.
- rows follow `itertools.product` (1st variable outermost); repeated combinations count once;
- common window: the start is the latest base day among the combinations and the end the earliest last session; each
  combination runs on that window (signals warmed up with earlier history, as in Tactical). The strategy starts at
  the latest strategy start among them;
- "light" metrics (without the whole backtester): those of `bt.stats` over the strategy series, plus
  `max_drawdown_years` and the daily `beta` against the benchmark (SPYSIM by default), `switches` and
  `switches_per_year` from the total of `tactical.allocation_stats`;
- `limiting_ticker`: the one with the latest start in the combination, only if the requested start (empty
  `start_date` = the earliest) precedes it; `limiting_signal`: the signal ready last, if after the window's 1st day;
- `currency_usage`: tickers in order of 1st appearance (allocations, then signals, combination by combination);
- `message`: "Evaluated N unique combination(s) from M requested in light mode. Common window: A to B.".
"""

from __future__ import annotations

import copy
import itertools

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.tactical import tactical
from oq_tools.core.tickers import native_start
from oq_tools.core.validate import checked


def _sub(node, combo: dict):
    """Replaces, at any depth, a string equal to a variable's name with its value."""
    if isinstance(node, dict):
        return {k: _sub(v, combo) for k, v in node.items()}
    if isinstance(node, list):
        return [_sub(v, combo) for v in node]
    return combo[node] if isinstance(node, str) and node in combo else node


def _upper_tickers(node):
    if isinstance(node, dict):
        return {k: (v.upper() if k in ("ticker", "ticker_2") and isinstance(v, str) else _upper_tickers(v))
                for k, v in node.items()}
    if isinstance(node, list):
        return [_upper_tickers(v) for v in node]
    return node


def substitute(base: dict, combo: dict) -> dict:
    """Tactical request for one combination: variables in the signals and allocation tickers (never in weights)."""
    body = copy.deepcopy(base)
    for key in ("signals", "derived_signals"):
        body[key] = _upper_tickers(_sub(body.get(key, []), combo))
    allocs = []
    for a in body["allocations"]:
        a = {**a, "kind": a.get("kind") or "FIXED"}  # the grid request carries no `kind`
        a["tickers"] = [{**t, "ticker": str(_sub(t["ticker"], combo)).upper()} for t in a["tickers"]]
        allocs.append(a)
    body["allocations"] = allocs
    body["benchmark_ticker"] = (body.get("benchmark_ticker") or "SPYSIM").upper()
    return body


def combos(variables: list[dict]) -> tuple[list[dict], int]:
    """(unique combinations in product order, requested combinations)."""
    names = [v["name"] for v in variables]
    every = [dict(zip(names, c)) for c in itertools.product(*(v["values"] for v in variables))]
    unique = list({tuple(map(repr, c.values())): c for c in every}.values())
    return unique, len(every)


def _tickers(body: dict) -> tuple[list[str], list[str]]:
    """(allocation tickers, signal tickers), each in order of 1st appearance."""
    own = list(dict.fromkeys(t["ticker"] for a in body["allocations"] for t in a["tickers"]))
    leaves = []

    def walk(n):
        if isinstance(n, dict):
            for k, v in n.items():
                if k in ("ticker", "ticker_2") and isinstance(v, str) and v:
                    leaves.append(v)
                else:
                    walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk([body.get("signals", []), body.get("derived_signals", [])])
    return own, list(dict.fromkeys(leaves))


def currency_usage(bodies: list[dict], target: str = "USD") -> list[dict]:
    seen = list(dict.fromkeys(t for b in bodies for part in _tickers(b) for t in part))
    return [{"ticker": t, "native_currency": "USD", "target_currency": target, "converted": target != "USD"}
            for t in seen]


def _bounds(body: dict, cache: dict) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Base day and last session of the combination alone (Tactical's `bt.align`)."""
    tickers = tuple(_tickers(body)[0])
    if tickers not in cache:
        window = (body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01")
        px = bt.align({"start_date": window[0], "end_date": window[1]}, bt.load_prices(list(tickers), window))
        cache[tickers] = (px.index[0], px.index[-1])
    return cache[tickers]


def light_stats(p: dict, bench: pd.Series, rf: pd.Series) -> dict:
    """Strategy metrics without the whole backtester; `p` is `tactical.path`."""
    value = p["value"]
    idx = value.index.intersection(bench.dropna().index)
    twr = value.loc[idx] / value.loc[idx].iloc[0]
    rf_ret = rf.reindex(idx, method="ffill").pct_change().to_numpy()[1:]
    st = bt.stats(twr, np.nan, rf_ret, np.nan)
    st["max_drawdown_years"] = bt.drawdown_dates(twr)["max_drawdown_years"]
    st["beta"] = bt._beta(bt._rets(twr), bt._rets(bench.loc[idx] / bench.loc[idx].iloc[0]))
    per = tactical.periods(p["px"].index, p["held"], p["alloc_rets"], p["allocs"], p["strat"], p["gross"])
    total = tactical.allocation_stats(per, p["held"], p["alloc_rets"], p["strat"], p["allocs"], p["px"].index)[-1]
    st["switches"], st["switches_per_year"] = total["switches"], total["switches_per_year"]
    keys = ("cagr", "max_drawdown", "avg_drawdown", "max_drawdown_years", "std", "sharpe", "sortino", "calmar",
            "ulcer_index", "upi", "beta", "switches", "switches_per_year")
    return {k: (None if np.isnan(st[k]) else float(st[k])) for k in keys}


def limiting(body: dict, p: dict, first_date: pd.Timestamp) -> tuple[str, str]:
    """(limiting_ticker, limiting_signal) of the combination."""
    own = _tickers(body)[0]
    firsts = {t: native_start(t) for t in own}
    start = pd.Timestamp(body["start_date"]) if body.get("start_date") else pd.Timestamp.min
    ticker = max(firsts, key=lambda t: firsts[t]) if start < max(firsts.values()) else ""
    ready = {n: int(np.argmax(~np.isnan(v))) for n, v in p["sig"].items()}
    signal = max(ready, key=lambda n: ready[n]) if ready and max(ready.values()) > 0 else ""
    return ticker, signal


@checked
def run(body: dict) -> dict:
    base, variables = body["base_params"], body["variables"]
    if base.get("target_currency", "USD") != "USD":
        raise NotImplementedError("grid search: USD only")
    grid, requested = combos(variables)
    bodies = [substitute(base, c) for c in grid]

    cache: dict = {}
    bounds = [_bounds(b, cache) for b in bodies]
    start, end = max(f for f, _ in bounds), min(l for _, l in bounds)

    def paths(day: pd.Timestamp):
        return [tactical.path({**b, "start_date": day.strftime("%Y-%m-%d"),
                               "end_date": end.strftime("%Y-%m-%d")}) for b in bodies]

    ps = paths(start)
    flags = [limiting(b, p, start) for b, p in zip(bodies, ps)]
    strategy_start = max(p["value"].index[0] for p in ps)
    if any(p["value"].index[0] != strategy_start for p in ps):  # unified window: all start together
        ps = paths(strategy_start)

    bm = bodies[0]["benchmark_ticker"]
    prices = bt.load_prices([bm, bt.RISK_FREE])
    rows = [{"combo": c, "stats": light_stats(p, prices[bm], prices[bt.RISK_FREE]),
             "start_date": start.strftime("%Y-%m-%d"), "end_date": end.strftime("%Y-%m-%d"),
             "strategy_start_date": p["value"].index[0].strftime("%Y-%m-%d"),
             "limiting_ticker": lt, "limiting_signal": ls}
            for c, p, (lt, ls) in zip(grid, ps, flags)]
    n = len(rows)
    return {"target_currency": "USD", "currency_usage": currency_usage(bodies), "status": "complete",
            "message": f"Evaluated {n} unique combination(s) from {requested} requested in light mode. "
                       f"Common window: {strategy_start:%Y-%m-%d} to {end:%Y-%m-%d}.",
            "variable_names": [v["name"] for v in variables], "combos_estimate": requested,
            "evaluated_combinations": n, "rows": rows, "errors": []}
