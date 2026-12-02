"""Portfolio Comparison: the backtester in
comparison mode, with exactly two portfolios and no benchmark in the request.


- Request = the backtester's without the `benchmark_ticker` key. The response is `{backtest_results, comparison_results}`.
- `backtest_results` = `backtest.run` with the default benchmark (SPYSIM), without the benchmark in the per-portfolio
  lists (`backtest.drop_benchmark`), with `benchmark_explicit` false and, as in 9Sig, without `asset_statistics`,
  without `ticker_allocations` and with `attribution`/`income` of the 2 portfolios only.
- `comparison_results` = second portfolio − first: the numeric metrics of `stats`, the series of `charts.rolling`
  point by point (None if either side is None; rounded to 4 decimals in `ROUND4`) and the distribution
  (`short_distribution`) of those differences.
"""

from __future__ import annotations

import numpy as np

from oq_tools.core import backtest as bt
from oq_tools.core.validate import checked

DEFAULT_BENCHMARK = bt.DEFAULT_BENCHMARK
# Rolling series that are not rounded to 2 decimals in the chart: their difference is rounded to 4 decimals.
ROUND4 = {"benchmark_corr", "beta", "swr", "pwr"}


def _is_num(v) -> bool:
    return isinstance(v, (int, float, np.floating)) and not isinstance(v, bool)


def _diff_series(a: list, b: list) -> list:
    return [None if x is None or y is None else y - x for x, y in zip(a, b)]


def comparison_results(res: dict) -> dict:
    """Differences (2nd − 1st portfolio) over what `backtest.run` already returned (res without the benchmark)."""
    a, b = res["stats"]
    main = {k: v - a[k] for k, v in b.items() if _is_num(v) and k in a and _is_num(a[k])}
    rolling, dist = {}, {}
    for key, (dates, ra, rb) in ((k, v[:3]) for k, v in res["charts"]["rolling"].items()):
        s = _diff_series(ra, rb)
        if key in ROUND4:
            s = [None if x is None else round(x, 4) for x in s]
        rolling[key] = [dates, s]
        dist[key] = bt.short_distribution(np.array([x for x in s if x is not None], dtype=float))
    return {"main_metrics_difference": main, "rolling_metrics_difference": rolling,
            "rolling_distribution_difference_statistics": dist}


@checked
def run(body: dict) -> dict:
    ports = body.get("backtests") or []
    if len(ports) != 2:
        raise ValueError("Portfolio Comparison needs exactly 2 portfolios")
    bench = body.get("benchmark_ticker") or DEFAULT_BENCHMARK
    res = bt.hide_benchmark(bt.run({**body, "benchmark_ticker": bench}), ports)
    res["asset_statistics"] = {"assets": [], "portfolio_assets": []}
    res.setdefault("withdrawal_surface", [])  # [] when the surface was not requested
    return {"backtest_results": res, "comparison_results": comparison_results(res)}
