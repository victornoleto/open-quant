"""Asset Analyzer: side-by-side statistics of several tickers, each as a 100% portfolio.

It is the backtester with one portfolio per ticker (no rebalancing) against the default benchmark (SPYSIM), without
the benchmark row in the lists. `nominal`/`inflation_adjusted` repeat the blocks on both bases.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.validate import checked

BENCHMARK = "SPYSIM"
BLOCKS = ("charts", "holding_period_statistics", "drawdowns", "stats", "corrs", "betas", "weekly_corrs",
          "weekly_betas", "monthly_corrs", "monthly_betas", "quarterly_corrs", "quarterly_betas", "annual_corrs",
          "annual_betas", "annual_returns", "quarterly_returns", "monthly_returns", "weekly_returns", "daily_returns",
          "annual_return_statistics", "quarterly_return_statistics", "monthly_return_statistics",
          "weekly_return_statistics", "daily_return_statistics")
HEAD = ("limiting_ticker", "start_date", "end_date", "treasury_yield_start", "treasury_yield_end",
        "treasury_yield_avg", "tbill_start", "tbill_end", "tbill_avg", "interest_rate_series")


def backtest_body(body: dict, adj_inflation: bool) -> dict:
    tickers = body["tickers"].split()
    return {"start_date": body.get("start_date") or "1800-01-01", "end_date": body.get("end_date") or "2100-01-01",
            "start_val": body.get("start_val", 10_000), "adj_inflation": adj_inflation,
            "rolling_window": body.get("rolling_window", 60), "target_currency": body.get("target_currency", "USD"),
            "cashflow": 0, "benchmark_ticker": BENCHMARK,
            "backtests": [{"allocation": {t: 100}, "rebalance_freq": "None"} for t in tickers]}


ROLLING_RELATIVE = ("sharpe", "sortino", "benchmark_corr", "beta", "swr", "pwr")  # not part of the Analyze response
STATS_EXTRA = ("total_contributions", "mwrr", "diversification_ratio")
TABLES = ("annual_returns", "quarterly_returns", "monthly_returns", "weekly_returns", "daily_returns")


def _drop_benchmark(res: dict, n: int) -> dict:
    """Removes the benchmark (last portfolio) from each block, in each one's shape."""
    out = {}
    for k in BLOCKS:
        v = res.get(k)
        if k in TABLES:  # [date, ret, value] × portfolio: drops the last 2 columns
            v = [row[:1 + 2 * n] for row in v]
        elif k.endswith(("corrs", "betas")):  # (n+1)×(n+1) matrix
            v = [row[:n] for row in v[:n]]
        elif k == "charts":
            v = {c: (s[:n + 1] if c in ("history", "drawdown") else s) for c, s in v.items()
                 if not c.startswith("seasonality")}
            v["rolling"] = {c: s[:n + 1] for c, s in v["rolling"].items() if c not in ROLLING_RELATIVE}
        elif k == "stats":
            v = [{a: b for a, b in st.items() if a not in STATS_EXTRA} for st in v[:n]]
        elif isinstance(v, list) and len(v) == n + 1:
            v = v[:n]
        out[k] = v
    return out


def rolling_pairs(history: list, months: int) -> dict:
    """`rolling_corr` and `rolling_beta`: per ticker i, [dates, series against each other ticker j] over the window of
    `corr_rolling_window` months × 21 sessions. Correlation with 3 decimals; beta = cov(i, j) / var(i) (j's against i)."""
    w = int(months) * 21
    r = pd.DataFrame(np.array(history[1:], dtype=float).T).pct_change().iloc[1:].reset_index(drop=True)
    n = r.shape[1]
    if len(r) < w:
        return {"rolling_corr": [[[]] + [[] for _ in range(n - 1)] for _ in range(n)],
                "rolling_beta": [[[]] + [[] for _ in range(n - 1)] for _ in range(n)]}
    dates = history[0][w:]
    var = [r[i].rolling(w).var(ddof=0).to_numpy()[w - 1:] for i in range(n)]
    corr, beta = [], []
    for i in range(n):
        others = [j for j in range(n) if j != i]
        corr.append([dates] + [np.round(r[i].rolling(w).corr(r[j]).to_numpy()[w - 1:], 3).tolist() for j in others])
        beta.append([dates] + [(r[i].rolling(w).cov(r[j], ddof=0).to_numpy()[w - 1:] / var[i]).tolist() for j in others])
    return {"rolling_corr": corr, "rolling_beta": beta}


def _block(body: dict, adj_inflation: bool) -> tuple[dict, dict]:
    """(backtester response, rolling pairs) on one basis. Pairs come from the unrounded series: each portfolio is 100%
    of one ticker, so the series is the price itself (deflated on the real basis)."""
    bt_body = backtest_body(body, adj_inflation)
    res = bt.run(bt_body)
    _, px = bt.market(bt_body)
    defl = px["INFLATION"] / px["INFLATION"].iloc[0] if adj_inflation else 1
    series = [(px[t] / defl).tolist() for t in body["tickers"].split()]
    return res, rolling_pairs([res["charts"]["history"][0]] + series, body.get("corr_rolling_window", 60))


@checked
def run(body: dict) -> dict:
    n = len(body["tickers"].split())
    (nominal, nominal_pairs), (real, real_pairs) = _block(body, False), _block(body, True)
    blocks = {}
    for key, res, pairs in (("nominal", nominal, nominal_pairs), ("inflation_adjusted", real, real_pairs)):
        blocks[key] = _drop_benchmark(res, n)
        blocks[key]["charts"].update(pairs)
    main = blocks["inflation_adjusted" if body.get("adj_inflation") else "nominal"]
    head = real if body.get("adj_inflation") else nominal
    return {**main, **{k: head.get(k) for k in HEAD},
            "interest_rate_labels": ["10Y", "2Y", "3M"], "detail_level": "full", "locked_tabs": [],
            **blocks, "initial_inflation_adjusted": bool(body.get("adj_inflation")), "errors": []}
