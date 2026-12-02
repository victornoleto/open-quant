"""Dividend Portfolio Analyzer:
the portfolio value follows the PRICE return and distributions leave as cash, without reinvestment ("inferred cash
distributions").

- Portfolio 1 (and 2 under `OWN_DISTRIBUTIONS`): `backtest._simulate` with `invest_dividends=False`. The distribution
  of day i is Σ weight_i (end of day, after rebalancing) × value_{i-1} × (total return − price return)_i, with the
  residue |div| < 1e-5 zeroed, like the backtester's `income`.
- `MATCH_PORTFOLIO_1_DISTRIBUTIONS`: portfolio 2 follows the total return (accepts simulated tickers) and withdraws,
  on each session, portfolio 1's distribution (`min(withdrawal, balance)`, at current weights); the rest is `unfunded`.
- Window: the base day is the last session up to `start_date` (inclusive), as in LETF Analysis.
- Monthly/quarterly/yearly tables: value on the 1st and last session of the period, distributions, % over the start
  of the period and over `start_val`; `Complete` with ≥ 19 / 60 / 248 sessions. Partial ones count in totals, not means.
- `inflation_adjusted`: everything ÷ INFLATION/INFLATION[base day] (purchasing power of the start date).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.tickers import native_start
from oq_tools.core.validate import checked

MIN_OBS = {"monthly": 19, "quarterly": 60, "annual": 248}  # sessions for a period to count as complete
PERIODS = {
    "monthly": lambda ix: ix.strftime("%Y-%m"),
    "quarterly": lambda ix: ix.year.astype(str) + "-Q" + ix.quarter.astype(str),
    "annual": lambda ix: ix.year.astype(str),
}
MATCH = "MATCH_PORTFOLIO_1_DISTRIBUTIONS"
OWN = "OWN_DISTRIBUTIONS"


def _market_body(body: dict, ports: list[dict]) -> dict:
    first = next(iter(ports[0]["allocation"]))
    return {"start_date": body.get("start_date") or "1900-01-01", "end_date": body.get("end_date") or "2100-01-01",
            "start_val": body.get("start_val", 10000), "target_currency": body.get("target_currency", "USD"),
            "backtests": [{**p, "invest_dividends": False} for p in ports], "benchmark_ticker": first}


def _check_real(port: dict) -> None:
    bad = [t for t in port["allocation"] if t.upper().endswith("SIM") or "?" in t or t.upper().startswith("B!")]
    if bad:
        raise ValueError(f"Inferred distributions only exist for market tickers (no simulated/preset/custom): {bad}")


def _first_day(px: pd.DataFrame, start: str) -> pd.DataFrame:
    """Base day = last session up to start_date (inclusive); without start_date or before the data, the first."""
    idx = px.index[px.index <= pd.Timestamp(start)]
    return px.loc[idx[-1]:] if len(idx) else px


def _price_path(px: pd.DataFrame, port: dict, mbody: dict) -> tuple[dict, np.ndarray]:
    """Simulation by price return and the daily distributions in dollars."""
    sim = bt.simulate(px, {**port, "invest_dividends": False}, mbody, None)
    tick = sim["tickers"]
    total = px[tick].pct_change().fillna(0).to_numpy()
    div = total - px[[f"{t}{bt.PRICE_SUFFIX}" for t in tick]].pct_change().fillna(0).to_numpy()
    div[np.abs(div) < 1e-5] = 0  # rounding residue of the series, not a distribution
    v, w = sim["values"].to_numpy(), sim["weights"]
    paid = np.zeros(len(px))
    paid[1:] = (w[1:] * v[:-1, None] * div[1:]).sum(1)
    return sim, paid


def _run_match(px: pd.DataFrame, port: dict, scheduled: np.ndarray, start_val: float) -> tuple[np.ndarray, np.ndarray]:
    """Total return with withdrawals equal to portfolio 1's distributions (cut at 0: the rest is `unfunded`).
    Within the day: return, withdrawal at current weights, rebalance (the backtester's order with cashflow)."""
    tick = list(port["allocation"])
    w = np.array([port["allocation"][t] for t in tick], dtype=float) / 100
    rets = px[tick].pct_change().fillna(0).to_numpy()
    rebal = bt.period_ends(px.index, port.get("rebalance_freq"), port.get("rebalance_offset", 0), last=2)
    if port.get("rebalance_freq") == "Daily":
        rebal[-1] = True
    rebal[0] = False  # on the base day the portfolio is born at the target weights
    n = len(px)
    hold, values, paid = start_val * w, np.empty(n), np.zeros(n)
    for i in range(n):
        if i:
            hold = hold * (1 + rets[i])
            v = hold.sum()
            take = min(scheduled[i], max(v, 0.0))
            if take > 0:
                hold = hold * (1 - take / v)
                paid[i] = take
        v = hold.sum()
        if rebal[i] and v > 0:
            hold = v * w
        values[i] = v
    return values, paid


def _perf(name: str, v: pd.Series, dist: pd.Series, start_val: float, rows: dict) -> dict:
    a = v.to_numpy()
    ret = np.divide(a[1:], a[:-1], out=np.zeros(len(a) - 1), where=a[:-1] > 0) - 1
    years = (v.index[-1] - v.index[0]).days / bt.DAYS_PER_YEAR
    dd = bt.drawdown(np.maximum(a, 1e-300)) * 100
    total = float(dist.sum())

    def avg(kind: str) -> float | None:
        full = [r["distribution_pct_initial_value"] for r in rows[kind] if r["status"] == "Complete"]
        return float(np.mean(full)) if full else None

    annual_full = [r["distributions"] for r in rows["annual"] if r["status"] == "Complete"]
    return {"name": name, "ending_price_value": float(a[-1]), "cumulative_price_return": (a[-1] / a[0] - 1) * 100,
            "price_cagr": ((a[-1] / a[0]) ** (1 / years) - 1) * 100 if a[-1] > 0 else -100.0,
            "volatility": float(ret.std() * np.sqrt(bt.TRADING_DAYS) * 100), "max_drawdown": float(dd.min()),
            "total_distributions": total, "total_distribution_pct": total / start_val * 100,
            "average_annual_distribution": float(np.mean(annual_full)) if annual_full else None,
            "average_monthly_distribution_pct": avg("monthly"), "average_quarterly_distribution_pct": avg("quarterly"),
            "average_annual_distribution_pct": avg("annual")}


def _rows(v: pd.Series, dist: pd.Series, unfunded: pd.Series, start_val: float, kind: str) -> list[dict]:
    key = pd.Index(PERIODS[kind](v.index))
    out = []
    for label in pd.unique(key):
        m = key == label
        first, last = float(v[m].iloc[0]), float(v[m].iloc[-1])
        d = float(dist[m].sum())
        out.append({"period": label, "beginning_price_value": first, "ending_price_value": last, "distributions": d,
                    "distribution_pct": d / first * 100 if first else 0.0,
                    "distribution_pct_initial_value": d / start_val * 100,
                    "unfunded_cashflow": float(unfunded[m].sum()),
                    "status": "Complete" if m.sum() >= MIN_OBS[kind] else "Partial"})
    return out


def _block(name: str, v: pd.Series, dist: pd.Series, unfunded: pd.Series, start_val: float) -> dict:
    rows = {k: _rows(v, dist, unfunded, start_val, k) for k in PERIODS}
    ts = bt._ts(v.index)
    return {"performance": _perf(name, v, dist, start_val, rows), "price_history": [ts, v.tolist()],
            "drawdown": [ts, (bt.drawdown(np.maximum(v.to_numpy(), 1e-300)) * 100).tolist()], **rows}


@checked
def run(body: dict) -> dict:
    p1 = body["portfolio"]
    cmp_ = body.get("comparison")
    ports = [p1] + ([cmp_["portfolio"]] if cmp_ else [])
    mode = cmp_.get("mode", OWN) if cmp_ else None
    _check_real(p1)
    if mode == OWN:
        _check_real(ports[1])
    if body.get("target_currency", "USD") != "USD" and mode == MATCH:
        raise NotImplementedError("currency ≠ USD in MATCH mode is not supported")
    mbody = _market_body(body, ports)
    prices, px = bt.market(mbody)
    px = _first_day(px, mbody["start_date"])
    start_val = float(body.get("start_val", 10000))
    deflator = px["INFLATION"] / px["INFLATION"].iloc[0]
    zero = pd.Series(0.0, index=px.index)

    sim1, paid1 = _price_path(px, p1, mbody)
    series = [(sim1["values"], pd.Series(paid1, index=px.index), zero)]
    scheduled = withdrawn = None
    if mode == OWN:
        sim2, paid2 = _price_path(px, ports[1], mbody)
        series.append((sim2["values"], pd.Series(paid2, index=px.index), zero))
    elif mode == MATCH:
        vals, paid = _run_match(px, ports[1], paid1, start_val)
        series.append((pd.Series(vals, index=px.index), pd.Series(paid, index=px.index),
                       pd.Series(paid1 - paid, index=px.index)))
        scheduled = paid1

    def blocks(real: bool) -> dict:
        d = deflator if real else 1
        out = [_block(p.get("name", ""), v / d, dist / d, un / d, start_val) for p, (v, dist, un) in zip(ports, series)]
        res = out[0]
        res["comparison"] = None
        if mode:
            c = out[1]
            c["mode"], c["cashflow_role"] = mode, "DISTRIBUTIONS" if mode == OWN else "MATCHED_WITHDRAWALS"
            if mode == MATCH:
                dist, un = series[1][1] / d, series[1][2] / d
                paid_t, un_t = float(dist.sum()), float(un.sum())
                dep = series[1][0]
                gone = dep.index[dep.to_numpy() <= 0]
                c.update({"scheduled_withdrawals": paid_t + un_t, "paid_withdrawals": paid_t,
                          "unfunded_withdrawals": un_t,
                          "depletion_date": gone[0].strftime("%Y-%m-%d") if len(gone) else None})
            else:
                c.update({"scheduled_withdrawals": None, "paid_withdrawals": None, "unfunded_withdrawals": None,
                          "depletion_date": None})
            res["comparison"] = {"mode": c.pop("mode"), "cashflow_role": c.pop("cashflow_role"), **c}
        return res

    nominal, real = blocks(False), blocks(True)
    tickers = list(dict.fromkeys(t for p in ports for t in p["allocation"]))
    firsts = {t: native_start(t) for t in tickers}
    limiting = ""
    if body.get("start_date") and pd.Timestamp(body["start_date"]) < max(firsts.values()):
        limiting = max(firsts, key=lambda t: firsts[t])
    cur = body.get("target_currency", "USD")
    return {
        "target_currency": cur,
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": cur != "USD"}
                           for t in tickers],
        "portfolio_name": p1.get("name", ""), "comparison_portfolio_name": ports[1].get("name", "") if mode else "",
        "comparison_mode": mode,
        "effective_start_date": px.index[0].strftime("%Y-%m-%d"), "effective_end_date": px.index[-1].strftime("%Y-%m-%d"),
        "limiting_ticker": limiting,
        **{k: nominal[k] for k in ("performance", "price_history", "drawdown", "monthly", "quarterly", "annual")},
        "nominal": nominal, "inflation_adjusted": real, "initial_inflation_adjusted": False, "errors": [],
    }
