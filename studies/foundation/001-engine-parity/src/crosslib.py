"""The same three portfolios in oq_tools, bt and vectorbt, on the same total-return series, with zero costs.

Conventions are oq_tools' (read from `core/backtest.py` and `tactical/tactical.py`) and the libraries are set up to
follow them: trades happen at the close of the decision day and earn from the next session; monthly rebalances on the
last session of each month; the band is checked at every close and a breach (> 5 p.p.) rebalances everything.
`bt` and `vectorbt` are imported inside their functions: run with
`uv run --with bt --with vectorbt --with quantstats python studies/foundation/001-engine-parity/src/run.py`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

START = "2004-11-18"  # first common session of SPY, IEF and GLD in the market database
CASES = {
    "static_6040": {"weights": {"SPY": 0.6, "IEF": 0.4}, "rule": "monthly"},
    "band_3asset": {"weights": {"SPY": 0.5, "IEF": 0.3, "GLD": 0.2}, "rule": "band", "band": 0.05},
    "sma200": {"weights": {"SPY": 1.0, "IEF": 0.0}, "rule": "sma", "lookback": 200},
}


# ---------------------------------------------------------------- comparison
def metrics(curve: pd.Series) -> dict:
    """CAGR (calendar years), Sharpe (daily, no risk-free, x sqrt 252) and max drawdown (negative fraction)."""
    years = (curve.index[-1] - curve.index[0]).days / 365.25
    rets = curve.pct_change().dropna()
    return {"cagr": (curve.iloc[-1] / curve.iloc[0]) ** (1 / years) - 1,
            "sharpe": rets.mean() / rets.std() * np.sqrt(252),
            "maxdd": (curve / curve.cummax() - 1).min()}


def compare(a: pd.Series, b: pd.Series) -> dict:
    """`a` against `b` on their common dates, both renormalized to 1 on the first one."""
    a, b = a.align(b, join="inner")
    a, b = a / a.iloc[0], b / b.iloc[0]
    ma, mb = metrics(a), metrics(b)
    return {"days": len(a), "max_rel_gap": float((a / b - 1).abs().max()),
            "ret_corr": float(a.pct_change().corr(b.pct_change())),
            "d_cagr": float(ma["cagr"] - mb["cagr"]), "d_maxdd": float(ma["maxdd"] - mb["maxdd"])}


# ---------------------------------------------------------------- inputs
def prices(case: str, end: str | None = None) -> pd.DataFrame:
    """Total-return series of the case's tickers from the market database, on their common sessions."""
    from oq_data import store

    tickers = list(CASES[case]["weights"])
    px = pd.concat({t: store.read("total", t) for t in tickers}, axis=1).dropna()
    return px.loc[START:end]


def sma_signal(px: pd.DataFrame, lookback: int) -> pd.Series:
    """True where SPY closes above its simple moving average; NaN-free from the first full window."""
    spy = px["SPY"]
    return (spy > spy.rolling(lookback).mean())[lookback - 1:]


def target_weights(case: str, px: pd.DataFrame) -> pd.DataFrame:
    """Target weights decided at each close (sma200: SPY or IEF; static cases: constant)."""
    spec = CASES[case]
    if spec["rule"] == "sma":
        on = sma_signal(px, spec["lookback"])
        return pd.DataFrame({"SPY": on.astype(float), "IEF": (~on).astype(float)})
    return pd.DataFrame([spec["weights"]] * len(px), index=px.index)


