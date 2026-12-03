"""Walk-Forward Optimization: reoptimizes the weights on training windows and measures the
out-of-sample performance.


Rules:
- the series is the tickers' common window from the 1st session ≥ `start_date` (no base day before it);
- the 1st decision is the 1st session ≥ start + `lookback_years`; the next ones are the period ends
  (monthly/quarterly/yearly) after it; a decision with no session left to implement and earn is dropped;
- rolling training = from the last session ≤ (decision − lookback) to the decision (the 1st session is the base day:
  returns start on the next one); expanding = from the start to the decision; direct weights use the daily returns;
- the target is implemented at the close of the session after the decision and earns from the session after that;
- between decisions the portfolio returns to the target in force at the period ends of `rebalance_freq` (and last day);
- cost = `transaction_cost_bps` × one-way turnover (Σ|Δweight|/2) × value, deducted at the close of the trade;
  the 1st implementation (entry) does not pay;
- benchmark: fixed weights (equal or `benchmark_weights`), same calendar and same cost;
- tickers: buy and hold from the day of the 1st implementation.

Exact: window dates, direct weights (Inverse Volatility/Variance and ERC), the path, the costs, the statistics and
the charts, given each window's weights (`simulate`/`report`). For the other objectives the Backtest Optimizer's
search runs on each training window with seed `(seed + i) % 2**32` (deterministic per seed); `evaluations` and
`objective_value` are its own.

Out of scope (`NotImplementedError`): what the Backtest Optimizer already refuses (advanced objectives and End Value,
cashflow, bands, short, `adj_inflation`, currency ≠ USD) and `rebalance_offset` > 0.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.optimization import backtest_optimizer as bo
from oq_tools.core import tickers as tk
from oq_tools.core.validate import checked

REOPT = {"monthly": "Monthly", "quarterly": "Quarterly", "annually": "Yearly"}
MODES = ("rolling", "expanding")
SEED_MOD = 2 ** 32


def _check(body: dict) -> None:
    bo._check(body)
    if body.get("objective") in bo.WITHDRAWAL:  # training windows do not load INFLATION
        raise NotImplementedError("Walk-Forward: Maximize SWR/PWR")
    if body.get("rebalance_offset"):
        raise NotImplementedError("Walk-Forward: rebalance_offset")
    if body.get("window_mode", "rolling") not in MODES:
        raise NotImplementedError(f"Walk-Forward: window_mode {body['window_mode']!r}")
    if body.get("reopt_frequency", "quarterly") not in REOPT:
        raise NotImplementedError(f"Walk-Forward: reopt_frequency {body['reopt_frequency']!r}")
    if len(body["tickers"]) < 2:
        raise ValueError("Walk-Forward: needs two tickers or more")
    if not 1 <= body.get("lookback_years", 5) <= 100:
        raise ValueError("Walk-Forward: lookback_years from 1 to 100")
    if not 0 <= body.get("transaction_cost_bps", 0) <= 1e4:
        raise ValueError("Walk-Forward: transaction_cost_bps from 0 to 10000")
    bw = body.get("benchmark_weights")
    if bw is not None and (len(bw) != len(body["tickers"]) or abs(sum(bw) - 100) > 1e-6):
        raise ValueError("Walk-Forward: benchmark_weights in ticker order, adding up to 100")


def prices(body: dict) -> pd.DataFrame:
    """Tickers (common window, from the 1st session ≥ `start_date` to `end_date`) and CASHX."""
    tickers = list(body["tickers"])
    start, end = body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01"
    p = bt.load_prices(tickers + [bt.RISK_FREE], (start, end))
    common = p[tickers].dropna()
    px = bt.sessions(common.loc[start:end], {"start_date": start, "end_date": end}) \
        .join(p[[bt.RISK_FREE]], how="left").ffill()
    after = common.index[common.index > px.index[-1]]
    px.attrs["next_day"] = after[0] if len(after) else None  # decides whether the last day closes a period
    return px


def schedule(body: dict, px: pd.DataFrame) -> list[dict]:
    """Windows (positions in `px.index`): decision, training, implementation and evaluation."""
    idx, n = px.index, len(px)
    lookback = pd.DateOffset(years=int(body.get("lookback_years", 5)))
    first = int(idx.searchsorted(idx[0] + lookback))
    ends = bt.period_ends(idx, REOPT[body.get("reopt_frequency", "quarterly")])
    decisions = [first] + [int(i) for i in np.nonzero(ends)[0] if i > first]
    expanding = body.get("window_mode", "rolling") == "expanding"
    out = []
    for d in decisions:
        if d + 2 >= n:  # no session left to implement and earn
            continue
        train = 0 if expanding else max(int(idx.searchsorted(idx[d] - lookback, side="right")) - 1, 0)
        out.append({"decision": d, "train": train, "impl": d + 1, "start": d + 2})
    if not out:
        raise ValueError("The period ends inside the lookback, leaving no out-of-sample days to test.")
    for w, nxt in zip(out, out[1:] + [None]):
        w["end"] = nxt["impl"] if nxt else n - 1
    return out


def decide(body: dict, px: pd.DataFrame, wins: list[dict]) -> tuple[list[np.ndarray], list[dict]]:
    """Weights (fractions) of each window and the solver fields. Direct weights are computed; for the other
    objectives the Backtest Optimizer's search runs on the training window, with seed `(seed + i) % 2**32`. An
    infeasible window after the 1st inherits the previous target (`status: previous`); an infeasible 1st is an error."""
    obj = body.get("objective", "Maximize CAGR")
    weights, info = [], []
    for i, w in enumerate(wins):
        train = px.iloc[w["train"]: w["decision"] + 1]
        ev = bo.Evaluator({**body, "start_date": train.index[0].strftime("%Y-%m-%d"),
                           "end_date": train.index[-1].strftime("%Y-%m-%d")}, px=train)
        if obj in bo.DIRECT:
            weights.append(bo.direct_weights({**body, "objective": obj}, ev))
            info.append({"objective_value": None, "status": "optimized", "reason": "", "evaluations": 1,
                         "backtest_evaluations": 1})
            continue
        try:
            wt = bo.optimize({**body, "seed": (int(body.get("seed", 42)) + i) % SEED_MOD}, ev)
        except ValueError as e:
            if not weights:
                raise
            weights.append(weights[-1])
            info.append({"objective_value": None, "status": "previous", "reason": str(e),
                         "evaluations": ev.evaluations, "backtest_evaluations": len(ev.seen)})
            continue
        key = bo.OBJECTIVES[obj][0]
        weights.append(wt)
        info.append({"objective_value": float(ev.vector_metrics(wt[None])[key][0]), "status": "optimized",
                     "reason": "", "evaluations": ev.evaluations, "backtest_evaluations": len(ev.seen)})
    return weights, info


def _benchmark_weights(body: dict) -> np.ndarray:
    k = len(body["tickers"])
    bw = body.get("benchmark_weights")
    return np.full(k, 1 / k) if bw is None else np.array(bw, float) / 100


def simulate(body: dict, px: pd.DataFrame, wins: list[dict], weights: list[np.ndarray]) -> dict:
    """Path of the strategy, the benchmark and the tickers, from the close of the 1st implementation to the end. Each
    portfolio keeps `v` (value at the close, net of cost), `pre` (value before the day's trades) and the weights after."""
    tickers = list(body["tickers"])
    idx, k = px.index, len(tickers)
    rets = px[tickers].pct_change().to_numpy()
    freq = body.get("rebalance_freq", "Monthly")
    rebal = bt.period_ends(idx, freq)
    if freq == "Daily":
        rebal[-1] = True
    elif freq != "None":
        # the last day only rebalances if it closes the period on the full calendar (an end on Nov 20 with
        # quarterly rebalancing does not; an end on Dec 31 does)
        nxt = px.attrs.get("next_day")
        key = bt.PERIOD_KEYS[freq]
        rebal[-1] = nxt is None or key(pd.DatetimeIndex([nxt]))[0] != key(idx[-1:])[0]
    bps = body.get("transaction_cost_bps", 0) / 1e4
    start_val = float(body.get("start_val", 10000))
    base = wins[0]["impl"]
    n = len(idx) - base
    impl_at = {w["impl"]: j for j, w in enumerate(wins)}

    def walk(first_target: np.ndarray, targets: dict[int, np.ndarray], label: str):
        """Daily loop of one portfolio with a target (`targets`: position → new target, only the strategy has them)."""
        hold, target = start_val * first_target, first_target
        v, pre = np.empty(n), np.empty(n)
        W, T = np.empty((n, k)), np.empty((n, k))
        v[0] = pre[0] = start_val
        W[0] = T[0] = target
        trades = []
        for j in range(1, n):
            i = base + j
            hold = hold * (1 + rets[i])
            val = pre[j] = hold.sum()
            kind = "reoptimization" if i in targets else "rebalance" if rebal[i] else None
            if kind:
                new = targets.get(i, target)
                turnover = np.abs(new - hold / val).sum() / 2
                cost = bps * turnover * val
                trades.append({"date": idx[i].strftime("%Y-%m-%d"), "portfolio": label, "kind": kind,
                               "turnover": turnover * 100, "transaction_cost": cost, "pos": j})
                val -= cost
                hold, target = val * new, new
            v[j] = val
            W[j], T[j] = hold / val, target
        return {"v": v, "pre": pre, "W": W, "T": T, "trades": trades}

    strat = walk(weights[0], {w["impl"]: weights[j] for j, w in enumerate(wins) if j}, "strategy")
    bench = walk(_benchmark_weights(body), {}, "benchmark")
    held = [start_val * px[t].to_numpy()[base:] / px[t].to_numpy()[base] for t in tickers]
    return {"strategy": strat, "benchmark": bench, "tickers": held, "base": base, "index": idx[base:]}


def _costs(trades: list[dict]) -> dict:
    out = {}
    for kind, name in (("reoptimization", "reopt"), ("rebalance", "rebalance")):
        sel = [t for t in trades if t["kind"] == kind]
        out[f"{name}_turnover"] = float(sum(t["turnover"] for t in sel))
        out[f"{name}_cost"] = float(sum(t["transaction_cost"] for t in sel))
    return {"turnover": out["reopt_turnover"] + out["rebalance_turnover"],
            "transaction_cost": out["reopt_cost"] + out["rebalance_cost"], **out}


def report(body: dict, px: pd.DataFrame, wins: list[dict], weights: list[np.ndarray], info: list[dict],
           sim: dict) -> dict:
    tickers = list(body["tickers"])
    idx = sim["index"]
    strat, bench = sim["strategy"], sim["benchmark"]
    start_val = float(body.get("start_val", 10000))
    rf_px = px[bt.RISK_FREE].loc[idx[0]:]
    rf = rf_px.pct_change().to_numpy()[1:]
    series = [strat["v"], bench["v"], *sim["tickers"]]
    twrs = [pd.Series(v / start_val, index=idx) for v in series]
    bw = _benchmark_weights(body)
    ends = {"strategy": strat, "benchmark": bench}

    summary = []
    for j, (v, twr) in enumerate(zip(series, twrs)):
        st = bt.stats(twr, float(v[-1]), rf, start_val)
        dd = bt.drawdown_dates(twr)
        port = {"allocation": dict(zip(tickers, bw * 100))} if j == 1 else \
            {"allocation": {tickers[j - 2]: 100}} if j > 1 else None
        div = bt.diversification_ratio(px.loc[idx[0]:], port, twr) if port else None
        summary.append({
            "end_val": st["end_val"], "nom_end_val": st["end_val"], "total_contributions": start_val,
            "cum_return": st["cum_return"], "cagr": st["cagr"], "mwrr": st["cagr"],
            "max_drawdown": st["max_drawdown"], "avg_drawdown": st["avg_drawdown"],
            "max_drawdown_years": dd["max_drawdown_years"], "std": st["std"], "sharpe": st["sharpe"],
            "sortino": st["sortino"], "calmar": st["calmar"], "ulcer_index": st["ulcer_index"], "upi": st["upi"],
            "diversification_ratio": div,
            "beta": bt._beta(v[1:] / v[:-1] - 1, series[1][1:] / series[1][:-1] - 1),
            "max_drawdown_dates": [dd["max_drawdown_peak_date"], dd["max_drawdown_bottom_date"],
                                   dd["max_drawdown_recovery_date"]],
            "longest_drawdown_dates": [dd["longest_drawdown_peak_date"], dd["longest_drawdown_bottom_date"],
                                      dd["longest_drawdown_recovery_date"]]})

    def block(name: str) -> dict:
        s = summary[0 if name == "strategy" else 1]
        return {"end_val": s["end_val"], "total_return": s["cum_return"], "cagr": s["cagr"],
                "volatility": s["std"], "max_drawdown": s["max_drawdown"], "sharpe": s["sharpe"],
                **_costs(ends[name]["trades"])}

    ts = bt._ts(idx)
    ir = bt.interest_rates(idx)
    out_wins = []
    for j, (w, wt, inf) in enumerate(zip(wins, weights, info)):
        a, b = w["impl"] - sim["base"], w["end"] - sim["base"]
        last = j == len(wins) - 1
        inwin = lambda t: a < t["pos"] < b or (last and t["pos"] == b and t["kind"] == "rebalance")  # noqa: E731
        reopt = next((t for t in strat["trades"] if t["kind"] == "reoptimization" and t["pos"] == a), None)
        reb = [t for t in strat["trades"] if t["kind"] == "rebalance" and inwin(t)]
        out_wins.append({
            "decision_date": px.index[w["decision"]].strftime("%Y-%m-%d"),
            "training_start": px.index[w["train"]].strftime("%Y-%m-%d"),
            "training_end": px.index[w["decision"]].strftime("%Y-%m-%d"),
            "implementation_date": px.index[w["impl"]].strftime("%Y-%m-%d"),
            "evaluation_start": px.index[w["start"]].strftime("%Y-%m-%d"),
            "evaluation_end": px.index[w["end"]].strftime("%Y-%m-%d"),
            "weights": (wt * 100).tolist(), **inf,
            # the window's entry (reoptimization cost) counts in it; the trade at the window's end, in the next one
            "strategy_return": ((strat["v"][b] if last else strat["pre"][b]) / strat["pre"][a] - 1) * 100,
            "benchmark_return": (bench["v"][b] / bench["v"][a] - 1) * 100,
            "entry_cost_return": -(reopt["transaction_cost"] / strat["pre"][a]) * 100 if reopt else 0.0,
            "turnover": reopt["turnover"] if reopt else 0.0,
            "transaction_cost": reopt["transaction_cost"] if reopt else 0.0,
            "rebalance_turnover": float(sum(t["turnover"] for t in reb)),
            "rebalance_cost": float(sum(t["transaction_cost"] for t in reb))})

    firsts = {t: tk.native_start(t) for t in tickers}
    start = body.get("start_date") or "1800-01-01"
    limiting = max(firsts, key=lambda t: firsts[t]) if pd.Timestamp(start) < max(firsts.values()) else ""
    cur = body.get("target_currency", "USD")
    trades = sorted((t for t in strat["trades"] + bench["trades"]), key=lambda t: (t["pos"], t["portfolio"] != "strategy"))
    return {
        "tickers": tickers, "benchmark_weights": (bw * 100).tolist(),
        "latest_weights": (weights[-1] * 100).tolist(),
        "requested_start_date": body.get("start_date"), "requested_end_date": body.get("end_date"),
        "effective_start_date": px.index[0].strftime("%Y-%m-%d"),
        "effective_end_date": px.index[-1].strftime("%Y-%m-%d"),
        "oos_start_date": out_wins[0]["evaluation_start"], "oos_end_date": px.index[-1].strftime("%Y-%m-%d"),
        "target_currency": cur,
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": False}
                           for t in tickers],
        "limiting_ticker": limiting,
        "equity_chart": [ts] + [v.tolist() for v in series],
        "drawdown_chart": [ts] + [(bt.drawdown(v) * 100).tolist() for v in series],
        "summary_statistics": summary,
        "growth_index_chart": [ts] + [t.to_numpy().tolist() for t in twrs],
        "interest_rate_series": ir["interest_rate_series"], "interest_rate_labels": ["10Y", "2Y", "3M"],
        "target_chart": [ts] + (strat["T"] * 100).T.tolist(),
        "allocation_chart": [ts] + (strat["W"] * 100).T.tolist(),
        "strategy": block("strategy"), "benchmark": block("benchmark"), "windows": out_wins,
        "trades": [{k: v for k, v in t.items() if k != "pos"} for t in trades],
        "warnings": [], "errors": []}


@checked
def run(body: dict) -> dict:
    _check(body)
    px = prices(body)
    wins = schedule(body, px)
    weights, info = decide(body, px, wins)
    return report(body, px, wins, weights, info, simulate(body, px, wins, weights))
