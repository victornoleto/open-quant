"""Monte Carlo Portfolio Simulator: block bootstrap of the daily history.

Rules (with a single block the scenario is a historical window and matches the backtest):

- the sample is the sessions common to all tickers up to end_date; each scenario concatenates blocks of
  daily returns (assets, CASHX and inflation of the same day) up to years × 252 sessions;
- the portfolio rebalances every 252/63/21 sessions counted from the scenario start (Yearly/Quarterly/Monthly);
- metrics as in the backtest, with years = sessions ÷ 252; ulcer without the initial point; real = deflated by
  the scenario's inflation, with CASHX real as well.

Blocks are drawn with numpy PCG64 from the request's seed: the same seed gives the same result.

`run(body, synthetic=)`: the daily curve of a strategy (tactical, symphony) enters as a ticker of the allocation. The
curve rebalances inside, so it equals its own assets only with `rebalance_freq: "Daily"`. `bt.add_curves` checks it
against the market calendar: a gap or a date that is not a session raises ValueError.

"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.retirement import withdrawal_policies as wp
from oq_tools.core.validate import checked

REBALANCE_DAYS = {"Daily": 1, "Weekly": 5, "Monthly": 21, "Quarterly": 63, "Semiannually": 126, "Yearly": 252}
MONTH = 21
PCTS = (1, 5, 10, 25, 50, 75, 90, 95, 99)
NOMINAL_KEYS = ("ending_value", "cagr", "max_drawdown", "avg_drawdown", "longest_drawdown_years", "volatility",
                "sharpe", "sortino", "calmar", "ulcer_index", "upi")
LABELS = {"ending_value": ("Ending Value", "currency"), "cagr": ("CAGR", "percent"), "swr": ("SWR", "percent"),
          "pwr": ("PWR", "percent"), "max_drawdown": ("Max Drawdown", "percent"),
          "avg_drawdown": ("Avg Drawdown", "percent"), "longest_drawdown_years": ("Longest Drawdown", "years"),
          "volatility": ("Volatility", "percent"), "sharpe": ("Sharpe", "number"), "sortino": ("Sortino", "number"),
          "calmar": ("Calmar", "number"), "ulcer_index": ("Ulcer Index", "number"), "upi": ("UPI", "number")}


def portfolios(body: dict) -> list[dict]:
    return [body["portfolio"]] + ([body["portfolio_2"]] if body.get("portfolio_2") else [])


def sample(body: dict, ports: list[dict] | None = None, synthetic: dict[str, pd.Series] | None = None) -> dict:
    """Daily returns of the sample (sessions common to all assets of the portfolios), CASHX and inflation; weights
    of each portfolio over the joint asset list."""
    ports = ports or portfolios(body)
    tickers = list(dict.fromkeys(t for p in ports for t in p["allocation"]))
    bt_body = {"start_date": body.get("start_date") or "1800-01-01", "end_date": body.get("end_date") or "2100-01-01",
               "start_val": body["start_val"], "cashflow": 0, "benchmark_ticker": tickers[0],
               "backtests": [{**ports[0], "allocation": {t: 1 for t in tickers}}]}
    _, px = bt.market(bt_body, synthetic, strict=True)
    rets = lambda cols: px[cols].pct_change().to_numpy()[1:]
    ws = [np.array([p["allocation"].get(t, 0) for t in tickers], dtype=float) / 100 for p in ports]
    return {"index": px.index, "R": rets(tickers), "rf": rets(bt.RISK_FREE), "infl": rets("INFLATION"),
            "tickers": tickers, "ws": ws}


def draw(rng: np.random.Generator, size: int, n: int, body: dict) -> np.ndarray:
    """Session indices of each scenario: blocks of uniform length between the limits, uniform start."""
    lo = int(round(body["min_block_length_years"] * bt.TRADING_DAYS))
    hi = int(round(body["max_block_length_years"] * bt.TRADING_DAYS))
    out = np.empty((body["simulations"], n), dtype=int)
    unique = body.get("block_sampling_method", "WITH_REPLACEMENT") == "WITHOUT_REPLACEMENT"
    for s in range(body["simulations"]):
        k, used = 0, []
        while k < n:
            length = min(int(rng.integers(lo, hi + 1)), size)
            start = int(rng.integers(0, size - length + 1))
            # Without replacement: a stretch of history is not repeated in the same scenario (redraw on overlap; if
            # the sample cannot fit that, the overlap is accepted after 1000 attempts).
            tries = 0
            while unique and tries < 1000 and any(start < b + m and b < start + length for b, m in used):
                start = int(rng.integers(0, size - length + 1))
                tries += 1
            used.append((start, length))
            take = min(length, n - k)
            out[s, k:k + take] = np.arange(start, start + take)
            k += take
    return out


def values(R: np.ndarray, w: np.ndarray, reb: int | None, start_val: float, flow: np.ndarray | None = None,
           flow_pct: np.ndarray | None = None, paid: np.ndarray | None = None) -> np.ndarray:
    """Wealth of each scenario (scenarios × (sessions + 1)); R: scenarios × sessions × assets.
    flow: amount (+ contribution, − withdrawal) at the end of each session (scenarios × sessions); flow_pct: % of
    wealth (sessions). The flow is pro rata at current weights; depleted wealth stays at zero. `paid` (scenarios ×
    sessions), if given, receives the effective flow of each day."""
    sims, n, _ = R.shape
    h = np.tile(w * start_val, (sims, 1))
    out = np.empty((sims, n + 1))
    out[:, 0] = start_val
    for k in range(n):
        h = h * (1 + R[:, k])
        tot = h.sum(axis=1)
        amt = (flow[:, k] if flow is not None else 0) + (tot * flow_pct[k] / 100 if flow_pct is not None else 0)
        if np.any(amt):
            new = np.maximum(tot + amt, 0)
            with np.errstate(invalid="ignore", divide="ignore"):
                h = np.where(tot[:, None] > 0, h * (new / tot)[:, None], 0)
            if paid is not None:
                paid[:, k] = new - tot
            tot = new
        if reb and (k + 1) % reb == 0:
            h = tot[:, None] * w
        out[:, k + 1] = tot
    return out


FLOW_DAYS = {"Monthly": 21, "Quarterly": 63, "Semiannually": 126, "Yearly": 252}


def schedule(body: dict, infl_idx: np.ndarray) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Flows at the end of each period of the scenario (session k+1 a multiple of 21/63/252): a fixed amount
    (adjusted by the scenario's inflation up to the day, if requested) or a % of wealth."""
    mode = body.get("cashflow_mode", "NO_CASHFLOWS")
    if mode == "NO_CASHFLOWS" or mode in wp.POLICY_MODES:  # policies: withdrawal_policies.simulate
        return None, None
    sims, n = infl_idx.shape[0], infl_idx.shape[1] - 1
    days = (np.arange(1, n + 1) % FLOW_DAYS[body["cashflow_freq"]]) == 0
    if mode == "WITHDRAW_PERCENT_OF_PORTFOLIO":
        return None, np.where(days, -body["cashflow_percent"], 0.0)
    if mode not in ("CONTRIBUTE_FIXED_AMOUNT", "WITHDRAW_FIXED_AMOUNT"):
        raise NotImplementedError(f"monte-carlo: cashflow {mode}")
    amt = body["cashflow_amount"] * (1 if mode == "CONTRIBUTE_FIXED_AMOUNT" else -1)
    flow = np.where(days, amt, 0.0) * np.ones((sims, 1))
    if body.get("adjust_cashflows_for_inflation"):
        flow = flow * infl_idx[:, 1:]
    return flow, None