# ---------------------------------------------------------------- oq_tools
def ours(case: str, px: pd.DataFrame) -> pd.Series:
    """The case run through oq_tools (`core.backtest` for static cases, `tactical` for sma200)."""
    spec, start, end = CASES[case], px.index[0].strftime("%Y-%m-%d"), px.index[-1].strftime("%Y-%m-%d")
    # charts.history rounds values to cents: a 1e9 base keeps that rounding below 1e-11 of the value.
    common = {"start_date": start, "end_date": end, "start_val": 1e9, "adj_inflation": False,
              "benchmark_ticker": None, "one_time_cashflows": [], "cashflow_legs": [], "rolling_window": 60,
              "trading_cost": 0.0}
    if spec["rule"] == "sma":
        from oq_tools.tactical.tactical import run

        signal = {"name": "SPY above SMA", "use_total_return": True, "tolerance": None, "comparison": ">",
                  "indicator_1": {"ticker": "SPY", "type": "Price"},
                  "indicator_2": {"ticker": "SPY", "type": "SMA", "lookback": spec["lookback"]}}
        alloc = lambda name, t, nots: {"name": name, "signals": ["SPY above SMA"], "ops": [], "nots": [nots],
                                       "tickers": [{"ticker": t, "percent": 100}], "kind": "FIXED"}
        res = run({**common, "name": "sma200", "signals": [signal], "include_turnover_taxes": False,
                   "allocations": [alloc("Risk on", "SPY", False), alloc("Risk off", "IEF", True)]})
    else:
        from oq_tools.core.backtest import run

        port = {"invest_dividends": True, "allocation": {t: w * 100 for t, w in spec["weights"].items()}, "drag": 0,
                "rebalance_freq": "Monthly" if spec["rule"] == "monthly" else "None", "rebalance_offset": 0,
                "absolute_dev": spec.get("band", 0) * 100, "relative_dev": 0}
        res = run({**common, "backtests": [port]})
    stamps, values = res["charts"]["history"][0], res["charts"]["history"][-1]
    return pd.Series(values, pd.to_datetime(stamps, unit="s"), name="oq_tools")


# ---------------------------------------------------------------- bt
def with_bt(case: str, px: pd.DataFrame) -> tuple[pd.Series, list[pd.Timestamp]]:
    """The case in bt (fractional shares, zero commission); also returns the dates bt rebalanced on."""
    import bt

    spec, dates = CASES[case], []

    class Record(bt.Algo):
        def __call__(self, target):
            dates.append(target.now)
            return True

    class Band(bt.Algo):  # bt has no band algo: rebalance when any weight drifts more than the band from target
        def __call__(self, target):
            if target.now == px.index[0]:
                return True
            value = target.value
            if value <= 0:
                return False
            cur = pd.Series({n: c.value / value for n, c in target.children.items()})
            drift = (cur.reindex(spec["weights"]).fillna(0) - pd.Series(spec["weights"])).abs()
            return bool((drift > spec["band"] + 1e-12).any())

    weights = target_weights(case, px)
    data = px.loc[weights.index]
    if spec["rule"] == "monthly":
        algos = [bt.algos.RunMonthly(run_on_first_date=True, run_on_end_of_period=True),
                 bt.algos.WeighSpecified(**spec["weights"])]
    elif spec["rule"] == "band":
        algos = [Band(), bt.algos.WeighSpecified(**spec["weights"])]
    else:
        algos = [bt.algos.RunDaily(), bt.algos.WeighTarget(weights)]
    algos = [*algos, Record(), bt.algos.Rebalance()]
    test = bt.Backtest(bt.Strategy(case, algos), data, initial_capital=1e6, integer_positions=False,
                       commissions=lambda q, p: 0.0, progress_bar=False)
    curve = bt.run(test).prices[case]
    return curve.loc[data.index[0]:], dates


# ---------------------------------------------------------------- vectorbt
def with_vectorbt(case: str, px: pd.DataFrame, rebalance_on: list[pd.Timestamp] | None = None) -> pd.Series:
    """The case in vectorbt as target-percent orders at the close. The band case replays `rebalance_on` (bt's
    dates): vectorbt has no band rule, so it checks the accounting of the same trades, not the trigger."""
    import vectorbt as vbt

    spec, weights = CASES[case], target_weights(case, px)
    data = px.loc[weights.index]
    size = weights.copy()
    if spec["rule"] == "monthly":
        month = data.index.to_period("M")
        keep = np.r_[True, month[1:] != month[:-1]]  # first day of the next month = last session of the previous
        keep = np.r_[keep[1:], False]
        keep[0] = True
        size[~keep] = np.nan
    elif spec["rule"] == "band":
        size[~size.index.isin(rebalance_on or [])] = np.nan
    pf = vbt.Portfolio.from_orders(data, size=size, size_type="targetpercent", price=data, init_cash=1e6,
                                   fees=0.0, group_by=True, cash_sharing=True, call_seq="auto", freq="1D")
    return pf.value()
