"""Rebalancing Sensitivity: the same portfolio under each frequency × calendar offset
and under band sweeps, compared by CAGR, drawdown, volatility and risk ratios.

Each row is a backtest (`backtest.simulate`), with the statistics of `backtest.stats`.
Rules:
- offsets from 0 to the typical number of sessions of the period − 1 (OFFSETS);
- bands without a calendar (`rebalance_freq` "None"), values start..end with step `step`;
- `mean_abs_drawdown` = mean of |drawdown| over all sessions;
- offset: see `calendar_ends` (clamped to the start of the period; last period with an estimated end). It differs
  from `bt.period_ends`, the backtester's rule (last period counted from the day before the last).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.validate import checked

OFFSETS = {"Daily": 1, "Weekly": 5, "Monthly": 22, "Bi-monthly": 43, "Quarterly": 64, "Every 4 Months": 85,
           "Semiannually": 127, "Yearly": 253}
METRICS = ("cagr", "max_drawdown", "mean_abs_drawdown", "volatility", "sharpe", "sortino", "calmar",
           "ulcer_index", "upi")


PERIOD_DAYS = {"Weekly": 5, "Monthly": 21, "Bi-monthly": 42, "Quarterly": 63, "Every 4 Months": 84,
               "Semiannually": 126, "Yearly": 252}  # round(252 / periods a year)


def calendar_ends(index: pd.DatetimeIndex, freq: str, offset: int) -> np.ndarray:
    """Rebalancing session of each period: period end − `offset` sessions, clamped to the first session of the
    period. In the last period (the one holding the window's last session) the actual end is not used: it is
    estimated as start + PERIOD_DAYS − 1 sessions, complete or not. With offset 0 it yields no event. The window's
    last day never rebalances."""
    key = np.asarray(pd.Index(bt.PERIOD_KEYS[freq](index)))
    starts = np.r_[0, np.nonzero(key[1:] != key[:-1])[0] + 1]
    ends = np.r_[starts[1:] - 1, len(index) - 1]
    n, out = len(index), np.zeros(len(index), dtype=bool)
    for k, (s_, e) in enumerate(zip(starts, ends)):
        if k == len(starts) - 1:
            if offset == 0:
                break
            e = s_ + PERIOD_DAYS[freq] - 1
        p = max(e - offset, s_)
        if 0 < p < n - 1:
            out[p] = True
    return out


def _variants(body: dict):
    if body.get("include_calendar", True):
        for freq in reversed(body["frequencies"]):  # listed from the longest period to the shortest
            for off in range(OFFSETS[freq]):
                yield {"rebalance_freq": freq, "rebalance_offset": off, "variant_type": "CALENDAR", "group": freq,
                       "band_mode": None, "band_variant": None, "band_value": None, "band_lower": None,
                       "band_upper": None}, {"rebalance_freq": freq, "rebalance_offset": off}
    for mode, key in (("ABSOLUTE", "absolute_band_sweep"), ("RELATIVE", "relative_band_sweep")):
        sweep = body.get(key) or {}
        if not sweep.get("enabled"):
            continue
        if sweep.get("asymmetric_enabled"):
            raise NotImplementedError("sweep of asymmetric bands")
        for val in np.arange(sweep["start"], sweep["end"] + sweep["step"] / 2, sweep["step"]):
            val = float(val)
            yield ({"rebalance_freq": "None", "rebalance_offset": 0, "variant_type": "BAND",
                    "group": f"{mode.title()} Bands", "band_mode": mode, "band_variant": "SYMMETRIC",
                    "band_value": val, "band_lower": None, "band_upper": None},
                   {"rebalance_freq": None, f"{mode.lower()}_dev": val})


@checked
def run(body: dict) -> dict:
    if body.get("adj_inflation") or body.get("target_currency", "USD") != "USD" or body.get("drag"):
        raise NotImplementedError("rebalancing-sensitivity: nominal USD without drag only")
    alloc = body["allocation"]
    tickers = list(alloc)
    window = (body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01")
    prices = bt.load_prices(tickers + [bt.RISK_FREE], window)
    px = bt.align({"start_date": window[0], "end_date": window[1]}, prices[tickers]).join(prices[[bt.RISK_FREE]],
                                                                                          how="left").ffill()
    rf = px[bt.RISK_FREE].pct_change().to_numpy()[1:]
    sim_body = {"start_val": 10_000.0}
    rows = []
    orig = bt.period_ends
    for head, port in _variants(body):
        freq, off = port.get("rebalance_freq"), port.get("rebalance_offset", 0)
        if freq and freq != "Daily":  # swaps the calendar rule only in this simulation
            bt.period_ends = lambda index, f, o=0, last=1, _f=freq, _o=off: calendar_ends(index, _f, _o)
        try:
            sim = bt.simulate(px, {"allocation": alloc, "invest_dividends": body.get("invest_dividends", True),
                                   **port}, sim_body, None)
        finally:
            bt.period_ends = orig
        st = bt.stats(sim["twr"], 0.0, rf, 0.0)
        dd = bt.drawdown(sim["twr"].to_numpy()) * 100
        reb, _ = bt.rebalancing(sim, len(px))
        rows.append({**head, "rebalancings": reb["rebalancings"], "rebalancings_per_year": reb["rebalancings_per_year"],
                     "cagr": st["cagr"], "max_drawdown": st["max_drawdown"], "mean_abs_drawdown": float(np.abs(dd).mean()),
                     "volatility": st["std"], "sharpe": st["sharpe"], "sortino": st["sortino"], "calmar": st["calmar"],
                     "ulcer_index": st["ulcer_index"], "upi": st["upi"]})
    return {"effective_start_date": px.index[0].strftime("%Y-%m-%d"),
            "effective_end_date": px.index[-1].strftime("%Y-%m-%d"),
            "limiting_ticker": max(tickers, key=lambda t: bt.native_start(t)), "rows": rows, "errors": []}