def _longest_underwater(dd: np.ndarray) -> np.ndarray:
    run = np.zeros(dd.shape[0])
    best = np.zeros(dd.shape[0])
    for k in range(dd.shape[1]):
        run = np.where(dd[:, k] < 0, run + 1, 0)
        best = np.maximum(best, run)
    return best / bt.TRADING_DAYS


def metrics(v: np.ndarray, rf: np.ndarray) -> dict[str, np.ndarray]:
    """Statistics per scenario (rows of v); rf: daily cash return in the same scenario."""
    n = v.shape[1] - 1
    years = n / bt.TRADING_DAYS
    ret = v[:, 1:] / v[:, :-1] - 1
    dd = (v / np.maximum.accumulate(v, axis=1) - 1) * 100
    ex = ret - rf
    mean_ex = ex.mean(axis=1) * bt.TRADING_DAYS * 100
    cagr = ((v[:, -1] / v[:, 0]) ** (1 / years) - 1) * 100
    ulcer = np.sqrt((dd[:, 1:] ** 2).mean(axis=1))
    down = np.sqrt((np.minimum(ex, 0) ** 2).mean(axis=1)) * np.sqrt(bt.TRADING_DAYS) * 100
    neg = np.where(dd < 0, dd, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        avg = np.nanmean(neg, axis=1)
    mdd = dd.min(axis=1)
    return {"ending_value": v[:, -1], "cagr": cagr, "max_drawdown": mdd, "avg_drawdown": np.nan_to_num(avg),
            "longest_drawdown_years": _longest_underwater(dd),
            "volatility": ret.std(axis=1) * np.sqrt(bt.TRADING_DAYS) * 100,
            "sharpe": mean_ex / (ex.std(axis=1) * np.sqrt(bt.TRADING_DAYS) * 100), "sortino": mean_ex / down,
            "calmar": cagr / np.abs(mdd), "ulcer_index": ulcer, "upi": mean_ex / ulcer}


def withdrawal_rates(real_v: np.ndarray, infl_idx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """SWR/PWR of the whole scenario (the backtest's calculation, a single window)."""
    swr, pwr = [], []
    n = real_v.shape[1] - 1
    for v, i in zip(real_v * infl_idx, infl_idx):  # Windows expects nominal value and inflation index
        w = bt.Windows(np.r_[v, v[-1]], np.r_[i, i[-1]], n)
        swr.append(w.swr[0])
        pwr.append(w.pwr[0])
    return np.array(swr), np.array(pwr)


def summary_stats(x: np.ndarray) -> dict:
    q = np.percentile(x, PCTS)
    return {"minimum": float(x.min()), **{("median" if p == 50 else f"p{p}"): float(v) for p, v in zip(PCTS, q)},
            "maximum": float(x.max()), "mean": float(x.mean()), "std": float(x.std())}


RANGE = (("minimum", "Minimum", None), ("p1", "1st percentile", 1), ("p5", "5th percentile", 5),
         ("p10", "10th percentile", 10), ("p25", "25th percentile", 25), ("median", "Median", 50),
         ("p75", "75th percentile", 75), ("p90", "90th percentile", 90), ("p95", "95th percentile", 95),
         ("p99", "99th percentile", 99), ("maximum", "Maximum", None))
SCENARIOS = (("best", "Best", 100), ("p75", "75th percentile", 75), ("p50", "Median", 50),
             ("p25", "25th percentile", 25), ("worst", "Worst", 0))


def _series(v: np.ndarray, step: int, first: int = 0) -> dict:
    k = np.arange(first, len(v), step)
    return {"years": (k / bt.TRADING_DAYS).tolist(), "values": np.asarray(v)[k].tolist()}


def _range_paths(v: np.ndarray) -> list[dict]:
    """Percentiles across scenarios every month (21 sessions), from start to end."""
    m = v[:, ::MONTH]
    out = []
    for key, label, q in RANGE:
        col = m.min(axis=0) if key == "minimum" else m.max(axis=0) if key == "maximum" else np.percentile(m, q, axis=0)
        out.append({"key": key, "label": label, "path_series": _series(col, 1) | {
            "years": (np.arange(m.shape[1]) * MONTH / bt.TRADING_DAYS).tolist()}})
    return out


def _success(v: np.ndarray, real_v: np.ndarray, start_val: float, net: tuple | None = None) -> list[dict]:
    """% of scenarios every month: alive (> 0), preserving the initial value and in profit (above the initial value
    plus the cumulative net flows, if any), nominal and real."""
    profit_base, real_base = (start_val, start_val) if net is None else net
    years = (np.arange(MONTH, v.shape[1], MONTH) / bt.TRADING_DAYS).tolist()
    pct = lambda mask: {"years": years, "values": (mask[:, MONTH::MONTH].mean(axis=0) * 100).tolist()}
    return [{"key": "survival", "label": "Survival",
             "series": [{"key": "survival", "label": "Survival", "path_series": pct(v > 0)}]},
            {"key": "preservation", "label": "Preservation",
             "series": [{"key": "preservation_nominal", "label": "Preservation", "path_series": pct(v >= start_val)},
                        {"key": "preservation_real", "label": "Preservation (Inflation Adjusted)",
                         "path_series": pct(real_v >= start_val)}]},
            {"key": "profit", "label": "Profit",
             "series": [{"key": "profit_nominal", "label": "Profit", "path_series": pct(v > profit_base)},
                        {"key": "profit_real", "label": "Profit (Inflation Adjusted)",
                         "path_series": pct(real_v > real_base)}]}]


def _stats(m: dict, i: int) -> dict:
    keys = {"end_val": "ending_value", "cagr": "cagr", "max_drawdown": "max_drawdown", "avg_drawdown": "avg_drawdown",
            "max_drawdown_years": "longest_drawdown_years", "std": "volatility", "sharpe": "sharpe",
            "sortino": "sortino", "calmar": "calmar", "ulcer_index": "ulcer_index", "upi": "upi"}
    return {k: float(m[src][i]) for k, src in keys.items()}


def _scenario_stats(m: dict, path: np.ndarray, i: int) -> dict:
    """In the statistics of the representative scenarios the ulcer includes the initial point (not in distributions)."""
    st = _stats(m, i)
    dd = (path / np.maximum.accumulate(path) - 1) * 100
    st["ulcer_index"] = float(np.sqrt((dd ** 2).mean()))
    st["upi"] = float(m["upi"][i] * m["ulcer_index"][i] / st["ulcer_index"])
    return st


DECILES = (("best", "Best", 100),) + tuple((f"p{q}", "Median" if q == 50 else f"{q}th percentile", q) for q in range(90, 0, -10)) \
    + (("worst", "Worst", 0),)


def _pick(end: np.ndarray, q: float) -> int:
    """Scenario whose final value is nearest to the interpolated percentile; a tie (rank x.5) goes to the first."""
    dist = np.abs(end - np.percentile(end, q))
    return int(np.nonzero(dist <= dist.min() * (1 + 1e-9) + 1e-9)[0][0])


def _row(p: dict, i: int, prefix: str) -> dict:
    empty = {"years": [], "values": []}
    st = lambda path, real: _scenario_stats(path["real" if real else "nominal"], path["real_v" if real else "v"][i], i)
    cf, free = p["cf"], p["free"]
    return {f"{prefix}cashflow_stats": st(cf, False), f"{prefix}real_cashflow_stats": st(cf, True),
            f"{prefix}no_cashflow_stats": st(free, False), f"{prefix}real_no_cashflow_stats": st(free, True),
            f"{prefix}cashflow_path_series": _series(cf["v"][i], 1) if p["has_flow"] else empty,
            f"{prefix}real_cashflow_path_series": _series(cf["real_v"][i], 1) if p["has_flow"] else empty,
            f"{prefix}no_cashflow_path_series": _series(free["v"][i], 1),
            f"{prefix}real_no_cashflow_path_series": _series(free["real_v"][i], 1)}


def _empty_row() -> dict:
    keys = ("end_val", "cagr", "max_drawdown", "avg_drawdown", "max_drawdown_years", "std", "sharpe", "sortino",
            "calmar", "ulcer_index", "upi")
    zero = dict.fromkeys(keys)  # the keys are present with null
    empty = {"years": [], "values": []}
    return {f"portfolio_2_{k}": (dict(zero) if k.endswith("stats") else dict(empty)) for k in (
        "cashflow_stats", "real_cashflow_stats", "no_cashflow_stats", "real_no_cashflow_stats",
        "cashflow_path_series", "real_cashflow_path_series", "no_cashflow_path_series",
        "real_no_cashflow_path_series")}


def _scenarios(ps: list[dict]) -> dict:
    """Representative scenarios, one set per ordering: final value of portfolio 1, of 2, of the difference and of
    the ratio (5 levels with one portfolio, deciles with two). Each row carries both portfolios in the same scenario."""
    levels = DECILES if len(ps) > 1 else SCENARIOS
    ends = [p["cf"]["nominal"]["ending_value"] for p in ps]
    rankings = {"rows": ends[0]}
    if len(ps) > 1:
        rankings.update(portfolio_2_rows=ends[1], difference_rows=ends[0] - ends[1], ratio_rows=ends[0] / ends[1])
    out = {"rows": [], "portfolio_2_rows": [], "difference_rows": [], "ratio_rows": []}
    for name_, end in rankings.items():
        for key, label, q in levels:
            i = _pick(end, q)
            wd = lambda p: p["withdrawals"]["per_scenario"][i] if p.get("withdrawals") else None
            row = {"withdrawals": wd(ps[0]), "portfolio_2_withdrawals": wd(ps[1]) if len(ps) > 1 else None,
                   "key": key, "name": label,
                   **_row(ps[0], i, ""), **(_row(ps[1], i, "portfolio_2_") if len(ps) > 1 else _empty_row())}
            out[name_].append(row)
    rate_rows = None
    if ps[0].get("withdrawals") and ps[0]["withdrawals"]["annual_rate"] is not None:  # sorted by the horizon rate
        rate = ps[0]["withdrawals"]["annual_rate"]
        rate_rows = {"rows": [], "portfolio_2_rows": [], "difference_rows": [], "ratio_rows": []}
        for key, label, q in levels:
            i = _pick(rate, q)  # as for the final value: nearest to the percentile, tie to the first
            rate_rows["rows"].append({"withdrawals": ps[0]["withdrawals"]["per_scenario"][i],
                                      "portfolio_2_withdrawals": None, "key": key, "name": label,
                                      **_row(ps[0], i, ""), **_empty_row()})
    return {**out, "withdrawal_rate_scenarios": rate_rows}


def _path(v: np.ndarray, rf: np.ndarray, infl: np.ndarray, infl_idx: np.ndarray) -> dict:
    real_v = v / infl_idx
    real_rf = (1 + rf) / (1 + infl) - 1
    with np.errstate(invalid="ignore", divide="ignore"):
        nominal, real = metrics(v, rf), metrics(real_v, real_rf)
    return {"v": v, "real_v": real_v, "nominal": nominal, "real": real}


def _portfolio(body: dict, port: dict, w: np.ndarray, R, rf, infl, infl_idx, tickers: list[str]) -> dict:
    """Paths with and without flows of one portfolio and the metrics of the distributions: final value with flows;
    the rest (CAGR, drawdowns, ratios) and SWR/PWR from the path without flows."""
    reb = REBALANCE_DAYS.get(port.get("rebalance_freq"))
    free = _path(values(R, w, reb, body["start_val"]), rf, infl, infl_idx)
    flow, flow_pct = schedule(body, infl_idx)
    has_flow = flow is not None or flow_pct is not None
    paid = np.zeros(R.shape[:2])
    policy = None
    if body.get("cashflow_mode") in wp.POLICY_MODES:
        policy = wp.simulate(body, port, R, reb, infl_idx, tickers)
        paid, has_flow = -policy["paid"], True
        cf = _path(policy["values"], rf, infl, infl_idx)
    else:
        cf = _path(values(R, w, reb, body["start_val"], flow, flow_pct, paid), rf, infl, infl_idx) if has_flow else free
    nominal = {**free["nominal"], "ending_value": cf["nominal"]["ending_value"]}
    real = {**free["real"], "ending_value": cf["real"]["ending_value"]}
    real["swr"], real["pwr"] = withdrawal_rates(free["real_v"], infl_idx)
    cum = lambda x: body["start_val"] + np.c_[np.zeros(len(R)), np.cumsum(x, axis=1)]
    net = (cum(paid), cum(paid / infl_idx[:, 1:])) if has_flow else None  # profit basis: net contribution
    report = None
    if policy is not None:
        report = withdrawal_report(body, paid, infl_idx, policy["scheduled"], np.inf, policy)
    elif body.get("cashflow_mode") in VARIABLE_MODES:
        scheduled = np.zeros_like(paid) if flow_pct is None else np.where(flow_pct < 0, 1e-12, 0) * np.ones_like(paid)
        report = withdrawal_report(body, paid, infl_idx, scheduled, body.get("cashflow_percent") or np.inf)
    return {"cf": cf, "free": free, "has_flow": has_flow, "nominal": nominal, "real": real, "withdrawals": report,
            "success": _success(cf["v"], cf["real_v"], body["start_val"], net)}


REAL_KEYS = ("ending_value", "cagr", "swr", "pwr") + NOMINAL_KEYS[2:]
VARIABLE_MODES = ("WITHDRAW_PERCENT_OF_PORTFOLIO", "WITHDRAW_TIME_BASED", "WITHDRAW_WEALTH_BASED",
                  "WITHDRAW_GUARDRAILS", "WITHDRAW_LEVEL3")
W_LABELS = {"total_withdrawals": ("Total funded withdrawals", "currency"),
            "annual_spending": ("Average annual funded spending", "currency"),
            "annual_rate": ("Full-horizon withdrawal rate (% of initial portfolio)", "percent"),
            "lowest_annual_rate": ("Lowest annual spending rate (% of initial portfolio)", "percent"),
            "spending_cuts": ("Spending cuts", "number"), "spending_increases": ("Spending increases", "number")}


def withdrawal_report(body: dict, paid: np.ndarray, infl_idx: np.ndarray, scheduled: np.ndarray,
                      policy_rate: float, policy: dict | None = None) -> dict:
    """Variable withdrawals: sum per scenario year (252 sessions), horizon rate = mean yearly spending ÷ initial
    value, lowest yearly rate capped by the policy's rate (the planned year 0). Real = each withdrawal deflated on
    its date. Fully funded = no payment below the
    scheduled one."""
    out = -paid
    real = out / infl_idx[:, 1:]
    sims, n = paid.shape
    years = n / bt.TRADING_DAYS
    yearly = lambda x: x[:, : int(years) * bt.TRADING_DAYS].reshape(sims, int(years), bt.TRADING_DAYS).sum(axis=2)
    a, ra = yearly(out), yearly(real)
    sv = body["start_val"]
    m = {"total_withdrawals": out.sum(axis=1), "annual_spending": out.sum(axis=1) / years}
    m["annual_rate"] = m["annual_spending"] / sv * 100
    m["lowest_annual_rate"] = np.minimum(a.min(axis=1) / sv * 100, policy_rate)
    rm = {"total_withdrawals": real.sum(axis=1), "annual_spending": real.sum(axis=1) / years}
    rm["annual_rate"] = rm["annual_spending"] / sv * 100
    rm["lowest_annual_rate"] = np.minimum(ra.min(axis=1) / sv * 100, policy_rate)
    if policy is not None:
        # Policies: series annualized per payment (payment × payments a year). Lowest nominal rate = lowest
        # annualized level; lowest real rate = lowest annualized level in force, deflated on every session; the
        # time-based policy has no lowest rate.

        step = FLOW_DAYS[body["cashflow_freq"]]
        cols = np.arange(step - 1, n, step)
        an, ran = out[:, cols] * (bt.TRADING_DAYS / step), real[:, cols] * (bt.TRADING_DAYS / step)
        an_years = ((cols + 1) / bt.TRADING_DAYS).tolist()
        if body["cashflow_mode"] == "WITHDRAW_TIME_BASED":
            m["lowest_annual_rate"] = rm["lowest_annual_rate"] = np.full(sims, np.nan)
        else:
            # The level in force is deflated with the index at the end of each session t (the payment covering t is
            # the next one from t on). Days after the last payment (n % step != 0) have no level and are left out.

            days = np.arange(cols[-1] + 1)
            lvl = an[:, np.searchsorted(cols, days)]
            m["lowest_annual_rate"] = an.min(axis=1) / sv * 100
            rm["lowest_annual_rate"] = (lvl / infl_idx[:, 1:][:, days]).min(axis=1) / sv * 100
    else:
        an, ran, an_years = a, ra, None
    short = (out < scheduled - 1e-9) & (scheduled > 0)
    first = [int(np.argmax(r)) + 1 if r.any() else None for r in short]
    yrs = (np.arange(1, int(years) + 1)).astype(float).tolist()
    num = lambda x: None if np.isnan(x) else float(x)
    per = [{"full_horizon_rate_pct": float(m["annual_rate"][i]), "real_full_horizon_rate_pct": float(rm["annual_rate"][i]),
            "lowest_annual_rate_pct": num(m["lowest_annual_rate"][i]),
            "real_lowest_annual_rate_pct": num(rm["lowest_annual_rate"][i]),
            "annualized_withdrawals": {"years": an_years or yrs, "values": an[i].tolist()},
            "real_annualized_withdrawals": {"years": an_years or yrs, "values": ran[i].tolist()},
            "annual_withdrawals": {"years": yrs, "values": a[i].tolist()},
            "real_annual_withdrawals": {"years": yrs, "values": ra[i].tolist()},
            "first_shortfall_day": first[i],
            "spending_cut_count": int(policy["cuts"][i]) if policy else 0,
            "spending_increase_count": int(policy["increases"][i]) if policy else 0,
            "first_cut_limit_day": (int(policy["first_cut_limit_day"][i]) if policy and policy["first_cut_limit_day"][i] > 0
                                    else None),
            "meets_withdrawal_criteria": None} for i in range(sims)]
    fmt = lambda d, keys: [{"key": k, "label": W_LABELS[k][0], "format": W_LABELS[k][1], **summary_stats(d[k])}
                           for k in keys if k in d]
    dist = lambda d: [{"key": k, "label": W_LABELS[k][0], "format": W_LABELS[k][1], "values": d[k].tolist()}
                      for k in ("annual_rate", "lowest_annual_rate")]
    l3 = None
    if policy and policy.get("level3"):
        share = np.divide(policy["reserve_paid"], out.sum(axis=1), out=np.zeros(sims), where=out.sum(axis=1) > 0)
        l3 = {"reserve_exhausted_pct": float(policy["reserve_exhausted"].mean() * 100),
              "forced_growth_sales_pct": float(policy["forced_growth_sales"].mean() * 100),
              "median_reserve_funding_pct": float(np.median(share) * 100)}
    summary = {"level3_diagnostics": l3, "metric_summaries": fmt(m, W_LABELS), "real_metric_summaries": fmt(rm, W_LABELS),
               "distributions": dist(m), "real_distributions": dist(rm),
               "fully_funded_pct": float((~short.any(axis=1)).mean() * 100),
               "scheduled_payment_count": int((scheduled > 0).any(axis=0).sum()),
               "meets_withdrawal_criteria_pct": None, "cut_limit_failure_pct": None}
    if body["cashflow_mode"] == "WITHDRAW_GUARDRAILS":  # count of cuts and raises (nominal = real)
        m["spending_cuts"] = rm["spending_cuts"] = policy["cuts"].astype(float)
        m["spending_increases"] = rm["spending_increases"] = policy["increases"].astype(float)
        keys = list(W_LABELS)
        summary.update(metric_summaries=fmt(m, keys), real_metric_summaries=fmt(rm, keys))
    if body["cashflow_mode"] == "WITHDRAW_TIME_BASED":  # fixed schedule: no lowest rate, distributions or ranking
        keys = [k for k in W_LABELS if k != "lowest_annual_rate"]
        summary.update(metric_summaries=fmt(m, keys), real_metric_summaries=fmt(rm, keys), distributions=[],
                       real_distributions=[])
        return {"summary": summary, "per_scenario": per, "annual_rate": None}
    return {"summary": summary, "per_scenario": per, "annual_rate": rm["annual_rate"]}  # ranked by the real rate


SUMMARY_FIELDS = ("minimum", "p1", "p5", "p10", "p25", "median", "p75", "p90", "p95", "p99", "maximum", "mean", "std")


def _dist(m: dict, keys, ratio: bool = False) -> list[dict]:
    fmt = lambda k: "number" if ratio else LABELS[k][1]
    return [{"key": k, "label": LABELS[k][0], "format": fmt(k),
             "values": m[k].tolist() if m[k] is not None else [None] * len(m["ending_value"])} for k in keys]


def _summ(m: dict, keys, ratio: bool = False) -> list[dict]:
    fmt = lambda k: "number" if ratio else LABELS[k][1]
    return [{"key": k, "label": LABELS[k][0], "format": fmt(k),
             **(summary_stats(m[k]) if m[k] is not None else dict.fromkeys(SUMMARY_FIELDS))} for k in keys]


def evaluate(body: dict, data: dict, idx: np.ndarray) -> dict:
    """Everything derived from already-drawn scenarios (idx: scenarios × sessions, sample indices). With two
    portfolios, also difference (1 − 2) and ratio (1 ÷ 2) scenario by scenario."""
    R, rf, infl = data["R"][idx], data["rf"][idx], data["infl"][idx]
    infl_idx = np.c_[np.ones(len(idx)), np.cumprod(1 + infl, axis=1)]
    ps = [_portfolio(body, port, w, R, rf, infl, infl_idx, data["tickers"])
          for port, w in zip(portfolios(body), data["ws"])]
    blocks = {"": ps[0]}
    if len(ps) > 1:
        a, b = ps
        with np.errstate(invalid="ignore", divide="ignore"):
            blocks["portfolio_2_"] = b
            blocks["difference_"] = {"nominal": {k: a["nominal"][k] - b["nominal"][k] for k in NOMINAL_KEYS},
                                     "real": {k: a["real"][k] - b["real"][k] for k in REAL_KEYS},
                                     "cf": {"v": a["cf"]["v"] - b["cf"]["v"],
                                            "real_v": a["cf"]["real_v"] - b["cf"]["real_v"]}}
            # The ratio only makes sense for the final value (rates and ratios may flip sign): the rest is null.
            ratio = lambda m1, m2, keys: {k: (m1[k] / m2[k] if k == "ending_value" else None) for k in keys}
            blocks["ratio_"] = {"nominal": ratio(a["nominal"], b["nominal"], NOMINAL_KEYS),
                                "real": ratio(a["real"], b["real"], REAL_KEYS), "ratio": True,
                                "cf": {"v": a["cf"]["v"] / b["cf"]["v"], "real_v": a["cf"]["real_v"] / b["cf"]["real_v"]}}
    out = {"distributions": {}, "scenarios": _scenarios(ps)}
    # real SWR/PWR are omitted under Level3
    real_keys = tuple(k for k in REAL_KEYS if k not in ("swr", "pwr")) \
        if body.get("cashflow_mode") == "WITHDRAW_LEVEL3" else REAL_KEYS
    for pre in ("", "portfolio_2_", "difference_", "ratio_"):
        blk = blocks.get(pre)
        is_ratio = bool(blk and blk.get("ratio"))
        out["distributions"][f"{pre}metrics"] = _dist(blk["nominal"], NOMINAL_KEYS, is_ratio) if blk else []
        out["distributions"][f"{pre}real_metrics"] = _dist(blk["real"], real_keys, is_ratio) if blk else []
        out[f"{pre}metric_summaries"] = _summ(blk["nominal"], NOMINAL_KEYS, is_ratio) if blk else []
        out[f"{pre}real_metric_summaries"] = _summ(blk["real"], real_keys, is_ratio) if blk else []
        out[f"{pre}portfolio_value_range_paths"] = _range_paths(blk["cf"]["v"]) if blk else []
        out[f"{pre}real_portfolio_value_range_paths"] = _range_paths(blk["cf"]["real_v"]) if blk else []
    out["withdrawals"] = ps[0]["withdrawals"]["summary"] if ps[0].get("withdrawals") else None
    out["portfolio_2_withdrawals"] = ps[1]["withdrawals"]["summary"] if len(ps) > 1 and ps[1].get("withdrawals") else None
    out["portfolio_success_groups"] = ps[0]["success"]
    out["portfolio_2_portfolio_success_groups"] = ps[1]["success"] if len(ps) > 1 else []
    # key order of the distributions
    order = [f"{p}{k}" for k in ("metrics",) for p in ("", "portfolio_2_", "difference_", "ratio_")] + \
            [f"{p}real_metrics" for p in ("", "portfolio_2_", "difference_", "ratio_")]
    out["distributions"] = {k: out["distributions"][k] for k in order}
    return out


SUMMARY_KEYS = tuple(f"{p}{k}" for k in ("metric_summaries", "real_metric_summaries", "portfolio_value_range_paths",
                                          "real_portfolio_value_range_paths")
                     for p in ("", "portfolio_2_", "difference_", "ratio_")) + \
    ("portfolio_success_groups", "portfolio_2_portfolio_success_groups")


@checked
def run(body: dict, synthetic: dict[str, pd.Series] | None = None) -> dict:
    if body.get("optimization"):
        raise NotImplementedError("monte-carlo: optimization (see the Monte Carlo Portfolio Optimizer)")
    data = sample(body, synthetic=synthetic)
    n = int(round(body["years"] * bt.TRADING_DAYS))
    idx = draw(np.random.default_rng(body.get("seed")), len(data["R"]), n, body)
    ev = evaluate(body, data, idx)
    return {"simulation_count": body["simulations"], "horizon_years": body["years"], "seed_used": body.get("seed"),
            "portfolio_count": len(data["ws"]), "sample_start_date": data["index"][1].strftime("%Y-%m-%d"),
            "sample_end_date": data["index"][-1].strftime("%Y-%m-%d"),
            "summary": {"withdrawals": ev["withdrawals"], "portfolio_2_withdrawals": ev["portfolio_2_withdrawals"],
                        **{k: ev[k] for k in SUMMARY_KEYS}},
            "distributions": ev["distributions"], "scenarios": ev["scenarios"], "optimization": None, "errors": []}
