"""Safe Withdrawal Rate Calculator: real withdrawals over **every rolling historical window** of one or more
portfolios (one report per `analysis_type`).


- Portfolios in form shape (camelCase, list of tickers). Each portfolio becomes a backtest TWR series
  (`backtest.simulate`: calendar rebalancing, bands and drag as there), computed **once** over the whole period;
  windows are cuts of that series (the portfolio enters a window with drifted weights, not at the targets).
- `SAFE_RATE`: `backtest.withdrawals` (sw/pw/swr/pwr per horizon 10..40 and `rw` = 5 years) and
  `backtest.withdrawal_surface`. The request has no `rw` of its own: the rolling window is the backtest default.
- Policies (`TIME_SCHEDULE`, `WEALTH_POLICY`, `GUARDRAIL_POLICY`, `LEVEL3_POLICY`): the same engine as Life Cycle /
  Monte Carlo (`lifecycle.simulate`), one daily phase of `round(horizon × 252)` sessions over each window
  (`starts[:, None] + arange(n)`, in place of the block draw). Initial wealth 1.0; everything in multiples of the
  initial real wealth. Under Level3 the groups (growth × `reserveTickers`) are two separate TWR series, each
  rebalanced within itself; the rest of the engine is Monte Carlo's.
- Report per portfolio: percentiles (0,5,10,25,50,75,90,95,100, linear interpolation), per-scenario lists in
  ascending order and 11 representative scenarios (Worst → Best, steps of 10 percentiles) in two rankings.

The surface and tables of `SAFE_RATE` follow `withdrawal_surface_projection` (NONE/LOOP/CAGR, minimum years from
`..._min_years`), even without the `withdrawal_surface_include` field.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.retirement import lifecycle as lc
from oq_tools.core.validate import check, checked

TD = bt.TRADING_DAYS
PCTS = (0, 5, 10, 25, 50, 75, 90, 95, 100)
HORIZONS = bt.WITHDRAWAL_YEARS
ROLLING_MONTHS = 60  # `rw` window of the withdrawal tables (backtest default; the request does not carry it)
KINDS = {"TIME_SCHEDULE": ("time_schedule", "WITHDRAW_TIME_BASED", "time_policy"),
         "WEALTH_POLICY": ("wealth_policy", "WITHDRAW_WEALTH_BASED", "wealth_policy"),
         "GUARDRAIL_POLICY": ("guardrail_policy", "WITHDRAW_GUARDRAILS", "guardrail_policy"),
         "LEVEL3_POLICY": ("level3_policy", "WITHDRAW_LEVEL3", "level3_policy")}
LABELS = {0: "Worst", 50: "Median", 100: "Best"}


def _portfolio(p: dict) -> dict:
    """Form portfolio (camelCase, list of tickers) → backtest portfolio (`allocation`, snake_case)."""
    alloc: dict[str, float] = {}
    for t in p["tickers"]:  # a repeated ticker adds up
        alloc[t["ticker"]] = alloc.get(t["ticker"], 0) + float(t["percent"])
    out = {"allocation": alloc, "rebalance_freq": p.get("rebalanceFreq", "Yearly"),
           "rebalance_offset": p.get("rebalanceOffset", 0), "invest_dividends": p.get("investDividends", True),
           "drag": p.get("drag", 0), "absolute_dev": p.get("absoluteDev", 0), "relative_dev": p.get("relativeDev", 0)}
    if p.get("rebalanceBandMode") == "ASYMMETRIC":
        out.update({f"{k}_dev_{s}": p.get(f"{c}Dev{S}") for k, c in (("absolute", "absolute"), ("relative", "relative"))
                    for s, S in (("below", "Below"), ("above", "Above"))})
    return out


def _horizon_days(years: float) -> int:
    return int(round(years * TD))


def _percentiles(x: np.ndarray) -> dict | None:
    return {f"p{q}": float(v) for q, v in zip(PCTS, np.percentile(x, PCTS))} if len(x) else None


def _policy(body: dict) -> tuple[str, str, dict, float]:
    """(cashflow_mode, policy key in the engine, policy in engine shape, horizon in years)."""
    field, mode, key = KINDS[body["analysis_type"]]
    pol = dict(body[field])
    years = float(pol["horizon_years"])
    if mode == "WITHDRAW_TIME_BASED":
        phases = sorted(pol["phases"], key=lambda x: x["end_year"])
        # boundary = round(end × 252) sessions; the last phase runs to the horizon
        pol = {"phases": [*phases[:-1], {**phases[-1], "end_year": years}]}
    return mode, key, pol, years


def _groups(px: pd.DataFrame, port: dict, bb: dict, infl: pd.Series, reserve: list[str] | None):
    """TWR series the engine consumes: [portfolio] or, under Level3, [growth, reserve] (each rebalanced
    within itself). Returns (names, daily returns, engine allocation, reserve_tickers)."""
    if not reserve:
        twr = bt.simulate(px, port, bb, infl)["twr"]
        return ["portfolio"], twr.pct_change().to_numpy()[1:, None], {"portfolio": 100.0}, []
    names, rets, alloc = [], [], {}
    for name, members in (("growth", {t: v for t, v in port["allocation"].items() if t not in reserve}),
                          ("reserve", {t: v for t, v in port["allocation"].items() if t in reserve})):
        weight = sum(members.values())
        if weight <= 0:
            continue
        sub = {**port, "allocation": {t: v / weight * 100 for t, v in members.items()}}
        names.append(name)
        rets.append(bt.simulate(px, sub, bb, infl)["twr"].pct_change().to_numpy()[1:])
        alloc[name] = weight
    return names, np.stack(rets, axis=1), alloc, ["reserve"] if "reserve" in names else []


def _rank_order(failed: np.ndarray, fail_day: np.ndarray, funded: np.ndarray, terminal: np.ndarray,
                by_rate: bool) -> np.ndarray:
    """Indices from worst to best. By wealth: failed before complete (less funded, then earlier failure);
    complete ones by final wealth, ties by funded spending and start. By rate: funded spending,
    ties by final wealth and start."""
    start = np.arange(len(failed))
    if by_rate:
        return np.lexsort((start, terminal, funded))
    return np.lexsort((start, funded, terminal, fail_day, np.where(failed, funded, 0), ~failed))


def _scenario(i: int, q: int, c: dict, index: pd.DatetimeIndex, n: int) -> dict:
    return {"key": "worst" if q == 0 else "best" if q == 100 else f"p{q}", "label": LABELS.get(q, f"{q}th"),
            "percentile_pct": float(q), "window_start_date": index[i].strftime("%Y-%m-%d"),
            "window_end_date": index[i + n].strftime("%Y-%m-%d"), "path_start_index": i, "projected_from_year": None,
            "outcome": "failed" if c["failed"][i] else "survived",
            "failure_year": float(c["fail_day"][i] / TD) if c["failed"][i] else None,
            "terminal_multiple": float(c["terminal"][i]), "funded_average_rate_pct": float(c["funded_rate"][i])}


def _policy_result(name: str, body: dict, rets: np.ndarray, alloc: dict, reserve: list[str], infl_r: np.ndarray,
                   index: pd.DatetimeIndex) -> dict:
    mode, key, pol, years = _policy(body)
    n = _horizon_days(years)
    count = len(rets) - n + 1
    if count < 1:
        raise ValueError(f"history of {len(rets)} sessions is shorter than the horizon of {n}")
    idx = np.arange(count)[:, None] + np.arange(n)
    infl_idx = np.c_[np.ones(count), np.cumprod(1 + infl_r[idx], axis=1)]
    phase = {"cashflow_mode": mode, key: pol, "cashflow_freq": "Daily", "adjust_cashflows_for_inflation": True,
             "portfolio": {"allocation": alloc, "reserve_tickers": reserve}, "years": years}
    f = lc.prepare(phase, list(alloc), last=True, advanced=False)
    f["reb"] = None  # rebalancing is already in the TWR series
    sim = lc.simulate([f], rets[idx], infl_idx, 1.0, n)

    real_v = sim["values"] / infl_idx
    paid, sched = -sim["flows"], sim["scheduled"]
    short = (sched > 0) & (paid < sched - 1e-9)
    failed = short.any(axis=1)
    c = {"failed": failed, "fail_day": np.where(failed, short.argmax(axis=1) + 1, 0), "terminal": real_v[:, -1]}
    # Funded real amount, summed sequentially (scenarios with the same budget get a bit-identical rate):
    # a day paid in full = exact real budget; a short day = paid ÷ index.
    real_paid = np.where(short, paid / infl_idx[:, 1:], sim["scheduled_real"])
    funded = np.cumsum(real_paid, axis=1)[:, -1]
    c["funded_rate"] = funded / years * 100
    # annualized level in force of the policy (the budget, not what was paid) deflated by the index at session end
    level = sched * TD / infl_idx[:, 1:] * 100
    funded_pct = funded / np.cumsum(sim["scheduled_real"], axis=1)[:, -1] * 100

    def srt(x: np.ndarray) -> list[float]:
        return np.sort(x).tolist()

    fy = c["fail_day"][failed] / TD
    grid = np.arange(0, int(years) + 1)
    res = {"name": name, "scenario_count": count, "fully_observed_count": count, "projected_count": 0,
           "survival_rate_pct": float((~failed).mean() * 100),
           "preservation_rate_pct": float((c["terminal"] >= 1).mean() * 100),
           "median_terminal_multiple": float(np.median(c["terminal"])),
           "median_funded_average_rate_pct": float(np.median(c["funded_rate"])),
           "median_failure_year": float(np.median(fy)) if len(fy) else None,
           "terminal_multiples": srt(c["terminal"]), "funded_average_rates_pct": srt(c["funded_rate"]),
           "lowest_annual_rates_pct": srt(level.min(axis=1)),
           "lowest_annual_rate_percentiles": _percentiles(level.min(axis=1))}
    if mode in ("WITHDRAW_TIME_BASED", "WITHDRAW_LEVEL3"):
        res["funded_schedule_pcts"] = srt(funded_pct)
    res.update({"failure_years": srt(fy), "terminal_percentiles": _percentiles(c["terminal"]),
                "funded_rate_percentiles": _percentiles(c["funded_rate"])})
    if mode in ("WITHDRAW_TIME_BASED", "WITHDRAW_LEVEL3"):
        res["funded_schedule_percentiles"] = _percentiles(funded_pct)
    res.update({"failure_year_percentiles": _percentiles(fy),
                "solvency_years": grid.astype(float).tolist(),
                "solvency_rates_pct": [float((c["fail_day"][failed] > y * TD).sum() + (~failed).sum()) / count * 100
                                       for y in grid],
                "path_timestamps": bt._ts(index)})
    if mode == "WITHDRAW_GUARDRAILS":
        cuts, ups = sim["cuts"][:, 0], sim["increases"][:, 0]
        res.update(median_spending_cut_count=float(np.median(cuts)), median_spending_increase_count=float(np.median(ups)),
                   median_lowest_annual_rate_pct=float(np.median(level.min(axis=1))))
    if mode == "WITHDRAW_LEVEL3":
        out = paid.sum(axis=1)
        share = np.divide(sim["reserve_paid"], out, out=np.zeros(count), where=out > 0)
        res["level3_diagnostics"] = {"reserve_exhausted_pct": float(sim["reserve_exhausted"].mean() * 100),
                                     "forced_growth_sales_pct": float(sim["forced_growth_sales"].mean() * 100),
                                     "median_reserve_funding_pct": float(np.median(share) * 100)}

    rate_path = mode in ("WITHDRAW_WEALTH_BASED", "WITHDRAW_GUARDRAILS")

    def reps(order: np.ndarray, by_rate: bool) -> list[dict]:
        out = []
        for q in range(0, 101, 10):
            i = int(order[int(np.floor(q / 100 * (count - 1) + 0.5))])
            sc = _scenario(i, q, c, index, n)
            if mode in ("WITHDRAW_TIME_BASED", "WITHDRAW_LEVEL3") and not by_rate:
                sc["funded_schedule_pct"] = float(funded_pct[i])
            sc["path_values"] = real_v[i].tolist()
            if rate_path:
                # rate of the session (the budget); from the failure day on, 0
                lv = np.where(failed[i] & (np.arange(1, n + 1) >= c["fail_day"][i]), 0.0, level[i])
                sc["withdrawal_rate_path_pct"] = np.r_[lv[0], lv].tolist()
            if mode == "WITHDRAW_GUARDRAILS":
                sc.update(spending_cut_count=int(sim["cuts"][i, 0]), spending_increase_count=int(sim["increases"][i, 0]),
                          lowest_annual_rate_pct=float(level[i].min()))
            out.append(sc)
        return out

    res["scenarios"] = reps(_rank_order(failed, c["fail_day"], c["funded_rate"], c["terminal"], False), False)
    if rate_path:
        res["withdrawal_rate_scenarios"] = reps(_rank_order(failed, c["fail_day"], c["funded_rate"], c["terminal"], True), True)
    return res


def _summary(body: dict) -> dict:
    field = KINDS[body["analysis_type"]][0]
    pol = body[field]
    years = float(pol["horizon_years"])
    out = {"horizon_years": years, "horizon_days": _horizon_days(years)}
    if body["analysis_type"] == "TIME_SCHEDULE":
        _, _, p, _ = _policy(body)
        ends = [0.0] + [x["end_year"] for x in p["phases"]]
        avg = sum(x["annual_rate_pct"] * (e1 - e0) for x, e0, e1 in zip(p["phases"], ends, ends[1:])) / years
        return {**out, "planned_average_rate_pct": avg, "planned_total_withdrawal_multiple": avg * years / 100}
    if body["analysis_type"] == "WEALTH_POLICY":
        k = lc.wp.REVIEW_DAYS[pol["review_frequency"]]
        return {**out, "review_frequency": pol["review_frequency"], "review_interval_days": k, "bands": pol["bands"]}
    if body["analysis_type"] == "GUARDRAIL_POLICY":
        return {**pol, **out, "review_interval_days": lc.wp.REVIEW_DAYS[pol["review_frequency"]]}
    rate = pol["initial_annual_rate_pct"]
    return {**pol, **out, "review_interval_days": lc.wp.REVIEW_DAYS[pol["review_frequency"]],
            "planned_average_rate_pct": rate, "planned_total_withdrawal_multiple": rate * years / 100}


def market(body: dict) -> tuple[dict, pd.DataFrame, pd.DataFrame, list[dict]]:
    """(backtest request, raw prices, aligned prices, backtest portfolios) from the request."""
    ports = [_portfolio(p) for p in body["portfolios"]]
    check({"backtests": ports})  # the weights arrive as a ticker list: validated once they are an allocation
    bb = {"start_date": body.get("start_date") or "1800-01-01", "end_date": body.get("end_date") or "2100-01-01",
          "start_val": 1.0, "cashflow": 0, "benchmark_ticker": next(iter(ports[0]["allocation"])), "backtests": ports,
          "target_currency": body.get("target_currency", "USD")}
    prices, px = bt.market(bb)
    return bb, prices, px, ports


@checked
def run(body: dict) -> dict:
    kind = body["analysis_type"]
    bb, prices, px, ports = market(body)
    infl = px["INFLATION"]
    meta = bt.metadata(bb, prices, px, sorted({t for p in ports for t in p["allocation"]}))
    out = {"status": "ok", "target_currency": meta["target_currency"], "currency_usage": meta["currency_usage"],
           "names": [p.get("name", f"Portfolio {i + 1}") for i, p in enumerate(body["portfolios"])],
           "start_date": px.index[0].strftime("%Y-%m-%d"), "end_date": px.index[-1].strftime("%Y-%m-%d"),
           "limiting_ticker": meta["limiting_ticker"], "errors": [], "analysis_type": kind}
    for field, _, _ in KINDS.values():
        out[f"{field}_summary"], out[f"{field}_results"] = None, []
    stats = {f"{k}_stats_{h}": [] for k in ("sw", "pw", "swr", "pwr") for h in [*map(str, HORIZONS), "rw"]}
    out.update(stats)
    out["withdrawal_surface"] = []
    if kind == "SAFE_RATE":
        proj = bt.projection(body, include=True)
        for p in ports:
            twr = bt.simulate(px, p, bb, infl)["twr"]
            wd = bt.withdrawals(twr, infl, ROLLING_MONTHS, proj)
            for k in ("sw", "pw", "swr", "pwr"):
                for h, st in wd["stats"].items():
                    out[f"{k}_stats_{h}"].append(st[k])
            out["withdrawal_surface"].append(bt.withdrawal_surface(twr, infl, body, include=True))
        return out
    field = KINDS[kind][0]
    out[f"{field}_summary"] = _summary(body)
    infl_r = infl.pct_change().to_numpy()[1:]
    for p, raw in zip(ports, body["portfolios"]):
        reserve = raw.get("reserveTickers") if kind == "LEVEL3_POLICY" else None
        _, rets, alloc, res_names = _groups(px, p, bb, infl, reserve)
        out[f"{field}_results"].append(_policy_result(raw.get("name", ""), body, rets, alloc, res_names, infl_r, px.index))
    return out
